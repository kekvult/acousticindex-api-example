#!/usr/bin/env python3
"""Acoustic Index Read API — minimal Python example.

Demonstrates the complete happy path of the Read API using only the
standard library, so it runs on any stock Python 3.8+ install:

    1. Search for materials
    2. Load the full detail for the first result
    3. Re-fetch the same detail with `If-None-Match` and confirm the 304

Usage::

    ACOUSTIC_INDEX_API_KEY=msk_live_... python main.py [query]

The first CLI argument is the search query (defaults to "holz").
Optional: ACOUSTIC_INDEX_BASE_URL to point at a non-production host.

Get an API key at https://acousticindex.com/api/access.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple


API_KEY = os.environ.get("ACOUSTIC_INDEX_API_KEY")
BASE_URL = os.environ.get(
    "ACOUSTIC_INDEX_BASE_URL",
    "https://acousticindex.com/api/v1",
).rstrip("/")

# Windows's default console encoding (cp1252) can't print the `→` and `α`
# glyphs we use for pretty output. Reconfigure stdout to UTF-8 if Python
# supports it (3.7+); if that fails, we fall back to ASCII-only markers.
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    ARROW = "\u2192"
    ALPHA_W = "\u03b1_w"
except Exception:
    ARROW = "->"
    ALPHA_W = "alpha_w"


def api_fetch(
    path: str,
    extra_headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, Dict[str, str], Optional[Dict[str, Any]]]:
    """Send a GET request to the Read API.

    Returns a tuple of ``(status_code, response_headers, parsed_body)``.
    ``parsed_body`` is ``None`` for 304 responses (which have no body).
    Logs timing and rate-limit headers to stdout on every call, and
    raises ``RuntimeError`` on 4xx / 5xx responses with the structured
    ``{error, message}`` body the API returns.
    """
    url = f"{BASE_URL}{path}"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    if extra_headers:
        headers.update(extra_headers)

    request = urllib.request.Request(url, headers=headers, method="GET")
    started = time.monotonic()

    try:
        with urllib.request.urlopen(request) as response:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            status = response.status
            resp_headers = {k.lower(): v for k, v in response.headers.items()}
            raw = response.read()
    except urllib.error.HTTPError as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        status = exc.code
        resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        raw = exc.read() if exc.fp else b""
        _log_headers(status, exc.reason or "", elapsed_ms, resp_headers)

        # 304 Not Modified isn't an error in our API: it means the client's
        # cached copy is still valid. urllib raises HTTPError for any
        # non-2xx status, so we have to special-case it here.
        if status == 304:
            return status, resp_headers, None

        try:
            body = json.loads(raw.decode("utf-8")) if raw else {"error": "unknown", "message": ""}
        except json.JSONDecodeError:
            body = {"error": "invalid_json", "message": raw.decode("utf-8", errors="replace")}
        raise RuntimeError(
            f"HTTP {status} {body.get('error')}: {body.get('message')}"
        ) from exc

    _log_headers(status, "OK", elapsed_ms, resp_headers)

    if status == 304:
        return status, resp_headers, None

    body = json.loads(raw.decode("utf-8")) if raw else None
    return status, resp_headers, body


def _log_headers(status: int, reason: str, elapsed_ms: int, headers: Dict[str, str]) -> None:
    print(f"  {status} {reason} in {elapsed_ms} ms")
    limit = headers.get("ratelimit-limit")
    remaining = headers.get("ratelimit-remaining")
    reset = headers.get("ratelimit-reset")
    if limit:
        print(f"  rate-limit: {remaining}/{limit} per window, resets in {reset}s")
    request_id = headers.get("x-request-id")
    if request_id:
        print(f"  x-request-id: {request_id}")


def format_alpha_w(value: Any) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}"


def main() -> int:
    if not API_KEY:
        print("ERROR: set ACOUSTIC_INDEX_API_KEY in your environment.", file=sys.stderr)
        print("       Get one at https://acousticindex.com/api/access", file=sys.stderr)
        return 1

    query = sys.argv[1] if len(sys.argv) > 1 else "holz"

    # --- Step 1: search ----------------------------------------------------
    from urllib.parse import quote

    print(f"\n{ARROW} GET /materials/search?q={query}&limit=5")
    _, _, search_body = api_fetch(f"/materials/search?q={quote(query)}&limit=5")
    if search_body is None:
        print("  Unexpected empty body")
        return 1

    items = search_body.get("items", [])
    total = search_body.get("total_count", 0)
    has_more = search_body.get("has_more", False)
    print(f"  total matches: {total} (has_more: {has_more})\n")

    for index, item in enumerate(items, start=1):
        label = item.get("label", "(no label)")
        manufacturer = item.get("manufacturer", "(unknown)")
        alpha_w = format_alpha_w(item.get("alpha_w"))
        print(f"  {index}. {label} - {manufacturer} ({ALPHA_W} = {alpha_w})")

    if not items:
        print("\nNo results, nothing to do.")
        return 0

    # --- Step 2: first detail ---------------------------------------------
    first_id = items[0]["id"]
    print(f"\n{ARROW} GET /materials/{first_id}")
    _, detail_headers, detail_body = api_fetch(f"/materials/{first_id}")
    etag = detail_headers.get("etag")
    if etag:
        print(f"  ETag: {etag}")

    variants = detail_body.get("variants") or [] if detail_body else []
    first_variant = variants[0] if variants else None
    if first_variant and first_variant.get("alpha_s_octave"):
        print(f"  octave bands: {json.dumps(first_variant['alpha_s_octave'])}")
    else:
        print("  (no measured variants yet)")

    # --- Step 3: conditional re-fetch with If-None-Match ------------------
    if etag:
        print(f"\n{ARROW} GET /materials/{first_id}  (with If-None-Match)")
        cached_status, _, _ = api_fetch(
            f"/materials/{first_id}",
            extra_headers={"If-None-Match": etag},
        )
        if cached_status == 304:
            print("  [ok] ETag cache hit - server skipped sending the body")
        else:
            print(f"  server did not return 304 (status {cached_status})")

    print("\nDone.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as err:
        print(f"\nRequest failed: {err}", file=sys.stderr)
        sys.exit(1)
