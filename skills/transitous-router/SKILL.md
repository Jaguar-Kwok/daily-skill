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

### Recommended survey layout (Installation / Update only)

Below are recommended examples you can adapt naturally to the user's language
and chat surface (prefer plain text over heavy markdown formatting so it reads
cleanly everywhere):

Chinese (HK) example:

```text
為了之後幫你揀最啱心水嘅路線，請揀以下 3 個情境你最傾向嘅選項（回覆例如：1B 2A 3B）：

情境 1｜中程跨區通勤
A. 0 次轉車｜共 48 分鐘（直達巴士一程過）
B. 1 次轉車｜共 36 分鐘（港鐵轉一次線，平衡之選）
C. 2 次轉車｜共 28 分鐘（港鐵＋巴士＋港鐵，最快）

情境 2｜市區出行（步行 vs 轉車）
A. 0 次轉車｜共 40 分鐘（步行 12 分鐘＋直達鐵路 28 分鐘）
B. 1 次轉車｜共 32 分鐘（步行 5 分鐘＋轉一次車 27 分鐘）
C. 2 次轉車｜共 26 分鐘（步行 2 分鐘＋轉兩次車 24 分鐘）

情境 3｜長途／去機場
A. 0 次轉車｜共 75 分鐘（直達巴士／機場巴，免轉車）
B. 1 次轉車｜共 55 分鐘（港鐵轉機場快線／巴士，慳 20 分鐘）
C. 2 次轉車｜共 45 分鐘（巴士＋港鐵＋快線，最快慳 30 分鐘）

另外，你有冇其他明確要求？（例如：最多行幾多分鐘、偏好或避開某類交通工具、最多轉車次數、需要無障礙／輪椅路線；冇嘅話可以答「無」）
```

English example:

```text
To tailor future route recommendations, pick your preferred option for each of these 3 scenarios (e.g. reply "1B 2A 3B"):

Scenario 1 | Medium commute
A. 0 transfers | 48 mins total (single direct bus)
B. 1 transfer  | 36 mins total (MTR with 1 interchange — balanced)
C. 2 transfers | 28 mins total (MTR + bus + MTR — fastest)

Scenario 2 | City trip (walking vs transfers)
A. 0 transfers | 40 mins total (12m walk + 28m direct train)
B. 1 transfer  | 32 mins total (5m walk + 27m with 1 transfer)
C. 2 transfers | 26 mins total (2m walk + 24m with 2 transfers)

Scenario 3 | Longer suburban / airport trip
A. 0 transfers | 75 mins total (direct bus/coach, no transfers)
B. 1 transfer  | 55 mins total (MTR + express/bus, saves 20m)
C. 2 transfers | 45 mins total (bus + MTR + express rail, saves 30m)

Any other explicit requirements? (e.g. max walking time, preferred or avoided modes, max transfers, wheelchair/step-free access — or reply "none")
```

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

## Optional 1-minute live updates (proactive bots only)

Only when **both** live ETAs are available (`hk-transport` installed, current
Hong Kong trip) **and** your assistant/bot supports sending proactive messages
(e.g. scheduled reminders or push messages):

- After answering the route query, briefly ask if the user wants **per-minute
  live departure updates for the next 10 minutes** (e.g.
  `使唔使接下來 10 分鐘每分鐘幫你更新一次班次？` /
  `Want 1-minute live departure updates for the next 10 minutes?`).
- **If the user accepts:**
  - Refresh only the **first transit leg's live ETA via `hk-transport`** once
    per minute (do **not** re-query Transitous `/plan` on every tick, so
    Transitous usage stays light).
  - **If the bot supports user location:** check whether the user has arrived
    at the boarding stop/station and then left it (boarded) within that
    10-minute window. Once the user leaves the stop/station, **stop the
    updates** automatically (with a short confirmation); otherwise keep
    updating every minute until the 10 minutes finish (or the user cancels).
  - **If the bot does not support location:** keep updating every minute until
    the 10 minutes finish (or the user cancels), then stop automatically.
- If your assistant/bot cannot send proactive messages, omit this offer.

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
  - Route steps (prefer a clean numbered list, e.g. 1. Walk 4m to Admiralty /
    2. MTR TWL Admiralty to Mong Kok 10m / 3. Walk 2m), Transfers, Total
    Duration, and Departure / Estimated Arrival time (local time, e.g. HKT).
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
- If your bot supports proactive messaging (and `hk-transport` is installed for
  a current Hong Kong trip), you may also briefly offer **1-minute live updates
  for the next 10 minutes** (auto-stopping early if location shows the user
  arrived at and left the boarding stop).
- Do **not** ask the 3-scenario preference questionnaire during a route query
  (only during installation/update or when explicitly requested).
- Include a brief attribution line:
  `Data: Transitous (https://transitous.org/sources/) & © OpenStreetMap contributors`
- Formatting recommendation: prefer clean plain-text labels (e.g. 最佳路線： /
  Best route:) and avoid heavy markdown like `**bold**` on chat surfaces that
  render asterisks literally, adapting naturally to the user's chat client.

### Recommended query reply layout

Below are recommended examples showing the intended level of brevity (adapt
freely to the user's language and chat surface while avoiding multi-route walls
of text or extra traffic clutter):

Chinese (HK) example (with `hk-transport` installed):

```text
最佳路線：金鐘往旺角（約 16 分鐘｜0 次轉車）
1. 步行 4 分鐘至金鐘站
2. 搭港鐵荃灣線（往荃灣，金鐘至旺角，約 10 分鐘）
3. 步行 2 分鐘至目的地
預計時間：15:18 出發，約 15:34 到達（已按實時班次更新）

首程下 3 班車（港鐵荃灣線・金鐘站往荃灣）：
1. 15:22（約 4 分鐘）— 預計 15:34 到達
2. 15:25（約 7 分鐘）— 預計 15:37 到達
3. 15:28（約 10 分鐘）— 預計 15:40 到達

如需其他備選路線可以話我知。
Data: Transitous (https://transitous.org/sources/) & © OpenStreetMap contributors
```

English example (with `hk-transport` installed):

```text
Best route: Admiralty to Mong Kok (~16 mins | 0 transfers)
1. Walk 4m to Admiralty Station
2. Take MTR Tsuen Wan Line (towards Tsuen Wan, Admiralty to Mong Kok, ~10m)
3. Walk 2m to destination
Timing: Depart 15:18, arrive ~15:34 HKT (updated with live ETA)

Next 3 departures for first leg (MTR Tsuen Wan Line, Admiralty towards Tsuen Wan):
1. 15:22 (in 4m) — Est. arrival 15:34
2. 15:25 (in 7m) — Est. arrival 15:37
3. 15:28 (in 10m) — Est. arrival 15:40

Let me know if you'd like to see alternative routes.
Data: Transitous (https://transitous.org/sources/) & © OpenStreetMap contributors
```

If `hk-transport` is NOT installed, you can replace the "Next 3 departures"
block with a brief reminder such as:

- ZH: `提示：未安裝 hk-transport skill，現時僅顯示時間表估算，會缺少實時班次及到站時間（安裝：npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y）。`
- EN: `Note: hk-transport is not installed, so times are schedule estimates without live departures/ETAs (install: npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y).`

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
