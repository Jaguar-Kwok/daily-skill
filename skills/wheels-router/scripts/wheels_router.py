#!/usr/bin/env python3
"""Stdlib-only CLI for Wheels Router (Hong Kong) + Transitous (global) transit
trip planning and OpenStreetMap Nominatim location search.

Zero external dependencies. Sends gzip-compressed requests with an identifying
User-Agent, caches Nominatim searches in a per-user temp directory (0o700),
and automatically falls back from Wheels Router to Transitous if the upstream
Hong Kong engine returns an error.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

WHEELS_BASE_URL = os.environ.get("WHEELS_BASE_URL", "https://engine.justusewheels.com")
TRANSITOUS_BASE_URL = os.environ.get("TRANSITOUS_BASE_URL", "https://api.transitous.org")
NOMINATIM_URL = os.environ.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
USER_AGENT = "daily-skill-wheels-router/1.0 (https://github.com/Jaguar-Kwok/daily-skill)"

TIMEOUT_SEC = 25
MAX_RESPONSE_BYTES = 10_000_000
COORD_RE = re.compile(r"^(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$")

TRANSITOUS_MODE_MAP = {
    "TRAM": "tram",
    "SUBWAY": "subway",
    "BUS": "bus",
    "FERRY": "ferry",
    "AIRPLANE": "air",
    "COACH": "coach",
    "RAIL": "mtr",
    "SUBURBAN": "mtr",
    "HIGHSPEED_RAIL": "mtr",
    "LONG_DISTANCE": "mtr",
    "NIGHT_RAIL": "mtr",
    "REGIONAL_FAST_RAIL": "mtr",
    "REGIONAL_RAIL": "mtr",
    "CABLE_CAR": "funicular",
    "FUNICULAR": "funicular",
    "AERIAL_LIFT": "funicular",
}


def _cache_dir() -> Path:
    uid = os.getuid() if hasattr(os, "getuid") else 0
    path = Path(tempfile.gettempdir()) / f"wheels_router_cache_{uid}"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def _cache_file(key: str) -> Path:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]
    return _cache_dir() / f"{digest}.json"


def _parse_coords(value: str) -> tuple[float, float] | None:
    m = COORD_RE.match(value.strip())
    if not m:
        return None
    return float(m.group(1)), float(m.group(2))


def _in_hong_kong(lat: float, lon: float) -> bool:
    return 22.15 <= lat <= 22.58 and 113.82 <= lon <= 114.45


def _detect_hk_transport_skill() -> dict[str, Any]:
    candidates = [
        Path(__file__).resolve().parents[2] / "hk-transport",
        Path.home() / ".agents" / "skills" / "hk-transport",
        Path.home() / ".claude" / "skills" / "hk-transport",
        Path.home() / ".codex" / "skills" / "hk-transport",
        Path.home() / ".cursor" / "skills" / "hk-transport",
    ]
    seen: set[Path] = set()
    for base in candidates:
        try:
            resolved = base.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        skill_md = resolved / "SKILL.md"
        if skill_md.is_file():
            script = resolved / "scripts" / "hk_transport.py"
            return {
                "skill": "hk-transport",
                "installed": True,
                "skill_path": str(skill_md),
                "script": str(script) if script.is_file() else None,
            }
    return {
        "skill": "hk-transport",
        "installed": False,
        "install_hint": "npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y",
        "note": "hk-transport skill not found locally; if not installed in your agent, remind the user they will miss real-time arrival data.",
    }


def _format_wheels_error(err: str) -> str:
    prefix = "HTTP 400: "
    if err.startswith(prefix):
        try:
            payload = json.loads(err[len(prefix):])
            code = payload.get("code")
            details = payload.get("details") or payload.get("message") or ""
            if code == "INVALID_ORIGIN" and "MOTIS" in str(details):
                return (
                    "Wheels Router upstream MOTIS error "
                    "(INVALID_ORIGIN: MOTIS rejected the request parameters — "
                    "upstream backend issue, not invalid coordinates)"
                )
            if code:
                return f"Wheels Router error ({code}: {details})"
        except json.JSONDecodeError:
            pass
    return f"Wheels Router unavailable ({err})"


def _fetch_json(url: str, ttl: int = 0, use_cache: bool = True) -> tuple[Any, str | None]:
    cpath = _cache_file(url)
    if use_cache and ttl > 0 and cpath.exists():
        if time.time() - cpath.stat().st_mtime < ttl:
            try:
                return json.loads(cpath.read_text(encoding="utf-8")), None
            except json.JSONDecodeError:
                pass

    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "User-Agent": USER_AGENT,
    }
    backoffs = (2, 4)
    for attempt in range(len(backoffs) + 1):
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
                raw = resp.read(MAX_RESPONSE_BYTES + 1)
                if len(raw) > MAX_RESPONSE_BYTES:
                    return None, f"Response exceeded {MAX_RESPONSE_BYTES} bytes"
                if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                if not raw:
                    return {"status": "ok"}, None
                parsed = json.loads(raw.decode("utf-8-sig"))
                if use_cache and ttl > 0:
                    cpath.write_text(json.dumps(parsed, ensure_ascii=False), encoding="utf-8")
                return parsed, None
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                raw_err = exc.read(2000)
                if raw_err[:2] == b"\x1f\x8b":
                    raw_err = gzip.decompress(raw_err)
                body = raw_err.decode("utf-8", errors="replace")[:500]
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            return None, f"HTTP {exc.code}: {body}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            return None, f"Request failed: {exc}"
    return None, "Exhausted retries"


def _simplify_wheels(data: Any, max_results: int | None) -> dict[str, Any]:
    plans_raw = data.get("plans", []) if isinstance(data, dict) else []
    if max_results:
        plans_raw = plans_raw[:max_results]
    plans = []
    for p in plans_raw:
        if not isinstance(p, dict):
            continue
        legs = []
        for leg in p.get("legs") or []:
            if not isinstance(leg, dict):
                continue
            ltype = leg.get("type")
            if ltype == "walk":
                legs.append({
                    "type": "walk",
                    "walk_type": leg.get("walk_type"),
                    "duration_seconds": leg.get("duration_seconds"),
                    "distance_meters": leg.get("distance_meters"),
                    "from": leg.get("from"),
                    "to": leg.get("to"),
                })
            elif ltype == "transit":
                opts = []
                for opt in leg.get("route_options") or []:
                    if not isinstance(opt, dict):
                        continue
                    opts.append({
                        "route_id": opt.get("route_id"),
                        "route_name": opt.get("route_name"),
                        "route_short_name": opt.get("route_short_name"),
                        "headsign": opt.get("headsign"),
                        "mode": opt.get("mode"),
                        "duration_seconds": opt.get("duration_seconds"),
                        "start_time": opt.get("start_time"),
                        "fare": opt.get("fare"),
                        "from": opt.get("from"),
                        "to": opt.get("to"),
                    })
                legs.append({"type": "transit", "route_options": opts})
            elif ltype in ("wait", "station_transfer"):
                legs.append(leg)
        plans.append({
            "duration_seconds": p.get("duration_seconds"),
            "duration_seconds_min": p.get("duration_seconds_min"),
            "duration_seconds_max": p.get("duration_seconds_max"),
            "start_time": p.get("start_time"),
            "fares_min": p.get("fares_min"),
            "fares_max": p.get("fares_max"),
            "currency": p.get("currency"),
            "legs": legs,
        })
    return {"provider": "wheels-router", "plans": plans}


def _simplify_transitous(data: Any, max_results: int | None) -> dict[str, Any]:
    itins = data.get("itineraries", []) if isinstance(data, dict) else []
    if max_results:
        itins = itins[:max_results]
    plans = []
    for itin in itins:
        if not isinstance(itin, dict):
            continue
        legs = []
        for leg in itin.get("legs") or []:
            if not isinstance(leg, dict):
                continue
            mode = str(leg.get("mode", ""))
            frm = leg.get("from") or {}
            to = leg.get("to") or {}
            if mode in ("WALK", "BIKE", "CAR", "RENTAL"):
                legs.append({
                    "type": "walk",
                    "walk_type": "street" if mode == "WALK" else mode.lower(),
                    "duration_seconds": leg.get("duration"),
                    "distance_meters": leg.get("distance"),
                    "from": {"address": frm.get("name"), "id": frm.get("stopId"), "location": {"lat": frm.get("lat"), "lon": frm.get("lon")}},
                    "to": {"address": to.get("name"), "id": to.get("stopId"), "location": {"lat": to.get("lat"), "lon": to.get("lon")}},
                })
            else:
                legs.append({
                    "type": "transit",
                    "route_options": [{
                        "route_id": leg.get("tripId"),
                        "route_name": leg.get("routeLongName") or leg.get("routeShortName") or leg.get("displayName"),
                        "route_short_name": leg.get("routeShortName"),
                        "headsign": leg.get("headsign"),
                        "mode": TRANSITOUS_MODE_MAP.get(mode, mode.lower()),
                        "duration_seconds": leg.get("duration"),
                        "start_time": leg.get("startTime"),
                        "fare": None,
                        "from": {"id": frm.get("stopId"), "stop_name": frm.get("name"), "platform": frm.get("track"), "location": {"lat": frm.get("lat"), "lon": frm.get("lon")}},
                        "to": {"id": to.get("stopId"), "stop_name": to.get("name"), "platform": to.get("track"), "location": {"lat": to.get("lat"), "lon": to.get("lon")}},
                    }],
                })
        plans.append({
            "duration_seconds": itin.get("duration"),
            "start_time": itin.get("startTime"),
            "end_time": itin.get("endTime"),
            "transfers": itin.get("transfers"),
            "fares_min": None,
            "fares_max": None,
            "currency": None,
            "legs": legs,
        })
    return {"provider": "transitous", "plans": plans}


def cmd_search(args: argparse.Namespace) -> Any:
    params = {
        "format": "jsonv2",
        "q": args.query,
        "limit": str(max(1, min(args.limit, 10))),
        "addressdetails": "1",
    }
    if args.hk:
        params["viewbox"] = "113.82,22.58,114.45,22.15"
        params["bounded"] = "1"
    url = f"{NOMINATIM_URL}?{urllib.parse.urlencode(params)}"
    data, err = _fetch_json(url, ttl=3600, use_cache=not args.no_cache)
    if err:
        return {"error": f"Nominatim search failed: {err}"}
    if not isinstance(data, list):
        return {"error": "Unexpected Nominatim response"}
    return [
        {
            "display_name": item.get("display_name"),
            "lat": item.get("lat"),
            "lon": item.get("lon"),
            "coords": f"{item.get('lat')},{item.get('lon')}",
            "type": item.get("type"),
            "class": item.get("class"),
        }
        for item in data
        if isinstance(item, dict)
    ]


def cmd_plan(args: argparse.Namespace) -> Any:
    if args.depart_at and args.arrive_by:
        return {"error": "Use only one of --depart-at or --arrive-by."}

    o_coords = _parse_coords(args.origin)
    d_coords = _parse_coords(args.destination)
    is_hk = bool(o_coords and d_coords and _in_hong_kong(*o_coords) and _in_hong_kong(*d_coords))
    use_wheels = (args.provider == "wheels") or (args.provider == "auto" and is_hk)

    wheels_err: str | None = None
    if use_wheels:
        params: dict[str, str] = {"origin": args.origin, "destination": args.destination}
        if args.depart_at:
            params["depart_at"] = args.depart_at
        if args.arrive_by:
            params["arrive_by"] = args.arrive_by
        if args.modes:
            params["modes"] = args.modes
        if args.max_results:
            params["max_results"] = str(args.max_results)
        url = f"{WHEELS_BASE_URL.rstrip('/')}/v1/plan?{urllib.parse.urlencode(params)}"
        data, wheels_err = _fetch_json(url, ttl=0, use_cache=False)
        if not wheels_err and isinstance(data, dict) and "plans" in data:
            result = _simplify_wheels(data, args.max_results)
            if is_hk:
                result["_realtime_eta_skill"] = _detect_hk_transport_skill()
            return result
        if args.provider == "wheels":
            return {"error": f"Wheels Router failed: {wheels_err or data}"}

    # Fallback (or global trip): Transitous
    t_params: dict[str, str] = {
        "fromPlace": args.origin,
        "toPlace": args.destination,
        "detailedTransfers": "true",
    }
    if args.depart_at:
        t_params["time"] = args.depart_at
        t_params["arriveBy"] = "false"
    elif args.arrive_by:
        t_params["time"] = args.arrive_by
        t_params["arriveBy"] = "true"
    if args.max_results:
        t_params["numItineraries"] = str(args.max_results)

    t_url = f"{TRANSITOUS_BASE_URL.rstrip('/')}/api/v5/plan?{urllib.parse.urlencode(t_params)}"
    t_data, t_err = _fetch_json(t_url, ttl=0, use_cache=False)
    if t_err:
        out: dict[str, Any] = {"error": f"Transitous failed: {t_err}"}
        if wheels_err:
            out["wheels_router_error"] = wheels_err
        return out

    result = _simplify_transitous(t_data, args.max_results)
    if wheels_err:
        result["_fallback_reason"] = f"{_format_wheels_error(wheels_err)}; served via Transitous."
    if is_hk:
        result["_realtime_eta_skill"] = _detect_hk_transport_skill()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Wheels Router / Transitous Public Transport Planner (stdlib-only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Geocode a place name to lat,lon via Nominatim")
    p_search.add_argument("query", help="Place name or address, e.g. 'Yau Tong MTR Exit A2'")
    p_search.add_argument("--limit", type=int, default=5, help="Max results (1-10, default: 5)")
    p_search.add_argument("--hk", action="store_true", help="Restrict search to Hong Kong (countrycodes=hk)")
    p_search.add_argument("--no-cache", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_plan = sub.add_parser("plan", help="Plan a public transport trip between origin and destination")
    p_plan.add_argument("origin", help="Origin as 'lat,lon' or 'stop:ID'")
    p_plan.add_argument("destination", help="Destination as 'lat,lon' or 'stop:ID'")
    p_plan.add_argument("--depart-at", help="ISO 8601 departure time (UTC preferred, e.g. 2026-12-10T15:00:00Z)")
    p_plan.add_argument("--arrive-by", help="ISO 8601 arrival deadline (mutually exclusive with --depart-at)")
    p_plan.add_argument("--modes", help="Optional comma-separated modes for Wheels Router (e.g. mtr,bus,ferry)")
    p_plan.add_argument("--max-results", type=int, default=5, help="Max plans to return (1-5, default: 5)")
    p_plan.add_argument("--provider", choices=["auto", "wheels", "transitous"], default="auto")
    p_plan.set_defaults(func=cmd_plan)

    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
