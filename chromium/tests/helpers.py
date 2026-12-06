"""Builders for realistic Chromium Bookmarks data used across tests."""
from __future__ import annotations

from typing import Any

from bookmark_organizer.checksum import compute_checksum


def url(node_id: int, name: str, href: str) -> dict[str, Any]:
    return {
        "date_added": "13300000000000000",
        "date_last_used": "13300000000000001",
        "guid": f"00000000-0000-4000-8000-{node_id:012d}",
        "id": str(node_id),
        "meta_info": {"power_bookmark_meta": ""},
        "name": name,
        "type": "url",
        "url": href,
    }


def folder(node_id: int, name: str, children: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "children": children,
        "date_added": "13300000000000000",
        "date_modified": "13300000000000002",
        "guid": f"00000000-0000-4000-9000-{node_id:012d}",
        "id": str(node_id),
        "name": name,
        "type": "folder",
    }


def make_bookmarks(bar: list[dict[str, Any]], other: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {
        "checksum": "",
        "roots": {
            "bookmark_bar": folder(1, "Bookmarks bar", bar),
            "other": folder(2, "Other bookmarks", other or []),
            "synced": folder(3, "Mobile bookmarks", []),
        },
        "sync_metadata": "opaque",
        "version": 1,
    }
    data["checksum"] = compute_checksum(data)
    return data
