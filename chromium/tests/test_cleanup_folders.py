"""Tests for folder cleanup: delete, keep, merge, auto, and safety guards."""
from __future__ import annotations

from collections.abc import Iterator

import pytest

from bookmark_organizer.cleanup import (
    ChangeLog,
    auto_cleanup_folders,
    interactive_cleanup_folders,
    prompt_keep_folder,
    same_location,
)
from bookmark_organizer.models import BookmarkNode, DuplicateFolderGroup, FolderNode


def _answers(monkeypatch: pytest.MonkeyPatch, *answers: str) -> Iterator[str]:
    it = iter(answers)
    monkeypatch.setattr("bookmark_organizer.cleanup.Prompt.ask", lambda *a, **k: next(it))
    return it


def _two_news() -> tuple[FolderNode, FolderNode, BookmarkNode, DuplicateFolderGroup]:
    root1 = FolderNode(name="Root1")
    root2 = FolderNode(name="Root2")
    f1 = FolderNode(name="News", parent=root1)
    f2 = FolderNode(name="News", parent=root2)
    bm = BookmarkNode(name="Link", url="https://example.com", parent=f2)
    f2.children = [bm]
    root1.children = [f1]
    root2.children = [f2]
    return f1, f2, bm, DuplicateFolderGroup(name="News", items=[f1, f2])


