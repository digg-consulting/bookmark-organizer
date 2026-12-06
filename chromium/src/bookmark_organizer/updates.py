"""Check GitHub for a newer release and offer to install it.

Runs once at the start of every command. It never gets in the way:

* Any network problem, timeout or odd answer means "no update" and the command
  carries on.
* It only asks when a person is at the terminal and the tool was installed with
  the installer (``uv tool``). Otherwise it prints the update command.
* ``--no-update-check`` or ``BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1`` turns it off.

An accepted update runs the release's own ``update.sh`` with the tag and the
SHA-256 from the release notes, so the download is verified, then re-runs the
original command with the new version.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from rich.console import Console
from rich.prompt import Confirm

__all__ = [
    "DISABLE_ENV",
    "Release",
    "check_for_update",
    "fetch_latest_release",
    "parse_version",
]

REPO = "digg-consulting/bookmark-organizer"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
UPDATE_SCRIPT_URL = "https://raw.githubusercontent.com/{repo}/{tag}/chromium/update.sh"
DISABLE_ENV = "BOOKMARK_ORGANIZER_NO_UPDATE_CHECK"
TIMEOUT_SECONDS = 2.0

console = Console(stderr=True)
Opener = Callable[..., Any]


@dataclass(frozen=True)
class Release:
    tag: str
    version: tuple[int, int, int]
    sha256: str | None


def parse_version(text: str) -> tuple[int, int, int] | None:
    """``"v1.2.3"`` or ``"1.2.3"`` -> ``(1, 2, 3)``; anything else (pre-releases too) -> None."""
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text.strip())
    if match is None:
        return None
    major, minor, patch = (int(g) for g in match.groups())
    return major, minor, patch


def _sha256_from_notes(body: str) -> str | None:
    match = re.search(r"\b[0-9a-f]{64}\b", body or "")
    return match.group(0) if match else None


def fetch_latest_release(opener: Opener = urllib.request.urlopen) -> Release | None:
    """The latest published release, or None if it can't be determined quickly."""
    request = urllib.request.Request(
        LATEST_URL,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "bookmark-organizer"},
    )
    try:
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - an update check must never break a command
        return None
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    tag = str(data.get("tag_name", ""))
    version = parse_version(tag)
    if version is None:
        return None
    return Release(tag=tag, version=version, sha256=_sha256_from_notes(str(data.get("body") or "")))


def _installed_with_installer() -> bool:
    """True when running from the ``uv tool`` environment the installer creates."""
    prefix = sys.prefix.replace("\\", "/")
    return "/uv/tools/bookmark-organizer" in prefix


def _update_command(release: Release) -> str:
    url = UPDATE_SCRIPT_URL.format(repo=REPO, tag=release.tag)
    env = f"BOOKMARK_ORGANIZER_REF={release.tag}"
    if release.sha256:
        env += f" BOOKMARK_ORGANIZER_SHA256={release.sha256}"
    return f"curl -fsSL {url} | {env} bash"


def _run_update(release: Release, opener: Opener = urllib.request.urlopen) -> bool:
    url = UPDATE_SCRIPT_URL.format(repo=REPO, tag=release.tag)
    try:
        with opener(url, timeout=30) as response:
            script = response.read().decode("utf-8")
    except Exception:  # noqa: BLE001
        return False
    env = dict(os.environ, BOOKMARK_ORGANIZER_REF=release.tag, **{DISABLE_ENV: "1"})
    if release.sha256:
        env["BOOKMARK_ORGANIZER_SHA256"] = release.sha256
    return subprocess.run(["bash", "-c", script], env=env, check=False).returncode == 0


def check_for_update(current: str, *, interactive: bool | None = None) -> None:
    """Tell the user about a newer release and, if they agree, install it and re-run."""
    if os.environ.get(DISABLE_ENV):
        return
    installed = parse_version(current)
    release = fetch_latest_release()
    if installed is None or release is None or release.version <= installed:
        return

    console.print(
        f"[bold yellow]bookmark-organizer {release.tag} is available[/bold yellow] "
        f"(you have v{current})."
    )
    if interactive is None:
        interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if not interactive or not _installed_with_installer():
        console.print(f"To update, run:\n  {_update_command(release)}")
        return
    if not Confirm.ask("Update now?", default=True, console=console):
        console.print(
            f"[dim]Continuing with v{current}. To update later: {_update_command(release)}[/dim]"
        )
        return
    if not release.sha256:
        console.print("[yellow]The release notes have no SHA-256; the download won't be verified.[/yellow]")
    if not _run_update(release):
        console.print(f"[red]Update failed. Continuing with v{current}.[/red]")
        return
    console.print(f"[green]Updated to {release.tag}. Running your command again…[/green]")
    os.environ[DISABLE_ENV] = "1"
    os.execvp(sys.argv[0], sys.argv)
