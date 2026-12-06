"""Regression test for install.sh / uninstall.sh, using the local checkout (no GitHub download)."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv is required")


def _env(home: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["PATH"] = f"{home / '.local' / 'bin'}{os.pathsep}{env.get('PATH', '')}"
    env["FORCE_INSTALL"] = "1"
    env["XDG_CONFIG_HOME"] = str(home / ".config")
    env["XDG_CACHE_HOME"] = str(home / ".cache")
    env["XDG_DATA_HOME"] = str(home / ".local" / "share")
    # Reuse the real uv cache so the test does not re-download every package.
    env.setdefault("UV_CACHE_DIR", subprocess.run(
        ["uv", "cache", "dir"], capture_output=True, text=True, check=True
    ).stdout.strip())
    env.pop("UV_PROJECT_ENVIRONMENT", None)
    env.pop("VIRTUAL_ENV", None)
    return env


def test_install_and_uninstall_from_local_source(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    shutil.copytree(
        PROJECT_ROOT,
        workspace,
        ignore=shutil.ignore_patterns(".venv", "__pycache__", ".*_cache", "*.egg-info"),
    )
    home = tmp_path / "home"
    home.mkdir()
    env = _env(home)
    env["BOOKMARK_ORGANIZER_SOURCE"] = str(workspace)

    result = subprocess.run(
        ["bash", str(workspace / "install.sh")], env=env, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, f"install.sh failed:\n{result.stdout}\n{result.stderr}"

    cli_bin = home / ".local" / "bin" / "bookmark-organizer"
    assert os.access(cli_bin, os.X_OK), f"CLI not installed at {cli_bin}"
    help_result = subprocess.run(
        [str(cli_bin), "--help"], env=env, capture_output=True, text=True, check=False
    )
    assert help_result.returncode == 0, help_result.stderr
    assert "restore" in help_result.stdout

    install_dir = home / ".local" / "share" / "digg" / "bookmark-organizer"
    assert (install_dir / "pyproject.toml").is_file()
    assert not list(install_dir.parent.glob("bookmark-organizer.new.*"))

    # Reinstall over an existing installation works.
    again = subprocess.run(
        ["bash", str(workspace / "install.sh")], env=env, capture_output=True, text=True, check=False
    )
    assert again.returncode == 0, again.stderr

    removed = subprocess.run(
        ["bash", str(workspace / "uninstall.sh")],
        env=env,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    assert removed.returncode == 0, removed.stderr
    assert not cli_bin.exists()
    assert not install_dir.exists()
