"""Data models for bookmark-organizer.

Every node keeps all fields of the original JSON in ``extra``. Writing the file
back therefore preserves ``id``, ``guid``, ``date_last_used``, ``meta_info`` and
any other keys that Chrome and Chrome Sync rely on; only the fields this tool
actually changes are rewritten.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "BookmarkNode",
    "DuplicateFolderGroup",
    "DuplicateLinkGroup",
    "FolderNode",
    "chrome_timestamp",
    "count_bookmarks",
    "is_ancestor",
    "is_attached",
    "iter_bookmarks",
]

# Seconds between 1601-01-01 (Windows/Chrome epoch) and 1970-01-01 (Unix epoch).
_CHROME_EPOCH_OFFSET_SECONDS = 11_644_473_600


def chrome_timestamp(now: float | None = None) -> str:
    """Return a Chrome timestamp: microseconds since 1601-01-01 UTC, as a string."""
    seconds = time.time() if now is None else now
    return str(int((seconds + _CHROME_EPOCH_OFFSET_SECONDS) * 1_000_000))


def _parent_path(node: BookmarkNode | FolderNode) -> str:
    parts: list[str] = []
    p = node.parent
    while p is not None:
        parts.append(p.name)
        p = p.parent
    parts.reverse()
    return "/".join(parts) if parts else "(root)"


@dataclass(eq=False)
class BookmarkNode:
    name: str
    url: str
    date_added: str | None = None
    parent: FolderNode | None = field(default=None, repr=False)
    extra: dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def path(self) -> str:
        """Path of the folder that contains this bookmark."""
        return _parent_path(self)

    def to_dict(self) -> dict[str, Any]:
        out = {k: v for k, v in self.extra.items() if k != "children"}
        out["type"] = "url"
        out["name"] = self.name
        out["url"] = self.url
        if self.date_added is not None:
            out["date_added"] = self.date_added
        return out


@dataclass(eq=False)
class FolderNode:
    name: str
    children: list[BookmarkNode | FolderNode] = field(default_factory=list)
    date_added: str | None = None
    parent: FolderNode | None = field(default=None, repr=False)
    extra: dict[str, Any] = field(default_factory=dict, repr=False)
    modified: bool = field(default=False, repr=False)

    @property
    def path(self) -> str:
        """Path of the folder that contains this folder."""
        return _parent_path(self)

    @property
    def full_path(self) -> str:
        """Path including this folder's own name."""
        parent = self.path
        return self.name if parent == "(root)" else f"{parent}/{self.name}"

    def mark_modified(self) -> None:
        self.modified = True

    def to_dict(self) -> dict[str, Any]:
        out = {k: v for k, v in self.extra.items() if k != "children"}
        out["type"] = "folder"
        out["name"] = self.name
        out["children"] = [c.to_dict() for c in self.children]
        if self.date_added is not None:
            out["date_added"] = self.date_added
        if self.modified:
            out["date_modified"] = chrome_timestamp()
        return out


@dataclass
class DuplicateLinkGroup:
    normalized_url: str
    items: list[BookmarkNode] = field(default_factory=list)


@dataclass
class DuplicateFolderGroup:
    name: str
    items: list[FolderNode] = field(default_factory=list)


def is_ancestor(ancestor: FolderNode, node: BookmarkNode | FolderNode) -> bool:
    """True if ``ancestor`` contains ``node`` at any depth."""
    p = node.parent
    while p is not None:
        if p is ancestor:
            return True
        p = p.parent
    return False


def is_attached(node: BookmarkNode | FolderNode) -> bool:
    """True if ``node`` is still reachable from its root (not removed or merged away)."""
    current: BookmarkNode | FolderNode = node
    while current.parent is not None:
        if not any(c is current for c in current.parent.children):
            return False
        current = current.parent
    return True


def iter_bookmarks(folder: FolderNode) -> Iterator[BookmarkNode]:
    """Yield every bookmark under ``folder``, at any depth."""
    for child in folder.children:
        if isinstance(child, BookmarkNode):
            yield child
        else:
            yield from iter_bookmarks(child)


def count_bookmarks(folder: FolderNode) -> int:
    return sum(1 for _ in iter_bookmarks(folder))