def test_prompt_keep_folder_keep_first(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _two_news()
    _answers(monkeypatch, "k")
    assert prompt_keep_folder(group) == ("keep", 1)


def test_prompt_keep_folder_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _two_news()
    _answers(monkeypatch, "m")  # no "Keep #" question: merges into the top-level folder
    assert prompt_keep_folder(group) == ("merge", 1)


def test_merge_picks_the_highest_level_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    root = FolderNode(name="Bar")
    imported = FolderNode(name="Imported", parent=root)
    deep = FolderNode(name="Family", parent=imported)
    top = FolderNode(name="Family", parent=root)
    bm = BookmarkNode(name="Link", url="https://example.com", parent=deep)
    deep.children = [bm]
    imported.children = [deep]
    root.children = [imported, top]
    group = DuplicateFolderGroup(name="Family", items=[deep, top])
    _answers(monkeypatch, "m")
    kept, deleted = interactive_cleanup_folders([group])
    assert kept == [top] and deleted == [deep]
    assert top.children == [bm] and bm.parent is top


def test_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    f1, f2, bm, group = _two_news()
    _answers(monkeypatch, "m")
    log = ChangeLog()
    kept, deleted = interactive_cleanup_folders([group], log)
    assert kept == [f1] and deleted == [f2]
    assert f1.children == [bm] and bm.parent is f1
    assert [c.action for c in log.changes] == ["merge-folder"]


def test_delete_removes_the_chosen_folder_and_merges_contents(monkeypatch: pytest.MonkeyPatch) -> None:
    """'Delete #2' must delete #2 (regression: it used to keep #2 and delete #1)."""
    f1, f2, bm, group = _two_news()
    _answers(monkeypatch, "d", "2", "m")
    kept, deleted = interactive_cleanup_folders([group])
    assert kept == [f1] and deleted == [f2]
    assert f2 not in f2.parent.children  # type: ignore[union-attr]
    assert f1.children == [bm] and bm.parent is f1


def test_delete_with_contents(monkeypatch: pytest.MonkeyPatch) -> None:
    f1, f2, _, group = _two_news()
    _answers(monkeypatch, "d", "2", "d")
    log = ChangeLog()
    kept, deleted = interactive_cleanup_folders([group], log)
    assert kept == [f1] and deleted == [f2]
    assert f1.children == []
    assert log.changes[0].action == "remove-folder"
    assert "1 bookmark" in log.changes[0].detail


def test_delete_empty_folder_does_not_ask(monkeypatch: pytest.MonkeyPatch) -> None:
    f1, f2, bm, group = _two_news()
    _answers(monkeypatch, "d", "1")  # no third answer: f1 is empty
    kept, deleted = interactive_cleanup_folders([group])
    assert kept == [f2] and deleted == [f1]
    assert f2.children == [bm]


def test_keep_asks_about_contents_and_defaults_to_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    f1, _f2, bm, group = _two_news()
    _answers(monkeypatch, "k", "m")
    interactive_cleanup_folders([group])
    assert f1.children == [bm]


def test_quit_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _two_news()
    _answers(monkeypatch, "q")
    log = ChangeLog()
    assert interactive_cleanup_folders([group], log) == ([], [])
    assert log.stopped


def test_auto_merges_instead_of_deleting() -> None:
    """--auto must never drop the bookmarks in a duplicate folder."""
    f1, f2, bm, group = _two_news()
    log = ChangeLog()
    kept, deleted = auto_cleanup_folders([group], log)
    assert kept == [f1] and deleted == [f2]
    assert f1.children == [bm]
    assert log.changes[0].action == "merge-folder"


def test_auto_recursive_merge_and_stale_groups() -> None:
    """Merging A2 into A1 also merges their 'Sub' folders; the later 'Sub' group is skipped."""
    bar = FolderNode(name="Bar")
    a1 = FolderNode(name="A", parent=bar)
    a2 = FolderNode(name="A", parent=bar)
    s1 = FolderNode(name="Sub", parent=a1)
    s2 = FolderNode(name="Sub", parent=a2)
    x = BookmarkNode("X", "https://x.com", parent=s1)
    y = BookmarkNode("Y", "https://y.com", parent=s2)
    s1.children, s2.children = [x], [y]
    a1.children, a2.children = [s1], [s2]
    bar.children = [a1, a2]
    groups = [DuplicateFolderGroup("A", [a1, a2]), DuplicateFolderGroup("Sub", [s1, s2])]
    auto_cleanup_folders(groups)
    assert bar.children == [a1]
    assert a1.children == [s1]
    assert s1.children == [x, y]
    assert y.parent is s1


def test_never_merges_into_own_subfolder(monkeypatch: pytest.MonkeyPatch) -> None:
    bar = FolderNode(name="Bar")
    outer = FolderNode(name="Work", parent=bar)
    inner = FolderNode(name="Work", parent=outer)
    a = BookmarkNode("A", "https://a.com", parent=inner)
    inner.children, outer.children, bar.children = [a], [inner], [outer]
    group = DuplicateFolderGroup("Work", [outer, inner])
    _answers(monkeypatch)  # no prompt expected: the group collapses to one folder
    assert interactive_cleanup_folders([group]) == ([], [])
    assert bar.children == [outer] and outer.children == [inner] and inner.children == [a]


def _tree(paths: list[str]) -> tuple[FolderNode, dict[str, FolderNode]]:
    """Build folders from slash paths under one root; returns root and path -> folder."""
    root = FolderNode(name="Bookmarks Bar")
    made: dict[str, FolderNode] = {}
    for path in paths:
        parent = root
        so_far = ""
        for part in path.split("/"):
            so_far = f"{so_far}/{part}" if so_far else part
            if so_far not in made:
                node = FolderNode(name=part, parent=parent)
                parent.children.append(node)
                made[so_far] = node
            parent = made[so_far]
    return root, made


def test_auto_reports_every_folder_merged_recursively() -> None:
    """Subfolders merged along with their parent appear in the change log."""
    _, f = _tree(["Guitar/Blues", "Imported/Guitar/Blues/Slide"])
    blues = f["Imported/Guitar/Blues"]
    blues.children.append(BookmarkNode("B", "https://b.com", parent=blues))
    log = ChangeLog()
    auto_cleanup_folders(
        [DuplicateFolderGroup("Guitar", [f["Guitar"], f["Imported/Guitar"]])], log
    )
    merged = [(c.name, c.location) for c in log.changes if c.action == "merge-folder"]
    assert merged == [
        ("Guitar", "Bookmarks Bar/Imported"),
        ("Blues", "Bookmarks Bar/Imported/Guitar"),
    ]
    assert "1 bookmark(s)" in log.changes[1].detail
    assert f["Guitar/Blues"].children[0].name == "Slide"


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("AI", "Imported/AI", True),
        ("Fitness/Health", "Imported/Health", True),
        ("Fitness/Health", "Imported/Fitness/Health", True),
        ("Investing/Trading", "Imported/Trading", True),
        ("FA/Training", "Investing/Trading/Training", False),
        ("FA/Training", "Imported/Training", True),
        ("Work/News", "Home/News", False),
    ],
)
def test_same_location(a: str, b: str, expected: bool) -> None:
    _, f = _tree([a, b])
    assert same_location(f[a], f[b]) is expected
    assert same_location(f[b], f[a]) is expected


