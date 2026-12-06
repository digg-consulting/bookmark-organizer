"""Tests for the update check: never breaks a command, asks only when it can update."""
from __future__ import annotations

import io
import json
from typing import Any

import pytest
from typer.testing import CliRunner

from bookmark_organizer import updates
from bookmark_organizer.cli import app
from bookmark_organizer.updates import (
    Release,
    check_for_update,
    fetch_latest_release,
    parse_version,
)

SHA = "a" * 64


def _opener(payload: Any) -> Any:
    def opener(*_: Any, **__: Any) -> io.BytesIO:
        return io.BytesIO(json.dumps(payload).encode())

    return opener


@pytest.fixture
def enabled(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Update check switched on, with every side effect recorded instead of performed."""
    monkeypatch.delenv(updates.DISABLE_ENV, raising=False)
    calls: dict[str, Any] = {"asked": 0, "ran": [], "exec": None}
    monkeypatch.setattr(updates, "fetch_latest_release", lambda: Release("v9.0.0", (9, 0, 0), SHA))
    monkeypatch.setattr(updates, "_installed_with_installer", lambda: True)

    def ask(*_: Any, **__: Any) -> bool:
        calls["asked"] += 1
        return bool(calls.get("answer", True))

    monkeypatch.setattr(updates.Confirm, "ask", ask)

    def run(release: Release) -> bool:
        calls["ran"].append(release)
        return bool(calls.get("update_ok", True))

    monkeypatch.setattr(updates, "_run_update", run)
    monkeypatch.setattr(updates.os, "execvp", lambda f, a: calls.__setitem__("exec", (f, a)))
    return calls


@pytest.mark.parametrize(
    ("text", "expected"),
    [("v0.3.0", (0, 3, 0)), ("1.10.2", (1, 10, 2)), ("v1.0.0-rc1", None), ("latest", None)],
)
def test_parse_version(text: str, expected: tuple[int, int, int] | None) -> None:
    assert parse_version(text) == expected


def test_fetch_reads_tag_and_sha() -> None:
    body = f"Notes.\n\n**Tarball SHA-256**: `{SHA}`"
    release = fetch_latest_release(_opener({"tag_name": "v0.4.0", "body": body}))
    assert release == Release("v0.4.0", (0, 4, 0), SHA)


@pytest.mark.parametrize(
    "payload",
    [{"tag_name": "nightly"}, {"tag_name": "v1.0.0", "prerelease": True}, ["not", "a", "dict"]],
)
def test_fetch_ignores_odd_answers(payload: Any) -> None:
    assert fetch_latest_release(_opener(payload)) is None


def test_fetch_survives_network_errors() -> None:
    def broken(*_: Any, **__: Any) -> Any:
        raise OSError("offline")

    assert fetch_latest_release(broken) is None


def test_up_to_date_says_nothing(enabled: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    check_for_update("9.0.0", interactive=True)
    assert enabled["asked"] == 0 and capsys.readouterr().err == ""


def test_newer_release_asks_updates_and_reruns(enabled: dict[str, Any]) -> None:
    check_for_update("0.3.0", interactive=True)
    assert enabled["asked"] == 1
    assert [r.tag for r in enabled["ran"]] == ["v9.0.0"]
    assert enabled["exec"] is not None
    assert updates.os.environ[updates.DISABLE_ENV] == "1"  # the re-run doesn't check again


def test_declining_keeps_going(enabled: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    enabled["answer"] = False
    check_for_update("0.3.0", interactive=True)
    assert enabled["ran"] == [] and enabled["exec"] is None
    assert "Continuing with v0.3.0" in capsys.readouterr().err


def test_failed_update_keeps_going(enabled: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> None:
    enabled["update_ok"] = False
    check_for_update("0.3.0", interactive=True)
    assert enabled["exec"] is None
    assert "Update failed" in capsys.readouterr().err


def test_not_at_a_terminal_only_prints_the_command(
    enabled: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    check_for_update("0.3.0", interactive=False)
    assert enabled["asked"] == 0 and enabled["ran"] == []
    err = " ".join(capsys.readouterr().err.split())
    assert "v9.0.0 is available" in err
    assert f"BOOKMARK_ORGANIZER_REF=v9.0.0 BOOKMARK_ORGANIZER_SHA256={SHA} bash" in err


def test_not_installed_with_installer_only_prints_the_command(
    enabled: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(updates, "_installed_with_installer", lambda: False)
    check_for_update("0.3.0", interactive=True)
    assert enabled["asked"] == 0 and enabled["ran"] == []


def test_env_var_turns_it_off(enabled: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(updates.DISABLE_ENV, "1")
    check_for_update("0.3.0", interactive=True)
    assert enabled["asked"] == 0


def test_cli_checks_on_every_command_unless_told_not_to(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    seen: list[str] = []
    monkeypatch.setattr("bookmark_organizer.cli.check_for_update", lambda v: seen.append(v))
    bad = tmp_path / "Bookmarks"
    bad.write_text("{}", encoding="utf-8")
    runner = CliRunner()
    runner.invoke(app, ["scan", str(bad)])
    runner.invoke(app, ["--no-update-check", "scan", str(bad)])
    assert len(seen) == 1


def test_version_flag() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.output.strip().startswith("bookmark-organizer ")
