"""Shared pytest fixtures."""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture
def write_bookmarks_file(tmp_path: Path) -> Callable[..., Path]:
    def _write(data: dict[str, Any], name: str = "Bookmarks") -> Path:
        path = tmp_path / name
        path.write_text(json.dumps(data, indent=3), encoding="utf-8")
        return path

    return _write
