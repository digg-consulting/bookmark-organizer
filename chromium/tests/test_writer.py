"""Tests for tree edits, atomic writes and backups."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from bookmark_organizer.checksum import checksum_status
from bookmark_organizer.models import BookmarkNode, FolderNode
from bookmark_organizer.writer import (
    backup_file,
    list_backups,
    merge_folders,
    move_children,
    restore_backup,
    write_bookmarks,
)

from .helpers import make_bookmarks, url


def test_move_children() -> None:
    source = FolderNode(name="Source")
    dest = FolderNode(name="Destination")
    bm = BookmarkNode(name="Link", url="https://example.com", parent=source)
    sub = FolderNode(name="Sub", parent=source)
    source.children = [bm, sub]

    move_children(source, dest)

    assert source.children == []
    assert dest.children == [bm, sub]
    assert bm.parent is dest and sub.parent is dest
    assert source.modified and dest.modified


def test_move_into_own_subfolder_is_refused() -> None:
    outer = FolderNode(name="Work")
    inner = FolderNode(name="Work", parent=outer)
    outer.children = [inner]
    with pytest.raises(ValueError):
        move_children(outer, inner)
    with pytest.raises(ValueError):
        merge_folders(outer, inner)
    with pytest.raises(ValueError):
        merge_folders(outer, outer)
    assert outer.children == [inner]


def test_merge_folders_is_recursive_and_case_insensitive() -> None:
    src, dst = FolderNode("A"), FolderNode("A")
    src_sub = FolderNode("recipes", parent=src)
    dst_sub = FolderNode("Recipes", parent=dst)
    pie = BookmarkNode("Pie", "https://pie.example", parent=src_sub)
    other = BookmarkNode("Other", "https://o.example", parent=src)
    src_sub.children, dst_sub.children = [pie], []
    src.children, dst.children = [src_sub, other], [dst_sub]
    merge_folders(src, dst)
    assert dst.children == [dst_sub, other]
    assert dst_sub.children == [pie] and pie.parent is dst_sub
    assert src.children == []


def test_merge_folders_drops_duplicates_only_when_asked() -> None:
    src, dst = FolderNode("A"), FolderNode("A")
    sub_src, sub_dst = FolderNode("Sub", parent=src), FolderNode("Sub", parent=dst)
    dup = BookmarkNode("Dup", "https://d.example", parent=sub_src)
    new = BookmarkNode("New", "https://n.example", parent=sub_src)
    have = BookmarkNode("Have", "https://d.example", parent=sub_dst)
    sub_src.children, sub_dst.children = [dup, new], [have]
    src.children, dst.children = [sub_src], [sub_dst]
    dropped: list[tuple[BookmarkNode, FolderNode]] = []
    merge_folders(src, dst, dropped=dropped)
    assert sub_dst.children == [have, new]
    assert dropped == [(dup, sub_dst)]


def test_write_bookmarks_sets_valid_checksum_atomically(tmp_path: Path) -> None:
    data = make_bookmarks([url(4, "A", "https://a.com")])
    data["checksum"] = "stale"
    path = tmp_path / "Bookmarks"
    path.write_text("old", encoding="utf-8")
    path.chmod(0o600)
    write_bookmarks(data, path)
    written = json.loads(path.read_text(encoding="utf-8"))
    assert checksum_status(written) == "match"
    assert written["sync_metadata"] == "opaque"
    assert oct(path.stat().st_mode & 0o777) == "0o600"
    assert [p.name for p in tmp_path.iterdir()] == ["Bookmarks"]  # no temp files left


def test_backups_are_timestamped_and_never_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "Bookmarks"
    path.write_text("v1", encoding="utf-8")
    (tmp_path / "Bookmarks.bak").write_text("chrome's own backup", encoding="utf-8")
    first = backup_file(path)
    time.sleep(0.01)
    path.write_text("v2", encoding="utf-8")
    second = backup_file(path)
    assert first != second
    assert first.read_text() == "v1" and second.read_text() == "v2"
    assert (tmp_path / "Bookmarks.bak").read_text() == "chrome's own backup"
    assert list_backups(path) == [second, first]
    restore_backup(first, path)
    assert path.read_text() == "v1"
