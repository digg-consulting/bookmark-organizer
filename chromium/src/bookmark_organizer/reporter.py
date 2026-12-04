"""Rich table output for duplicate groups and planned changes."""
from __future__ import annotations

from typing import TYPE_CHECKING

from rich.console import Console
from rich.table import Table

from .models import DuplicateFolderGroup, DuplicateLinkGroup

if TYPE_CHECKING:
    from .cleanup import ChangeLog

__all__ = ["print_changes", "print_duplicate_folders", "print_duplicate_links"]

console = Console()

_ACTION_LABELS = {
    "remove-link": "Remove link",
    "remove-folder": "Remove folder",
    "merge-folder": "Merge folder",
    "remove-empty-folder": "Remove empty folder",
}


def print_duplicate_links(groups: list[DuplicateLinkGroup]) -> None:
    if not groups:
        console.print("[green]No duplicate links found.[/green]")
        return
    table = Table(title="Duplicate Links")
    table.add_column("Group", style="cyan")
    table.add_column("Normalized URL", style="magenta")
    table.add_column("Name", style="white")
    table.add_column("Path", style="yellow")
    for i, group in enumerate(groups, 1):
        for item in group.items:
            table.add_row(str(i), group.normalized_url, item.name, item.path)
    console.print(table)
    console.print(f"[bold]Total duplicate link groups: {len(groups)}[/bold]")


def print_duplicate_folders(groups: list[DuplicateFolderGroup]) -> None:
    if not groups:
        console.print("[green]No duplicate folders found.[/green]")
        return
    table = Table(title="Duplicate Folders")
    table.add_column("Group", style="cyan")
    table.add_column("Folder Name", style="white")
    table.add_column("Full Path", style="yellow")
    for i, group in enumerate(groups, 1):
        for item in group.items:
            table.add_row(str(i), item.name, item.full_path)
    console.print(table)
    console.print(f"[bold]Total duplicate folder groups: {len(groups)}[/bold]")


def print_changes(log: ChangeLog, *, title: str = "Changes") -> None:
    if not log.changes:
        return
    table = Table(title=title)
    table.add_column("Action", style="cyan")
    table.add_column("Name", style="white")
    table.add_column("In folder", style="yellow")
    table.add_column("Detail", style="magenta")
    for change in log.changes:
        table.add_row(_ACTION_LABELS[change.action], change.name, change.location, change.detail)
    console.print(table)
    console.print(
        f"[bold]{log.count('remove-link')} link(s) removed, "
        f"{log.count('merge-folder')} folder(s) merged, "
        f"{log.count('remove-folder') + log.count('remove-empty-folder')} folder(s) removed.[/bold]"
    )
