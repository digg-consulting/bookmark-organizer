"""Tests for the URL normalizer module."""
from __future__ import annotations

from bookmark_organizer.normalizer import normalize_url


def test_normalize_url_lowercase_scheme_host() -> None:
    assert normalize_url("HTTPS://Example.COM/Path") == "https://example.com/Path"


def test_normalize_url_trailing_slash() -> None:
    assert normalize_url("https://example.com/path/") == "https://example.com/path"


def test_normalize_url_default_ports() -> None:
    assert normalize_url("https://example.com:443/path") == "https://example.com/path"
    assert normalize_url("http://example.com:80/path") == "http://example.com/path"


def test_normalize_url_non_default_port() -> None:
    assert normalize_url("http://example.com:8080/path") == "http://example.com:8080/path"


def test_normalize_url_query_sort() -> None:
    assert normalize_url("https://example.com/path?b=2&a=1") == "https://example.com/path?a=1&b=2"


def test_normalize_url_empty() -> None:
    assert normalize_url("") == ""


def test_fragment_kept_by_default() -> None:
    assert normalize_url("https://example.com/path#section") == "https://example.com/path#section"


def test_fragment_dropped_when_ignored() -> None:
    assert normalize_url("https://example.com/path#section", ignore_fragment=True) == (
        "https://example.com/path"
    )


def test_loose_rules() -> None:
    assert normalize_url("http://www.example.com/a?utm_source=x&id=3&fbclid=y", loose=True) == (
        "https://example.com/a?id=3"
    )
    assert normalize_url("http://www.example.com/a") == "http://www.example.com/a"


def test_loose_keeps_non_default_port() -> None:
    assert normalize_url("http://example.com:8080/", loose=True) == "https://example.com:8080"


def test_non_web_urls_are_left_alone() -> None:
    js = "javascript:alert('Hi')"
    assert normalize_url(js) == js
    assert normalize_url("chrome://settings/") == "chrome://settings/"


def test_invalid_port_does_not_crash() -> None:
    assert normalize_url("http://example.com:99999/x") == "http://example.com/x"
