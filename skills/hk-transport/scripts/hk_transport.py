#!/usr/bin/env python3
"""Stdlib-only CLI for Hong Kong Public Transport Arrivals open-data APIs.

Zero external dependencies. Covers MTR heavy rail, MTR Light Rail, MTR Bus
(POST), KMB/Long Win Bus, Citybus (CTB), and New Lantao Bus (NLB).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

RT_BASE = "https://rt.data.gov.hk"
CTB_2019_BASE = f"{RT_BASE}/v1/transport/citybus-nwfb"
KMB_BASE = "https://data.etabus.gov.hk/v1/transport/kmb"
MTR_TRAIN_URL = f"{RT_BASE}/v1/transport/mtr/getSchedule.php"
LRT_URL = f"{RT_BASE}/v1/transport/mtr/lrt/getSchedule"
MTR_BUS_URL = f"{RT_BASE}/v1/transport/mtr/bus/getSchedule"

CACHE_DIR = Path("/tmp/hk_transport_cache")
TIMEOUT_SEC = 25
MIN_HOST_INTERVAL_SEC = 1.0
_LAST_HOST_CALL: dict[str, float] = {}


def _pace(url: str) -> None:
    host = urllib.parse.urlsplit(url).netloc
    now = time.time()
    wait = MIN_HOST_INTERVAL_SEC - (now - _LAST_HOST_CALL.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    _LAST_HOST_CALL[host] = time.time()


def _cache_file(key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{hashlib.sha256(key.encode('utf-8')).hexdigest()[:24]}.json"


def _request_json(
    url: str,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    ttl: int = 0,
    use_cache: bool = True,
) -> Any:
    cache_key = f"{method}|{url}|{json.dumps(body, sort_keys=True) if body else ''}"
    cpath = _cache_file(cache_key)
    if use_cache and ttl > 0 and cpath.exists():
        if time.time() - cpath.stat().st_mtime < ttl:
            try:
                return json.loads(cpath.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    headers = {"Accept": "application/json"}
    data_bytes = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data_bytes = json.dumps(body).encode("utf-8")

    backoffs = (2, 4, 8)
    for attempt in range(len(backoffs) + 1):
        _pace(url)
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
                raw = resp.read()
                if not raw:
                    return {"status": "ok"}
                parsed = json.loads(raw.decode("utf-8-sig"))
                if use_cache and ttl > 0:
                    cpath.write_text(json.dumps(parsed, ensure_ascii=False), encoding="utf-8")
                return parsed
        except urllib.error.HTTPError as exc:
            snippet = ""
            try:
                snippet = exc.read().decode("utf-8", errors="replace")[:300]
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            return {"error": f"API returned {exc.code}", "detail": snippet, "url": url}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return {"error": f"API request failed: {exc}", "url": url}
    return {"error": "API request failed: exhausted retries", "url": url}


def _dedupe_kmb(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique: list[dict[str, Any]] = []
    for r in records:
        key = f"{r.get('route')}|{r.get('dir')}|{r.get('seq')}|{r.get('eta_seq')}|{r.get('eta')}"
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def cmd_mtr(args: argparse.Namespace) -> Any:
    line = args.line.upper()
    sta = args.station.upper()
    qs = urllib.parse.urlencode({"line": line, "sta": sta, "lang": "en"})
    env = _request_json(f"{MTR_TRAIN_URL}?{qs}", ttl=10, use_cache=not args.no_cache)
    if isinstance(env, dict) and "error" in env and isinstance(env["error"], str):
        return env
    if isinstance(env.get("error"), dict) and env["error"].get("errorMsg"):
        code = env["error"].get("errorCode")
        msg = env["error"]["errorMsg"]
        if code == "NT-204":
            msg = f"No data for {line}-{sta}: station code may not belong to that line (NT-204)."
        return {"error": msg, "errorCode": code}
    if env.get("status") is not None and str(env.get("status")) == "0":
        return {"error": env.get("message") or "Service alert / no data", "url": env.get("url")}
    payload = (env.get("data") or {}).get(f"{line}-{sta}", {})
    if args.dest:
        wanted = args.dest.strip().upper()
        payload = {
            **payload,
            "UP": [t for t in payload.get("UP", []) if str(t.get("dest", "")).upper() == wanted],
            "DOWN": [t for t in payload.get("DOWN", []) if str(t.get("dest", "")).upper() == wanted],
        }
    return {
        "line": line,
        "station": sta,
        "curr_time": env.get("curr_time"),
        "isdelay": env.get("isdelay"),
        "UP": payload.get("UP", []),
        "DOWN": payload.get("DOWN", []),
    }


def cmd_lrt(args: argparse.Namespace) -> Any:
    qs = urllib.parse.urlencode({"station_id": args.station_id, "with_special": "0" if args.no_special else "1"})
    env = _request_json(f"{LRT_URL}?{qs}", ttl=10, use_cache=not args.no_cache)
    if isinstance(env, dict) and "error" in env:
        return env
    if env.get("status") is not None and str(env.get("status")) == "0":
        return {"error": "Light Rail API reported an error for this station_id"}
    platforms = []
    for plat in env.get("platform_list") or []:
        routes = []
        for r in plat.get("route_list") or []:
            rno = (r.get("additionalInfo1") or "").strip() if r.get("special") == 1 else r.get("route_no")
            routes.append({
                "route": rno or r.get("route_no"),
                "dest_en": r.get("dest_en"),
                "dest_ch": r.get("dest_ch"),
                "time_en": r.get("time_en"),
                "time_ch": r.get("time_ch"),
                "train_length": r.get("train_length"),
                "arrival_departure": r.get("arrival_departure"),
                "special": r.get("special"),
            })
        platforms.append({"platform_id": plat.get("platform_id"), "routes": routes})
    return {"station_id": args.station_id, "system_time": env.get("system_time"), "platforms": platforms}


def cmd_mtr_bus(args: argparse.Namespace) -> Any:
    route = args.route.upper()
    env = _request_json(
        MTR_BUS_URL,
        method="POST",
        body={"language": args.lang, "routeName": route},
        ttl=0,
        use_cache=False,
    )
    if isinstance(env, dict) and "error" in env:
        return env
    stops = env.get("busStop") or []
    if str(env.get("caseNumber")) == "1" or not stops:
        return {"error": f"No arrival data for MTR Bus route {route} (unknown route or not currently running)."}
    groups: dict[str, list[dict[str, Any]]] = {}
    for s in stops:
        buses = s.get("bus") or []
        lref = buses[0].get("lineRef", "") if buses else ""
        cleaned_buses = []
        for b in buses:
            first_stop = b.get("arrivalTimeInSecond") == "108000" and not b.get("arrivalTimeText")
            cleaned_buses.append({
                "lineRef": b.get("lineRef"),
                "time_text": b.get("departureTimeText") if first_stop else b.get("arrivalTimeText"),
                "time_type": "departure" if first_stop else "arrival",
                "is_scheduled": b.get("isScheduled") == "1",
                "busId": b.get("busId"),
            })
        groups.setdefault(lref, []).append({
            "busStopId": s.get("busStopId"),
            "isSuspended": s.get("isSuspended") == "1",
            "buses": cleaned_buses,
        })
    return {
        "routeName": env.get("routeName"),
        "routeStatus": env.get("routeStatus"),
        "routeStatusTime": env.get("routeStatusTime"),
        "directions": [
            {"lineRef": k, "destination_initials": k.split("_", 1)[1] if "_" in k else k, "stops": v}
            for k, v in groups.items()
        ],
    }


def cmd_bus_eta(args: argparse.Namespace) -> Any:
    net = args.network.lower()
    use_cache = not args.no_cache
    if net in ("ctb", "nlb"):
        co = net.upper()
        qs = urllib.parse.urlencode({"lang": args.lang})
        url = f"{RT_BASE}/v1/transport/batch/stop-eta/{co}/{urllib.parse.quote(args.stop_id, safe='')}?{qs}"
        env = _request_json(url, ttl=25, use_cache=use_cache)
        if isinstance(env, dict) and "error" in env:
            return env
        data = env.get("data") or []
        if args.route:
            wanted = args.route.upper()
            data = [e for e in data if str(e.get("route", "")).upper() == wanted]
        return {"network": net, "stop_id": args.stop_id, "generated_timestamp": env.get("generated_timestamp"), "data": data}

    if args.route:
        url = f"{KMB_BASE}/eta/{urllib.parse.quote(args.stop_id, safe='')}/{urllib.parse.quote(args.route.upper(), safe='')}/{urllib.parse.quote(args.service_type, safe='')}"
    else:
        url = f"{KMB_BASE}/stop-eta/{urllib.parse.quote(args.stop_id, safe='')}"
    env = _request_json(url, ttl=15, use_cache=use_cache)
    if isinstance(env, dict) and "error" in env:
        return env
    data = _dedupe_kmb(env.get("data") or [])
    return {"network": "kmb", "stop_id": args.stop_id, "generated_timestamp": env.get("generated_timestamp"), "data": data}


def cmd_kmb_route_eta(args: argparse.Namespace) -> Any:
    url = f"{KMB_BASE}/route-eta/{urllib.parse.quote(args.route.upper(), safe='')}/{urllib.parse.quote(args.service_type, safe='')}"
    env = _request_json(url, ttl=15, use_cache=not args.no_cache)
    if isinstance(env, dict) and "error" in env:
        return env
    return {"route": args.route.upper(), "service_type": args.service_type, "data": _dedupe_kmb(env.get("data") or [])}


def cmd_route_info(args: argparse.Namespace) -> Any:
    net = args.network.lower()
    route = urllib.parse.quote(args.route.upper(), safe="")
    if net == "ctb":
        return _request_json(f"{CTB_2019_BASE}/route/CTB/{route}", ttl=86400, use_cache=not args.no_cache)
    return _request_json(
        f"{KMB_BASE}/route/{route}/{args.direction}/{urllib.parse.quote(args.service_type, safe='')}",
        ttl=86400,
        use_cache=not args.no_cache,
    )


def cmd_route_stops(args: argparse.Namespace) -> Any:
    net = args.network.lower()
    route = urllib.parse.quote(args.route.upper(), safe="")
    if net == "ctb":
        env = _request_json(f"{CTB_2019_BASE}/route-stop/CTB/{route}/{args.direction}", ttl=86400, use_cache=not args.no_cache)
    else:
        env = _request_json(
            f"{KMB_BASE}/route-stop/{route}/{args.direction}/{urllib.parse.quote(args.service_type, safe='')}",
            ttl=86400,
            use_cache=not args.no_cache,
        )
    if isinstance(env, dict) and isinstance(env.get("data"), list):
        env["data"] = sorted(env["data"], key=lambda s: int(s.get("seq", 0)))
    return env


def cmd_stop_info(args: argparse.Namespace) -> Any:
    net = args.network.lower()
    sid = urllib.parse.quote(args.stop_id, safe="")
    if net == "ctb":
        return _request_json(f"{CTB_2019_BASE}/stop/{sid}", ttl=86400, use_cache=not args.no_cache)
    return _request_json(f"{KMB_BASE}/stop/{sid}", ttl=86400, use_cache=not args.no_cache)


def cmd_find_route(args: argparse.Namespace) -> Any:
    net = args.network.lower()
    url = f"{CTB_2019_BASE}/route/CTB" if net == "ctb" else f"{KMB_BASE}/route/"
    env = _request_json(url, ttl=86400, use_cache=not args.no_cache)
    if isinstance(env, dict) and "error" in env:
        return env
    q = args.query.lower()
    matches = [
        r
        for r in (env.get("data") or [])
        if any(q in str(r.get(k, "")).lower() for k in ("route", "orig_en", "orig_tc", "dest_en", "dest_tc"))
    ]
    return {"network": net, "query": args.query, "count": len(matches), "matches": matches[: args.limit]}


def main() -> int:
    parser = argparse.ArgumentParser(description="Hong Kong Public Transport Arrivals CLI (stdlib-only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_mtr = sub.add_parser("mtr", help="MTR heavy rail next trains")
    p_mtr.add_argument("line", help="Line code, e.g. ISL, TWL, KTL, TKL, EAL, TML, TCL, AEL, SIL, DRL")
    p_mtr.add_argument("station", help="3-letter station code, e.g. ADM, CEN, MOK")
    p_mtr.add_argument("--dest", help="Filter by destination station code")
    p_mtr.add_argument("--no-cache", action="store_true")
    p_mtr.set_defaults(func=cmd_mtr)

    p_lrt = sub.add_parser("lrt", help="MTR Light Rail next trains")
    p_lrt.add_argument("station_id", type=int, help="Numeric station_id, e.g. 295 (Tuen Mun)")
    p_lrt.add_argument("--no-special", action="store_true")
    p_lrt.add_argument("--no-cache", action="store_true")
    p_lrt.set_defaults(func=cmd_lrt)

    p_mb = sub.add_parser("mtr-bus", help="MTR Bus route arrivals (POST)")
    p_mb.add_argument("route", help="Route name, e.g. K12, K17, 506")
    p_mb.add_argument("--lang", default="en", choices=["en", "zh"])
    p_mb.set_defaults(func=cmd_mtr_bus)

    p_be = sub.add_parser("bus-eta", help="Bus arrivals at a stop (ctb, nlb, kmb)")
    p_be.add_argument("network", choices=["ctb", "nlb", "kmb"])
    p_be.add_argument("stop_id")
    p_be.add_argument("--route", help="Optional route filter")
    p_be.add_argument("--service-type", default="1")
    p_be.add_argument("--lang", default="zh-hant", choices=["en", "zh-hant", "zh-hans"])
    p_be.add_argument("--no-cache", action="store_true")
    p_be.set_defaults(func=cmd_bus_eta)

    p_kre = sub.add_parser("kmb-route-eta", help="KMB arrivals at every stop along a route")
    p_kre.add_argument("route")
    p_kre.add_argument("--service-type", default="1")
    p_kre.add_argument("--no-cache", action="store_true")
    p_kre.set_defaults(func=cmd_kmb_route_eta)

    p_ri = sub.add_parser("route-info", help="Bus route origin/destination (ctb, kmb)")
    p_ri.add_argument("network", choices=["ctb", "kmb"])
    p_ri.add_argument("route")
    p_ri.add_argument("--direction", default="outbound", choices=["outbound", "inbound"])
    p_ri.add_argument("--service-type", default="1")
    p_ri.add_argument("--no-cache", action="store_true")
    p_ri.set_defaults(func=cmd_route_info)

    p_rs = sub.add_parser("route-stops", help="Ordered stop IDs on a bus route (ctb, kmb)")
    p_rs.add_argument("network", choices=["ctb", "kmb"])
    p_rs.add_argument("route")
    p_rs.add_argument("--direction", default="outbound", choices=["outbound", "inbound"])
    p_rs.add_argument("--service-type", default="1")
    p_rs.add_argument("--no-cache", action="store_true")
    p_rs.set_defaults(func=cmd_route_stops)

    p_si = sub.add_parser("stop-info", help="Bus stop name and coordinates (ctb, kmb)")
    p_si.add_argument("network", choices=["ctb", "kmb"])
    p_si.add_argument("stop_id")
    p_si.add_argument("--no-cache", action="store_true")
    p_si.set_defaults(func=cmd_stop_info)

    p_fr = sub.add_parser("find-route", help="Search bus routes by number or place name (ctb, kmb)")
    p_fr.add_argument("network", choices=["ctb", "kmb"])
    p_fr.add_argument("query")
    p_fr.add_argument("--limit", type=int, default=20)
    p_fr.add_argument("--no-cache", action="store_true")
    p_fr.set_defaults(func=cmd_find_route)

    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
