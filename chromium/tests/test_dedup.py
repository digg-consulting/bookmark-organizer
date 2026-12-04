"""Tests for the duplicate detection module."""
from __future__ import annotations

from bookmark_organizer.dedup import group_by_normalized_url, group_duplicate_folders
from bookmark_organizer.models import BookmarkNode, FolderNode


def test_group_by_normalized_url_detects_duplicates() -> None:
    b1 = BookmarkNode(name="A", url="https://example.com/a")
    b2 = BookmarkNode(name="B", url="https://example.com/a/")
    b3 = BookmarkNode(name="C", url="https://example.com/b")
    groups = group_by_normalized_url([b1, b2, b3])
    assert len(groups) == 1
    assert groups[0].normalized_url == "https://example.com/a"
    assert groups[0].items == [b1, b2]


def test_group_by_normalized_url_no_duplicates() -> None:
    bookmarks = [
        BookmarkNode(name="A", url="https://example.com/a"),
        BookmarkNode(name="B", url="https://example.com/b"),
    ]
    assert group_by_normalized_url(bookmarks) == []


def test_empty_urls_are_not_grouped() -> None:
    assert group_by_normalized_url([BookmarkNode("A", ""), BookmarkNode("B", "")]) == []


def test_hash_routes_are_distinct_by_default() -> None:
    a = BookmarkNode("Inbox", "https://app.example.com/#/inbox")
    b = BookmarkNode("Settings", "https://app.example.com/#/settings")
    assert group_by_normalized_url([a, b]) == []
    assert len(group_by_normalized_url([a, b], ignore_fragment=True)) == 1


def test_loose_matching() -> None:
    a = BookmarkNode("A", "http://www.example.com/page?utm_source=x")
    b = BookmarkNode("B", "https://example.com/page")
    assert group_by_normalized_url([a, b]) == []
    assert len(group_by_normalized_url([a, b], loose=True)) == 1


def test_group_duplicate_folders_detects_duplicates() -> None:
    root = FolderNode(name="Root")
    f1 = FolderNode(name="News", parent=root)
    f2 = FolderNode(name="news", parent=root)
    root.children = [f1, f2]
    groups = group_duplicate_folders([f1, f2])
    assert len(groups) == 1
    assert groups[0].name == "News"
    assert groups[0].items == [f1, f2]


def test_group_duplicate_folders_detects_cross_parent_duplicates() -> None:
    root1 = FolderNode(name="Bookmarks bar")
    root2 = FolderNode(name="Other bookmarks")
    f1 = FolderNode(name="AI", parent=root1)
    f2 = FolderNode(name="AI", parent=root2)
    groups = group_duplicate_folders([f1, f2])
    assert len(groups) == 1
    assert {item.path for item in groups[0].items} == {"Bookmarks bar", "Other bookmarks"}


def test_path_match_ignores_same_name_under_different_parents() -> None:
    root1 = FolderNode(name="Bookmarks bar")
    root2 = FolderNode(name="Other bookmarks")
    f1 = FolderNode(name="AI", parent=root1)
    f2 = FolderNode(name="AI", parent=root2)
    f3 = FolderNode(name="ai", parent=root1)
    groups = group_duplicate_folders([f1, f2, f3], match="path")
    assert len(groups) == 1
    assert groups[0].items == [f1, f3]


def test_nested_same_name_folders_are_not_duplicates() -> None:
    bar = FolderNode(name="Bar")
    outer = FolderNode(name="Work", parent=bar)
    inner = FolderNode(name="Work", parent=outer)
    outer.children = [inner]
    bar.children = [outer]
    assert group_duplicate_folders([outer, inner]) == []


def test_group_duplicate_folders_no_duplicates() -> None:
    root = FolderNode(name="Root")
    f1 = FolderNode(name="News", parent=root)
    f2 = FolderNode(name="Tech", parent=root)
    assert group_duplicate_folders([f1, f2]) == []
