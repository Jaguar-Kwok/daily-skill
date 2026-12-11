#!/usr/bin/env python3
"""Stdlib-only CLI for Transitous (MOTIS 2) public transport trip planning
and OpenStreetMap Nominatim location search.

Zero external dependencies. Follows the Transitous API usage policy
(https://transitous.org/api/):
- Open-source, non-commercial, light resource usage (< 720 /plan reqs / 24h)
- Sends gzip-compressed requests with an identifying User-Agent containing
  application name, client version, and contact URL
- Uses only the stable production endpoint (https://api.transitous.org/api/v5/plan)
- Includes attribution to Transitous sources and OpenStreetMap contributors
- Caches Nominatim geocoding searches in a per-user temp directory (0o700)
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

TRANSITOUS_BASE_URL = os.environ.get("TRANSITOUS_BASE_URL", "https://api.transitous.org")
NOMINATIM_URL = os.environ.get("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
USER_AGENT = "daily-skill-transitous-router/1.1 (https://github.com/Jaguar-Kwok/daily-skill)"
ATTRIBUTION = (
    "Routing via Transitous (https://transitous.org/sources/); "
    "map data © OpenStreetMap contributors (ODbL)."
)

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
    "RAIL": "rail",
    "SUBURBAN": "rail",
    "HIGHSPEED_RAIL": "rail",
    "LONG_DISTANCE": "rail",
    "NIGHT_RAIL": "rail",
    "REGIONAL_FAST_RAIL": "rail",
    "REGIONAL_RAIL": "rail",
    "CABLE_CAR": "funicular",
    "FUNICULAR": "funicular",
    "AERIAL_LIFT": "funicular",
}

FRIENDLY_TO_TRANSITOUS_MODES: dict[str, list[str]] = {
    "mtr": ["SUBWAY", "RAIL", "SUBURBAN", "REGIONAL_RAIL"],
    "subway": ["SUBWAY"],
    "rail": ["RAIL", "SUBURBAN", "REGIONAL_RAIL", "REGIONAL_FAST_RAIL", "LONG_DISTANCE"],
    "bus": ["BUS", "COACH"],
    "tram": ["TRAM"],
    "ferry": ["FERRY"],
    "funicular": ["FUNICULAR", "CABLE_CAR", "AERIAL_LIFT"],
    "transit": ["TRANSIT"],
}


def _cache_dir() -> Path:
    uid = os.getuid() if hasattr(os, "getuid") else 0
    path = Path(tempfile.gettempdir()) / f"transitous_router_cache_{uid}"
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


def _map_modes(modes_csv: str) -> str:
    out: list[str] = []
    for raw in modes_csv.split(","):
        token = raw.strip().lower()
        if not token:
            continue
        mapped = FRIENDLY_TO_TRANSITOUS_MODES.get(token, [token.upper()])
        for item in mapped:
            if item not in out:
                out.append(item)
    return ",".join(out)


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
                        "end_time": leg.get("endTime"),
                        "from": {"id": frm.get("stopId"), "stop_name": frm.get("name"), "platform": frm.get("track"), "location": {"lat": frm.get("lat"), "lon": frm.get("lon")}},
                        "to": {"id": to.get("stopId"), "stop_name": to.get("name"), "platform": to.get("track"), "location": {"lat": to.get("lat"), "lon": to.get("lon")}},
                    }],
                })
        plans.append({
            "duration_seconds": itin.get("duration"),
            "start_time": itin.get("startTime"),
            "end_time": itin.get("endTime"),
            "transfers": itin.get("transfers"),
            "legs": legs,
        })
    return {
        "provider": "transitous",
        "attribution": ATTRIBUTION,
        "plans": plans,
    }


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
    if args.max_transfers is not None:
        t_params["maxTransfers"] = str(args.max_transfers)
    if args.modes:
        mapped = _map_modes(args.modes)
        if mapped:
            t_params["transitModes"] = mapped
    if args.pedestrian_profile:
        t_params["pedestrianProfile"] = args.pedestrian_profile.upper()

    t_url = f"{TRANSITOUS_BASE_URL.rstrip('/')}/api/v5/plan?{urllib.parse.urlencode(t_params)}"
    t_data, t_err = _fetch_json(t_url, ttl=0, use_cache=False)
    if t_err:
        return {"error": f"Transitous failed: {t_err}"}

    result = _simplify_transitous(t_data, args.max_results)
    if is_hk:
        result["_realtime_eta_skill"] = _detect_hk_transport_skill()
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Transitous (MOTIS 2) Public Transport Planner (stdlib-only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Geocode a place name to lat,lon via Nominatim")
    p_search.add_argument("query", help="Place name or address, e.g. 'Yau Tong MTR Exit A2'")
    p_search.add_argument("--limit", type=int, default=5, help="Max results (1-10, default: 5)")
    p_search.add_argument("--hk", action="store_true", help="Restrict search to Hong Kong bounding box")
    p_search.add_argument("--no-cache", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_plan = sub.add_parser("plan", help="Plan a public transport trip via Transitous")
    p_plan.add_argument("origin", help="Origin as 'lat,lon'")
    p_plan.add_argument("destination", help="Destination as 'lat,lon'")
    p_plan.add_argument("--depart-at", help="ISO 8601 departure time (UTC preferred, e.g. 2026-12-11T04:00:00Z)")
    p_plan.add_argument("--arrive-by", help="ISO 8601 arrival deadline (mutually exclusive with --depart-at)")
    p_plan.add_argument("--modes", help="Optional comma-separated modes (e.g. mtr,bus,ferry,tram)")
    p_plan.add_argument("--max-transfers", type=int, help="Optional maximum number of transfers (e.g. 0, 1, 2)")
    p_plan.add_argument("--pedestrian-profile", choices=["FOOT", "WHEELCHAIR", "foot", "wheelchair"], help="Optional walking profile (FOOT or WHEELCHAIR)")
    p_plan.add_argument("--max-results", type=int, default=5, help="Max plans to return (1-5, default: 5)")
    p_plan.set_defaults(func=cmd_plan)

    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
