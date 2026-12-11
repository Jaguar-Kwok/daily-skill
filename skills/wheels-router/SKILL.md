---
name: wheels-router
description: >-
  Plan multi-modal public transport trips in Hong Kong (MTR, bus, minibus, tram,
  ferry, walking — with fares, interchange discounts, platform & exit details)
  via the Wheels Router API (engine.justusewheels.com), with automatic fallback
  to Transitous (api.transitous.org) for global coverage or upstream outages,
  and place-name geocoding via OpenStreetMap Nominatim. Uses bundled stdlib
  Python (preferred) and Bash scripts with zero MCP dependency. Use this skill
  whenever the user asks how to get from A to B by public transport, wants a
  transit route/fare/transfer plan, or says things like "how do I get from
  Admiralty to Airport", "plan a transit trip", "best bus or MTR route" — or in
  Chinese, "點樣搭車去", "點去", "搭咩車", "轉車路線", "交通規劃", "車費幾多"
  — even casually. Generated from Wheels Router V1 API & wheelstransit/wheels-router-mcp.
---

# Wheels Router Public Transport Planner

Built for the **Wheels Router V1 API** (`https://engine.justusewheels.com/v1/plan`)
with companion global fallback via **Transitous** (`https://api.transitous.org/api/v5/plan`)
and geocoding via **OpenStreetMap Nominatim** (`https://nominatim.openstreetmap.org/search`),
informed by `wheelstransit/wheels-router-mcp` on 2026-12-10. All routing and
geocoding is performed directly through the bundled scripts and recipes below —
no MCP server required.

**Upstream & rate limits:**
- `https://engine.justusewheels.com/v1/plan` — Free public HK multi-modal
  transit planner (MTR, bus, minibus, tram, ferry). Rate limit: **20 requests
  per 2 minutes**. Requests should send `Accept-Encoding: gzip` and an
  identifying `User-Agent`.
- `https://api.transitous.org/api/v5/plan` — Free public MOTIS-based global
  transit router (also covers Hong Kong GTFS as fallback).
- `https://nominatim.openstreetmap.org/search` — Free OpenStreetMap geocoder
  (strictly max 1 req/sec; requires identifying `User-Agent`; cache results).

**Verified reachable:** 2026-12-11 — `engine.justusewheels.com/v1/plan`
responded with HTTP 400 (`INVALID_ORIGIN / MOTIS rejected the request
parameters`), an upstream MOTIS backend issue affecting even the official
`justusewheels.com` example coordinates (not a coordinate-format bug). Both
bundled scripts (`wheels_router.py` and `wheels_router.sh`) detect this and
automatically fall back to `api.transitous.org/api/v5/plan`, which returns live
HK itineraries.

## Quick reference

**Preferred approach (L0 → L1):**
- **L0 (preferred):** Run the bundled stdlib-only Python script
  [`scripts/wheels_router.py`](scripts/wheels_router.py) whenever `python3` is
  available — handles `gzip`, identifying `User-Agent`, HK bounding-box
  detection, automatic Wheels Router → Transitous fallback, and per-user
  cached Nominatim geocoding with zero external dependencies:

```bash
python3 scripts/wheels_router.py search "Yau Tong MTR Exit A2" --hk --limit 3
python3 scripts/wheels_router.py plan "22.2793,114.1628" "22.3193,114.1694"
python3 scripts/wheels_router.py plan "22.2793,114.1628" "22.3193,114.1694" --modes "mtr,bus" --depart-at "2026-12-10T16:00:00Z"
```

- **L1 (Bash fallback):** If `python3` is unavailable, run
  [`scripts/wheels_router.sh`](scripts/wheels_router.sh) (`curl --compressed`):

```bash
bash scripts/wheels_router.sh search "Hong Kong Airport" 3
bash scripts/wheels_router.sh plan "22.2793,114.1628" "22.3193,114.1694" 5 auto
bash scripts/wheels_router.sh plan "22.2793,114.1628" "22.3193,114.1694" 5 transitous
```

| Capability | Preferred (L0) | Fallback (L1) | Auth |
|---|---|---|---|
| Geocode place name → `lat,lon` | `python3 scripts/wheels_router.py search "<place>" --hk` | `bash scripts/wheels_router.sh search "<place>"` | None |
| Plan HK / global transit trip | `python3 scripts/wheels_router.py plan "<lat,lon>" "<lat,lon>"` | `bash scripts/wheels_router.sh plan "<lat,lon>" "<lat,lon>"` | None |

## Data conventions (important!)

- **Coordinate order:** Always `lat,lon` (e.g. `22.2793,114.1628`), NEVER `lon,lat`.
- **Hong Kong bounding box:** `22.15 <= lat <= 22.58` and `113.82 <= lon <= 114.45`.
  Trips with both endpoints inside HK try Wheels Router first; trips outside HK
  (or when Wheels Router returns an upstream error) use Transitous.
- **Time parameters:** Use **either** `depart_at` OR `arrive_by`, never both.
  Format: ISO 8601 with timezone offset (UTC preferred, e.g. `2026-12-10T16:00:00Z`).
  Wheels Router rejects departure times in the past (`INVALID_TIME`).
