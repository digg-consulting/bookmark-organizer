"""CLI commands for bookmark-organizer."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.prompt import Confirm
from rich.table import Table

from . import __version__
from .browsers import (
    SUPPORTED_BROWSERS,
    browser_for_path,
    find_profiles,
    is_browser_running,
)
from .checksum import checksum_status
from .cleanup import (
    ChangeLog,
    auto_cleanup_folders,
    auto_cleanup_links,
    interactive_cleanup_folders,
    interactive_cleanup_links,
    remove_empty_folders,
)
from .dedup import group_by_normalized_url, group_duplicate_folders
from .parser import (
    BookmarksFormatError,
    build_trees,
    collect_bookmarks,
    collect_folders,
    load_bookmarks,
)
from .reporter import print_changes, print_duplicate_folders, print_duplicate_links
from .updates import check_for_update
from .writer import backup_file, list_backups, restore_backup, write_bookmarks

__all__ = ["app"]

app = typer.Typer(
    help="Find and remove duplicate bookmarks and folders in Brave, Chrome and Chromium",
    no_args_is_help=True,
)
console = Console()


def _print_version(value: bool) -> None:
    if value:
        console.print(f"bookmark-organizer {__version__}")
        raise typer.Exit()


@app.callback()
def _main(
    version: bool = typer.Option(
        False, "--version", callback=_print_version, is_eager=True, help="Show the version and exit"
    ),
    no_update_check: bool = typer.Option(
        False,
        "--no-update-check",
        help="Don't check GitHub for a newer release (or set BOOKMARK_ORGANIZER_NO_UPDATE_CHECK=1)",
    ),
) -> None:
    if not no_update_check:
        check_for_update(__version__)


class FolderMatch(str, Enum):
    name = "name"
    path = "path"


_BROWSER_NAMES = {"brave": "Brave", "chrome": "Chrome", "chromium": "Chromium"}


def _browser_callback(value: str) -> str:
    if value == "auto":  # v0.2.0 name; "all" replaced it
        return "all"
    if value not in ("all", *SUPPORTED_BROWSERS):
        raise typer.BadParameter("Browser must be 'all', 'brave', 'chrome', or 'chromium'")
    return value


_INPUT_PATH = typer.Argument(
    None, help="Path to a Bookmarks JSON file. Defaults to the browsers' own files."
)
_BROWSER = typer.Option(
    "all",
    "--browser",
    "-b",
    help="all (default), brave, chrome, or chromium",
    callback=_browser_callback,
)
_PROFILE = typer.Option(
    None,
    "--profile",
    "-p",
    help="Profile folder, e.g. 'Default' or 'Profile 1', or 'all'. "
    "Needed when a browser has more than one profile.",
)
_FOLDER_MATCH = typer.Option(
    FolderMatch.name,
    "--folder-match",
    help="name: same folder name anywhere in the tree. path: same full path only.",
)
_IGNORE_FRAGMENT = typer.Option(
    False, "--ignore-fragment", help="Treat URLs that differ only after '#' as duplicates"
)
_LOOSE = typer.Option(
    False,
    "--loose",
    help="Also match http/https, www/bare host, and ignore tracking parameters (utm_*, fbclid, ...)",
)

_OUTPUT = typer.Option(
    None, "--output", "-o", help="Write the result to this file instead of the input file"
)
_FROM = typer.Option(None, "--from", help="Backup file to restore. Defaults to the newest backup.")


def _fail(message: str) -> typer.Exit:
    console.print(f"[red]{message}[/red]")
    return typer.Exit(1)


@dataclass(frozen=True)
class Target:
    """One Bookmarks file to work on: a browser profile, or a file given on the command line."""

    path: Path
    browser: str | None = None
    profile: str | None = None

    @property
    def label(self) -> str:
        if self.browser is None or self.profile is None:
            return str(self.path)
        return f"{_BROWSER_NAMES[self.browser]} · {self.profile}"


def _resolve_targets(
    input_path: Path | None, browser: str, profile: str | None
) -> list[Target]:
    if input_path is not None:
        if not input_path.is_file():
            raise _fail(f"Bookmarks file not found: {input_path}")
        return [Target(input_path, browser_for_path(input_path))]
    if profile is None:
        return _single_profile_targets(browser)
    targets = [Target(path, b, p) for b, p, path in find_profiles(browser, profile)]
    if targets:
        return targets
    browsers = "Brave, Chrome or Chromium" if browser == "all" else _BROWSER_NAMES[browser]
    where = "" if profile == "all" else f" for profile '{profile}'"
    hint = ""
    if profile != "all":
        others = [f"{_BROWSER_NAMES[b]} · {p}" for b, p, _ in find_profiles(browser, "all")]
        hint = f" Profiles with bookmarks: {', '.join(others)}." if others else ""
    raise _fail(f"No {browsers} bookmarks found{where}.{hint} Pass --browser/--profile or a file path.")


def _single_profile_targets(browser: str) -> list[Target]:
    """Without --profile: each browser's only profile; stop if any browser has several."""
    found = find_profiles(browser, "all")
    if not found:
        names = "Brave, Chrome or Chromium" if browser == "all" else _BROWSER_NAMES[browser]
        raise _fail(f"No {names} bookmarks found. Pass --browser or a file path.")
    by_browser: dict[str, list[tuple[str, Path]]] = {}
    for b, p, path in found:
        by_browser.setdefault(b, []).append((p, path))
    several = {b: [p for p, _ in items] for b, items in by_browser.items() if len(items) > 1}
    if several:
        lines = "; ".join(f"{_BROWSER_NAMES[b]}: {', '.join(ps)}" for b, ps in several.items())
        raise _fail(
            f"Choose a profile. More than one was found ({lines}). "
            'Pass --profile "<name>", or --profile all to use every profile.'
        )
    return [Target(items[0][1], b, items[0][0]) for b, items in by_browser.items()]


