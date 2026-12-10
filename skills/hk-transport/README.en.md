# Teach Your AI to Check Hong Kong Bus & MTR Arrivals

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (Muse, Claude Code, Codex, OpenCode, Cursor, …) to install the `hk-transport` skill from this repository and check live arrival times for MTR heavy rail, MTR Light Rail, MTR Bus, Kowloon Motor Bus (KMB/LWB), Citybus (CTB), and New Lantao Bus (NLB) directly from official Hong Kong public open-data APIs (no API keys, no MCP server required).

## Prompt to Install the Skill

Copy the prompt below and send it to your AI assistant (e.g. **Muse**, Claude Code, Codex, OpenCode, Cursor, …) so it fetches and installs `hk-transport` directly from this repo:

### English prompt

```text
Please install the `hk-transport` skill from the GitHub repository https://github.com/Jaguar-Kwok/daily-skill (located at `skills/hk-transport/`).
If you can run commands, install it with `npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y`; otherwise, fetch or copy `SKILL.md`, `references/catalogues.md`, and `scripts/hk_transport.py` (fallback: `scripts/hk_transport.sh`) from that directory into your skills folder.
Let me know once it's installed, and whenever I ask about Hong Kong bus, MTR, Light Rail, or MTR Bus arrival times, prefer running the bundled Python script in that skill for live data.
```

## Example prompts (after installing)

**Simple:**

```text
"When is the next Island Line train at Admiralty towards Chai Wan?"
```

```text
"How long is the wait for Light Rail trains at Tuen Mun station right now?"
```

**Advanced:**

```text
Check when the next Citybus 969 arrives at Tin Shui Wai Station.
```

```text
Check live arrivals along MTR Bus route K12 and tell me whether the times are GPS or timetable-based.
```

## Manual installation (advanced users)

### Install with the skills CLI (easiest)

The [`skills` CLI](https://github.com/vercel-labs/skills) detects which agents you have installed (opencode, Claude Code, Codex, Cursor, …) and wires the skill in for each of them:

```bash
# guided: confirm the skill and the agents to install it for
npx skills add Jaguar-Kwok/daily-skill --skill hk-transport

# global install (available in every project), non-interactive
npx skills add Jaguar-Kwok/daily-skill --skill hk-transport -g -y
```

Update later with `npx skills update hk-transport`; remove with `npx skills remove hk-transport`.

### Install without Node.js (manual)

```bash
cp -r skills/hk-transport ~/.agents/skills/
```

(Or symlink it: `ln -s "$(pwd)/skills/hk-transport" ~/.agents/skills/hk-transport`.)

## Upstream caveats

- **`NWFB` is served empty upstream** — use `CTB` or `NLB` instead.
- **New Lantao Bus (`NLB`)** has no route-to-stop lookup endpoint; a numeric stop ID is required.
- The **full Citybus route list** takes ~14 seconds upstream; the script caches it in `/tmp/` for reuse.
- Underlying specifications and open data are © Citybus Limited, New World First Bus Services Limited, New Lantao Bus Company (1973) Limited, Kowloon Motor Bus, Long Win Bus, and MTR Corporation; code and documentation in this repository are released under the [MIT licence](../../LICENSE).

## Directory layout

```text
skills/hk-transport/
├── SKILL.md                  # agent skill (hk-transport) — for AI assistants
├── scripts/
│   ├── hk_transport.py       # zero-dependency Python 3 script (preferred)
│   └── hk_transport.sh       # Bash fallback script
├── references/
│   └── catalogues.md         # MTR, Light Rail, and MTR Bus station/route code tables
├── README.md                 # 繁體中文（香港）version + skill-install prompt
└── README.en.md              # this file: English version + skill-install prompt
```

This file and [`README.md`](README.md) are kept in sync — same content, different language (this file carries only the English prompt; the Hong Kong Chinese prompt block lives in `README.md`).
