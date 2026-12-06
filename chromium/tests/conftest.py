"""Shared pytest fixtures."""
from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

# Rich wraps output to the terminal width, read once when each Console is created.
# Fix it before the CLI modules are imported so assertions on output don't depend
# on the terminal (or CI runner) the tests happen to run in.
os.environ["COLUMNS"] = "200"
# Never reach GitHub from the test suite; tests of the update check unset this.
os.environ["BOOKMARK_ORGANIZER_NO_UPDATE_CHECK"] = "1"


@pytest.fixture
def write_bookmarks_file(tmp_path: Path) -> Callable[..., Path]:
    def _write(data: dict[str, Any], name: str = "Bookmarks") -> Path:
        path = tmp_path / name
        path.write_text(json.dumps(data, indent=3), encoding="utf-8")
        return path

    return _write
