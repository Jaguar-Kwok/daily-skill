#!/usr/bin/env bash
# Fallback Bash CLI for Sushiro Hong Kong (SushiPass) public API.
# Prefer scripts/sushiro.py when python3 is available.

set -euo pipefail

BASE_URL="https://sushipass.sushiro.com.hk/api/2.0"
UA="sushiro-scraper/1.0 (personal research)"

usage() {
  cat <<'EOF' >&2
Usage:
  sushiro.sh list-stores [lat] [lon] [region]
  sushiro.sh store-queue <store_id> [region]
EOF
  exit 1
}

cmd="${1:-}"
[ -z "$cmd" ] && usage
shift

case "$cmd" in
  list-stores)
    lat="${1:-22.0}"
    lon="${2:-114.0}"
    region="${3:-HK}"
    url="${BASE_URL}/info/storelist?latitude=${lat}&longitude=${lon}&numresults=100&region=${region}"
    resp="$(curl -sS --max-time 30 -H "Accept: application/json" -A "$UA" "$url")"
    if command -v jq >/dev/null 2>&1; then
      printf '%s\n' "$resp" | jq '[.[] | {id, name, name_en: .nameEn, store_status: .storeStatus, net_ticket_status: .netTicketStatus, wait, address, area, latitude, longitude}]'
    else
      printf '%s\n' "$resp"
    fi
    ;;
  store-queue)
    store_id="${1:-}"
    [ -z "$store_id" ] && usage
    region="${2:-HK}"
    url="${BASE_URL}/remote/groupqueues?region=${region}&storeid=${store_id}"
    resp="$(curl -sS --max-time 30 -H "Accept: application/json" -A "$UA" "$url")"
    if command -v jq >/dev/null 2>&1; then
      printf '%s\n' "$resp" | jq .
    else
      printf '%s\n' "$resp"
    fi
    ;;
  *)
    usage
    ;;
esac
