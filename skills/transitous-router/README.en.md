# Teach Your AI to Plan Public Transport Trips with Transitous

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (Muse, Claude Code, Codex, OpenCode, Cursor, …) to install the `transitous-router` skill from this repository and plan multi-modal public transport trips in Hong Kong and worldwide (MTR, rail, bus, tram, ferry, walking) via the **Transitous MOTIS 2 API** (`api.transitous.org`) with **OpenStreetMap Nominatim** geocoding (no API keys, no MCP server required). The AI remembers whether you prefer fewer transfers or shorter riding time (walking you through 3 simulated scenarios + follow-up requirements if you haven't answered yet), and pairs with the companion [`hk-transport`](../hk-transport/README.en.md) skill to automatically update the best route's departure and arrival times with official real-time Hong Kong transit ETAs.

## Prompt to Install the Skill

Copy the prompt below and send it to your AI assistant (e.g. **Muse**, Claude Code, Codex, OpenCode, Cursor, …) so it fetches and installs `transitous-router` and `hk-transport` directly from this repo:

### English prompt

```text
Please install both the `transitous-router` (`skills/transitous-router/`) and `hk-transport` (`skills/hk-transport/`) skills from the GitHub repository https://github.com/Jaguar-Kwok/daily-skill.
If you can run commands, install them together with `npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport -g -y`; otherwise, fetch or copy `SKILL.md` and `scripts/` from both directories into your skills folder.
Let me know once they are installed, and whenever I ask how to get somewhere by public transport or want a transit route plan, plan 5 routes with `transitous-router`, pick the best option according to my transfer-vs-riding-time preference, and update its arrival time with live ETAs from `hk-transport`.
```

## Example prompts (after installing)

**Simple:**

```text
"What's the fastest public transport route from Admiralty to Mong Kok right now?"
```

```text
"How do I get from Yau Tong MTR Exit A2 to Hong Kong International Airport?"
```

**Advanced:**

```text
Plan a public transit route from Tseung Kwan O Industrial Estate to Central IFC arriving before 9am tomorrow with at most 1 transfer.
```

```text
Plan a transit trip from Tokyo Station to Shibuya.
```

## Manual installation (advanced users)

### Install with the skills CLI (easiest)

The [`skills` CLI](https://github.com/vercel-labs/skills) detects which agents you have installed (opencode, Claude Code, Codex, Cursor, …) and wires the skill in for each of them:

```bash
# guided: confirm the skills and the agents to install them for
npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport

# global install (available in every project), non-interactive (recommended: pair with hk-transport for live ETAs)
npx skills add Jaguar-Kwok/daily-skill --skill transitous-router --skill hk-transport -g -y
```

Update later with `npx skills update transitous-router`; remove with `npx skills remove transitous-router`.

### Install without Node.js (manual)

```bash
cp -r skills/transitous-router skills/hk-transport ~/.agents/skills/
```

(Or symlink it: `ln -s "$(pwd)/skills/transitous-router" ~/.agents/skills/transitous-router`.)

## Upstream & Transitous Usage Policy

This skill strictly follows the [Transitous API Usage Policy](https://transitous.org/api/):

- **Open-source & non-commercial only:** Transitous is provided free of charge by community volunteers for **open-source, non-commercial** projects only.
- **Light usage & identifying headers:** The bundled scripts call only the stable production endpoint `https://api.transitous.org/api/v5/plan` (never staging or internal MOTIS servers) with `gzip` compression and an identifying `User-Agent` containing application name, version, and contact URL. Keep `/plan` usage light (well under 720 requests / 24h; no scraping or polling loops).
- **Attribution:** Routing data via [Transitous data sources](https://transitous.org/sources/); map & geocoding data `© OpenStreetMap contributors` (ODbL). If you find Transitous useful, consider supporting the [Transitous donation page](https://transitous.org/donate/).
- **Real-time arrival data:** Transitous plans trips from static GTFS timetables (and does not include fares). When [`hk-transport`](../hk-transport/README.en.md) is installed alongside `transitous-router`, the AI automatically fetches live official Hong Kong ETAs to update the best route's departure and arrival times; if `hk-transport` is not installed, the AI reminds you that you will miss real-time arrival data.
- **Personalised route preferences:** The AI checks memory for your transfer-vs-riding-time preference; if you have never answered, it presents 3 sets of simulated scenarios (3 answer choices each), follows up for any explicit requirements (walking distance, preferred/avoided modes, wheelchair access, etc.), and combines both to write your transit behaviour into memory.
- Code and documentation in this repository are released under the [MIT licence](../../LICENSE).

## Directory layout

```text
skills/transitous-router/
├── SKILL.md                 # agent skill (transitous-router) — for AI assistants
├── scripts/
│   ├── transitous_router.py     # zero-dependency Python 3 script (preferred, Transitous MOTIS 2 + Nominatim)
│   └── transitous_router.sh     # Bash fallback script
├── README.md                # 繁體中文（香港）version + skill-install prompt
└── README.en.md             # this file: English version + skill-install prompt
```

This file and [`README.md`](README.md) are kept in sync — same content, different language (this file carries only the English prompt; the Hong Kong Chinese prompt block lives in `README.md`).