def _print_targets(targets: list[Target], title: str) -> None:
    table = Table(title=title)
    table.add_column("Browser · profile", style="cyan")
    table.add_column("Bookmarks file", style="dim")
    for t in targets:
        table.add_row(t.label, str(t.path))
    console.print(table)


def _header(target: Target) -> None:
    console.rule(f"[bold]{target.label}[/bold]")


def _load(path: Path) -> dict[str, Any]:
    try:
        return load_bookmarks(path)
    except BookmarksFormatError as exc:
        raise _fail(str(exc)) from exc


def _running_browsers(paths: list[Path]) -> list[str]:
    """Browsers that own one of ``paths`` and appear to be running."""
    owners = {b for b in (browser_for_path(p) for p in paths) if b is not None}
    return [b for b in SUPPORTED_BROWSERS if b in owners and is_browser_running(b)]


def _ensure_browsers_closed(paths: list[Path], allow_running: bool) -> None:
    if allow_running:
        return
    running = _running_browsers(paths)
    if running:
        names = " and ".join(_BROWSER_NAMES[b] for b in running)
        verb, them = ("is", "it") if len(running) == 1 else ("are", "them")
        raise _fail(
            f"{names} {verb} running. Quit {them} first; nothing was changed. "
            "A running browser keeps bookmarks "
            "in memory and overwrites the file on exit. Use --output to write a copy "
            "instead, or --allow-running to override."
        )


def _report_checksum(data: dict[str, Any], *, verbose: bool) -> None:
    status = checksum_status(data)
    if status == "mismatch":
        console.print(
            "[yellow]Warning: the file's stored checksum does not match its contents. "
            "It may have been edited outside the browser.[/yellow]"
        )
    elif verbose:
        label = "verified" if status == "match" else "not present"
        console.print(f"[dim]Checksum {label}.[/dim]")


@app.command()
def scan(
    input_path: Path | None = _INPUT_PATH,
    browser: str = _BROWSER,
    profile: str | None = _PROFILE,
    links: bool = typer.Option(True, "--links/--no-links", help="Scan for duplicate links"),
    folders: bool = typer.Option(True, "--folders/--no-folders", help="Scan for duplicate folders"),
    folder_match: FolderMatch = _FOLDER_MATCH,
    ignore_fragment: bool = _IGNORE_FRAGMENT,
    loose: bool = _LOOSE,
) -> None:
    """Report duplicate links and folders. Never changes anything.

    Scans every browser unless --browser narrows it. A browser with several
    profiles needs --profile (a name, or 'all').
    """
    targets = _resolve_targets(input_path, browser, profile)
    for target in targets:
        if len(targets) > 1:
            _header(target)
        data = _load(target.path)
        console.print(f"Scanning {target.path}")
        _report_checksum(data, verbose=True)
        trees = build_trees(data)
        if links:
            print_duplicate_links(
                group_by_normalized_url(
                    collect_bookmarks(trees), ignore_fragment=ignore_fragment, loose=loose
                )
            )
        if folders:
            print_duplicate_folders(
                group_duplicate_folders(collect_folders(trees), match=folder_match.value)
            )


