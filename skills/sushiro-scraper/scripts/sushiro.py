#!/usr/bin/env python3
"""Stdlib-only CLI for Sushiro Hong Kong (SushiPass) public API.

Zero external dependencies. Enforces polite pacing (>=1.2s between calls to
sushipass.sushiro.com.hk) and short /tmp caching (30s).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

BASE_URL = "https://sushipass.sushiro.com.hk/api/2.0"
USER_AGENT = "sushiro-scraper/1.0 (personal research)"
TIMEOUT_SEC = 30
MIN_INTERVAL_SEC = 1.2
CACHE_TTL_SEC = 30
CACHE_DIR = Path("/tmp/sushiro_scraper_cache")
PACE_FILE = CACHE_DIR / "_last_request_ts"


def _ensure_cache_dir() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _pace() -> None:
    _ensure_cache_dir()
    now = time.time()
    if PACE_FILE.exists():
        try:
            last = float(PACE_FILE.read_text().strip())
            wait = MIN_INTERVAL_SEC - (now - last)
            if wait > 0:
                time.sleep(wait)
        except ValueError:
            pass
    PACE_FILE.write_text(str(time.time()))


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    return CACHE_DIR / f"{digest}.json"


def _fetch_json(url: str, use_cache: bool = True) -> Any:
    _ensure_cache_dir()
    cpath = _cache_path(url)
    if use_cache and cpath.exists():
        age = time.time() - cpath.stat().st_mtime
        if age < CACHE_TTL_SEC:
            try:
                return json.loads(cpath.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    backoffs = (2, 4, 8)
    for attempt in range(len(backoffs) + 1):
        _pace()
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
                if resp.status == 204:
                    return {"status": "ok"}
                raw = resp.read()
                if not raw:
                    return {"status": "ok"}
                data = json.loads(raw.decode("utf-8-sig"))
                if use_cache:
                    cpath.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return data
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", errors="replace")[:500]
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoffs):
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                delay = float(retry_after) if retry_after and retry_after.isdigit() else backoffs[attempt]
                time.sleep(min(delay, 15))
                continue
            return {"error": f"API returned {exc.code}", "detail": body}
        except urllib.error.URLError as exc:
            return {"error": f"API request failed: {exc.reason}"}
        except (TimeoutError, json.JSONDecodeError) as exc:
            return {"error": f"API request failed: {exc}"}
    return {"error": "API request failed: exhausted retries"}


def cmd_list_stores(args: argparse.Namespace) -> Any:
    qs = urllib.parse.urlencode(
        {
            "latitude": args.lat,
            "longitude": args.lon,
            "numresults": 100,
            "region": args.region,
        }
    )
    url = f"{BASE_URL}/info/storelist?{qs}"
    data = _fetch_json(url, use_cache=not args.no_cache)
    if isinstance(data, dict):
        return data
    if not isinstance(data, list):
        return {"error": "Unexpected response shape", "detail": str(data)[:500]}

    out = []
    for item in data:
        if not isinstance(item, dict):
            continue
        out.append(
            {
                "id": item.get("id"),
                "name": item.get("name"),
                "name_en": item.get("nameEn"),
                "store_status": item.get("storeStatus"),
                "net_ticket_status": item.get("netTicketStatus"),
                "wait": item.get("wait"),
                "address": item.get("address"),
                "area": item.get("area"),
                "latitude": item.get("latitude"),
                "longitude": item.get("longitude"),
            }
        )
    return out


def cmd_store_queue(args: argparse.Namespace) -> Any:
    qs = urllib.parse.urlencode({"region": args.region, "storeid": args.store_id})
    url = f"{BASE_URL}/remote/groupqueues?{qs}"
    return _fetch_json(url, use_cache=not args.no_cache)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sushiro HK SushiPass CLI (stdlib-only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list-stores", help="List Sushiro HK stores near a coordinate")
    p_list.add_argument("--lat", type=float, default=22.0, help="Centre latitude (default: 22.0)")
    p_list.add_argument("--lon", type=float, default=114.0, help="Centre longitude (default: 114.0)")
    p_list.add_argument("--region", default="HK", help="Region code (default: HK)")
    p_list.add_argument("--no-cache", action="store_true", help="Bypass 30s /tmp cache")
    p_list.set_defaults(func=cmd_list_stores)

    p_queue = sub.add_parser("store-queue", help="Get live ticket queue for one store ID")
    p_queue.add_argument("store_id", type=int, help="Numeric store ID from list-stores")
    p_queue.add_argument("--region", default="HK", help="Region code (default: HK)")
    p_queue.add_argument("--no-cache", action="store_true", help="Bypass 30s /tmp cache")
    p_queue.set_defaults(func=cmd_store_queue)

    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
