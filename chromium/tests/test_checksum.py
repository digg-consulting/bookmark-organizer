"""Tests for the Chromium checksum implementation."""
from __future__ import annotations

import hashlib

from bookmark_organizer.checksum import checksum_status, compute_checksum

from .helpers import folder, make_bookmarks, url


def test_checksum_matches_hand_computed_md5() -> None:
    data = {
        "roots": {
            "bookmark_bar": {
                "id": "1",
                "name": "Bar",
                "type": "folder",
                "children": [{"id": "4", "name": "Ä", "type": "url", "url": "https://a.com/"}],
            },
            "other": {"id": "2", "name": "Other", "type": "folder", "children": []},
            "synced": {"id": "3", "name": "Mobile", "type": "folder", "children": []},
        }
    }
    md5 = hashlib.md5()
    for chunk in [
        b"1", "Bar".encode("utf-16-le"), b"folder",
        b"4", "Ä".encode("utf-16-le"), b"url", b"https://a.com/",
        b"2", "Other".encode("utf-16-le"), b"folder",
        b"3", "Mobile".encode("utf-16-le"), b"folder",
    ]:
        md5.update(chunk)
    assert compute_checksum(data) == md5.hexdigest()


def test_checksum_status() -> None:
    data = make_bookmarks([folder(10, "Work", [url(11, "A", "https://a.com")])])
    assert checksum_status(data) == "match"
    data["roots"]["bookmark_bar"]["children"][0]["name"] = "Changed"
    assert checksum_status(data) == "mismatch"
    del data["checksum"]
    assert checksum_status(data) == "absent"
