"""Load a Chromium ``Bookmarks`` file and build an in-memory tree."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import BookmarkNode, FolderNode

__all__ = [
    "ROOT_KEYS",
    "BookmarksFormatError",
    "build_trees",
    "collect_bookmarks",
    "collect_folders",
    "load_bookmarks",
]

ROOT_KEYS = ("bookmark_bar", "other", "synced")


class BookmarksFormatError(ValueError):
    """The file is not a readable Chromium bookmarks file."""


def load_bookmarks(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BookmarksFormatError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("roots"), dict):
        raise BookmarksFormatError(
            f"{path} does not look like a Chromium Bookmarks file (no 'roots' object)"
        )
    return data


def _extra(node: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in node.items() if k != "children"}


def _build_folder(node: dict[str, Any], parent: FolderNode | None) -> FolderNode:
    folder = FolderNode(
        name=node.get("name", ""),
        date_added=node.get("date_added"),
        parent=parent,
        extra=_extra(node),
    )
    for child in node.get("children", []):
        built = _build_node(child, folder)
        if built is not None:
            folder.children.append(built)
    return folder


def _build_node(node: dict[str, Any], parent: FolderNode) -> FolderNode | BookmarkNode | None:
    node_type = node.get("type")
    if node_type == "folder":
        return _build_folder(node, parent)
    if node_type == "url":
        return BookmarkNode(
            name=node.get("name", ""),
            url=node.get("url", ""),
            date_added=node.get("date_added"),
            parent=parent,
            extra=_extra(node),
        )
    return None


def build_trees(data: dict[str, Any]) -> list[tuple[str, FolderNode]]:
    """Build folder trees for the bookmark bar, other and mobile ("synced") roots."""
    roots = data.get("roots", {})
    trees: list[tuple[str, FolderNode]] = []
    for key in ROOT_KEYS:
        root = roots.get(key)
        if isinstance(root, dict):
            trees.append((key, _build_folder(root, parent=None)))
    return trees


def collect_bookmarks(trees: list[tuple[str, FolderNode]]) -> list[BookmarkNode]:
    """All bookmarks, breadth-first, in root order."""
    out: list[BookmarkNode] = []
    for _, root in trees:
        queue = [root]
        while queue:
            current = queue.pop(0)
            for child in current.children:
                if isinstance(child, BookmarkNode):
                    out.append(child)
                else:
                    queue.append(child)
    return out


def collect_folders(trees: list[tuple[str, FolderNode]]) -> list[FolderNode]:
    """All non-root folders, breadth-first, in root order."""
    out: list[FolderNode] = []
    for _, root in trees:
        queue = [root]
        while queue:
            current = queue.pop(0)
            for child in current.children:
                if isinstance(child, FolderNode):
                    out.append(child)
                    queue.append(child)
    return out