@dataclass
class _Outcome:
    target: Target
    removed: int = 0
    merged: int = 0
    status: str = "no duplicates"


def _dedupe_one(
    target: Target,
    *,
    interactive: bool,
    links: bool,
    folders: bool,
    folder_match: FolderMatch,
    ignore_fragment: bool,
    loose: bool,
    remove_empty: bool,
    dry_run: bool,
    output: Path | None,
    backup: bool,
    ask: bool,
) -> _Outcome:
    outcome = _Outcome(target)
    write_path = output or target.path
    data = _load(target.path)
    _report_checksum(data, verbose=False)
    trees = build_trees(data)
    log = ChangeLog()

    folder_groups = (
        group_duplicate_folders(collect_folders(trees), match=folder_match.value) if folders else []
    )
    dup_links = []
    if links:
        dup_links = group_by_normalized_url(
            collect_bookmarks(trees), ignore_fragment=ignore_fragment, loose=loose
        )
        n_links = sum(len(g.items) - 1 for g in dup_links)
        console.print(
            f"[bold]Found {len(folder_groups)} duplicate folder group(s) and "
            f"{n_links} duplicate bookmark(s) in {len(dup_links)} group(s).[/bold]"
        )
        if folder_groups and dup_links:
            console.print("Folders are handled first (step 1 of 2), then bookmarks (step 2 of 2).")
    elif folder_groups:
        console.print(f"[bold]Found {len(folder_groups)} duplicate folder group(s).[/bold]")

    two_steps = bool(folder_groups and dup_links)
    if folder_groups:
        if two_steps:
            console.print("\n[bold underline]Step 1 of 2: duplicate folders[/bold underline]")
        if interactive:
            interactive_cleanup_folders(folder_groups, log)
        else:
            auto_cleanup_folders(folder_groups, log)

    if links and not log.stopped:
        link_groups = group_by_normalized_url(
            collect_bookmarks(trees), ignore_fragment=ignore_fragment, loose=loose
        )
        if link_groups:
            step = "Step 2 of 2: " if two_steps else ""
            console.print(
                f"\n[bold underline]{step}duplicate bookmarks[/bold underline] "
                f"({len(link_groups)} group(s))"
            )
            if interactive:
                interactive_cleanup_links(link_groups, log)
            else:
                auto_cleanup_links(link_groups, log)

    if remove_empty and not log.stopped:
        for _, root in trees:
            remove_empty_folders(root, log)

    if not log.changes:
        console.print("[green]No duplicates found. Nothing to change.[/green]")
        return outcome

    outcome.removed = log.count("remove-link")
    outcome.merged = log.count("merge-folder")
    print_changes(log, title="Planned changes" if dry_run else "Changes")
    for key, root in trees:
        data["roots"][key] = root.to_dict()

    if dry_run:
        outcome.status = "dry run, not written"
        return outcome
    if ask and not Confirm.ask(f"Write changes to {write_path}?", default=True):
        console.print("[yellow]Changes discarded.[/yellow]")
        outcome.status = "discarded"
        return outcome
    if backup and write_path.exists():
        saved = backup_file(write_path)
        console.print(f"[yellow]Backup saved to {saved}[/yellow]")
    write_bookmarks(data, write_path)
    console.print(f"[green]Changes written to {write_path}[/green]")
    outcome.status = "written"
    return outcome


def _print_summary(outcomes: list[_Outcome]) -> None:
    table = Table(title="Summary")
    table.add_column("Browser · profile", style="cyan")
    table.add_column("Links removed", justify="right")
    table.add_column("Folders merged", justify="right")
    table.add_column("Result")
    for o in outcomes:
        table.add_row(o.target.label, str(o.removed), str(o.merged), o.status)
    console.print(table)