def test_auto_keeps_unrelated_same_name_folders_apart() -> None:
    """Regression from a real profile: trading 'Training' must not merge into firearms 'Training'."""
    _, f = _tree(["FA/Training", "Investing/Trading/Training", "Imported/Training"])
    trading = BookmarkNode("System", "https://t.com", parent=f["Investing/Trading/Training"])
    f["Investing/Trading/Training"].children.append(trading)
    imported = BookmarkNode("Dojo", "https://d.com", parent=f["Imported/Training"])
    f["Imported/Training"].children.append(imported)
    group = DuplicateFolderGroup(
        "Training", [f["FA/Training"], f["Investing/Trading/Training"], f["Imported/Training"]]
    )
    log = ChangeLog()
    kept, deleted = auto_cleanup_folders([group], log)
    assert kept == [f["FA/Training"], f["Investing/Trading/Training"]]
    assert deleted == [f["Imported/Training"]]
    assert trading.parent is f["Investing/Trading/Training"]
    assert imported.parent is f["FA/Training"]


def test_merge_moves_only_unique_bookmarks(monkeypatch: pytest.MonkeyPatch) -> None:
    root = FolderNode(name="Bar")
    keep = FolderNode(name="Family", parent=root)
    other = FolderNode(name="Family", parent=root)
    same_keep = BookmarkNode(name="Same", url="https://same.example/", parent=keep)
    same_other = BookmarkNode(name="Same copy", url="https://same.example", parent=other)
    unique = BookmarkNode(name="Unique", url="https://unique.example", parent=other)
    keep.children = [same_keep]
    other.children = [same_other, unique]
    root.children = [keep, other]
    _answers(monkeypatch, "m")
    log = ChangeLog()
    kept, deleted = interactive_cleanup_folders(
        [DuplicateFolderGroup(name="Family", items=[keep, other])], log
    )
    assert kept == [keep] and deleted == [other]
    assert keep.children == [same_keep, unique]
    assert [c.action for c in log.changes] == ["merge-folder", "remove-link"]
    assert "1 unique" in log.changes[0].detail and "1 already there" in log.changes[0].detail


def test_identical_folders_merge_to_one_copy() -> None:
    root = FolderNode(name="Bar")
    imp = FolderNode(name="Imported", parent=root)
    imp1 = FolderNode(name="Imported (1)", parent=root)
    a = FolderNode(name="Family", parent=imp)
    b = FolderNode(name="Family", parent=imp1)
    a.children = [BookmarkNode(name="X", url="https://x.example", parent=a)]
    b.children = [BookmarkNode(name="X", url="https://x.example", parent=b)]
    imp.children, imp1.children, root.children = [a], [b], [imp, imp1]
    kept, deleted = auto_cleanup_folders([DuplicateFolderGroup(name="Family", items=[a, b])])
    assert kept == [a] and deleted == [b]
    assert len(a.children) == 1
