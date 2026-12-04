"""End-to-end tests for the scan, clean and restore commands."""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from bookmark_organizer.checksum import checksum_status
from bookmark_organizer.cli import app

from .helpers import folder, make_bookmarks, url

runner = CliRunner()
WriteFile = Callable[..., Path]


@pytest.fixture(autouse=True)
def confirm_yes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("bookmark_organizer.cli.Confirm.ask", lambda *a, **k: True)


def _sample() -> dict[str, Any]:
    return make_bookmarks(
        [
            folder(10, "Work", [url(11, "A", "https://a.com")]),
            folder(20, "work", [url(21, "B", "https://b.com"), url(22, "C", "https://c.com")]),
            url(30, "X", "https://x.com"),
            url(31, "X again", "https://x.com/"),
        ]
    )


def _text(result: Any) -> str:
    """CLI output with Rich's line wrapping undone, so a long path can't split a phrase."""
    return " ".join(str(result.output).split())


def _bar(path: Path) -> list[dict[str, Any]]:
    children: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))["roots"][
        "bookmark_bar"
    ]["children"]
    return children


def test_auto_clean_merges_folders_and_keeps_every_field(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    result = runner.invoke(app, ["clean", "--auto", str(path)])
    assert result.exit_code == 0, result.output

    data = json.loads(path.read_text(encoding="utf-8"))
    bar = data["roots"]["bookmark_bar"]["children"]
    assert [n["name"] for n in bar] == ["Work", "X"]
    assert [n["name"] for n in bar[0]["children"]] == ["A", "B", "C"]
    kept = bar[0]["children"][1]
    assert kept["guid"] == "00000000-0000-4000-8000-000000000021"
    assert kept["id"] == "21" and kept["meta_info"] == {"power_bookmark_meta": ""}
    assert kept["date_last_used"] == "13300000000000001"
    assert bar[0]["date_modified"] != "13300000000000002"  # folder marked modified
    assert data["sync_metadata"] == "opaque"
    assert checksum_status(data) == "match"


def test_dry_run_lists_changes_and_writes_nothing(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    before = path.read_text(encoding="utf-8")
    result = runner.invoke(app, ["clean", "--auto", "--dry-run", str(path)])
    assert result.exit_code == 0, result.output
    assert "Planned changes" in _text(result)
    assert "Merge folder" in _text(result) and "Remove link" in _text(result)
    assert "X again" in _text(result)
    assert path.read_text(encoding="utf-8") == before
    assert list(path.parent.glob("*.bak")) == []


def test_backup_is_on_by_default(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    original = path.read_text(encoding="utf-8")
    result = runner.invoke(app, ["clean", "--auto", str(path)])
    assert result.exit_code == 0, result.output
    backups = list(path.parent.glob("Bookmarks.*.bak"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == original


def test_no_backup(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    runner.invoke(app, ["clean", "--auto", "--no-backup", str(path)])
    assert list(path.parent.glob("*.bak")) == []


def test_output_leaves_input_untouched(write_bookmarks_file: WriteFile, tmp_path: Path) -> None:
    path = write_bookmarks_file(_sample())
    before = path.read_text(encoding="utf-8")
    out = tmp_path / "cleaned.json"
    result = runner.invoke(app, ["clean", "--auto", "-o", str(out), str(path)])
    assert result.exit_code == 0, result.output
    assert path.read_text(encoding="utf-8") == before
    assert [n["name"] for n in _bar(out)] == ["Work", "X"]


def test_links_only(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    result = runner.invoke(app, ["clean", "--auto", "--no-folders", str(path)])
    assert result.exit_code == 0, result.output
    assert [n["name"] for n in _bar(path)] == ["Work", "work", "X"]


def test_refuses_to_write_while_browser_runs(
    write_bookmarks_file: WriteFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_bookmarks_file(_sample())
    before = path.read_text(encoding="utf-8")
    monkeypatch.setattr("bookmark_organizer.cli.browser_for_path", lambda p: "brave")
    monkeypatch.setattr("bookmark_organizer.cli.is_browser_running", lambda b: True)
    result = runner.invoke(app, ["clean", "--auto", str(path)])
    assert result.exit_code == 1
    assert "Brave is running" in _text(result)
    assert path.read_text(encoding="utf-8") == before

    result = runner.invoke(app, ["clean", "--auto", "--allow-running", str(path)])
    assert result.exit_code == 0, result.output


def test_restore_newest_backup(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    original = path.read_text(encoding="utf-8")
    runner.invoke(app, ["clean", "--auto", str(path)])
    assert path.read_text(encoding="utf-8") != original

    listed = runner.invoke(app, ["restore", "--list", str(path)])
    assert listed.exit_code == 0 and ".bak" in listed.output

    result = runner.invoke(app, ["restore", str(path)])
    assert result.exit_code == 0, result.output
    assert path.read_text(encoding="utf-8") == original
    assert len(list(path.parent.glob("Bookmarks.*.bak"))) == 2


def test_scan_reports_checksum_and_duplicates(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    result = runner.invoke(app, ["scan", str(path)])
    assert result.exit_code == 0, result.output
    assert "Checksum verified" in _text(result)
    assert "Duplicate Links" in _text(result) and "Duplicate Folders" in _text(result)


def test_invalid_file_gives_clean_error(tmp_path: Path) -> None:
    bad = tmp_path / "Bookmarks"
    bad.write_text("{oops", encoding="utf-8")
    result = runner.invoke(app, ["scan", str(bad)])
    assert result.exit_code == 1
    assert "not valid JSON" in _text(result)


def test_no_duplicates(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(make_bookmarks([url(4, "A", "https://a.com")]))
    result = runner.invoke(app, ["clean", "--auto", str(path)])
    assert result.exit_code == 0
    assert "No duplicates found" in _text(result)
