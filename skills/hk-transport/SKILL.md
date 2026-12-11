---
name: hk-transport
description: >-
  Fetch live Hong Kong public transport arrivals and route/stop information for
  MTR heavy rail, MTR Light Rail, MTR Bus, Kowloon Motor Bus (KMB/LWB),
  Citybus (CTB), and New Lantao Bus (NLB) directly from Hong Kong's official
  public open-data APIs (rt.data.gov.hk and data.etabus.gov.hk), using a
  multi-layer fallback ladder (direct GET/POST -> throwaway script -> curl+jq ->
  webfetch/websearch) with no MCP server required. Use this skill whenever the
  user asks about next bus or train times in Hong Kong, MTR/Light Rail/KMB/
  Citybus/NLB/MTR Bus ETAs, bus stops along a route, or station/route lookups —
  or in Chinese, "下班車", "地鐵幾點到", "港鐵班次", "輕鐵幾時到", "九巴到站時間",
  "城巴幾時到", "嶼巴", "港鐵巴士", "巴士幾耐到", "邊個站落車" — even casually.
  Generated from Jaguar-Kwok/cloudflare-worker-mcp.
---

# Hong Kong Public Transport Arrivals

Generated from `Jaguar-Kwok/cloudflare-worker-mcp` (`src/server.ts`, TypeScript
`@modelcontextprotocol/server` v2.1.0 on Cloudflare Workers) on 2026-12-10.
Original MCP tools converted: `bus_arrivals`, `bus_route_eta`,
`bus_route_stops`, `bus_route_info`, `find_route`, `train_arrivals`,
`light_rail_arrivals`, `find_station`. (`whoami` was Cloudflare Access OAuth
session metadata and is intentionally omitted.) All work is done directly by
you, the agent, through the recipes below — no MCP server required.

**Upstream:**

- `https://rt.data.gov.hk` — Citybus / NLB batch ETA API, Citybus 2019 metadata
  API, MTR Next Train API, Light Rail Next Train API, and MTR Bus POST API.
- `https://data.etabus.gov.hk` — KMB / Long Win Bus real-time ETA & route API.
All six upstream APIs are official Hong Kong public open data and require no
API key or login.

**Verified reachable:** 2026-12-10, single `curl -sI` probes on
`https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line=ISL&sta=ADM` and
`https://data.etabus.gov.hk/v1/transport/kmb/stop-eta/A3ADFCDF8487ADB9` both
returned HTTP 200 (`application/json; charset=utf-8`).

**Static catalogues:** No MTR, Light Rail, or MTR Bus API resolves station or
route names to codes. Read [`references/catalogues.md`](references/catalogues.md)
for the complete MTR line/station code tables, Light Rail numeric station IDs
(EN + 中文), and MTR Bus route codes.

## Quick reference

**Preferred approach (L0 → L1):**

- **L0 (preferred):** Run the bundled stdlib-only Python script
  [`scripts/hk_transport.py`](scripts/hk_transport.py) whenever `python3` is
  available — it implements all 6 APIs (including MTR Bus POST, KMB ETA
  deduplication, MTR HTTP-200 error checking, Light Rail `special` route handling,
  24h `/tmp` caching for static route/stop lists, and ≥1s per-host pacing) with
  zero external dependencies:

```bash
python3 scripts/hk_transport.py mtr ISL ADM
python3 scripts/hk_transport.py lrt 295
python3 scripts/hk_transport.py mtr-bus K12 --lang zh
python3 scripts/hk_transport.py bus-eta ctb 002153 --route 969 --lang zh-hant
python3 scripts/hk_transport.py route-stops ctb 969 --direction outbound
python3 scripts/hk_transport.py find-route kmb "Mong Kok"
```

- **L1 (Bash fallback):** If `python3` is unavailable, run
  [`scripts/hk_transport.sh`](scripts/hk_transport.sh) (`curl`-only):

```bash
bash scripts/hk_transport.sh mtr ISL ADM
bash scripts/hk_transport.sh bus-eta ctb 002153 zh-hant
```

Fall back to the raw HTTP recipes below only if neither script can run.

