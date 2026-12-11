---
name: hk-parking
description: Fetch real-time Hong Kong car park vacancies, car park details (fees, height limits, hours, facilities), on-street metered and sensor-equipped parking availability, and public EV charger locations/availability directly from Hong Kong's official public open-data APIs (DPO One-Stop, EKEO Kowloon East, Transport Department, HKSTP, West Kowloon Cultural District, GPA, CLP, EPD/CSDI), using a multi-layer fallback ladder (direct GET → throwaway Python script → curl+jq → webfetch/websearch) with no MCP server required. Use this skill whenever the user asks about parking in Hong Kong, available spaces near a location, car park fees/height limits, metered street parking, Science Park / West Kowloon / Kowloon East parking, or EV charging stations — or in Chinese, "泊車", "停車場", "邊度有位泊", "停車場空位", "時租", "高度限制", "咪錶位", "電動車充電", "叉電位", "科學園泊車", "西九泊車" — even casually. Generated from Jaguar-Kwok/hk-parking-mcp.
---

# Hong Kong Parking & EV Charging

Generated from `hk-parking-mcp` (`src/hk_parking_mcp/server.py`, Python MCP SDK v2).
All fetching is done directly by you, the agent, through the public Hong Kong
open-data recipes below — no MCP server or API keys required.

**Upstream data:** All 9 datasets below are Hong Kong public open data
(data.gov.hk / CSDI / public operator feeds) and require no credentials by
default. The deprecated "Parking Vacancy Data (City Dashboard Version)" dataset
is intentionally excluded.

## Quick reference — bundled scripts & data sources

**Preferred approach (L0 → L1):**

- **L0 (preferred):** Run the bundled stdlib-only Python script
  [`scripts/hk_parking.py`](scripts/hk_parking.py) whenever `python3` is available
  — it handles bounding-box/Haversine filtering, `-1` no-data normalisation, TD
  vehicle codes & `_D` accessible separation, CSV preamble skipping, `/tmp`
  caching, and polite pacing with zero external dependencies:

```bash
python3 scripts/hk_parking.py find-available --lat 22.3193 --lon 114.1694 --radius 1.5 --lang zh_TW
python3 scripts/hk_parking.py metered --lat 22.2785 --lon 114.2735 --radius 1.5
python3 scripts/hk_parking.py hkstp --mode utilization
python3 scripts/hk_parking.py wkcda
python3 scripts/hk_parking.py ev-epd --district "Sha Tin"
```

When searching for parking near a location, check **both** `find-available`
(multi-storey / off-street car parks) **and** `metered --lat ... --lon ...`
(on-street metered spaces with live occupancy, especially important in
industrial estates and street-parking areas where One-Stop has few car parks).

- **L1 (Bash fallback):** If `python3` is unavailable, run
  [`scripts/hk_parking.sh`](scripts/hk_parking.sh) (`curl`-only):

```bash
bash scripts/hk_parking.sh hkstp utilization
bash scripts/hk_parking.sh onestop-vacancy "114.15,22.30,114.19,22.34" privateCar zh_TW
```

Fall back to the raw HTTP recipes below only if neither script can run.

| Source | Best for | Base URL | Auth |
|---|---|---|---|
| **DPO One-Stop** (primary) | Territory-wide car park info & live vacancy with bounding-box (`extent`) & vehicle filters | `https://api.data.gov.hk/v1` | None |
| **EKEO** | Kowloon East car parks (info & live vacancy, `extent` supported) | `https://sps-opendata.pilotsmartke.gov.hk/rest` | None (optional `X-API-Key` if ever required) |
| **Transport Dept (TD)** | TD car parks (all or by ID), plus metered on-street parking CSVs | `https://resource.data.one.gov.hk/td` | None |
| **Non-metered Sensors** | Non-metered on-street sensor-equipped spaces & occupancy (CSV) | `https://data.nmospiot.gov.hk/api/pvds/Download` | None |
| **HKSTP** | Hong Kong Science Park car park & EV vacancy (no coordinates) | `https://opendata.hkstp.org/carpark/v1` | None |
| **WKCDA** | West Kowloon Cultural District car parks & live vacancies | `https://openapi.westkowloon.hk` | None |
| **GPA** | Static inventory of government car parks open to the public | `https://www.gpa.gov.hk/doc/psi/ds` | None |
| **CLP** | CLP public EV charging stations & availability (may 403 from some networks) | `https://api.clp.com.hk/evcharger` | None |
| **EPD (CSDI ArcGIS)** | Territory-wide EPD public EV chargers (filterable by English district) | `https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0` | None |

Start with **DPO One-Stop** (`extent` bounding box) for general "parking near X" queries — it is fast, supports spatial filtering, and covers most of Hong Kong. Only fetch the heavier full-territory TD JSONs or CSVs when the user specifically asks for TD / metered / on-street data or wants cross-source verification.

## Data conventions (important!)

