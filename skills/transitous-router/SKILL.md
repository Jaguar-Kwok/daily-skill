---
name: transitous-router
description: >-
  Plan multi-modal public transport trips in Hong Kong and worldwide (MTR, rail,
  subway, bus, tram, ferry, walking) via the Transitous MOTIS 2 API
  (api.transitous.org) with OpenStreetMap Nominatim place-name geocoding,
  personalised transfer-vs-riding-time preference onboarding, and optional live
  Hong Kong ETA updates via the companion hk-transport skill. Uses bundled
  stdlib Python (preferred) and Bash scripts with zero MCP dependency. Use this
  skill whenever the user asks how to get from A to B by public transport, wants
  a transit route or transfer plan, or says things like "how do I get from
  Admiralty to Airport", "plan a transit trip", "best bus or MTR route" — or in
  Chinese, "點樣搭車去", "點去", "搭咩車", "轉車路線", "交通規劃" — even
  casually.
---

# Public Transport Trip Planner (Transitous)

Built for the **Transitous MOTIS 2 API** (`https://api.transitous.org/api/v5/plan`)
with place-name geocoding via **OpenStreetMap Nominatim**
(`https://nominatim.openstreetmap.org/search`). All routing and geocoding is
performed directly through the bundled scripts and recipes below — no MCP
server required.

