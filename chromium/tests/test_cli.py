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
    result = runner.invoke(app, ["dedupe", "--auto", str(path)])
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
    result = runner.invoke(app, ["dedupe", "--auto", "--dry-run", str(path)])
    assert result.exit_code == 0, result.output
    assert "Planned changes" in _text(result)
    assert "Merge folder" in _text(result) and "Remove link" in _text(result)
    assert "X again" in _text(result)
    assert path.read_text(encoding="utf-8") == before
    assert list(path.parent.glob("*.bak")) == []


def test_backup_is_on_by_default(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    original = path.read_text(encoding="utf-8")
    result = runner.invoke(app, ["dedupe", "--auto", str(path)])
    assert result.exit_code == 0, result.output
    backups = list(path.parent.glob("Bookmarks.*.bak"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == original


def test_no_backup(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    runner.invoke(app, ["dedupe", "--auto", "--no-backup", str(path)])
    assert list(path.parent.glob("*.bak")) == []


def test_output_leaves_input_untouched(write_bookmarks_file: WriteFile, tmp_path: Path) -> None:
    path = write_bookmarks_file(_sample())
    before = path.read_text(encoding="utf-8")
    out = tmp_path / "cleaned.json"
    result = runner.invoke(app, ["dedupe", "--auto", "-o", str(out), str(path)])
    assert result.exit_code == 0, result.output
    assert path.read_text(encoding="utf-8") == before
    assert [n["name"] for n in _bar(out)] == ["Work", "X"]


def test_links_only(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    result = runner.invoke(app, ["dedupe", "--auto", "--no-folders", str(path)])
    assert result.exit_code == 0, result.output
    assert [n["name"] for n in _bar(path)] == ["Work", "work", "X"]


def test_refuses_to_write_while_browser_runs(
    write_bookmarks_file: WriteFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_bookmarks_file(_sample())
    before = path.read_text(encoding="utf-8")
    monkeypatch.setattr("bookmark_organizer.cli.browser_for_path", lambda p: "brave")
    monkeypatch.setattr("bookmark_organizer.cli.is_browser_running", lambda b: True)
    result = runner.invoke(app, ["dedupe", "--auto", str(path)])
    assert result.exit_code == 1
    assert "Brave is running" in _text(result)
    assert path.read_text(encoding="utf-8") == before

    result = runner.invoke(app, ["dedupe", "--auto", "--allow-running", str(path)])
    assert result.exit_code == 0, result.output


def test_restore_newest_backup(write_bookmarks_file: WriteFile) -> None:
    path = write_bookmarks_file(_sample())
    original = path.read_text(encoding="utf-8")
    runner.invoke(app, ["dedupe", "--auto", str(path)])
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
    result = runner.invoke(app, ["dedupe", "--auto", str(path)])
    assert result.exit_code == 0
    assert "No duplicates found" in _text(result)


# --- several browsers and profiles ---------------------------------------------


MAC = "Library/Application Support"
PROFILES = {
    ("brave", "Default"): f"{MAC}/BraveSoftware/Brave-Browser/Default/Bookmarks",
    ("chrome", "Default"): f"{MAC}/Google/Chrome/Default/Bookmarks",
    ("chrome", "Profile 1"): f"{MAC}/Google/Chrome/Profile 1/Bookmarks",
}


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[tuple[str, str], Path]:
    """A fake home with Brave (Default) and Chrome (Default, Profile 1), each with duplicates."""
    from bookmark_organizer import browsers

    monkeypatch.setattr(browsers.Path, "home", lambda: tmp_path)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr("bookmark_organizer.cli.is_browser_running", lambda b: False)
    paths = {}
    for key, rel in PROFILES.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(_sample(), indent=3), encoding="utf-8")
        paths[key] = path
    return paths


def _deduped(path: Path) -> bool:
    return [n["name"] for n in _bar(path)] == ["Work", "X"]


def test_profile_all_dedupes_every_profile_of_every_browser(
    home: dict[tuple[str, str], Path],
) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert all(_deduped(p) for p in home.values())
    text = _text(result)
    assert "Deduping 3 browser profiles" in text
    assert "Brave · Default" in text and "Chrome · Profile 1" in text
    assert "Summary" in text
    assert all(len(list(p.parent.glob("Bookmarks.*.bak"))) == 1 for p in home.values())


def test_declining_the_all_profiles_confirmation_changes_nothing(
    home: dict[tuple[str, str], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []

    def no(prompt: str, **_: Any) -> bool:
        asked.append(prompt)
        return False

    monkeypatch.setattr("bookmark_organizer.cli.Confirm.ask", no)
    before = {k: p.read_text(encoding="utf-8") for k, p in home.items()}
    result = runner.invoke(app, ["dedupe", "--auto", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert asked == ["Dedupe all 3 profiles above?"]
    assert {k: p.read_text(encoding="utf-8") for k, p in home.items()} == before


def test_yes_skips_every_confirmation(
    home: dict[tuple[str, str], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: Any, **__: Any) -> bool:
        raise AssertionError("asked")

    monkeypatch.setattr("bookmark_organizer.cli.Confirm.ask", fail)
    result = runner.invoke(app, ["dedupe", "--auto", "--yes", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert all(_deduped(p) for p in home.values())


def test_browser_and_profile_narrow_the_targets(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "--browser", "chrome", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert not _deduped(home["brave", "Default"])
    assert _deduped(home["chrome", "Default"]) and _deduped(home["chrome", "Profile 1"])

    result = runner.invoke(app, ["dedupe", "--auto", "-b", "brave", "-p", "Default"])
    assert result.exit_code == 0, result.output
    assert "Deduping" not in _text(result)  # one profile: no all-profiles prompt
    assert _deduped(home["brave", "Default"])


def test_one_running_browser_stops_the_whole_run(
    home: dict[tuple[str, str], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("bookmark_organizer.cli.is_browser_running", lambda b: b == "chrome")
    before = {k: p.read_text(encoding="utf-8") for k, p in home.items()}
    result = runner.invoke(app, ["dedupe", "--auto", "-p", "all"])
    assert result.exit_code == 1
    assert "Chrome is running" in _text(result) and "nothing was changed" in _text(result)
    assert {k: p.read_text(encoding="utf-8") for k, p in home.items()} == before


def test_dry_run_all_profiles_writes_nothing(home: dict[tuple[str, str], Path]) -> None:
    before = {k: p.read_text(encoding="utf-8") for k, p in home.items()}
    result = runner.invoke(app, ["dedupe", "--auto", "--dry-run", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert "Checking 3 browser profiles" in _text(result)
    assert {k: p.read_text(encoding="utf-8") for k, p in home.items()} == before


def test_output_needs_a_single_profile(home: dict[tuple[str, str], Path], tmp_path: Path) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "-p", "all", "-o", str(tmp_path / "out")])
    assert result.exit_code == 1
    assert "3 profiles were found" in _text(result)


def test_scan_reports_each_profile(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["scan", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert _text(result).count("Checksum verified") == 3


def test_restore_needs_one_profile(home: dict[tuple[str, str], Path]) -> None:
    runner.invoke(app, ["dedupe", "--auto", "-y", "-p", "all"])
    result = runner.invoke(app, ["restore", "-p", "all"])
    assert result.exit_code == 1
    assert "one profile at a time" in _text(result)
    result = runner.invoke(app, ["restore", "-b", "chrome", "-p", "Profile 1"])
    assert result.exit_code == 0, result.output
    assert not _deduped(home["chrome", "Profile 1"])
    assert _deduped(home["chrome", "Default"])


def test_clean_still_works_and_points_to_dedupe(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["clean", "--auto", "-y", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert "`clean` is now called `dedupe`" in _text(result)
    assert all(_deduped(p) for p in home.values())


def test_auto_browser_means_all(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "-y", "--browser", "auto", "-p", "all"])
    assert result.exit_code == 0, result.output
    assert all(_deduped(p) for p in home.values())


def test_unknown_profile_lists_the_ones_found(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["scan", "-p", "Work"])
    assert result.exit_code == 1
    assert "Chrome · Profile 1" in _text(result)


def test_several_profiles_need_profile(home: dict[tuple[str, str], Path]) -> None:
    """Chrome has two profiles: without --profile nothing runs, and the profiles are listed."""
    before = {k: p.read_text(encoding="utf-8") for k, p in home.items()}
    result = runner.invoke(app, ["dedupe", "--auto", "-y"])
    assert result.exit_code == 1
    text = _text(result)
    assert "Choose a profile" in text and "Chrome: Default, Profile 1" in text
    assert "Brave" not in text  # Brave has one profile, so it isn't listed
    assert {k: p.read_text(encoding="utf-8") for k, p in home.items()} == before


def test_a_browser_with_one_profile_needs_no_profile(home: dict[tuple[str, str], Path]) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "-b", "brave"])
    assert result.exit_code == 0, result.output
    assert _deduped(home["brave", "Default"])
    assert not _deduped(home["chrome", "Default"])


def test_named_profile_applies_to_every_browser_that_has_it(
    home: dict[tuple[str, str], Path],
) -> None:
    result = runner.invoke(app, ["dedupe", "--auto", "-y", "-p", "Default"])
    assert result.exit_code == 0, result.output
    assert "Deduping 2 browser profiles" in _text(result)
    assert _deduped(home["brave", "Default"]) and _deduped(home["chrome", "Default"])
    assert not _deduped(home["chrome", "Profile 1"])


def test_single_profile_browsers_all_run_without_profile(
    home: dict[tuple[str, str], Path],
) -> None:
    home["chrome", "Profile 1"].unlink()
    result = runner.invoke(app, ["dedupe", "--auto", "-y"])
    assert result.exit_code == 0, result.output
    assert _deduped(home["brave", "Default"]) and _deduped(home["chrome", "Default"])