- **Negative vacancy (`-1`)** means the operator did not provide data — treat as `no_data` / `null`, NEVER as available or full.
- **Vacancy types:** `A` = exact count, `B` = binary (`0` = full, `1` = available), `C` = car park closed.
- **TD & WKCDA vehicle codes:**
  `P` → `privateCar`, `M` → `motorCycle`, `L` → `LGV`, `H` → `HGV`, `C` → `coach`, `T` → `CV`, `B` → `lightBus`.
  A `_D` suffix (e.g. `P_D`) denotes **accessible (disabled) spaces** — keep them separate (`vacancyDIS`) and never add them to ordinary vacancy counts.
- **One-Stop vehicleTypes values:** `privateCar`, `LGV`, `HGV`, `CV`, `coach`, `motorCycle`.
- **EKEO vehicleTypes values:** `privateCar`, `LGV`, `HGV`, `coach`, `motorCycle` (no `CV`); `carparkTypes`: `multi-storey`, `off-street`, `metered`.
- **Bounding box (`extent`):** `leftLon,bottomLat,rightLon,topLat`. For a centre `(lat, lon)` and `radius_km`:
  - `delta_lat = radius_km / 111.32`
  - `delta_lon = radius_km / (111.32 * max(0.01, cos(radians(lat))))`
  - `extent = f"{lon - delta_lon:.6f},{lat - delta_lat:.6f},{lon + delta_lon:.6f},{lat + delta_lat:.6f}"`
  Then filter exact distances using Haversine (`R = 6371.0088 km`).
- **CSV preamble:** TD and non-metered sensor CSVs start with a generation-date line (and sometimes blank lines) before the header row. Locate the first line containing any of `ParkingSpaceId`, `FeatureID`, `OccupancyStatus`, `ParkingMeterStatus` (or first line with `>= 2` commas) before parsing.
- **JSON decoding:** Decode with `utf-8-sig` (BOM-safe) and `strict=False` (GPA JSON occasionally contains raw control characters).
- **ID namespaces are independent** across One-Stop, TD, and EKEO (`id="1"` can be different car parks). Only cross-link when an explicit `td_eParking_id` matches a TD `park_id` (e.g. WKCDA).

---

## Recipes by task

All endpoints use plain `GET` with `Accept: application/json, text/csv, */*` and a 30s timeout.

### 1. Find available parking near a location (recommended primary workflow)

1. Geocode the user's location to WGS84 `(latitude, longitude)` (ask only if ambiguous). Default radius: `2.0 km`, default vehicle type: `privateCar`.
2. Compute `extent = leftLon,bottomLat,rightLon,topLat`.
3. Fetch DPO One-Stop info + vacancy (add `lang=zh_TW` for Traditional Chinese, `zh_CN` for Simplified Chinese, or `en_US` for English):

   ```
   GET https://api.data.gov.hk/v1/carpark-info-vacancy?data=info&extent={extent}&lang={lang}
   GET https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy&vehicleTypes=privateCar&extent={extent}&lang={lang}
   ```

4. Optionally enrich with regional/cross-source feeds if relevant to the area:
   - **Kowloon East (EKEO):**

     ```
     GET https://sps-opendata.pilotsmartke.gov.hk/rest/getCarparkInfos?vehicleTypes=privateCar&extent={extent}
     GET https://sps-opendata.pilotsmartke.gov.hk/rest/getCarparkVacancies?vehicleTypes=privateCar&extent={extent}&lang=en_US
     ```

     Note: EKEO `coordinates` is `[longitude, latitude]`.
   - **West Kowloon (WKCDA):**

     ```
     GET https://openapi.westkowloon.hk/datagovhk/carpark
     ```

   - **Science Park (HKSTP — no coordinates, fetch directly when user asks about Science Park / Pak Shek Kok):**

     ```
     GET https://opendata.hkstp.org/carpark/v1/utilization
     ```

     (Or `/vacancy` for non-EV only, `/ev-vacancy` for EV only.)
   - **Transport Department (all parks — large payload, only fetch if needed):**

     ```
     GET https://resource.data.one.gov.hk/td/carpark/basic_info_all.json
     GET https://resource.data.one.gov.hk/td/carpark/vacancy_all.json
     ```

5. Join info and vacancy by `park_Id` (One-Stop) / `_id` (EKEO) / `park_id` (TD), skip `CLOSED` parks and negative (`-1`) vacancies, filter by Haversine distance `<= radius_km` (and `vacancyEV > 0` / `vacancyDIS > 0` if requested), and sort by availability (descending) or distance (ascending) according to what the user asked.

### 2. Look up one car park by ID

- **One-Stop:**

  ```
  GET https://api.data.gov.hk/v1/carpark-info-vacancy?data=info&carparkIds={id}&lang={lang}
  GET https://api.data.gov.hk/v1/carpark-info-vacancy?data=vacancy&carparkIds={id}&lang={lang}
  ```

- **EKEO:**

  ```
  GET https://sps-opendata.pilotsmartke.gov.hk/rest/getCarparkInfo?carparkId={id}&lang={lang}
  GET https://sps-opendata.pilotsmartke.gov.hk/rest/getCarparkVacancy?carparkId={id}&lang={lang}
  ```

