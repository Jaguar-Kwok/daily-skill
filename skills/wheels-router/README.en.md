# Teach Your AI to Plan Public Transport Trips with Wheels Router

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (Muse, Claude Code, Codex, OpenCode, Cursor, …) to install the `wheels-router` skill from this repository and plan multi-modal public transport trips in Hong Kong (MTR, bus, minibus, tram, ferry, walking — with fares and interchange discounts) via the **Wheels Router API** (`engine.justusewheels.com`), with automatic **Transitous** fallback for global coverage or upstream outages and **OpenStreetMap Nominatim** geocoding (no API keys, no MCP server required).

## Prompt to Install the Skill

Copy the prompt below and send it to your AI assistant (e.g. **Muse**, Claude Code, Codex, OpenCode, Cursor, …) so it fetches and installs `wheels-router` directly from this repo:

### English prompt

```text
Please install the `wheels-router` skill from the GitHub repository https://github.com/Jaguar-Kwok/daily-skill (located at `skills/wheels-router/`).
If you can run commands, install it with `npx skills add Jaguar-Kwok/daily-skill --skill wheels-router -g -y`; otherwise, fetch or copy `SKILL.md` and `scripts/wheels_router.py` (fallback: `scripts/wheels_router.sh`) from that directory into your skills folder.
Let me know once it's installed, and whenever I ask how to get somewhere by public transport or want a transit route plan, prefer running the bundled Python script in that skill.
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
Plan the fastest and cheapest public transit routes from Tseung Kwan O Industrial Estate to Central IFC arriving before 9am tomorrow.
```

```text
Plan a transit trip from Tokyo Station to Shibuya.
```

## Manual installation (advanced users)

### Install with the skills CLI (easiest)

The [`skills` CLI](https://github.com/vercel-labs/skills) detects which agents you have installed (opencode, Claude Code, Codex, Cursor, …) and wires the skill in for each of them:

```bash
# guided: confirm the skill and the agents to install it for
npx skills add Jaguar-Kwok/daily-skill --skill wheels-router

# global install (available in every project), non-interactive
npx skills add Jaguar-Kwok/daily-skill --skill wheels-router -g -y
```

Update later with `npx skills update wheels-router`; remove with `npx skills remove wheels-router`.

### Install without Node.js (manual)

```bash
cp -r skills/wheels-router ~/.agents/skills/
```

(Or symlink it: `ln -s "$(pwd)/skills/wheels-router" ~/.agents/skills/wheels-router`.)

## Upstream caveats

- **Wheels Router API** (`engine.justusewheels.com/v1/plan`) is rate-limited to **20 requests per 2 minutes** and recommends `gzip` compression + an identifying `User-Agent` (both handled automatically by the bundled scripts).
- If Wheels Router returns an upstream error or the trip is outside Hong Kong, the Python script automatically falls back to **Transitous** (`api.transitous.org/api/v5/plan`) and reports `_fallback_reason` transparently (Transitous plans do not include fares).
- Code and documentation in this repository are released under the [MIT licence](../../LICENSE).

## Directory layout

```text
skills/wheels-router/
├── SKILL.md                 # agent skill (wheels-router) — for AI assistants
├── scripts/
│   ├── wheels_router.py     # zero-dependency Python 3 script (preferred, auto Transitous fallback)
│   └── wheels_router.sh     # Bash fallback script
├── README.md                # 繁體中文（香港）version + skill-install prompt
└── README.en.md             # this file: English version + skill-install prompt
```

This file and [`README.md`](README.md) are kept in sync — same content, different language (this file carries only the English prompt; the Hong Kong Chinese prompt block lives in `README.md`).
