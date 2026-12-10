#!/usr/bin/env bash
# Fallback Bash CLI for Hong Kong Public Transport Arrivals open-data APIs.
# Prefer scripts/hk_transport.py when python3 is available.

set -euo pipefail

RT_BASE="https://rt.data.gov.hk"
CTB_2019_BASE="${RT_BASE}/v1/transport/citybus-nwfb"
KMB_BASE="https://data.etabus.gov.hk/v1/transport/kmb"

usage() {
  cat <<'EOF' >&2
Usage:
  hk_transport.sh mtr <LINE> <STA>
  hk_transport.sh lrt <station_id>
  hk_transport.sh mtr-bus <route> [en|zh]
  hk_transport.sh bus-eta <ctb|nlb|kmb> <stop_id> [lang]
  hk_transport.sh kmb-route-eta <route> [service_type]
  hk_transport.sh route-stops <ctb|kmb> <route> [outbound|inbound] [service_type]
  hk_transport.sh stop-info <ctb|kmb> <stop_id>
EOF
  exit 1
}

fetch() {
  curl -sS --max-time 25 -H "Accept: application/json" "$1"
}

cmd="${1:-}"
[ -z "$cmd" ] && usage
shift

case "$cmd" in
  mtr)
    line="${1:-}"; sta="${2:-}"
    [ -z "$line" ] || [ -z "$sta" ] && usage
    fetch "${RT_BASE}/v1/transport/mtr/getSchedule.php?line=${line^^}&sta=${sta^^}&lang=en"
    ;;
  lrt)
    sid="${1:-}"
    [ -z "$sid" ] && usage
    fetch "${RT_BASE}/v1/transport/mtr/lrt/getSchedule?station_id=${sid}&with_special=1"
    ;;
  mtr-bus)
    route="${1:-}"
    [ -z "$route" ] && usage
    lang="${2:-en}"
    curl -sS --max-time 25 -X POST \
      -H "Content-Type: application/json" \
      -H "Accept: application/json" \
      -d "{\"language\":\"${lang}\",\"routeName\":\"${route^^}\"}" \
      "${RT_BASE}/v1/transport/mtr/bus/getSchedule"
    ;;
  bus-eta)
    net="${1:-}"; sid="${2:-}"; lang="${3:-zh-hant}"
    [ -z "$net" ] || [ -z "$sid" ] && usage
    case "${net,,}" in
      ctb|nlb) fetch "${RT_BASE}/v1/transport/batch/stop-eta/${net^^}/${sid}?lang=${lang}" ;;
      kmb) fetch "${KMB_BASE}/stop-eta/${sid}" ;;
      *) usage ;;
    esac
    ;;
  kmb-route-eta)
    route="${1:-}"; stype="${2:-1}"
    [ -z "$route" ] && usage
    fetch "${KMB_BASE}/route-eta/${route^^}/${stype}"
    ;;
  route-stops)
    net="${1:-}"; route="${2:-}"; dir="${3:-outbound}"; stype="${4:-1}"
    [ -z "$net" ] || [ -z "$route" ] && usage
    case "${net,,}" in
      ctb) fetch "${CTB_2019_BASE}/route-stop/CTB/${route^^}/${dir}" ;;
      kmb) fetch "${KMB_BASE}/route-stop/${route^^}/${dir}/${stype}" ;;
      *) usage ;;
    esac
    ;;
  stop-info)
    net="${1:-}"; sid="${2:-}"
    [ -z "$net" ] || [ -z "$sid" ] && usage
    case "${net,,}" in
      ctb) fetch "${CTB_2019_BASE}/stop/${sid}" ;;
      kmb) fetch "${KMB_BASE}/stop/${sid}" ;;
      *) usage ;;
    esac
    ;;
  *)
    usage
    ;;
esac
