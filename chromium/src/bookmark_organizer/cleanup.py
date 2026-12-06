"""Interactive and automatic cleanup of duplicate bookmarks and folders.

Rules that keep cleanup safe:

* Folder cleanup never discards bookmarks unless the user explicitly chooses
  "delete contents". Automatic mode always merges a duplicate folder's contents
  into the folder it keeps.
* Groups are re-checked before each decision, so items already merged or
  removed by an earlier decision are skipped, and a folder is never merged into
  its own subfolder.
* Every change is recorded in a :class:`ChangeLog`, which is what ``--dry-run``
  prints.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from rich.console import Console
from rich.prompt import Prompt

from .dedup import drop_nested
from .models import (
    BookmarkNode,
    DuplicateFolderGroup,
    DuplicateLinkGroup,
    FolderNode,
    count_bookmarks,
    is_attached,
    iter_bookmarks,
)
from .normalizer import normalize_url
from .writer import collect_empty_folders, merge_folders, remove_bookmark, remove_folder

__all__ = [
    "Change",
    "ChangeLog",
    "auto_cleanup_folders",
    "auto_cleanup_links",
    "interactive_cleanup_folders",
    "interactive_cleanup_links",
    "prompt_keep_choice",
    "prompt_keep_folder",
    "remove_empty_folders",
    "same_location",
]

console = Console()

ChangeAction = Literal["remove-link", "remove-folder", "merge-folder", "remove-empty-folder"]
_LinkAction = Literal["keep", "delete", "all", "quit"]
_FolderAction = Literal["keep", "delete", "merge", "quit"]


@dataclass
class Change:
    action: ChangeAction
    name: str
    location: str
    detail: str = ""


@dataclass
class ChangeLog:
    changes: list[Change] = field(default_factory=list)
    stopped: bool = False

    def add(self, action: ChangeAction, name: str, location: str, detail: str = "") -> None:
        self.changes.append(Change(action, name, location, detail))

    def count(self, action: ChangeAction) -> int:
        return sum(1 for c in self.changes if c.action == action)


def _pick(label: str, count: int) -> int:
    return int(Prompt.ask(label, choices=[str(i) for i in range(1, count + 1)]))


def _list_items(items: Sequence[BookmarkNode | FolderNode]) -> None:
    for idx, item in enumerate(items, 1):
        console.print(f"  {idx}. {item.name} — {item.path}")


def _urls(folder: FolderNode) -> set[str]:
    return {k for b in iter_bookmarks(folder) if (k := normalize_url(b.url))}


def _list_folders(items: Sequence[FolderNode]) -> None:
    """List folders with their bookmark count and how many are found only there."""
    url_sets = [_urls(f) for f in items]
    for idx, item in enumerate(items, 1):
        others = set().union(*(u for j, u in enumerate(url_sets) if j != idx - 1))
        n = count_bookmarks(item)
        unique = len(url_sets[idx - 1] - others)
        console.print(
            f"  {idx}. {item.name} — {item.path}  "
            f"[dim]({n} bookmark{'s' if n != 1 else ''}, {unique} only here)[/dim]"
        )


def _depth(folder: FolderNode) -> int:
    depth = 0
    p = folder.parent
    while p is not None:
        depth += 1
        p = p.parent
    return depth


def _shallowest(items: Sequence[FolderNode]) -> int:
    """1-based index of the highest-level folder; the first one wins a tie."""
    best = min(range(len(items)), key=lambda i: _depth(items[i]))
    return best + 1


# --- links ------------------------------------------------------------------


def prompt_keep_choice(group: DuplicateLinkGroup) -> tuple[_LinkAction, int | None]:
    console.print(f"\n[bold cyan]Link group:[/bold cyan] {group.normalized_url}")
    _list_items(group.items)
    console.print(
        "  [bold]Actions:[/bold] [K]eep first  [S]elect keep  [D]elete one  "
        "[A]ll (delete every copy)  [Q]uit"
    )
    choice = Prompt.ask("Choose action", choices=["k", "s", "d", "a", "q"], default="k", case_sensitive=False).lower()
    if choice == "k":
        return "keep", 1
    if choice == "a":
        return "all", None
    if choice == "d":
        console.print("Delete which (enter number):")
        _list_items(group.items)
        return "delete", _pick("Delete #", len(group.items))
    if choice == "s":
        console.print("Select which to keep (enter number):")
        _list_items(group.items)
        return "keep", _pick("Keep #", len(group.items))
    return "quit", None


def _remove_link(item: BookmarkNode, log: ChangeLog, deleted: list[BookmarkNode]) -> None:
    location = item.path
    remove_bookmark(item)
    deleted.append(item)
    log.add("remove-link", item.name, location, item.url)


def interactive_cleanup_links(
    groups: list[DuplicateLinkGroup], log: ChangeLog | None = None
) -> tuple[list[BookmarkNode], list[BookmarkNode]]:
    log = log if log is not None else ChangeLog()
    kept: list[BookmarkNode] = []
    deleted: list[BookmarkNode] = []
    for group in groups:
        items = [i for i in group.items if is_attached(i)]
        if len(items) < 2:
            continue
        action, value = prompt_keep_choice(DuplicateLinkGroup(group.normalized_url, items))
        if action == "quit":
            log.stopped = True
            console.print("[yellow]Skipped remaining groups.[/yellow]")
            break
        for idx, item in enumerate(items, 1):
            remove = (
                action == "all"
                or (action == "keep" and idx != value)
                or (action == "delete" and idx == value)
            )
            if remove:
                _remove_link(item, log, deleted)
            else:
                kept.append(item)
    return kept, deleted


def auto_cleanup_links(
    groups: list[DuplicateLinkGroup], log: ChangeLog | None = None
) -> tuple[list[BookmarkNode], list[BookmarkNode]]:
    """Keep the first copy of each link, remove the others."""
    log = log if log is not None else ChangeLog()
    kept: list[BookmarkNode] = []
    deleted: list[BookmarkNode] = []
    for group in groups:
        items = [i for i in group.items if is_attached(i)]
        if not items:
            continue
        kept.append(items[0])
        for item in items[1:]:
            _remove_link(item, log, deleted)
    return kept, deleted


# --- folders ----------------------------------------------------------------


def prompt_keep_folder(group: DuplicateFolderGroup) -> tuple[_FolderAction, int | None]:
    console.print(f"\n[bold cyan]Folder group:[/bold cyan] '{group.name}'")
    _list_folders(group.items)
    console.print(
        "  [bold]Actions:[/bold] [K]eep first  [S]elect keep  [D]elete one  "
        "[M]erge all into the top-level one  [Q]uit"
    )
    choice = Prompt.ask("Choose action", choices=["k", "s", "d", "m", "q"], default="m", case_sensitive=False).lower()
    if choice == "k":
        return "keep", 1
    if choice == "m":
        target = _shallowest(group.items)
        console.print(f"  Merging into {group.items[target - 1].full_path}")
        return "merge", target
    if choice == "d":
        console.print("Delete which (enter number):")
        _list_folders(group.items)
        return "delete", _pick("Delete #", len(group.items))
    if choice == "s":
        console.print("Select which to keep (enter number):")
        _list_folders(group.items)
        return "keep", _pick("Keep #", len(group.items))
    return "quit", None


def _ask_merge_contents(folder: FolderNode, keep: FolderNode) -> bool:
    """Ask what to do with a non-empty folder being removed. True = merge."""
    n = count_bookmarks(folder)
    console.print(
        f"[yellow]'{folder.full_path}' contains {n} bookmark(s) "
        f"and {len(folder.children)} item(s) at its top level.[/yellow]"
    )
    console.print(f"  [M]erge them into '{keep.full_path}' (default)")
    console.print("  [D]elete them with the folder")
    return Prompt.ask("Choose action", choices=["m", "d"], default="m", case_sensitive=False).lower() == "m"


def _dispose_folder(
    folder: FolderNode,
    keep: FolderNode,
    log: ChangeLog,
    deleted: list[FolderNode],
    *,
    ask: bool,
) -> None:
    """Remove ``folder``; merge its contents into ``keep`` unless the user says delete."""
    location = folder.path
    n = count_bookmarks(folder)
    merge = True
    if folder.children and ask:
        merge = _ask_merge_contents(folder, keep)
    if folder.children and merge:
        sizes = {id(f): count_bookmarks(f) for f in _subfolders(folder)}
        dropped: list[tuple[BookmarkNode, FolderNode]] = []
        try:
            nested = merge_folders(folder, keep, dropped=dropped)
        except ValueError as exc:
            console.print(f"[yellow]Skipped: {exc}[/yellow]")
            return
        remove_folder(folder)
        moved = n - len(dropped)
        detail = f"{moved} unique bookmark(s) moved into {keep.full_path}"
        if dropped:
            detail += f", {len(dropped)} already there dropped"
        log.add("merge-folder", folder.name, location, detail)
        for bm, has_it in dropped:
            log.add("remove-link", bm.name, bm.path, f"duplicate, already in {has_it.full_path}")
        for sub, target, sub_location in nested:
            log.add(
                "merge-folder",
                sub.name,
                sub_location,
                f"contents ({sizes.get(id(sub), 0)} bookmark(s), duplicates dropped) "
                f"merged into {target.full_path} "
                f"(with '{folder.name}')",
            )
    else:
        remove_folder(folder)
        detail = f"deleted with {n} bookmark(s)" if folder.children else "empty"
        log.add("remove-folder", folder.name, location, detail)
    deleted.append(folder)


def _subfolders(folder: FolderNode) -> list[FolderNode]:
    found: list[FolderNode] = []
    stack = [c for c in folder.children if isinstance(c, FolderNode)]
    while stack:
        current = stack.pop()
        found.append(current)
        stack.extend(c for c in current.children if isinstance(c, FolderNode))
    return found


def _is_import_folder(folder: FolderNode) -> bool:
    """Folders browsers create when importing bookmarks ("Imported", "Imported From Safari")."""
    return folder.name.strip().lower().startswith("imported")


def _location(folder: FolderNode) -> list[str]:
    """The folder's path for matching: without its bookmark root or "Imported" folders."""
    parts: list[str] = []
    current: FolderNode | None = folder
    while current is not None and current.parent is not None:
        if current is folder or not _is_import_folder(current):
            parts.append(current.name.strip().lower())
        current = current.parent
    return parts  # innermost first