| Network / Capability (was MCP tool) | Upstream host | Auth | Preferred layer | Fallback order |
|---|---|---|---|---|
| `ctb` / `nlb` stop arrivals (`bus_arrivals`) | `rt.data.gov.hk` (batch GET) | None | L0 (direct GET) | L1 → L2 → L4 → L5 |
| `ctb` routes & stops (`bus_route_stops`, `bus_route_info`, `find_route`) | `rt.data.gov.hk` (2019 GET) | None | L0 (direct GET) | L1 → L2 → L4 → L5 |
| `kmb` stops, routes & ETAs (`bus_arrivals`, `bus_route_eta`, `bus_route_stops`, `bus_route_info`, `find_route`) | `data.etabus.gov.hk` (GET) | None | L0 (direct GET) | L1 → L2 → L4 → L5 |
| `mtr-bus` route ETA (`bus_route_eta`, `bus_arrivals`) | `rt.data.gov.hk` (POST JSON) | None | L0 (direct POST) | L1 → L2 → L4 → L5 |
| `mtr` heavy rail (`train_arrivals`, `find_station`) | `rt.data.gov.hk` (GET) | None | L0 (direct GET) | L1 → L2 → L4 → L5 |
| `lrt` Light Rail (`light_rail_arrivals`, `find_station`) | `rt.data.gov.hk` (GET) | None | L0 (direct GET) | L1 → L2 → L4 → L5 |

## Data conventions & upstream quirks (important!)

Every item below reflects live API behaviour (not just the PDF specs):

- **Operators are not interchangeable** — each uses its own stop ID format:
  - `ctb`: 6 digits, e.g. `001145`
  - `nlb`: short numeric, e.g. `1` (**no** route-to-stop or route-info API)
  - `kmb`: 16-char uppercase hex-like code, e.g. `A3ADFCDF8487ADB9`
  - `mtr-bus`: `busStopId` like `K12-D010` (discovered via `bus_route_eta`)
- **Batch API version split:** `stop-route` uses `/v1.1/transport/batch/stop-route/...`
  while `stop-eta` uses `/v1/transport/batch/stop-eta/...`. Do NOT normalise them.
- **NWFB is empty upstream:** `NWFB` is no longer served; use `CTB` (or `NLB` on
  the batch API).
- **KMB duplicate ETAs:** KMB repeats the same bus across every `service_type`
  sharing a stop. Always deduplicate on `(route, dir, String(seq), eta_seq, eta)`.
- **KMB `service_type`:** required path segment, not a fixed enum (live values
  include `1`–`7`, `9`). Default to `1` unless the user specifies another.
- **KMB `seq` type:** string in `route-stop`, integer in `eta` — sort numerically,
  never lexicographically.
- **Null/empty `eta`:** means "no ETA published" (check `rmk` / `rmk_en` / `rmk_tc`
  for the reason, e.g. Sunday-only service), NOT "no bus exists".
- **Unknown route/stop returns HTTP 200 with empty `data`:** never a 404. Explain
  both possibilities ("does not exist" or "not currently running").
- **Citybus 2019 quirks:** `"generated_timestamp "` has a trailing space, and
  stop `lat`/`long` arrive as strings. Full CTB route list is ~400 routes (~110 KB)
  and can take ~14s upstream — cache it in `/tmp/` for the session.
- **MTR heavy rail quirks:**
  - Always returns HTTP 200 even on failure! Check `error.errorMsg` (`NT-204` =
    invalid `line`-`sta` pair) and `status == 0` (service alert with `message`
    and optional `url`).
  - Arrival/departure flag is `timeType` live (`timetype` in spec) — accept both.
  - `lang=TC` still returns English station codes (`dest`), never Chinese names;
    translate codes using [`references/catalogues.md`](references/catalogues.md).
  - `plat` is sent as a string and may be `"1/3"`. `ttnt` is minutes until arrival.
  - East Rail Line (`EAL`) `route: "RAC"` means the train serves Racecourse.
- **Light Rail quirks:**
  - Always pass `with_special=1` (omitting it silently drops special routes).
  - No clock times — only relative text (`time_en` like `"12 mins"` or `"Arriving"`,
    `time_ch` like `"12 分鐘"` or `"即將抵達"`). Never invent absolute clock times.
  - When `special === 1`, display `additionalInfo1` as the route number, NOT `route_no`.
- **MTR Bus quirks:**
  - Single **POST** JSON endpoint (`{"language": "en"|"zh", "routeName": "K12"}`).
  - `status` is inverted (`"0"` on success). Check `Number(caseNumber) === 1 || busStop.length === 0`
    for unknown / not-running routes. Documented `400` response is HTML, not JSON.
  - Direction is encoded in `lineRef` (e.g. `K12_TPMS` → destination initials `TPMS`;
    circular routes end in `_CIR`). Do not guess expansions of initials.
  - `arrivalTimeInSecond === "108000"` with empty `arrivalTimeText` marks the first
    stop of a non-circular route (use `departureTimeText` instead).
  - `isScheduled === "1"` = timetable-derived; `"0"` = live GPS.
- **No fares:** none of these six APIs expose fare data.

---

## Recipes

All GET endpoints use `Accept: application/json` and a 15–30s timeout.

### 1. MTR heavy rail arrivals (`train_arrivals`)

