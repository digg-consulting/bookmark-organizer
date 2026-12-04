"""Duplicate detection: group bookmarks and folders by normalized keys."""
from __future__ import annotations

from collections import defaultdict
from typing import Literal

from .models import BookmarkNode, DuplicateFolderGroup, DuplicateLinkGroup, FolderNode, is_ancestor
from .normalizer import normalize_url

__all__ = ["FolderMatch", "drop_nested", "group_by_normalized_url", "group_duplicate_folders"]

FolderMatch = Literal["name", "path"]


def group_by_normalized_url(
    bookmarks: list[BookmarkNode], *, ignore_fragment: bool = False, loose: bool = False
) -> list[DuplicateLinkGroup]:
    groups: dict[str, list[BookmarkNode]] = defaultdict(list)
    for bm in bookmarks:
        key = normalize_url(bm.url, ignore_fragment=ignore_fragment, loose=loose)
        if key:
            groups[key].append(bm)
    return [
        DuplicateLinkGroup(normalized_url=key, items=items)
        for key, items in groups.items()
        if len(items) > 1
    ]


def drop_nested(folders: list[FolderNode]) -> list[FolderNode]:
    """Remove folders that sit inside another folder of the same list.

    ``Work/Work`` is not treated as two copies of one folder: merging a folder
    into its own subfolder would detach the whole subtree.
    """
    return [f for f in folders if not any(o is not f and is_ancestor(o, f) for o in folders)]


def _folder_key(folder: FolderNode, match: FolderMatch) -> str:
    if match == "path":
        return folder.full_path.lower()
    return folder.name.lower()


def group_duplicate_folders(
    folders: list[FolderNode], *, match: FolderMatch = "name"
) -> list[DuplicateFolderGroup]:
    """Group folders by case-insensitive name (anywhere) or by full path."""
    groups: dict[str, list[FolderNode]] = defaultdict(list)
    for folder in folders:
        groups[_folder_key(folder, match)].append(folder)
    result: list[DuplicateFolderGroup] = []
    for items in groups.values():
        items = drop_nested(items)
        if len(items) > 1:
            result.append(DuplicateFolderGroup(name=items[0].name, items=items))
    return result
