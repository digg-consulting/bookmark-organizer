"""URL normalization for bookmark deduplication.

Default rules are conservative: two URLs are only grouped when they load the
same page. Fragments are kept because many web apps route on them
(``app.example.com/#/inbox`` vs ``#/settings``).

Optional rules:

* ``ignore_fragment`` drops everything after ``#``.
* ``loose`` also treats ``http``/``https`` and ``www.``/bare host as the same,
  and drops common tracking parameters (``utm_*``, ``fbclid``, ``gclid``, ...).
"""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

__all__ = ["TRACKING_PARAMS", "normalize_url"]

TRACKING_PARAMS = frozenset(
    {
        "fbclid",
        "gclid",
        "dclid",
        "gbraid",
        "wbraid",
        "msclkid",
        "yclid",
        "igshid",
        "mc_cid",
        "mc_eid",
        "_hsenc",
        "_hsmi",
        "ref_src",
    }
)

_DEFAULT_PORTS = {"http": 80, "https": 443}


def _is_tracking(key: str) -> bool:
    k = key.lower()
    return k.startswith("utm_") or k in TRACKING_PARAMS


def normalize_url(url: str, *, ignore_fragment: bool = False, loose: bool = False) -> str:
    if not url:
        return ""
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower()
    if scheme not in _DEFAULT_PORTS or not parsed.hostname:
        # javascript:, chrome://, file:// and other non-web URLs: compare as-is,
        # apart from scheme/authority case.
        fragment = "" if ignore_fragment else parsed.fragment
        return urlunparse(
            (scheme, parsed.netloc.lower(), parsed.path, parsed.params, parsed.query, fragment)
        )

    host = parsed.hostname.lower()
    try:
        port = parsed.port
    except ValueError:
        port = None
    if port == _DEFAULT_PORTS[scheme]:
        port = None
    if loose:
        if scheme == "http":
            scheme = "https"
        host = host.removeprefix("www.")
    netloc = f"{host}:{port}" if port else host

    path = parsed.path.rstrip("/")
    pairs = parse_qsl(parsed.query, keep_blank_values=True)
    if loose:
        pairs = [(k, v) for k, v in pairs if not _is_tracking(k)]
    pairs.sort()
    query = urlencode(pairs, doseq=True)
    fragment = "" if ignore_fragment else parsed.fragment
    return urlunparse((scheme, netloc, path, parsed.params, query, fragment))