**Inputs:** `line` (10-line code, e.g. `ISL`, `TWL`, `KTL`, `TKL`, `EAL`, `TML`,
`TCL`, `AEL`, `SIL`, `DRL`) and `sta` (3-letter station code, e.g. `ADM`, `CEN`,
`MOK`). Look up codes in [`references/catalogues.md`](references/catalogues.md)
first — never guess. Optional `destination` filter (match against `dest` code or
station name after fetching).

**Recipe (preferred, L0):**

```
GET https://rt.data.gov.hk/v1/transport/mtr/getSchedule.php?line={LINE}&sta={STA}&lang=en
Headers: Accept: application/json
```

**Parsing:**

1. Check `error.errorMsg` (`NT-204` = station not on that line) and `Number(status) === 0` (service alert).
2. Read `data["{LINE}-{STA}"]` → `UP` and `DOWN` arrays (either may be absent).
3. For each train: `dest` (resolve via catalogue), `plat`, `time` (`yyyy-MM-dd HH:mm:ss`), `ttnt` (mins), `timeType ?? timetype` (`A`/`D` on EAL), `route` (`RAC` on EAL). Note `isdelay: "Y"` if delayed.

### 2. MTR Light Rail arrivals (`light_rail_arrivals`)

**Inputs:** `station_id` (numeric ID from [`references/catalogues.md`](references/catalogues.md),
e.g. `295` Tuen Mun, `600` Yuen Long, `430` Tin Shui Wai).

**Recipe (preferred, L0):**

```
GET https://rt.data.gov.hk/v1/transport/mtr/lrt/getSchedule?station_id={station_id}&with_special=1
Headers: Accept: application/json
```

**Parsing:**

1. Check `Number(status) === 0` for error.
2. Iterate `platform_list[]` (`platform_id`, `route_list[]`):
   - Route number: `special === 1 && additionalInfo1` → `additionalInfo1`, else `route_no`.
   - Destination: `dest_en` / `dest_ch`; ETA text: `time_en` / `time_ch`; `train_length` (cars); `arrival_departure` (`A`/`D`).

### 3. Bus arrivals at a stop (`bus_arrivals`)

- **Citybus (`CTB`) or New Lantao Bus (`NLB`) — all routes at one stop:**

  ```
  GET https://rt.data.gov.hk/v1/transport/batch/stop-eta/{CTB|NLB}/{stopId}?lang={en|zh-hant|zh-hans}
  ```

  (To list routes serving the stop without ETAs: `GET https://rt.data.gov.hk/v1.1/transport/batch/stop-route/{CTB|NLB}/{stopId}?lang={lang}`.)
  Fields: `route`, `dir` (`I`/`O`), `dest`, `eta_seq`, `eta`, `rmk`, `departed`, `noGPS`, `wheelChair`.

- **KMB / Long Win Bus — all routes at one stop:**

  ```
  GET https://data.etabus.gov.hk/v1/transport/kmb/stop-eta/{stopId}
  ```

  (Or one route at one stop: `GET https://data.etabus.gov.hk/v1/transport/kmb/eta/{stopId}/{route}/{service_type}`.)
  Always deduplicate on `(route, dir, String(seq), eta_seq, eta)`. Fields: `route`, `dir`, `service_type`, `seq`, `dest_en`/`dest_tc`, `eta_seq`, `eta`, `rmk_en`/`rmk_tc`.

### 4. Whole-route bus ETAs (`bus_route_eta`)

- **KMB (all stops along a route in one call):**

  ```
  GET https://data.etabus.gov.hk/v1/transport/kmb/route-eta/{route}/{service_type}
  ```

  (Default `service_type = 1`; deduplicate ETAs; join `seq` with `route-stop` if stop names are needed.)

- **MTR Bus (POST JSON — all stops along a route in one call):**

  ```
  POST https://rt.data.gov.hk/v1/transport/mtr/bus/getSchedule
  Headers: Content-Type: application/json, Accept: application/json
  Body: {"language": "en", "routeName": "{route}"}
  ```

  (`language`: `"en"` or `"zh"`; valid route names in [`references/catalogues.md`](references/catalogues.md).)
  Group `busStop[]` by `bus[0].lineRef` (split on `_` for destination initials; `CIR` = circular). Check `isSuspended === "1"`, `arrivalTimeInSecond === "108000"` (first stop → use `departureTimeText`), and `isScheduled === "1"` (scheduled vs GPS).

### 5. Find routes & resolve stops (`find_route`, `bus_route_info`, `bus_route_stops`)