def dedupe(
    ctx: typer.Context,
    input_path: Path | None = _INPUT_PATH,
    browser: str = _BROWSER,
    profile: str | None = _PROFILE,
    interactive: bool = typer.Option(
        True, "--interactive/--auto", help="Ask about each group, or keep the first automatically"
    ),
    links: bool = typer.Option(True, "--links/--no-links", help="Remove duplicate links"),
    folders: bool = typer.Option(True, "--folders/--no-folders", help="Merge duplicate folders"),
    folder_match: FolderMatch = _FOLDER_MATCH,
    ignore_fragment: bool = _IGNORE_FRAGMENT,
    loose: bool = _LOOSE,
    remove_empty: bool = typer.Option(False, "--remove-empty", help="Remove empty folders afterwards"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show every change without writing"),
    output: Path | None = _OUTPUT,
    backup: bool = typer.Option(
        True, "--backup/--no-backup", help="Save a timestamped copy of the file before overwriting it"
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y", help="Don't ask before deduping several profiles or writing changes"
    ),
    allow_running: bool = typer.Option(
        False, "--allow-running", help="Write even if a browser appears to be running"
    ),
) -> None:
    """Remove duplicate links and merge duplicate folders, in each browser separately.

    Works on every browser unless --browser narrows it. A browser with several
    profiles needs --profile (a name, or 'all').
    Folders are processed first (their contents are merged, never dropped, unless
    you choose to delete them), then links are deduplicated in the merged tree.
    Browsers are not synced with each other.
    """
    if ctx.info_name == "clean":
        console.print("[dim]Note: `clean` is now called `dedupe`.[/dim]")
    targets = _resolve_targets(input_path, browser, profile)
    if output is not None and len(targets) > 1:
        raise _fail(
            f"--output writes one file, but {len(targets)} profiles were found. "
            "Pick one with --browser and --profile, or pass a file path."
        )
    if not dry_run and output is None:
        _ensure_browsers_closed([t.path for t in targets], allow_running)

    if len(targets) > 1:
        verb = "Checking" if dry_run else "Deduping"
        _print_targets(targets, f"{verb} {len(targets)} browser profiles, each on its own")
        if not dry_run and not yes and not Confirm.ask(
            f"Dedupe all {len(targets)} profiles above?", default=True
        ):
            console.print("[yellow]Nothing changed.[/yellow]")
            raise typer.Exit(0)

    outcomes: list[_Outcome] = []
    for target in targets:
        if len(targets) > 1:
            _header(target)
        outcomes.append(
            _dedupe_one(
                target,
                interactive=interactive,
                links=links,
                folders=folders,
                folder_match=folder_match,
                ignore_fragment=ignore_fragment,
                loose=loose,
                remove_empty=remove_empty,
                dry_run=dry_run,
                output=output,
                backup=backup,
                ask=not yes,
            )
        )
    if len(targets) > 1:
        _print_summary(outcomes)
    if dry_run and any(o.status.startswith("dry run") for o in outcomes):
        console.print("[yellow]Dry run complete. No changes written.[/yellow]")


app.command("dedupe")(dedupe)
app.command("clean", hidden=True)(dedupe)


@app.command()
def restore(
    input_path: Path | None = _INPUT_PATH,
    browser: str = _BROWSER,
    profile: str | None = _PROFILE,
    backup_path: Path | None = _FROM,
    list_only: bool = typer.Option(False, "--list", help="List available backups and exit"),
    allow_running: bool = typer.Option(
        False, "--allow-running", help="Restore even if the browser appears to be running"
    ),
) -> None:
    """Restore a backup made by `dedupe`. The current file is backed up first.

    Works on one browser profile at a time.
    """
    targets = _resolve_targets(input_path, browser, profile)
    if len(targets) > 1:
        _print_targets(targets, "Profiles found")
        raise _fail(
            "restore works on one profile at a time. Pick one with --browser and --profile, "
            'e.g. --browser chrome --profile "Default".'
        )
    path = targets[0].path
    backups = list_backups(path)
    if list_only:
        if not backups:
            console.print(f"No backups found next to {path}.")
            raise typer.Exit(0)
        table = Table(title=f"Backups of {path}")
        table.add_column("#", style="cyan")
        table.add_column("File", style="white")
        for i, b in enumerate(backups, 1):
            table.add_row(str(i), b.name)
        console.print(table)
        raise typer.Exit(0)

    source = backup_path or (backups[0] if backups else None)
    if source is None or not source.is_file():
        raise _fail(f"No backup to restore for {path}.")
    _load(source)  # refuse to restore a file that is not valid bookmarks JSON
    _ensure_browsers_closed([path], allow_running)
    if not Confirm.ask(f"Replace {path} with {source.name}?", default=False):
        console.print("[yellow]Restore cancelled.[/yellow]")
        raise typer.Exit(0)
    saved = backup_file(path)
    restore_backup(source, path)
    console.print(f"[green]Restored {source.name}. Previous file saved to {saved.name}.[/green]")


if __name__ == "__main__":
    app()
