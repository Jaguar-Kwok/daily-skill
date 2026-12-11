#!/usr/bin/env bash
# Fallback Bash CLI for Wheels Router (HK) / Transitous (global) and Nominatim.
# Prefer scripts/wheels_router.py when python3 is available.

set -euo pipefail

WHEELS_BASE="${WHEELS_BASE_URL:-https://engine.justusewheels.com}"
TRANSITOUS_BASE="${TRANSITOUS_BASE_URL:-https://api.transitous.org}"
NOMINATIM_URL="${NOMINATIM_URL:-https://nominatim.openstreetmap.org/search}"
UA="daily-skill-wheels-router/1.0 (https://github.com/Jaguar-Kwok/daily-skill)"

usage() {
  cat <<'EOF' >&2
Usage:
  wheels_router.sh search <query> [limit]
  wheels_router.sh plan <lat,lon> <lat,lon> [max_results] [auto|wheels|transitous]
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
    provider="${4:-auto}"
    [ -z "$origin" ] || [ -z "$dest" ] && usage
    if [ "$provider" = "transitous" ]; then
      curl -sS --compressed --max-time 25 -G \
        -A "$UA" -H "Accept: application/json" \
        --data-urlencode "fromPlace=${origin}" \
        --data-urlencode "toPlace=${dest}" \
        --data-urlencode "detailedTransfers=true" \
        --data-urlencode "numItineraries=${max_res}" \
        "${TRANSITOUS_BASE}/api/v5/plan"
    elif [ "$provider" = "wheels" ]; then
      curl -sS --compressed --max-time 25 -G \
        -A "$UA" -H "Accept: application/json" \
        --data-urlencode "origin=${origin}" \
        --data-urlencode "destination=${dest}" \
        --data-urlencode "max_results=${max_res}" \
        "${WHEELS_BASE}/v1/plan"
    else
      resp="$(curl -sS --compressed --max-time 25 -G \
        -A "$UA" -H "Accept: application/json" \
        --data-urlencode "origin=${origin}" \
        --data-urlencode "destination=${dest}" \
        --data-urlencode "max_results=${max_res}" \
        "${WHEELS_BASE}/v1/plan" || true)"
      if printf '%s' "$resp" | grep -q '"plans"'; then
        printf '%s\n' "$resp"
      else
        printf 'Note: Wheels Router unavailable (%s); falling back to Transitous.\n' "${resp:-no response}" >&2
        curl -sS --compressed --max-time 25 -G \
          -A "$UA" -H "Accept: application/json" \
          --data-urlencode "fromPlace=${origin}" \
          --data-urlencode "toPlace=${dest}" \
          --data-urlencode "detailedTransfers=true" \
          --data-urlencode "numItineraries=${max_res}" \
          "${TRANSITOUS_BASE}/api/v5/plan"
      fi
    fi
    ;;
  *)
    usage
    ;;
esac
