"""Tests for the bookmark parser module."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from bookmark_organizer.models import BookmarkNode, FolderNode
from bookmark_organizer.parser import BookmarksFormatError, build_trees, load_bookmarks

from .helpers import folder, make_bookmarks, url


def test_load_bookmarks_simple(tmp_path: Path) -> None:
    sample = {
        "roots": {
            "bookmark_bar": {
                "children": [
                    {"type": "url", "name": "A", "url": "https://a.com"},
                    {"type": "url", "name": "B", "url": "https://b.com"},
                ]
            },
            "other": {"children": []},
            "synced": {"children": []},
        },
        "version": 1,
    }
    p = tmp_path / "bookmarks.json"
    p.write_text(json.dumps(sample), encoding="utf-8")
    data = load_bookmarks(p)
    trees = build_trees(data)
    assert [key for key, _ in trees] == ["bookmark_bar", "other", "synced"]
    assert [c.name for c in trees[0][1].children] == ["A", "B"]


def test_load_bookmarks_rejects_non_bookmarks(tmp_path: Path) -> None:
    p = tmp_path / "x.json"
    p.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(BookmarksFormatError):
        load_bookmarks(p)
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(BookmarksFormatError):
        load_bookmarks(p)


def test_round_trip_preserves_every_field() -> None:
    data = make_bookmarks([folder(10, "Work", [url(11, "A", "https://a.com")])])
    trees = build_trees(data)
    bar = trees[0][1]
    work = bar.children[0]
    assert isinstance(work, FolderNode)
    bm = work.children[0]
    assert isinstance(bm, BookmarkNode)
    assert bm.path == "Bookmarks bar/Work"
    assert bar.to_dict() == data["roots"]["bookmark_bar"]