- **Always geocode first** when the user gives place names instead of coordinates.
- **Fares & interchange discounts:** Provided by Wheels Router (`fares_min`,
  `fares_max`, per-leg `fare.base_fare`, `fare.discount`, `fare.final_fare`);
  Transitous fallback does not include fares (`null`) — say so transparently
  when fallback was used.

## Real-time arrival update (companion `hk-transport` skill)

Wheels Router and Transitous plan trips from **static GTFS timetables**, not
live GPS / real-time ETAs. For **Hong Kong trips departing now (or within ~60
minutes)**, always follow this post-planning step after finding the 5 routes and
identifying the **best / recommended route**:

1. **Check whether `hk-transport` is installed** — check your active skills list
   and the `_realtime_eta_skill` object returned by `scripts/wheels_router.py`
   (which checks sibling/standard skill paths for `hk-transport/SKILL.md`).
2. **If `hk-transport` IS installed:**
   - Query live next-departure ETAs for the best route's boarding transit leg(s)
     using `hk-transport` (supports MTR heavy rail, Light Rail, MTR Bus,
     KMB/LWB, Citybus, and NLB — e.g. `python3 <hk_transport_script> mtr <LINE> <STA>`,
     `lrt <STATION_ID>`, `mtr-bus <ROUTE>`, or `bus-eta <kmb|ctb|nlb> <STOP_ID> --route <ROUTE>`).
   - **Update the best route's departure time and estimated arrival time** using
     the live ETA (shift the scheduled arrival time by the live wait/delay
     difference from the scheduled boarding time, and clearly label the updated
     time as live-ETA-adjusted vs GTFS schedule).
   - If the best route's boarding leg uses a mode not covered by `hk-transport`
     (e.g. tram, green minibus, ferry), or the trip is scheduled far in the
     future / outside Hong Kong, skip the live lookup and note that times are
     timetable-based.
3. **If `hk-transport` is NOT installed alongside `wheels-router`:**
   - Still present all 5 planned routes (noting they are static GTFS schedule
     estimates).
   - **Explicitly remind the user** that `hk-transport` is not installed, so
     they will **miss real-time arrival/departure data** (即時到站時間), and
     provide the install command so they can pair both skills:
     `npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y`

---

## Recipes (reference & fallback)

### 1. Geocode a place name (`search`)

```
GET https://nominatim.openstreetmap.org/search?format=jsonv2&q={query}&limit=5&addressdetails=1
Headers: Accept: application/json, User-Agent: daily-skill-wheels-router/1.0
```
(Add `&countrycodes=hk` when searching Hong Kong places.)

### 2. Plan a Hong Kong trip (`plan` — Wheels Router primary)

```
GET https://engine.justusewheels.com/v1/plan?origin={lat,lon}&destination={lat,lon}&max_results=5
Headers: Accept: application/json, Accept-Encoding: gzip, User-Agent: daily-skill-wheels-router/1.0
```
Optional query params: `depart_at` (ISO 8601), `arrive_by` (ISO 8601), `modes`
(comma-separated e.g. `mtr,bus,ferry`), `max_results` (default `5`).

### 3. Plan a global trip or fallback (`plan` — Transitous)

```
GET https://api.transitous.org/api/v5/plan?fromPlace={lat,lon}&toPlace={lat,lon}&detailedTransfers=true&numItineraries=5
Headers: Accept: application/json, Accept-Encoding: gzip, User-Agent: daily-skill-wheels-router/1.0
```
Optional query params: `time` (ISO 8601), `arriveBy` (`true` / `false`).

---

## Return format

- Always request and present 5 route options (or all returned if fewer than 5
  exist) in human-readable prose and a compact markdown table (raw JSON only
  if explicitly asked).
- For each option show: Total Duration (mins), Transfers, Mode/Route sequence
  (e.g. Walk 4m → MTR TWL Admiralty to Mong Kok 10m → Walk 2m), Departure /
  Arrival time (HKT), and Fare (or note "N/A — Transitous fallback" if
  Transitous served the plan).
- Highlight the best route and, for current Hong Kong trips, either:
  - show its **live-ETA-updated departure and arrival time** fetched via
    `hk-transport`, OR
  - remind the user to install `hk-transport` alongside `wheels-router` if it is
    missing so they don't miss real-time arrival data.
- Formatting: write labels as plain text (e.g. 最快路線： / Fastest route:) —
  never use markdown bold (`**bold**`); many chat surfaces print asterisks
  literally.
- Surface fallback usage (`_fallback_reason`) or upstream errors transparently.

## Politeness

- Respect Wheels Router's **20 requests / 2 minutes** rate limit; always send
  `Accept-Encoding: gzip` and an identifying `User-Agent`.
- Respect Nominatim's **1 request / second** limit and reuse cached geocoding
  results.
- Public data only; never bypass rate limits or access controls.

## Self-healing

If `scripts/wheels_router.py` or `scripts/wheels_router.sh` fails because the
Wheels Router API changed, moved, or updated its parameters/schema:
1. Use `websearch` / `webfetch` to check the official documentation at
   `justusewheels.com` or `github.com/wheelstransit`.
2. Show the user the proposed diff for [`scripts/wheels_router.py`](scripts/wheels_router.py),
   [`scripts/wheels_router.sh`](scripts/wheels_router.sh), and this `SKILL.md`
   and ask for confirmation before modifying and re-running the scripts.
