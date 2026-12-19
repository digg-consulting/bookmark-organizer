"""Tree edits, safe file writes, backups and restore."""
from __future__ import annotations

import json
import os
import shutil
import stat
import tempfile
import time
from pathlib import Path
from typing import Any

from .checksum import compute_checksum
from .models import BookmarkNode, FolderNode, is_ancestor
from .normalizer import normalize_url

__all__ = [
    "atomic_write_bytes",
    "backup_file",
    "collect_empty_folders",
    "list_backups",
    "merge_folders",
    "move_children",
    "remove_bookmark",
    "remove_folder",
    "restore_backup",
    "write_bookmarks",
]


# --- tree edits -------------------------------------------------------------


def _check_move(source: FolderNode, destination: FolderNode) -> None:
    if source is destination or is_ancestor(source, destination):
        raise ValueError(
            f"Cannot move '{source.full_path}' into itself or its own subfolder "
            f"'{destination.full_path}'"
        )


def move_children(source: FolderNode, destination: FolderNode) -> None:
    """Move all children of ``source`` to the end of ``destination``."""
    _check_move(source, destination)
    for child in list(source.children):
        child.parent = destination
        destination.children.append(child)
    source.children = []
    source.mark_modified()
    destination.mark_modified()


def merge_folders(
    source: FolderNode,
    destination: FolderNode,
    *,
    dropped: list[tuple[BookmarkNode, FolderNode]] | None = None,
) -> list[tuple[FolderNode, FolderNode, str]]:
    """Move ``source``'s contents into ``destination``, merging same-name subfolders.

    If ``dropped`` is given, a bookmark whose URL is already in the folder it would
    move into is not moved; it is appended to ``dropped`` as
    ``(bookmark, folder_that_already_has_it)`` and discarded with ``source``.
    Without ``dropped``, every bookmark is moved.

    Returns the subfolders that were merged into an existing same-name subfolder
    (and so disappear) as ``(subfolder, merged_into, original_location)``, deepest
    last, so callers can report every folder that is removed.
    """
    _check_move(source, destination)
    nested: list[tuple[FolderNode, FolderNode, str]] = []
    existing = {c.name.lower(): c for c in destination.children if isinstance(c, FolderNode)}
    urls = {
        normalize_url(c.url) for c in destination.children if isinstance(c, BookmarkNode)
    }
    for child in list(source.children):
        if isinstance(child, FolderNode) and child.name.lower() in existing:
            target = existing[child.name.lower()]
            nested.append((child, target, child.path))
            nested.extend(merge_folders(child, target, dropped=dropped))
            continue
        if isinstance(child, BookmarkNode) and dropped is not None:
            key = normalize_url(child.url)
            if key and key in urls:
                dropped.append((child, destination))
                continue
            urls.add(key)
        child.parent = destination
        destination.children.append(child)
        if isinstance(child, FolderNode):
            existing[child.name.lower()] = child
    source.children = []
    source.mark_modified()
    destination.mark_modified()
    return nested


def remove_bookmark(node: BookmarkNode) -> None:
    parent = node.parent
    if parent is not None:
        parent.children = [c for c in parent.children if c is not node]
        parent.mark_modified()


def remove_folder(node: FolderNode) -> None:
    parent = node.parent
    if parent is not None:
        parent.children = [c for c in parent.children if c is not node]
        parent.mark_modified()


def collect_empty_folders(node: FolderNode) -> list[FolderNode]:
    empty: list[FolderNode] = []
    stack: list[BookmarkNode | FolderNode] = list(node.children)
    while stack:
        child = stack.pop(0)
        if isinstance(child, FolderNode):
            if not child.children:
                empty.append(child)
            else:
                stack.extend(child.children)
    return empty


# --- files ------------------------------------------------------------------


def atomic_write_bytes(path: Path, payload: bytes) -> None:
    """Write to a temp file in the same folder, fsync, then rename over ``path``.

    A crash or full disk leaves the original file untouched.
    """
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        if path.exists():
            os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_bookmarks(data: dict[str, Any], path: Path) -> None:
    """Write ``data`` with a recomputed checksum, atomically."""
    data["checksum"] = compute_checksum(data)
    text = json.dumps(data, ensure_ascii=False, indent=3)
    atomic_write_bytes(path, text.encode("utf-8"))


def backup_file(path: Path) -> Path:
    """Copy ``path`` to ``<name>.<YYYYmmdd-HHMMSS>.bak`` in the same folder.

    Never overwrites an existing backup, and never touches Chrome's own
    ``Bookmarks.bak``.
    """
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.name}.{stamp}.bak")
    n = 1
    while target.exists():
        target = path.with_name(f"{path.name}.{stamp}-{n}.bak")
        n += 1
    shutil.copyfile(path, target)
    shutil.copymode(path, target)
    return target


def list_backups(path: Path) -> list[Path]:
    """Backups made by :func:`backup_file`, newest first."""
    found = [p for p in path.parent.glob(f"{path.name}.*.bak") if p.is_file()]
    return sorted(found, key=lambda p: (p.stat().st_mtime, p.name), reverse=True)


def restore_backup(backup: Path, path: Path) -> None:
    atomic_write_bytes(path, backup.read_bytes())
