# daily-skill

A collection of practical, zero-MCP AI agent skills (with bundled stdlib Python & Bash scripts) for everyday life in Hong Kong.

## Skills

| Skill | Description | Guide |
|---|---|---|
| [`sushiro-scraper`](skills/sushiro-scraper/SKILL.md) | Check live Sushiro Hong Kong store lists and SushiPass ticket queues directly from the public API. | [繁體中文（香港）](skills/sushiro-scraper/README.md) · [English](skills/sushiro-scraper/README.en.md) |
| [`hk-parking`](skills/hk-parking/SKILL.md) | Check live Hong Kong car park vacancies, height limits, on-street metered/sensor parking, and public EV chargers from official open data. | [繁體中文（香港）](skills/hk-parking/README.md) · [English](skills/hk-parking/README.en.md) |
| [`hk-transport`](skills/hk-transport/SKILL.md) | Check live Hong Kong public transport arrivals (MTR, Light Rail, MTR Bus, KMB/LWB, Citybus, NLB) and route/stop info from official open data. | [繁體中文（香港）](skills/hk-transport/README.md) · [English](skills/hk-transport/README.en.md) |
| [`transitous-router`](skills/transitous-router/SKILL.md) | Plan multi-modal public transport trips in Hong Kong and worldwide via Transitous (MOTIS 2) and Nominatim geocoding, with preference onboarding and optional `hk-transport` live ETA updates. | [繁體中文（香港）](skills/transitous-router/README.md) · [English](skills/transitous-router/README.en.md) |

## Installation

### Ask your AI assistant (e.g. Muse, Claude Code, Codex, OpenCode, Cursor)

Send this prompt to your AI assistant to install any (or all) skills from this repo:

```text
Please install the skills from https://github.com/Jaguar-Kwok/daily-skill (for example `sushiro-scraper`, `hk-parking`, `hk-transport`, or `transitous-router`) using `npx skills add Jaguar-Kwok/daily-skill --skill <skill-name> -g -y`, or by copying the skill folder under `skills/` into your skills directory.
```

### With the `skills` CLI (recommended)

Use the [`skills` CLI](https://github.com/vercel-labs/skills) to install one or all skills into your installed agents (Claude Code, Codex, Cursor, OpenCode, etc.):

```bash
# List available skills
npx skills add Jaguar-Kwok/daily-skill --list

# Install a specific skill
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper

# Global install (available in all projects), non-interactive
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper -g -y
```

### Manual installation

Copy or symlink any skill directory under `skills/` into your agent's skills folder:

```bash
cp -r skills/sushiro-scraper ~/.agents/skills/
```

## Repository structure

```text
daily-skill/
├── README.md
├── LICENSE
└── skills/
    └── <skill-name>/
        ├── SKILL.md
        └── ...
```

## License

Code and documentation in this repository are released under the [MIT License](LICENSE). Individual skills that interact with third-party public endpoints include their own `NOTICE.md`, `DISCLAIMER.md`, and `SECURITY.md` files.
