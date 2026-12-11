#!/usr/bin/env bash
# Fallback Bash CLI for Transitous (MOTIS 2) trip planning and Nominatim geocoding.
# Prefer scripts/transitous_router.py when python3 is available.
# Follows https://transitous.org/api/ usage policy (non-commercial, identifying User-Agent,
# production endpoint only, light resource usage).

set -euo pipefail

TRANSITOUS_BASE="${TRANSITOUS_BASE_URL:-https://api.transitous.org}"
NOMINATIM_URL="${NOMINATIM_URL:-https://nominatim.openstreetmap.org/search}"
UA="daily-skill-transitous-router/1.1 (https://github.com/Jaguar-Kwok/daily-skill)"

usage() {
  cat <<'EOF' >&2
Usage:
  transitous_router.sh search <query> [limit]
  transitous_router.sh plan <lat,lon> <lat,lon> [max_results]
EOF
  exit 1
}

cmd="${1:-}"
[ -z "$cmd" ] && usage
shift

case "$cmd" in
  search)
    query="${1:-}"
    limit="${2:-5}"
    [ -z "$query" ] && usage
    curl -sS --compressed --max-time 25 -G \
      -A "$UA" -H "Accept: application/json" \
      --data-urlencode "format=jsonv2" \
      --data-urlencode "q=${query}" \
      --data-urlencode "limit=${limit}" \
      --data-urlencode "addressdetails=1" \
      "$NOMINATIM_URL"
    ;;
  plan)
    origin="${1:-}"
    dest="${2:-}"
    max_res="${3:-5}"
    [ -z "$origin" ] || [ -z "$dest" ] && usage
    curl -sS --compressed --max-time 25 -G \
      -A "$UA" -H "Accept: application/json" \
      --data-urlencode "fromPlace=${origin}" \
      --data-urlencode "toPlace=${dest}" \
      --data-urlencode "detailedTransfers=true" \
      --data-urlencode "numItineraries=${max_res}" \
      "${TRANSITOUS_BASE}/api/v5/plan"
    ;;
  *)
    usage
    ;;
esac