- **TD (e.g. `tdcp2`):**

  ```
  GET https://resource.data.one.gov.hk/td/carpark/basic_info_{id}.json
  GET https://resource.data.one.gov.hk/td/carpark/vacancy_{id}.json
  ```

### 3. On-street metered & sensor-equipped parking (CSV)

- **Metered spaces (locations):**

  ```
  GET https://resource.data.one.gov.hk/td/psiparkingspaces/spaceinfo/parkingspaces.csv
  ```

- **Metered occupancy (live):**

  ```
  GET https://resource.data.one.gov.hk/td/psiparkingspaces/occupancystatus/occupancystatus.csv
  ```

- **Non-metered sensor spaces (locations):**

  ```
  GET https://data.nmospiot.gov.hk/api/pvds/Download/parkingspace
  ```

- **Non-metered sensor occupancy (live):**

  ```
  GET https://data.nmospiot.gov.hk/api/pvds/Download/occupancystatus
  ```

These CSVs are large — download to `/tmp/` once per session and filter in Python by coordinates/street name rather than printing raw rows.

### 4. Government car park static inventory (GPA)

```
GET https://www.gpa.gov.hk/doc/psi/ds/psi-t-cp_{ENG|TC|SC}.json
```

Static inventory only (no live vacancy). Parse with `json.loads(..., strict=False)`.

### 5. Public EV chargers (EPD via CSDI & CLP)

- **EPD via CSDI ArcGIS REST (recommended, filterable by English district):**

  ```
  GET https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0/query?f=json&where=1%3D1&outFields=*&returnGeometry=false&resultRecordCount=100&resultOffset=0
  ```

  - District filter: set `where=NAME_OF_DISTRICT_COUNCIL_DISTRICT_EN LIKE '%{district}%'` (replace `&` with ` and `, e.g. `Central and Western`; keep letters and spaces only).
  - Set `f=geojson&returnGeometry=true` if coordinates/geometry are needed.
  - If `exceededTransferLimit: true`, page with `resultOffset`.
- **CLP public EV chargers (live availability):**

  ```
  GET https://api.clp.com.hk/evcharger/list
  ```

  Note: CLP's endpoint sometimes returns `HTTP 403` from certain networks. If it fails with 403, surface that clearly and fall back to EPD/CSDI or One-Stop `vacancyEV` counts.

---

## Return format

- Reply in human-readable prose and a compact markdown table, not raw JSON (output raw JSON only when the user explicitly asks for JSON/machine-readable data).
- Include: a short one-line summary (area searched, how many car parks with live vacancies found), then a table of the best 5–15 matches showing: Car Park Name, Distance (km), Available Spaces (and EV / Accessible counts if relevant), Height Limit (if available), and Last Updated time.
- If a source fails (e.g. CLP 403 or a pilot domain timeout), mention it transparently rather than pretending there are no spaces.
- Formatting: write labels as plain text (e.g. 最近有位： / Nearest available:) — never use markdown bold (`**bold**`); many chat surfaces print the asterisks literally.

## Ladder rules

Try the preferred layer first; escalate only on a matching failure class; first success wins. Track internally which layer served the data and mention it only when a fallback rescued the request or the user asks.

- **L0 (direct GET):** the exact recipes above.
- **L1 (throwaway script):** stdlib Python only (`urllib.request`, `json`, `csv`, `math`, `time`) — no pip installs. Save fetched feeds to `/tmp/hk_parking_*.json` or `.csv` to reuse within the session; retry up to 3× with backoff (2s/4s/8s) on 429/5xx only.
- **L2 (`curl` + `jq`):** single GETs and quick filtering; cache raw output in `/tmp/`.
- **L4 (provider tools):** `webfetch` for plain GET endpoints; `websearch` if a pilot domain (`pilotsmartke.gov.hk`, `nmospiot.gov.hk`) or CSDI layer URL moves.
- **L5 (degradation):** return a cached earlier result (stating its age) or a precise failure report naming which sources failed and why.

## Politeness

- Cache downloaded JSON/CSV payloads in `/tmp/` for at least 30–60 seconds within a session; never re-download multi-MB TD/CSV feeds repeatedly.
- Prefer spatially filtered One-Stop (`extent=...`) over full-territory downloads whenever possible.
- Leave at least 1–2 seconds between sequential calls to the same host; never poll in tight loops (if monitoring, re-check at most once every 30–60 seconds).
- Public data only; never bypass access controls.

## Self-healing

If `scripts/hk_parking.py` or `scripts/hk_parking.sh` fails because an upstream
URL, pilot domain (`pilotsmartke.gov.hk`, `nmospiot.gov.hk`), CSDI layer ID,
query parameter, or JSON/CSV schema changed:

1. Use `websearch` / `webfetch` to fetch the latest API documentation from the
   official source (data.gov.hk / CSDI / operator portal).
2. Update **all three** — [`scripts/hk_parking.py`](scripts/hk_parking.py),
   [`scripts/hk_parking.sh`](scripts/hk_parking.sh), and this `SKILL.md` —
   immediately, noting what changed and when.
3. Re-run `scripts/hk_parking.py` (and `scripts/hk_parking.sh`) to verify the
   fix before replying.