- **KMB:**
  - All routes (cache in `/tmp/`): `GET https://data.etabus.gov.hk/v1/transport/kmb/route/`
  - One route: `GET https://data.etabus.gov.hk/v1/transport/kmb/route/{route}/{inbound|outbound}/{service_type}`
  - Stops on a route: `GET https://data.etabus.gov.hk/v1/transport/kmb/route-stop/{route}/{inbound|outbound}/{service_type}`
  - All stops (cache in `/tmp/`): `GET https://data.etabus.gov.hk/v1/transport/kmb/stop`
  - One stop: `GET https://data.etabus.gov.hk/v1/transport/kmb/stop/{stopId}`
- **Citybus (`CTB` only — 2019 metadata API):**
  - All routes (~14s, cache in `/tmp/`): `GET https://rt.data.gov.hk/v1/transport/citybus-nwfb/route/CTB`
  - One route: `GET https://rt.data.gov.hk/v1/transport/citybus-nwfb/route/CTB/{route}`
  - Stops on a route: `GET https://rt.data.gov.hk/v1/transport/citybus-nwfb/route-stop/CTB/{route}/{inbound|outbound}`
  - One stop: `GET https://rt.data.gov.hk/v1/transport/citybus-nwfb/stop/{stopId}`
- **NLB:** has no route-list or route-to-stop endpoint; ask the user for the numeric stop ID if unknown.
- **MTR Bus:** use [`references/catalogues.md`](references/catalogues.md) for route discovery, then POST `getSchedule`.

---

## Return format

- Reply in human-readable prose and a compact markdown table, not raw JSON (output raw JSON only when explicitly asked).
- Group arrivals by direction / platform / route, soonest first. Show relative minutes (or exact clock time for MTR/KMB/CTB) and surface remarks (`rmk`, `isdelay`, `isScheduled`, `RAC`, suspended stops).
- Cap long stop lists or arrival tables at ~10–15 rows and offer the rest.
- Formatting: write labels as plain text (e.g. 下班車： / Next train:) — never use markdown bold (`**bold**`); many chat surfaces print the asterisks literally.
- Surface upstream errors and empty-body ambiguity transparently.

## Ladder rules

Try the preferred layer first; escalate only on a matching failure class; first success wins. Mention which layer served the data only when a fallback rescued the request or the user asks.

- **L0 (direct request):** exact GET/POST recipes above.
- **L1 (throwaway script):** stdlib Python only (`urllib.request`, `json`, `time`) — no `pip` installs. Cache static route/stop lists in `/tmp/hk_transport_*.json` (24h); never cache ETAs longer than 10–30s. Retry up to 3× with backoff (2s/4s/8s) on 429/5xx only.
- **L2 (`curl` + `jq`):** single GET/POST calls (`curl -sS --max-time 20` or `-X POST -H "Content-Type: application/json" -d '...'`); fallback `python3 -m json.tool`.
- **L4 (provider tools):** `webfetch` for plain GET endpoints (note: `webfetch` cannot POST to MTR Bus); `websearch` if an endpoint 404s or moves.
- **L5 (degradation):** return a cached earlier result (stating its age) or a precise failure report.

Escalation triggers:

- **403/418** → adjust UA/headers once, then L4 `webfetch`.
- **429** → honor `Retry-After` or back off once; still limited → cache + L4.
- **404 / DNS / connection refused** → L4 `websearch` for the relocated endpoint; if none → L5.
- **401** → all these APIs are public, so 401 means the endpoint changed → L4 `websearch`, never ask for a key.
- **301/302 → login page** → stop and say so; never bypass a login wall.
- **HTML where JSON expected** → e.g. MTR Bus 400 returns HTML; check `routeName`/`language` once, then L4.
- One diagnosis before one retry: inspect actual status/headers before changing anything.

## Politeness

- Cache static datasets (KMB `/route/`, KMB `/stop`, CTB `/route/CTB`) in `/tmp/` for the whole session — never re-download them per question.
- Leave at least 1–2 seconds between sequential calls to the same host; never fan-out over every stop on a route (for KMB/MTR Bus use the single-call route-ETA endpoint instead).
- If the user asks for live monitoring, re-check at most once every 30–60 seconds.
- Public data only; never bypass access controls.

## Self-healing

If `scripts/hk_transport.py` or `scripts/hk_transport.sh` fails because an
upstream API changed, moved, or drifted from its specification (e.g. HTTP 404,
401, changed JSON keys, or new error shapes):

1. Use `websearch` / `webfetch` to fetch the latest official API specification /
   data dictionary from data.gov.hk or the operator's portal.
2. Update **all three** — [`scripts/hk_transport.py`](scripts/hk_transport.py),
   [`scripts/hk_transport.sh`](scripts/hk_transport.sh), and this `SKILL.md`
   (plus `references/catalogues.md` if station/route codes changed) —
   immediately, noting what changed and when.
3. Re-run `scripts/hk_transport.py` (and `scripts/hk_transport.sh`) to verify
   the fix before replying.
