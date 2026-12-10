# Teach Your AI to Check Hong Kong Parking & EV Chargers

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (Muse, Claude Code, Codex, OpenCode, Cursor, …) to install the `hk-parking` skill from this repository and check live car park vacancies, height limits, on-street metered/sensor parking, and public EV charging stations across Hong Kong directly from official public open-data APIs (no API keys required).

## Prompt to Install the Skill

Copy the prompt below and send it to your AI assistant (e.g. **Muse**, Claude Code, Codex, OpenCode, Cursor, …) so it fetches and installs `hk-parking` directly from this repo:

### English prompt

```text
Please install the `hk-parking` skill from the GitHub repository https://github.com/Jaguar-Kwok/daily-skill (located at `skills/hk-parking/`).
If you can run commands, install it with `npx skills add Jaguar-Kwok/daily-skill --skill hk-parking -g -y`; otherwise, fetch or copy `SKILL.md` and `scripts/hk_parking.py` (fallback: `scripts/hk_parking.sh`) from that directory into your skills folder.
Let me know once it's installed, and whenever I ask about Hong Kong car park vacancies, metered street parking, or EV charging stations, prefer running the bundled Python script in that skill for live open data.
```

## Example prompts (after installing)

**Simple:**

```text
"Which car parks within 1 km of Langham Place in Mong Kok have private car spaces available right now?"
```

```text
"How many regular and EV parking spaces are currently available at Hong Kong Science Park?"
```

**Advanced:**

```text
I'm driving a 2.0m-tall SUV to Harbour City in Tsim Sha Tsui. Find nearby car parks with available spaces, enough clearance, and ideally EV charging.
```

```text
I'm near Chun Ying Street in Tseung Kwan O Industrial Estate — check nearby car parks and on-street metered parking availability.
```

Note: vacancy and fee data come from public open-data feeds and change constantly — verify on-site before relying on it.

## Manual installation (advanced users)

### Install with the skills CLI (easiest)

The [`skills` CLI](https://github.com/vercel-labs/skills) detects which agents you have installed (opencode, Claude Code, Codex, Cursor, …) and wires the skill in for each of them:

```bash
# guided: confirm the skill and the agents to install it for
npx skills add Jaguar-Kwok/daily-skill --skill hk-parking

# global install (available in every project), non-interactive
npx skills add Jaguar-Kwok/daily-skill --skill hk-parking -g -y
```

Update later with `npx skills update hk-parking`; remove with `npx skills remove hk-parking`.

### Install without Node.js (manual)

```bash
cp -r skills/hk-parking ~/.agents/skills/
```

(Or symlink it: `ln -s "$(pwd)/skills/hk-parking" ~/.agents/skills/hk-parking`.)

## Upstream caveats

- The **CLP EV charger endpoint** may return `HTTP 403` from some networks; the skill surfaces this and falls back to EPD or One-Stop `vacancyEV` data.
- **`pilotsmartke.gov.hk` (EKEO)** and **`nmospiot.gov.hk` (non-metered sensors)** are pilot domains and may change over time; if a script goes stale, the skill instructs the AI to fetch updated API docs and update the scripts.
- All data come from Hong Kong public open-data sources (data.gov.hk / CSDI / public operators); code and docs are released under the [MIT licence](../../LICENSE).

## Directory layout

```text
skills/hk-parking/
├── SKILL.md           # agent skill (hk-parking) — for AI assistants
├── scripts/
│   ├── hk_parking.py  # zero-dependency Python 3 script (preferred)
│   └── hk_parking.sh  # Bash fallback script
├── README.md          # 繁體中文（香港）version + skill-install prompt
└── README.en.md       # this file: English version + skill-install prompt
```

This file and [`README.md`](README.md) are kept in sync — same content, different language (this file carries only the English prompt; the Hong Kong Chinese prompt block lives in `README.md`).
