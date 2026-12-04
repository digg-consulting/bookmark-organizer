"""CLI commands for bookmark-organizer."""
from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.prompt import Confirm
from rich.table import Table

from .browsers import (
    SUPPORTED_BROWSERS,
    auto_detect_browser,
    bookmarks_path,
    browser_for_path,
    is_browser_running,
    list_profiles,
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
from .writer import backup_file, list_backups, restore_backup, write_bookmarks

__all__ = ["app"]

app = typer.Typer(
    help="Detect and clean up duplicate bookmarks in Brave, Chrome and Chromium",
    no_args_is_help=True,
)
console = Console()


class FolderMatch(str, Enum):
    name = "name"
    path = "path"


def _browser_callback(value: str) -> str:
    if value not in ("auto", *SUPPORTED_BROWSERS):
        raise typer.BadParameter("Browser must be 'auto', 'brave', 'chrome', or 'chromium'")
    return value


_INPUT_PATH = typer.Argument(
    None, help="Path to a Bookmarks JSON file. Defaults to the browser profile's live file."
)
_BROWSER = typer.Option(
    "auto",
    "--browser",
    "-b",
    help="auto, brave, chrome, or chromium",
    callback=_browser_callback,
)
_PROFILE = typer.Option(
    "Default", "--profile", "-p", help="Browser profile folder, e.g. 'Default' or 'Profile 1'"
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


def _resolve_path(input_path: Path | None, browser: str, profile: str) -> Path:
    if input_path is not None:
        if not input_path.is_file():
            raise _fail(f"Bookmarks file not found: {input_path}")
        return input_path
    if browser == "auto":
        detected = auto_detect_browser(profile)
        if detected is None:
            raise _fail(
                f"No Brave, Chrome or Chromium bookmarks found for profile '{profile}'. "
                "Pass --browser/--profile or a file path."
            )
        browser = detected
        console.print(f"[yellow]Auto-detected browser: {browser}[/yellow]")
    path = bookmarks_path(browser, profile)
    if path is None:
        profiles = list_profiles(browser)
        hint = f" Profiles with bookmarks: {', '.join(profiles)}." if profiles else ""
        raise _fail(f"No {browser} bookmarks found for profile '{profile}'.{hint}")
    return path


def _load(path: Path) -> dict[str, Any]:
    try:
        return load_bookmarks(path)
    except BookmarksFormatError as exc:
        raise _fail(str(exc)) from exc


def _ensure_browser_closed(path: Path, allow_running: bool) -> None:
    browser = browser_for_path(path)
    if browser is None or allow_running:
        return
    if is_browser_running(browser):
        raise _fail(
            f"{browser.capitalize()} is running. Quit it before changing {path}: "
            "the browser keeps bookmarks in memory and overwrites the file on exit. "
            "Use --output to write a copy instead, or --allow-running to override."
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
    profile: str = _PROFILE,
    links: bool = typer.Option(True, "--links/--no-links", help="Scan for duplicate links"),
    folders: bool = typer.Option(True, "--folders/--no-folders", help="Scan for duplicate folders"),
    folder_match: FolderMatch = _FOLDER_MATCH,
    ignore_fragment: bool = _IGNORE_FRAGMENT,
    loose: bool = _LOOSE,
) -> None:
    """Report duplicate links and folders. Never changes anything."""
    path = _resolve_path(input_path, browser, profile)
    data = _load(path)
    console.print(f"Scanning {path}")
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


@app.command()
def clean(
    input_path: Path | None = _INPUT_PATH,
    browser: str = _BROWSER,
    profile: str = _PROFILE,
    interactive: bool = typer.Option(
        True, "--interactive/--auto", help="Ask about each group, or keep the first automatically"
    ),
    links: bool = typer.Option(True, "--links/--no-links", help="Clean duplicate links"),
    folders: bool = typer.Option(True, "--folders/--no-folders", help="Clean duplicate folders"),
    folder_match: FolderMatch = _FOLDER_MATCH,
    ignore_fragment: bool = _IGNORE_FRAGMENT,
    loose: bool = _LOOSE,
    remove_empty: bool = typer.Option(False, "--remove-empty", help="Remove empty folders after cleanup"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show every change without writing"),
    output: Path | None = _OUTPUT,
    backup: bool = typer.Option(
        True, "--backup/--no-backup", help="Save a timestamped copy of the file before overwriting it"
    ),
    allow_running: bool = typer.Option(
        False, "--allow-running", help="Write even if the browser appears to be running"
    ),
) -> None:
    """Remove duplicate links and merge duplicate folders.

    Folders are processed first (their contents are merged, never dropped, unless
    you choose to delete them), then links are deduplicated in the merged tree.
    """
    path = _resolve_path(input_path, browser, profile)
    write_path = output or path
    if not dry_run:
        _ensure_browser_closed(write_path, allow_running)

    data = _load(path)
    _report_checksum(data, verbose=False)
    trees = build_trees(data)
    log = ChangeLog()

    if folders:
        folder_groups = group_duplicate_folders(collect_folders(trees), match=folder_match.value)
        if folder_groups:
            console.print(f"[bold]Found {len(folder_groups)} duplicate folder group(s).[/bold]")
            if interactive:
                interactive_cleanup_folders(folder_groups, log)
            else:
                auto_cleanup_folders(folder_groups, log)

    if links and not log.stopped:
        link_groups = group_by_normalized_url(
            collect_bookmarks(trees), ignore_fragment=ignore_fragment, loose=loose
        )
        if link_groups:
            console.print(f"[bold]Found {len(link_groups)} duplicate link group(s).[/bold]")
            if interactive:
                interactive_cleanup_links(link_groups, log)
            else:
                auto_cleanup_links(link_groups, log)

    if remove_empty and not log.stopped:
        for _, root in trees:
            remove_empty_folders(root, log)

    if not log.changes:
        console.print("[green]No duplicates found. Nothing to change.[/green]")
        raise typer.Exit(0)

    print_changes(log, title="Planned changes" if dry_run else "Changes")
    for key, root in trees:
        data["roots"][key] = root.to_dict()

    if dry_run:
        console.print("[yellow]Dry run complete. No changes written.[/yellow]")
        raise typer.Exit(0)

    if not Confirm.ask(f"Write changes to {write_path}?", default=True):
        console.print("[yellow]Changes discarded.[/yellow]")
        raise typer.Exit(0)
    if backup and write_path.exists():
        saved = backup_file(write_path)
        console.print(f"[yellow]Backup saved to {saved}[/yellow]")
    write_bookmarks(data, write_path)
    console.print(f"[green]Changes written to {write_path}[/green]")


@app.command()
def restore(
    input_path: Path | None = _INPUT_PATH,
    browser: str = _BROWSER,
    profile: str = _PROFILE,
    backup_path: Path | None = _FROM,
    list_only: bool = typer.Option(False, "--list", help="List available backups and exit"),
    allow_running: bool = typer.Option(
        False, "--allow-running", help="Restore even if the browser appears to be running"
    ),
) -> None:
    """Restore a backup made by `clean`. The current file is backed up first."""
    path = _resolve_path(input_path, browser, profile)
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
    _ensure_browser_closed(path, allow_running)
    if not Confirm.ask(f"Replace {path} with {source.name}?", default=False):
        console.print("[yellow]Restore cancelled.[/yellow]")
        raise typer.Exit(0)
    saved = backup_file(path)
    restore_backup(source, path)
    console.print(f"[green]Restored {source.name}. Previous file saved to {saved.name}.[/green]")


if __name__ == "__main__":
    app()