def same_location(a: FolderNode, b: FolderNode) -> bool:
    """True if two same-name folders plausibly hold the same thing.

    Ignoring bookmark roots and "Imported" folders, one folder's path must end with
    the other's: ``Imported/Fitness/Health`` matches ``Fitness/Health`` and ``Health``,
    but ``FA/Training`` and ``Investing/Trading/Training`` do not match.
    """
    la, lb = _location(a), _location(b)
    shorter, longer = (la, lb) if len(la) <= len(lb) else (lb, la)
    return longer[: len(shorter)] == shorter


def _live_folders(group: DuplicateFolderGroup) -> list[FolderNode]:
    return drop_nested([f for f in group.items if is_attached(f)])


def interactive_cleanup_folders(
    groups: list[DuplicateFolderGroup], log: ChangeLog | None = None
) -> tuple[list[FolderNode], list[FolderNode]]:
    log = log if log is not None else ChangeLog()
    kept: list[FolderNode] = []
    deleted: list[FolderNode] = []
    for group in groups:
        items = _live_folders(group)
        if len(items) < 2:
            continue
        action, value = prompt_keep_folder(DuplicateFolderGroup(group.name, items))
        if action == "quit":
            log.stopped = True
            console.print("[yellow]Skipped remaining groups.[/yellow]")
            break
        assert value is not None
        chosen = items[value - 1]
        if action == "delete":
            keep = next(i for i in items if i is not chosen)
            _dispose_folder(chosen, keep, log, deleted, ask=True)
            kept.extend(i for i in items if i is not chosen)
            continue
        kept.append(chosen)
        for item in items:
            if item is not chosen:
                _dispose_folder(item, chosen, log, deleted, ask=(action == "keep"))
    return kept, deleted


