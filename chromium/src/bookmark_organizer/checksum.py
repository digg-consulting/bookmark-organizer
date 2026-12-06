"""Chromium bookmark-file checksum.

Chromium stores an MD5 checksum in the ``Bookmarks`` file. When it does not
match the contents, Chromium reassigns every bookmark id on load. This module
reproduces Chromium's algorithm (components/bookmarks/browser/bookmark_codec.cc)
so a cleaned file keeps a valid checksum:

* nodes are visited depth-first, roots in the order bookmark_bar, other, synced;
* a URL node feeds: id (UTF-8), name (UTF-16LE), the literal "url", url (UTF-8);
* a folder node feeds: id (UTF-8), name (UTF-16LE), the literal "folder",
  then its children.

``bookmark-organizer scan`` reports whether a file's stored checksum matches
this computation, which verifies the algorithm against your browser's own file.
"""
from __future__ import annotations

import hashlib
from typing import Any, Literal

from .parser import ROOT_KEYS

__all__ = ["checksum_status", "compute_checksum"]


def compute_checksum(data: dict[str, Any]) -> str:
    md5 = hashlib.md5(usedforsecurity=False)

    def feed_utf8(value: str) -> None:
        md5.update(value.encode("utf-8"))

    def feed_utf16(value: str) -> None:
        md5.update(value.encode("utf-16-le"))

    def visit(node: dict[str, Any]) -> None:
        node_id = str(node.get("id", ""))
        name = str(node.get("name", ""))
        if node.get("type") == "url":
            feed_utf8(node_id)
            feed_utf16(name)
            feed_utf8("url")
            feed_utf8(str(node.get("url", "")))
            return
        feed_utf8(node_id)
        feed_utf16(name)
        feed_utf8("folder")
        for child in node.get("children", []):
            visit(child)

    roots = data.get("roots", {})
    for key in ROOT_KEYS:
        root = roots.get(key)
        if isinstance(root, dict):
            visit(root)
    return md5.hexdigest()


def checksum_status(data: dict[str, Any]) -> Literal["match", "mismatch", "absent"]:
    stored = data.get("checksum")
    if not stored:
        return "absent"
    return "match" if stored == compute_checksum(data) else "mismatch"
