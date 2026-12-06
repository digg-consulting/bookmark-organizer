"""Tests for browser auto-detection and profile paths."""
from __future__ import annotations

from pathlib import Path

import pytest

from bookmark_organizer import browsers


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(browsers.Path, "home", lambda: tmp_path)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    return tmp_path


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}", encoding="utf-8")
    return path


def test_auto_detect_brave(home: Path) -> None:
    _touch(home / "Library/Application Support/BraveSoftware/Brave-Browser/Default/Bookmarks")
    assert browsers.auto_detect_browser() == "brave"


def test_auto_detect_chrome(home: Path) -> None:
    _touch(home / "Library/Application Support/Google/Chrome/Default/Bookmarks")
    assert browsers.auto_detect_browser() == "chrome"


def test_auto_detect_chromium_linux(home: Path) -> None:
    _touch(home / ".config/chromium/Default/Bookmarks")
    assert browsers.auto_detect_browser() == "chromium"


def test_auto_detect_none(home: Path) -> None:
    assert browsers.auto_detect_browser() is None


def test_chromium_macos_path(home: Path) -> None:
    expected = _touch(home / "Library/Application Support/Chromium/Default/Bookmarks")
    assert browsers.bookmarks_path("chromium") == expected


def test_named_profile(home: Path) -> None:
    expected = _touch(home / ".config/google-chrome/Profile 2/Bookmarks")
    assert browsers.bookmarks_path("chrome") is None
    assert browsers.bookmarks_path("chrome", "Profile 2") == expected
    assert browsers.auto_detect_browser("Profile 2") == "chrome"


def test_list_profiles(home: Path) -> None:
    _touch(home / ".config/BraveSoftware/Brave-Browser/Default/Bookmarks")
    _touch(home / ".config/BraveSoftware/Brave-Browser/Profile 1/Bookmarks")
    (home / ".config/BraveSoftware/Brave-Browser/System Profile").mkdir()
    assert browsers.list_profiles("brave") == ["Default", "Profile 1"]


def test_windows_paths(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    local = home / "AppData" / "Local"
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    expected = _touch(local / "Google/Chrome/User Data/Default/Bookmarks")
    assert browsers.bookmarks_path("chrome") == expected


def test_browser_for_path(home: Path) -> None:
    live = _touch(home / "Library/Application Support/BraveSoftware/Brave-Browser/Default/Bookmarks")
    assert browsers.browser_for_path(live) == "brave"
    assert browsers.browser_for_path(home / "elsewhere.json") is None


def test_find_profiles_all_and_filtered(home: Path) -> None:
    b = _touch(home / "Library/Application Support/BraveSoftware/Brave-Browser/Default/Bookmarks")
    c1 = _touch(home / "Library/Application Support/Google/Chrome/Default/Bookmarks")
    c2 = _touch(home / "Library/Application Support/Google/Chrome/Profile 2/Bookmarks")
    (home / "Library/Application Support/Google/Chrome/Guest Profile").mkdir()  # no Bookmarks
    assert browsers.find_profiles() == [
        ("brave", "Default", b),
        ("chrome", "Default", c1),
        ("chrome", "Profile 2", c2),
    ]
    assert browsers.find_profiles("chrome", "Profile 2") == [("chrome", "Profile 2", c2)]
    assert browsers.find_profiles("all", "Default") == [("brave", "Default", b), ("chrome", "Default", c1)]
    assert browsers.find_profiles("chromium") == []