**Upstream & usage policy ([transitous.org/api](https://transitous.org/api/)):**
- `https://api.transitous.org/api/v5/plan` — Community-run MOTIS 2 global
  transit router (covers Hong Kong GTFS and global transit feeds).
  - **Open-source & non-commercial use only** (commercial use is prohibited by
    Transitous).
  - **Identifying `User-Agent` required on every request** with app name,
    client version, and contact URL (`daily-skill-transitous-router/1.1
    (https://github.com/Jaguar-Kwok/daily-skill)`).
  - **Light resource usage:** stay well below **720 `/plan` requests / 24h**;
    never scrape, poll in loops, or fan-out bulk `/plan` calls.
  - **Production endpoint only:** NEVER call `staging.api.transitous.org` or
    internal MOTIS hosts (`*.motis-project.org`, `*.motis-project.de`,
    `*.spline.de`).
  - **Required attribution:** visibly credit
    [Transitous data sources](https://transitous.org/sources/) and
    `© OpenStreetMap contributors` (ODbL).
- `https://nominatim.openstreetmap.org/search` — Free OpenStreetMap geocoder
  (strictly max 1 req/sec; requires identifying `User-Agent`; cache results).

**Verified reachable:** 2026-12-11 — `api.transitous.org/api/v5/plan` returned
5 live Hong Kong MTR/bus itineraries with `maxTransfers` support.

## Quick reference

**Preferred approach (L0 → L1):**
- **L0 (preferred):** Run the bundled stdlib-only Python script
  [`scripts/transitous_router.py`](scripts/transitous_router.py) whenever `python3` is
  available — handles `gzip`, Transitous-compliant `User-Agent`, optional
  `--max-transfers` / `--modes` / `--pedestrian-profile`, per-user cached
  Nominatim geocoding, and `hk-transport` companion detection with zero external
  dependencies:

```bash
python3 scripts/transitous_router.py search "Yau Tong MTR Exit A2" --hk --limit 3
python3 scripts/transitous_router.py plan "22.2793,114.1628" "22.3193,114.1694"
python3 scripts/transitous_router.py plan "22.2793,114.1628" "22.3193,114.1694" --modes "mtr,bus" --max-transfers 1 --depart-at "2026-12-11T08:00:00Z"
```

- **L1 (Bash fallback):** If `python3` is unavailable, run
  [`scripts/transitous_router.sh`](scripts/transitous_router.sh) (`curl --compressed`):

```bash
bash scripts/transitous_router.sh search "Hong Kong Airport" 3
bash scripts/transitous_router.sh plan "22.2793,114.1628" "22.3193,114.1694" 5
```

| Capability | Preferred (L0) | Fallback (L1) | Auth |
|---|---|---|---|
| Geocode place name → `lat,lon` | `python3 scripts/transitous_router.py search "<place>" --hk` | `bash scripts/transitous_router.sh search "<place>"` | None |
| Plan HK / global transit trip | `python3 scripts/transitous_router.py plan "<lat,lon>" "<lat,lon>"` | `bash scripts/transitous_router.sh plan "<lat,lon>" "<lat,lon>" 5` | None |

## Data conventions (important!)

- **Coordinate order:** Always `lat,lon` (e.g. `22.2793,114.1628`), NEVER `lon,lat`.
- **Hong Kong bounding box:** `22.15 <= lat <= 22.58` and `113.82 <= lon <= 114.45`.
  Used to detect Hong Kong trips for companion `hk-transport` live ETA updates.
- **Time parameters:** Use **either** `--depart-at` OR `--arrive-by`, never both.
  Format: ISO 8601 with timezone offset (UTC preferred, e.g. `2026-12-11T08:00:00Z`).
- **Always geocode first** when the user gives place names instead of coordinates.
- **Fares:** Transitous does not provide fare data; do not invent fares.

## User preference setup (Installation / Update ONLY)

- **When to ask:** Run this preference calibration **ONLY during skill
  installation or update** (or if the user explicitly asks to configure/update
  their transit preferences). **NEVER interrupt a normal route query** with
  this questionnaire.
- **During installation / update:** Check memory / user profile first. If the
  user has never answered, present **3 sets of simulated scenarios, each with
  3 answer choices (A / B / C)** spanning fewer transfers (longer riding time)
  ↔ balanced ↔ more transfers (shorter riding time), in the user's language:
  - **Scenario 1 (Medium commute — 0 vs 1 vs 2 transfers):**
    - Option A: 0 transfers, 48 mins total (single direct bus, sit all the way)
    - Option B: 1 transfer, 36 mins total (MTR with 1 interchange — balanced)
    - Option C: 2 transfers, 28 mins total (MTR + bus + MTR, fastest)
  - **Scenario 2 (City trip — walking vs transfers vs speed):**
    - Option A: 0 transfers, 12 min walk + 28 min direct train (40 mins total)
    - Option B: 1 transfer, 5 min walk + 27 min train/bus (32 mins total)
    - Option C: 2 transfers, 2 min walk + 24 min bus/MTR/bus (26 mins total)
  - **Scenario 3 (Longer suburban / airport trip — direct vs express transfer vs fastest):**
    - Option A: 0 transfers, 75 mins total (direct bus/coach, zero transfer hassle)
    - Option B: 1 transfer, 55 mins total (MTR + express/bus, saves 20 mins)
    - Option C: 2 transfers, 45 mins total (bus + MTR + express rail, saves 30 mins)
- **Follow up at the end** by asking if they have any **explicit
  requirements** — e.g. maximum walking time/distance, preferred or avoided
  transport modes (MTR / bus / tram / ferry), maximum transfers
  (`--max-transfers`), or step-free / wheelchair-accessible routing
  (`--pedestrian-profile WHEELCHAIR`).
- **Combine their 3 scenario answers with their explicit requirements** into a
  concise transit-behaviour summary (transfer tolerance, time-saving threshold
  per transfer, walking tolerance, mode preferences, accessibility) and **write
  that user behaviour to memory**.
- **During a route query:** Silently check memory and apply any saved
  preferences (e.g. `--max-transfers`, `--modes`, `--pedestrian-profile`) when
  selecting the best route from the 5 candidates. If no preference is saved in
  memory, use sensible balanced defaults and answer the query directly without
  asking the questionnaire.

## Real-time arrival update (companion `hk-transport` skill)

Transitous plans trips from **static GTFS timetables**, not live GPS /
real-time ETAs. For **Hong Kong trips departing now (or within ~60 minutes)**,
always follow this post-planning step after selecting the **single best route**:

1. **Check whether `hk-transport` is installed** — check your active skills list
   and the `_realtime_eta_skill` object returned by `scripts/transitous_router.py`
   (which checks sibling/standard skill paths for `hk-transport/SKILL.md`).
2. **If `hk-transport` IS installed:**
   - Query live ETAs for the **first transit leg** of the best route using
     `hk-transport` (supports MTR heavy rail, Light Rail, MTR Bus, KMB/LWB,
     Citybus, and NLB — e.g. `python3 <hk_transport_script> mtr <LINE> <STA>`,
     `lrt <STATION_ID>`, `mtr-bus <ROUTE>`, or `bus-eta <kmb|ctb|nlb> <STOP_ID> --route <ROUTE>`).
   - **Show the next 3 departures** (下 3 班車 / next 3 trains or buses) for
     that first transit leg — e.g. clock time & minutes away — so the user can
     plan which departure to catch to start their journey, and **update the
     best route's estimated arrival time** based on the soonest catchable
     departure (accounting for the initial walk time).
   - If the first transit leg uses a mode not covered by `hk-transport` (e.g.
     tram, green minibus, ferry), or the trip is scheduled far in the future /
     outside Hong Kong, skip the live lookup and note that times are
     timetable-based.
3. **If `hk-transport` is NOT installed alongside `transitous-router`:**
   - Still present the best route (noting it is based on static GTFS schedules).
   - **Briefly remind the user** that `hk-transport` is not installed, so they
     will **miss real-time arrival/departure data** (即時到站時間), and provide
     the install command:
     `npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y`

---

## Recipes (reference & fallback)

### 1. Geocode a place name (`search`)

```
GET https://nominatim.openstreetmap.org/search?format=jsonv2&q={query}&limit=5&addressdetails=1
Headers: Accept: application/json, User-Agent: daily-skill-transitous-router/1.1 (https://github.com/Jaguar-Kwok/daily-skill)
```
(Add `&viewbox=113.82,22.58,114.45,22.15&bounded=1` when searching Hong Kong places.)

### 2. Plan a trip (`plan` — Transitous MOTIS 2)

```
GET https://api.transitous.org/api/v5/plan?fromPlace={lat,lon}&toPlace={lat,lon}&detailedTransfers=true&numItineraries=5
Headers: Accept: application/json, Accept-Encoding: gzip, User-Agent: daily-skill-transitous-router/1.1 (https://github.com/Jaguar-Kwok/daily-skill)
```
Optional query params: `time` (ISO 8601), `arriveBy` (`true` / `false`),
`maxTransfers` (integer), `transitModes` (comma-separated MOTIS modes e.g.
`SUBWAY,RAIL,BUS,FERRY,TRAM`), `pedestrianProfile` (`FOOT` / `WHEELCHAIR`).

---

## Return format

- **Do not overflow the user with traffic information.** Keep the reply crisp,
  concise, and easy to scan.
- Internally fetch 5 candidates (`--max-results 5`) so you can pick the best
  match against the user's saved preferences, then **propose ONLY the single
  best route** (raw JSON or full multi-route tables only if the user explicitly
  asks).
- For the proposed best route, show concisely:
  - Route sequence (e.g. Walk 4m → MTR TWL Admiralty to Mong Kok 10m → Walk 2m),
    Transfers, Total Duration, and Departure / Estimated Arrival time (local
    time, e.g. HKT).
  - For current Hong Kong trips:
    - If `hk-transport` is installed: show the **next 3 departures** (下 3 班車)
      for the **first transit leg** so the user can decide which one to catch,
      and update the estimated arrival time using the live ETA.
    - If `hk-transport` is missing: briefly remind the user to install
      `hk-transport` alongside `transitous-router` so they don't miss real-time
      arrival data.
- Add a brief one-line reminder that **alternative routes are available** if
  they want to see other options (e.g. `如需其他備選路線可以話我知。` /
  `Let me know if you'd like to see alternative routes.`).
- Do **not** ask the 3-scenario preference questionnaire during a route query
  (only during installation/update or when explicitly requested).
- Include a brief attribution line:
  `Data: Transitous (https://transitous.org/sources/) & © OpenStreetMap contributors`
- Formatting: write labels as plain text (e.g. 最佳路線： / Best route:) —
  never use markdown bold (`**bold**`); many chat surfaces print asterisks
  literally.

## Politeness & Transitous Usage Policy

- **Non-commercial use only** per [transitous.org/api](https://transitous.org/api/).
- Keep `/plan` usage light (well below **720 requests / 24h**); never scrape,
  loop-poll, or issue redundant `/plan` calls.
- Always send `Accept-Encoding: gzip` and the identifying `User-Agent` with app
  name, version, and contact URL.
- Use only the stable production endpoint (`https://api.transitous.org/api/v5/plan`),
  never staging or internal MOTIS endpoints.
- Respect Nominatim's **1 request / second** limit and reuse cached geocoding
  results.
- Public data only; never bypass rate limits or access controls.

## Self-healing

If `scripts/transitous_router.py` or `scripts/transitous_router.sh` fails because the
Transitous MOTIS 2 API changed or updated its parameters/schema:
1. Use `websearch` / `webfetch` to check the official documentation at
   `https://transitous.org/api/`.
2. Show the user the proposed diff for [`scripts/transitous_router.py`](scripts/transitous_router.py),
   [`scripts/transitous_router.sh`](scripts/transitous_router.sh), and this `SKILL.md`
   and ask for confirmation before modifying and re-running the scripts.
