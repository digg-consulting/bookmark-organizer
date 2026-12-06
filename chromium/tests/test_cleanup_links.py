"""Tests for link cleanup."""
from __future__ import annotations

import pytest

from bookmark_organizer.cleanup import (
    ChangeLog,
    auto_cleanup_links,
    interactive_cleanup_links,
    prompt_keep_choice,
)
from bookmark_organizer.models import BookmarkNode, DuplicateLinkGroup, FolderNode


def _group() -> tuple[FolderNode, BookmarkNode, BookmarkNode, DuplicateLinkGroup]:
    root = FolderNode(name="Root")
    a = BookmarkNode(name="A", url="https://example.com", parent=root)
    b = BookmarkNode(name="B", url="https://example.com/", parent=root)
    root.children = [a, b]
    return root, a, b, DuplicateLinkGroup(normalized_url="https://example.com", items=[a, b])


def _answers(monkeypatch: pytest.MonkeyPatch, *answers: str) -> None:
    it = iter(answers)
    monkeypatch.setattr("bookmark_organizer.cleanup.Prompt.ask", lambda *a, **k: next(it))


def test_prompt_keep_choice_keep_first(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _group()
    _answers(monkeypatch, "k")
    assert prompt_keep_choice(group) == ("keep", 1)


def test_prompt_keep_choice_delete_specific(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _group()
    _answers(monkeypatch, "d", "2")
    assert prompt_keep_choice(group) == ("delete", 2)


def test_prompt_keep_choice_delete_all(monkeypatch: pytest.MonkeyPatch) -> None:
    *_, group = _group()
    _answers(monkeypatch, "a")
    assert prompt_keep_choice(group) == ("all", None)


def test_interactive_delete_one(monkeypatch: pytest.MonkeyPatch) -> None:
    root, a, b, group = _group()
    _answers(monkeypatch, "d", "1")
    log = ChangeLog()
    kept, deleted = interactive_cleanup_links([group], log)
    assert kept == [b] and deleted == [a] and root.children == [b]
    assert log.changes[0].action == "remove-link"


def test_interactive_select_keep(monkeypatch: pytest.MonkeyPatch) -> None:
    root, _a, b, group = _group()
    _answers(monkeypatch, "s", "2")
    interactive_cleanup_links([group])
    assert root.children == [b]


def test_auto_keeps_first() -> None:
    root, a, b, group = _group()
    kept, deleted = auto_cleanup_links([group])
    assert kept == [a] and deleted == [b] and root.children == [a]