def auto_cleanup_folders(
    groups: list[DuplicateFolderGroup], log: ChangeLog | None = None
) -> tuple[list[FolderNode], list[FolderNode]]:
    """Merge each duplicate folder into the first earlier folder at the same location.

    Folders that share a name but live in unrelated places (see :func:`same_location`)
    are left alone; interactive mode lets the user merge those.
    """
    log = log if log is not None else ChangeLog()
    kept: list[FolderNode] = []
    deleted: list[FolderNode] = []
    for group in groups:
        items = _live_folders(group)
        if len(items) < 2:
            continue
        keeps: list[FolderNode] = []
        for item in items:
            keep = next((k for k in keeps if same_location(item, k)), None)
            if keep is None:
                keeps.append(item)
            else:
                _dispose_folder(item, keep, log, deleted, ask=False)
        kept.extend(keeps)
        if len(keeps) > 1:
            console.print(
                f"[yellow]Kept separate (same name, different place): "
                f"{', '.join(k.full_path for k in keeps)}. "
                f"Run without --auto to merge them.[/yellow]"
            )
    return kept, deleted


def remove_empty_folders(root: FolderNode, log: ChangeLog | None = None) -> list[FolderNode]:
    log = log if log is not None else ChangeLog()
    removed: list[FolderNode] = []
    while True:
        empty = collect_empty_folders(root)
        if not empty:
            return removed
        for folder in empty:
            location = folder.path
            remove_folder(folder)
            removed.append(folder)
            log.add("remove-empty-folder", folder.name, location)
