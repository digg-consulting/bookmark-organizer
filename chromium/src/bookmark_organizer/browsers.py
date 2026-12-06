"""Locate Brave, Chrome and Chromium profiles and detect running browsers."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

__all__ = [
    "SUPPORTED_BROWSERS",
    "auto_detect_browser",
    "bookmarks_path",
    "browser_for_path",
    "candidate_paths",
    "find_profiles",
    "is_browser_running",
    "list_profiles",
    "user_data_dirs",
]

SUPPORTED_BROWSERS = ("brave", "chrome", "chromium")

# Process names as reported by pgrep -x (macOS: app name; Linux: 15-char comm)
# and by tasklist on Windows.
_PROCESS_NAMES: dict[str, tuple[str, ...]] = {
    "brave": ("Brave Browser", "brave", "brave.exe"),
    "chrome": ("Google Chrome", "chrome", "chrome.exe"),
    "chromium": ("Chromium", "chromium", "chromium-browse", "chromium.exe"),
}


def user_data_dirs(browser: str) -> list[Path]:
    """Candidate "User Data" directories for a browser on macOS, Linux and Windows."""
    home = Path.home()
    mac = home / "Library" / "Application Support"
    linux = home / ".config"
    local = os.environ.get("LOCALAPPDATA")
    win = Path(local) if local else home / "AppData" / "Local"
    table = {
        "brave": [
            mac / "BraveSoftware" / "Brave-Browser",
            linux / "BraveSoftware" / "Brave-Browser",
            win / "BraveSoftware" / "Brave-Browser" / "User Data",
        ],
        "chrome": [
            mac / "Google" / "Chrome",
            linux / "google-chrome",
            win / "Google" / "Chrome" / "User Data",
        ],
        "chromium": [
            mac / "Chromium",
            linux / "chromium",
            win / "Chromium" / "User Data",
        ],
    }
    return table[browser]


def candidate_paths(browser: str, profile: str = "Default") -> list[Path]:
    return [d / profile / "Bookmarks" for d in user_data_dirs(browser)]


def bookmarks_path(browser: str, profile: str = "Default") -> Path | None:
    """The first existing Bookmarks file for ``browser`` / ``profile``, if any."""
    for candidate in candidate_paths(browser, profile):
        if candidate.is_file():
            return candidate
    return None


def auto_detect_browser(profile: str = "Default") -> str | None:
    """Return the first of brave, chrome, chromium that has a Bookmarks file."""
    for browser in SUPPORTED_BROWSERS:
        if bookmarks_path(browser, profile) is not None:
            return browser
    return None


def list_profiles(browser: str) -> list[str]:
    """Profile directory names (Default, Profile 1, ...) that contain bookmarks."""
    found: list[str] = []
    for data_dir in user_data_dirs(browser):
        if not data_dir.is_dir():
            continue
        for child in sorted(data_dir.iterdir()):
            if (child / "Bookmarks").is_file() and child.name not in found:
                found.append(child.name)
    return found


def find_profiles(browser: str = "all", profile: str = "all") -> list[tuple[str, str, Path]]:
    """``(browser, profile, Bookmarks path)`` for every match, in Brave, Chrome, Chromium order.

    ``browser`` and ``profile`` are a name or ``"all"``. Profiles without a
    Bookmarks file are skipped.
    """
    names = SUPPORTED_BROWSERS if browser == "all" else (browser,)
    found: list[tuple[str, str, Path]] = []
    for name in names:
        profiles = list_profiles(name) if profile == "all" else [profile]
        for prof in profiles:
            path = bookmarks_path(name, prof)
            if path is not None:
                found.append((name, prof, path))
    return found


def browser_for_path(path: Path) -> str | None:
    """If ``path`` is inside a known browser profile, return that browser."""
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        return None
    for browser in SUPPORTED_BROWSERS:
        for data_dir in user_data_dirs(browser):
            try:
                if resolved.is_relative_to(data_dir.resolve()):
                    return browser
            except OSError:
                continue
    return None


def is_browser_running(browser: str) -> bool:
    """Best-effort check whether ``browser`` is running. False if it cannot tell."""
    names = _PROCESS_NAMES[browser]
    if sys.platform == "win32":
        try:
            out = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, check=False
            ).stdout.lower()
        except OSError:
            return False
        return any(f'"{n.lower()}"' in out for n in names if n.endswith(".exe"))
    pgrep = shutil.which("pgrep")
    if pgrep is None:
        return False
    for name in names:
        if name.endswith(".exe"):
            continue
        result = subprocess.run([pgrep, "-x", name], capture_output=True, check=False)
        if result.returncode == 0:
            return True
    return False
