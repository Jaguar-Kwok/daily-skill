#!/usr/bin/env python3
"""Stdlib-only CLI for Hong Kong Parking & EV Charging public open-data APIs.

Zero external dependencies. Covers DPO One-Stop, EKEO, Transport Department,
non-metered on-street sensors, HKSTP, WKCDA, GPA, CLP, and EPD (CSDI ArcGIS).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

PARKING_BASE = os.environ.get("PARKING_BASE_URL", "https://api.data.gov.hk/v1")
EKEO_BASE = os.environ.get("EKEO_BASE_URL", "https://sps-opendata.pilotsmartke.gov.hk/rest")
TD_BASE = os.environ.get("TD_BASE_URL", "https://resource.data.one.gov.hk/td")
NONMETERED_BASE = os.environ.get("NONMETERED_BASE_URL", "https://data.nmospiot.gov.hk/api/pvds/Download")
HKSTP_BASE = os.environ.get("HKSTP_BASE_URL", "https://opendata.hkstp.org/carpark/v1")
WKCDA_BASE = os.environ.get("WKCDA_BASE_URL", "https://openapi.westkowloon.hk")
GPA_BASE = os.environ.get("GPA_BASE_URL", "https://www.gpa.gov.hk/doc/psi/ds")
CLP_BASE = os.environ.get("CLP_BASE_URL", "https://api.clp.com.hk/evcharger")
CSDI_BASE = os.environ.get(
    "CSDI_BASE_URL",
    "https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0",
)
EKEO_API_KEY = os.environ.get("EKEO_API_KEY", "")

TIMEOUT_SEC = 30
MAX_RESPONSE_BYTES = 16_000_000
CACHE_DIR = Path("/tmp/hk_parking_cache")
MIN_HOST_INTERVAL_SEC = 1.0
_LAST_HOST_CALL: dict[str, float] = {}

TD_VEHICLE_CODES = {
    "P": "privateCar",
    "M": "motorCycle",
    "L": "LGV",
    "H": "HGV",
    "C": "coach",
    "T": "CV",
    "B": "lightBus",
}


def _pace(url: str) -> None:
    host = urllib.parse.urlsplit(url).netloc
    now = time.time()
    last = _LAST_HOST_CALL.get(host, 0.0)
    wait = MIN_HOST_INTERVAL_SEC - (now - last)
    if wait > 0:
        time.sleep(wait)
    _LAST_HOST_CALL[host] = time.time()


def _cache_file(url: str, ext: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    return CACHE_DIR / f"{digest}.{ext}"


def _fetch_bytes(url: str, ttl: int = 30, ext: str = "bin", use_cache: bool = True) -> tuple[bytes | None, dict[str, Any] | None]:
    cpath = _cache_file(url, ext)
    if use_cache and ttl > 0 and cpath.exists():
        if time.time() - cpath.stat().st_mtime < ttl:
            return cpath.read_bytes(), None

    headers = {"Accept": "application/json, text/csv, */*"}
    if url.startswith(EKEO_BASE) and EKEO_API_KEY:
        headers["X-API-Key"] = EKEO_API_KEY

    backoffs = (2, 4, 8)
    for attempt in range(len(backoffs) + 1):
        _pace(url)
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
                data = resp.read(MAX_RESPONSE_BYTES + 1)
                if len(data) > MAX_RESPONSE_BYTES:
                    return None, {"error": f"Response exceeded {MAX_RESPONSE_BYTES} bytes"}
                if use_cache and ttl > 0:
                    cpath.write_bytes(data)
                return data, None
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoffs):
                time.sleep(backoffs[attempt])
                continue
            return None, {"error": f"API returned {exc.code}", "url": url}
        except (urllib.error.URLError, TimeoutError) as exc:
            return None, {"error": f"API request failed: {exc}", "url": url}
    return None, {"error": "API request failed: exhausted retries", "url": url}


def _get_json(url: str, ttl: int = 30, use_cache: bool = True) -> Any:
    raw, err = _fetch_bytes(url, ttl=ttl, ext="json", use_cache=use_cache)
    if err is not None:
        return err
    if not raw:
        return {"status": "ok"}
    try:
        return json.loads(raw.decode("utf-8-sig"), strict=False)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"error": f"Could not decode JSON: {exc}", "url": url}


def _parse_csv(text: str) -> list[dict[str, str]]:
    lines = text.splitlines()
    tokens = ("ParkingSpaceId", "FeatureID", "OccupancyStatus", "ParkingMeterStatus")
    start = next((i for i, line in enumerate(lines) if any(t in line for t in tokens)), None)
    if start is None:
        start = next((i for i, line in enumerate(lines) if line.count(",") >= 2), None)
    if start is None:
        raise ValueError("Could not locate CSV header row")
    return list(csv.DictReader(lines[start:]))


def _get_csv(url: str, ttl: int = 60, use_cache: bool = True) -> Any:
    raw, err = _fetch_bytes(url, ttl=ttl, ext="csv", use_cache=use_cache)
    if err is not None:
        return err
    try:
        return _parse_csv((raw or b"").decode("utf-8-sig"))
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        return {"error": f"CSV parse failed: {exc}", "url": url}


def _as_float(v: Any) -> float | None:
    try:
        r = float(v)
        return r if math.isfinite(r) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _as_int(v: Any) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _usable(v: int | None) -> int | None:
    return v if v is not None and v >= 0 else None


def _as_list(v: Any) -> list[Any]:
    if isinstance(v, list):
        return v
    if isinstance(v, dict):
        return [v]
    return []


def _status(vacancy: Any, vtype: Any = None) -> str:
    if vtype == "C":
        return "closed"
    val = _as_int(vacancy)
    if val is None or val < 0:
        return "no_data"
    return "full" if val == 0 else "available"


def _bbox(lat: float, lon: float, radius_km: float) -> str:
    dlat = radius_km / 111.32
    dlon = radius_km / (111.32 * max(0.01, math.cos(math.radians(lat))))
    return f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"


def _haversine(lat1: Any, lon1: Any, lat2: Any, lon2: Any) -> float | None:
    if None in (lat1, lon1, lat2, lon2):
        return None
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _norm_onestop(info: Any, vacancy: Any) -> list[dict[str, Any]]:
    if not isinstance(info, dict) or "error" in info:
        return []
    vmap: dict[str, dict[str, Any]] = {}
    if isinstance(vacancy, dict) and "error" not in vacancy:
        for item in _as_list(vacancy.get("results")):
            if not isinstance(item, dict):
                continue
            per_v: dict[str, Any] = {}
            for k, entries in item.items():
                if k == "park_Id" or not isinstance(entries, list) or not entries:
                    continue
                best, best_score = None, -2
                ev_best = dis_best = None
                lu_best = None
                for c in entries:
                    if not isinstance(c, dict):
                        continue
                    val = _as_int(c.get("vacancy"))
                    score = val if val is not None and val >= 0 else -2
                    if score > best_score:
                        best, best_score = c, score
                    ev = _usable(_as_int(c.get("vacancyEV")))
                    dis = _usable(_as_int(c.get("vacancyDIS")))
                    if ev is not None and (ev_best is None or ev > ev_best):
                        ev_best = ev
                    if dis is not None and (dis_best is None or dis > dis_best):
                        dis_best = dis
                    if c.get("lastupdate") and (lu_best is None or str(c["lastupdate"]) > str(lu_best)):
                        lu_best = c["lastupdate"]
                if best is None:
                    if ev_best is None and dis_best is None and lu_best is None:
                        continue
                    per_v[k] = {"vacancy": None, "vacancyEV": ev_best, "vacancyDIS": dis_best, "lastupdate": lu_best, "status": "no_data"}
                else:
                    val = _as_int(best.get("vacancy"))
                    per_v[k] = {"vacancy": _usable(val), "vacancyEV": ev_best, "vacancyDIS": dis_best, "lastupdate": lu_best, "status": _status(val, best.get("vacancy_type"))}
            vmap[str(item.get("park_Id") or "")] = per_v

    out = []
    for p in _as_list(info.get("results")):
        if not isinstance(p, dict):
            continue
        pid = str(p.get("park_Id") or "")
        bd = vmap.get(pid, {})
        limits = _as_list(p.get("heightLimits"))
        out.append({
            "source": "one-stop",
            "id": pid,
            "name": p.get("name"),
            "address": p.get("displayAddress"),
            "latitude": _as_float(p.get("latitude")),
            "longitude": _as_float(p.get("longitude")),
            "vehicle_breakdown": bd,
            "lastupdate": next((e.get("lastupdate") for e in bd.values() if e.get("lastupdate")), None),
            "height_limit": _as_float(limits[0].get("height")) if limits and isinstance(limits[0], dict) else None,
            "is_closed": str(p.get("opening_status", "")).upper() == "CLOSED",
        })
    return out


def _norm_ekeo(info: Any, vacancy: Any) -> list[dict[str, Any]]:
    if not isinstance(info, dict) or "error" in info:
        return []
    vmap: dict[str, dict[str, Any]] = {}
    closed: set[str] = set()
    if isinstance(vacancy, dict) and "error" not in vacancy:
        for item in _as_list(vacancy.get("results")):
            if not isinstance(item, dict):
                continue
            pid = str(item.get("_id") or "")
            if item.get("closed"):
                closed.add(pid)
            per_v: dict[str, Any] = {}
            for name in ("privateCar", "LGV", "HGV", "coach", "motorCycle"):
                e = item.get(name)
                if not isinstance(e, dict):
                    continue
                val = _as_int(e.get("vacancy"))
                per_v[name] = {
                    "vacancy": _usable(val),
                    "vacancyEV": _usable(_as_int(e.get("vacancyEV"))),
                    "vacancyDIS": _usable(_as_int(e.get("vacancyDIS"))),
                    "status": "closed" if item.get("closed") else _status(val),
                    "lastupdate": item.get("lastUploadDate"),
                }
            vmap[pid] = per_v
    out = []
    for p in _as_list(info.get("results")):
        if not isinstance(p, dict):
            continue
        pid = str(p.get("_id") or "")
        coords = _as_list(p.get("coordinates"))
        addr = p.get("address") or {}
        addr_text = " ".join(str(v) for v in addr.values() if v) if isinstance(addr, dict) else str(addr)
        bd = vmap.get(pid, {})
        out.append({
            "source": "ekeo",
            "id": pid,
            "name": p.get("name"),
            "address": addr_text,
            "latitude": _as_float(coords[1]) if len(coords) > 1 else None,
            "longitude": _as_float(coords[0]) if len(coords) > 0 else None,
            "vehicle_breakdown": bd,
            "lastupdate": next((e.get("lastupdate") for e in bd.values() if e.get("lastupdate")), None),
            "height_limit": None,
            "is_closed": pid in closed,
        })
    return out


def _norm_wkcda(data: Any) -> list[dict[str, Any]]:
    if not isinstance(data, dict) or "error" in data:
        return []
    out = []
    for p in _as_list(data.get("carParks")):
        if not isinstance(p, dict):
            continue
        names = p.get("name") or {}
        addrs = p.get("address") or {}
        bd: dict[str, Any] = {}
        for e in _as_list(p.get("vacancies")):
            if not isinstance(e, dict):
                continue
            rt = e.get("vehicleType") or "unknown"
            name = TD_VEHICLE_CODES.get(rt, rt)
            raw = _as_int(e.get("hourly"))
            val = _usable(raw)
            slot = bd.setdefault(name, {"vacancy": None, "vacancyEV": None, "vacancyDIS": None, "status": "no_data", "lastupdate": None})
            if val is not None and (slot["vacancy"] is None or val > slot["vacancy"]):
                slot["vacancy"] = val
                slot["status"] = _status(raw)
            if e.get("timestamp"):
                slot["lastupdate"] = e["timestamp"]
        out.append({
            "source": "wkcda",
            "id": str(p.get("id") or ""),
            "name": names.get("en") if isinstance(names, dict) else None,
            "address": addrs.get("en") if isinstance(addrs, dict) else None,
            "latitude": _as_float(p.get("latitude")),
            "longitude": _as_float(p.get("longitude")),
            "vehicle_breakdown": bd,
            "lastupdate": p.get("timestamp"),
            "height_limit": _as_float(p.get("heightLimit")),
            "is_closed": str(p.get("openingStatus", "")).upper() == "CLOSED",
        })
    return out


def _norm_td(info: Any, vacancy: Any) -> list[dict[str, Any]]:
    if not isinstance(info, dict) or "error" in info:
        return []
    vmap: dict[str, dict[str, Any]] = {}
    if isinstance(vacancy, dict) and "error" not in vacancy:
        for park in _as_list(vacancy.get("car_park")):
            if not isinstance(park, dict):
                continue
            per_v: dict[str, Any] = {}
            for veh in _as_list(park.get("vehicle_type")):
                if not isinstance(veh, dict):
                    continue
                rt = str(veh.get("type", ""))
                disabled = rt.endswith("_D")
                base = rt[:-2] if disabled else rt
                name = TD_VEHICLE_CODES.get(base, base or "unknown")
                entry = per_v.setdefault(name, {"vacancy": None, "vacancyEV": None, "vacancyDIS": None, "status": "no_data", "lastupdate": None})
                for svc in _as_list(veh.get("service_category")):
                    if not isinstance(svc, dict):
                        continue
                    val = _as_int(svc.get("vacancy"))
                    if val is None or val < 0:
                        continue
                    if disabled:
                        if entry["vacancyDIS"] is None or val > entry["vacancyDIS"]:
                            entry["vacancyDIS"] = val
                    elif entry["vacancy"] is None or val > entry["vacancy"]:
                        entry["vacancy"] = val
                        entry["status"] = _status(val, svc.get("vacancy_type"))
                        entry["lastupdate"] = svc.get("lastupdate")
            vmap[str(park.get("park_id") or "")] = per_v
    out = []
    for p in _as_list(info.get("car_park")):
        if not isinstance(p, dict):
            continue
        pid = str(p.get("park_id") or "")
        bd = vmap.get(pid, {})
        out.append({
            "source": "td",
            "id": pid,
            "name": p.get("name_en") or p.get("name_tc"),
            "address": p.get("displayaddress_en") or p.get("displayaddress_tc"),
            "latitude": _as_float(p.get("latitude")),
            "longitude": _as_float(p.get("longitude")),
            "vehicle_breakdown": bd,
            "lastupdate": next((e.get("lastupdate") for e in bd.values() if e.get("lastupdate")), None),
            "height_limit": _as_float(p.get("height")),
            "is_closed": str(p.get("opening_status", "")).upper() == "CLOSED",
        })
    return out


def cmd_find_available(args: argparse.Namespace) -> Any:
    extent = _bbox(args.lat, args.lon, args.radius)
    wanted = set(args.vehicle or ["privateCar"])
    v_str = ",".join(sorted(wanted))
    use_cache = not args.no_cache
    failed: list[str] = []
    records: list[dict[str, Any]] = []

    info_url = f"{PARKING_BASE}/carpark-info-vacancy?{urllib.parse.urlencode({'data': 'info', 'extent': extent, 'lang': args.lang})}"
    vac_url = f"{PARKING_BASE}/carpark-info-vacancy?{urllib.parse.urlencode({'data': 'vacancy', 'vehicleTypes': v_str, 'extent': extent, 'lang': args.lang})}"
    info = _get_json(info_url, use_cache=use_cache)
    vac = _get_json(vac_url, use_cache=use_cache)
    if (isinstance(info, dict) and "error" in info) or (isinstance(vac, dict) and "error" in vac):
        failed.append("one-stop")
    else:
        records.extend(_norm_onestop(info, vac))

    if args.include_ekeo:
        ekeo_v = ",".join(v for v in sorted(wanted) if v in ("privateCar", "LGV", "HGV", "coach", "motorCycle"))
        if ekeo_v:
            ei = _get_json(f"{EKEO_BASE}/getCarparkInfos?{urllib.parse.urlencode({'vehicleTypes': ekeo_v, 'extent': extent})}", use_cache=use_cache)
            ev = _get_json(f"{EKEO_BASE}/getCarparkVacancies?{urllib.parse.urlencode({'vehicleTypes': ekeo_v, 'extent': extent, 'lang': 'en_US'})}", use_cache=use_cache)
            if (isinstance(ei, dict) and "error" in ei) or (isinstance(ev, dict) and "error" in ev):
                failed.append("ekeo")
            else:
                records.extend(_norm_ekeo(ei, ev))

    if args.include_wkcda:
        wk = _get_json(f"{WKCDA_BASE}/datagovhk/carpark", use_cache=use_cache)
        if isinstance(wk, dict) and "error" in wk:
            failed.append("wkcda")
        else:
            records.extend(_norm_wkcda(wk))

    if args.include_td:
        ti = _get_json(f"{TD_BASE}/carpark/basic_info_all.json", ttl=300, use_cache=use_cache)
        tv = _get_json(f"{TD_BASE}/carpark/vacancy_all.json", ttl=30, use_cache=use_cache)
        if (isinstance(ti, dict) and "error" in ti) or (isinstance(tv, dict) and "error" in tv):
            failed.append("td")
        else:
            records.extend(_norm_td(ti, tv))

    results = []
    for p in records:
        if p.get("is_closed"):
            continue
        dist = _haversine(args.lat, args.lon, p["latitude"], p["longitude"])
        if dist is None or dist > args.radius:
            continue
        matching = {k: v for k, v in p["vehicle_breakdown"].items() if k in wanted}
        avail = [v["vacancy"] for v in matching.values() if v.get("vacancy") is not None]
        if not avail or max(avail) < args.min_spaces:
            continue
        if args.ev and not any((v.get("vacancyEV") or 0) > 0 for v in matching.values()):
            continue
        if args.disabled and not any((v.get("vacancyDIS") or 0) > 0 for v in matching.values()):
            continue
        results.append({
            "source": p["source"],
            "id": p["id"],
            "name": p["name"],
            "address": p["address"],
            "distance_km": round(dist, 2),
            "available_spaces": max(avail),
            "vehicles": matching,
            "height_limit": p["height_limit"],
            "lastupdate": p["lastupdate"],
        })

    results.sort(key=lambda x: (-x["available_spaces"], x["distance_km"]))
    out: Any = results[: args.limit]
    if failed:
        return {"results": out, "_warning": f"Some upstream sources failed: {', '.join(failed)}"}
    return out


def cmd_by_id(args: argparse.Namespace) -> Any:
    cid = args.carpark_id
    use_cache = not args.no_cache
    info = _get_json(f"{PARKING_BASE}/carpark-info-vacancy?{urllib.parse.urlencode({'data': 'info', 'carparkIds': cid, 'lang': args.lang})}", use_cache=use_cache)
    vac = _get_json(f"{PARKING_BASE}/carpark-info-vacancy?{urllib.parse.urlencode({'data': 'vacancy', 'carparkIds': cid, 'lang': args.lang})}", use_cache=use_cache)
    return {"carpark_id": cid, "one_stop": _norm_onestop(info, vac)}


def cmd_hkstp(args: argparse.Namespace) -> Any:
    return _get_json(f"{HKSTP_BASE}/{args.mode}", use_cache=not args.no_cache)


def cmd_wkcda(args: argparse.Namespace) -> Any:
    return _norm_wkcda(_get_json(f"{WKCDA_BASE}/datagovhk/carpark", use_cache=not args.no_cache))


def cmd_gpa(args: argparse.Namespace) -> Any:
    suffix = {"en": "ENG", "tc": "TC", "sc": "SC"}[args.lang]
    return _get_json(f"{GPA_BASE}/psi-t-cp_{suffix}.json", ttl=3600, use_cache=not args.no_cache)


def cmd_csv_spaces(args: argparse.Namespace) -> Any:
    if args.command == "metered":
        loc_url = f"{TD_BASE}/psiparkingspaces/spaceinfo/parkingspaces.csv"
        occ_url = f"{TD_BASE}/psiparkingspaces/occupancystatus/occupancystatus.csv"
    else:
        loc_url = f"{NONMETERED_BASE}/parkingspace"
        occ_url = f"{NONMETERED_BASE}/occupancystatus"

    if args.lat is not None and args.lon is not None:
        spaces = _get_csv(loc_url, ttl=300, use_cache=not args.no_cache)
        if isinstance(spaces, dict):
            return spaces
        occ_rows = _get_csv(occ_url, ttl=30, use_cache=not args.no_cache)
        occ_map: dict[str, dict[str, str]] = {}
        if isinstance(occ_rows, list):
            for r in occ_rows:
                sid = r.get("ParkingSpaceId") or r.get("FeatureID")
                if sid:
                    occ_map[sid] = r
        by_group: dict[tuple[str, str, str], dict[str, Any]] = {}
        for s in spaces:
            lat = _as_float(s.get("Latitude") or s.get("latitude"))
            lon = _as_float(s.get("Longitude") or s.get("longitude"))
            dist = _haversine(args.lat, args.lon, lat, lon)
            if dist is None or dist > args.radius:
                continue
            sid = s.get("ParkingSpaceId") or s.get("FeatureID") or ""
            o = occ_map.get(sid, {})
            street = s.get("Street_tc") or s.get("Street") or s.get("RoadName_TC") or s.get("RoadName_EN") or "Unknown"
            section = s.get("SectionOfStreet_tc") or s.get("SectionOfStreet") or ""
            vtype = s.get("VehicleType") or s.get("VehicleType_EN") or ""
            key = (street, section, vtype)
            grp = by_group.setdefault(
                key,
                {
                    "street": street,
                    "section": section,
                    "vehicle_type": vtype,
                    "distance_km": round(dist, 2),
                    "total_spaces": 0,
                    "vacant": 0,
                    "occupied": 0,
                    "unknown": 0,
                    "fee": f"${s.get('PaymentUnit')}/{s.get('TimeUnit')}min" if s.get("PaymentUnit") else None,
                    "lastupdate": "",
                },
            )
            if round(dist, 2) < grp["distance_km"]:
                grp["distance_km"] = round(dist, 2)
            grp["total_spaces"] += 1
            st = (o.get("OccupancyStatus") or "").upper()
            if st == "V":
                grp["vacant"] += 1
            elif st == "O":
                grp["occupied"] += 1
            else:
                grp["unknown"] += 1
            ts = o.get("OccupancyDateChanged") or ""
            if ts > grp["lastupdate"]:
                grp["lastupdate"] = ts
        groups = sorted(by_group.values(), key=lambda x: x["distance_km"])
        return groups[: args.limit]

    url = occ_url if args.occupancy else loc_url
    rows = _get_csv(url, ttl=60, use_cache=not args.no_cache)
    if isinstance(rows, dict):
        return rows
    if args.query:
        q = args.query.lower()
        rows = [r for r in rows if any(q in str(v).lower() for v in r.values())]
    return rows[: args.limit]


def cmd_ev_epd(args: argparse.Namespace) -> Any:
    where = "1=1"
    if args.district:
        safe = re.sub(r"[^A-Za-z ]", "", args.district.replace("&", " and "))
        safe = re.sub(r" {2,}", " ", safe)[:80].strip()
        if not safe:
            return {"error": "District filter must contain letters"}
        where = f"NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN LIKE '%{safe}%'"
    qs = urllib.parse.urlencode({
        "f": "geojson" if args.geojson else "json",
        "where": where,
        "outFields": "*",
        "returnGeometry": "true" if args.geojson else "false",
        "resultRecordCount": args.limit,
        "resultOffset": args.offset,
    })
    return _get_json(f"{CSDI_BASE}/query?{qs}", ttl=300, use_cache=not args.no_cache)


def cmd_ev_clp(args: argparse.Namespace) -> Any:
    return _get_json(f"{CLP_BASE}/list", ttl=60, use_cache=not args.no_cache)


def main() -> int:
    parser = argparse.ArgumentParser(description="Hong Kong Parking & EV Charging CLI (stdlib-only)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_avail = sub.add_parser("find-available", help="Find available car parks near a coordinate")
    p_avail.add_argument("--lat", type=float, required=True)
    p_avail.add_argument("--lon", type=float, required=True)
    p_avail.add_argument("--radius", type=float, default=2.0)
    p_avail.add_argument("--vehicle", action="append", help="Vehicle type (repeatable; default privateCar)")
    p_avail.add_argument("--min-spaces", type=int, default=1)
    p_avail.add_argument("--ev", action="store_true")
    p_avail.add_argument("--disabled", action="store_true")
    p_avail.add_argument("--lang", default="en_US", choices=["en_US", "zh_TW", "zh_CN"])
    p_avail.add_argument("--limit", type=int, default=20)
    p_avail.add_argument("--include-ekeo", action="store_true")
    p_avail.add_argument("--include-wkcda", action="store_true")
    p_avail.add_argument("--include-td", action="store_true")
    p_avail.add_argument("--no-cache", action="store_true")
    p_avail.set_defaults(func=cmd_find_available)

    p_id = sub.add_parser("by-id", help="Look up one One-Stop car park by ID")
    p_id.add_argument("carpark_id")
    p_id.add_argument("--lang", default="en_US", choices=["en_US", "zh_TW", "zh_CN"])
    p_id.add_argument("--no-cache", action="store_true")
    p_id.set_defaults(func=cmd_by_id)

    p_hkstp = sub.add_parser("hkstp", help="Hong Kong Science Park parking vacancy")
    p_hkstp.add_argument("--mode", default="utilization", choices=["utilization", "vacancy", "ev-vacancy"])
    p_hkstp.add_argument("--no-cache", action="store_true")
    p_hkstp.set_defaults(func=cmd_hkstp)

    p_wk = sub.add_parser("wkcda", help="West Kowloon Cultural District car parks")
    p_wk.add_argument("--no-cache", action="store_true")
    p_wk.set_defaults(func=cmd_wkcda)

    p_gpa = sub.add_parser("gpa", help="GPA static government car park inventory")
    p_gpa.add_argument("--lang", default="en", choices=["en", "tc", "sc"])
    p_gpa.add_argument("--no-cache", action="store_true")
    p_gpa.set_defaults(func=cmd_gpa)

    for name in ("metered", "sensor"):
        p_csv = sub.add_parser(name, help=f"On-street {name} spaces or occupancy (CSV)")
        p_csv.add_argument("--lat", type=float, help="Centre latitude for spatial search + live occupancy join")
        p_csv.add_argument("--lon", type=float, help="Centre longitude for spatial search + live occupancy join")
        p_csv.add_argument("--radius", type=float, default=1.5, help="Search radius in km (default: 1.5)")
        p_csv.add_argument("--occupancy", action="store_true", help="Fetch live occupancy instead of space locations (non-spatial mode)")
        p_csv.add_argument("--query", help="Case-insensitive substring filter")
        p_csv.add_argument("--limit", type=int, default=50)
        p_csv.add_argument("--no-cache", action="store_true")
        p_csv.set_defaults(func=cmd_csv_spaces)

    p_epd = sub.add_parser("ev-epd", help="EPD public EV chargers via CSDI")
    p_epd.add_argument("--district", help="English district name, e.g. 'Sha Tin' or 'Eastern'")
    p_epd.add_argument("--limit", type=int, default=100)
    p_epd.add_argument("--offset", type=int, default=0)
    p_epd.add_argument("--geojson", action="store_true")
    p_epd.add_argument("--no-cache", action="store_true")
    p_epd.set_defaults(func=cmd_ev_epd)

    p_clp = sub.add_parser("ev-clp", help="CLP public EV chargers (may 403 from some networks)")
    p_clp.add_argument("--no-cache", action="store_true")
    p_clp.set_defaults(func=cmd_ev_clp)

    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
