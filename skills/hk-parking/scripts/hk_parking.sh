#!/usr/bin/env bash
# Fallback Bash CLI for Hong Kong Parking & EV Charging public open-data APIs.
# Prefer scripts/hk_parking.py when python3 is available.

set -euo pipefail

PARKING_BASE="${PARKING_BASE_URL:-https://api.data.gov.hk/v1}"
EKEO_BASE="${EKEO_BASE_URL:-https://sps-opendata.pilotsmartke.gov.hk/rest}"
TD_BASE="${TD_BASE_URL:-https://resource.data.one.gov.hk/td}"
NONMETERED_BASE="${NONMETERED_BASE_URL:-https://data.nmospiot.gov.hk/api/pvds/Download}"
HKSTP_BASE="${HKSTP_BASE_URL:-https://opendata.hkstp.org/carpark/v1}"
WKCDA_BASE="${WKCDA_BASE_URL:-https://openapi.westkowloon.hk}"
GPA_BASE="${GPA_BASE_URL:-https://www.gpa.gov.hk/doc/psi/ds}"
CLP_BASE="${CLP_BASE_URL:-https://api.clp.com.hk/evcharger}"
CSDI_BASE="${CSDI_BASE_URL:-https://portal.csdi.gov.hk/server/rest/services/common/epd_rcd_1631080339740_69941/FeatureServer/0}"

usage() {
  cat <<'EOF' >&2
Usage:
  hk_parking.sh onestop-info <extent> [lang]
  hk_parking.sh onestop-vacancy <extent> [vehicleTypes] [lang]
  hk_parking.sh by-id <carpark_id> [lang]
  hk_parking.sh hkstp [utilization|vacancy|ev-vacancy]
  hk_parking.sh wkcda
  hk_parking.sh gpa [ENG|TC|SC]
  hk_parking.sh ev-epd [limit] [offset]
  hk_parking.sh ev-clp
EOF
  exit 1
}

fetch() {
  curl -sS --max-time 30 -H "Accept: application/json, text/csv, */*" "$1"
}

cmd="${1:-}"
[ -z "$cmd" ] && usage
shift

case "$cmd" in
  onestop-info)
    extent="${1:-}"
    [ -z "$extent" ] && usage
    lang="${2:-en_US}"
    fetch "${PARKING_BASE}/carpark-info-vacancy?data=info&extent=${extent}&lang=${lang}"
    ;;
  onestop-vacancy)
    extent="${1:-}"
    [ -z "$extent" ] && usage
    vtypes="${2:-privateCar}"
    lang="${3:-en_US}"
    fetch "${PARKING_BASE}/carpark-info-vacancy?data=vacancy&vehicleTypes=${vtypes}&extent=${extent}&lang=${lang}"
    ;;
  by-id)
    cid="${1:-}"
    [ -z "$cid" ] && usage
    lang="${2:-en_US}"
    printf '{"info":'
    fetch "${PARKING_BASE}/carpark-info-vacancy?data=info&carparkIds=${cid}&lang=${lang}"
    printf ',"vacancy":'
    fetch "${PARKING_BASE}/carpark-info-vacancy?data=vacancy&carparkIds=${cid}&lang=${lang}"
    printf '}\n'
    ;;
  hkstp)
    mode="${1:-utilization}"
    fetch "${HKSTP_BASE}/${mode}"
    ;;
  wkcda)
    fetch "${WKCDA_BASE}/datagovhk/carpark"
    ;;
  gpa)
    lang="${1:-ENG}"
    fetch "${GPA_BASE}/psi-t-cp_${lang}.json"
    ;;
  ev-epd)
    limit="${1:-100}"
    offset="${2:-0}"
    fetch "${CSDI_BASE}/query?f=json&where=1%3D1&outFields=*&returnGeometry=false&resultRecordCount=${limit}&resultOffset=${offset}"
    ;;
  ev-clp)
    fetch "${CLP_BASE}/list"
    ;;
  *)
    usage
    ;;
esac
