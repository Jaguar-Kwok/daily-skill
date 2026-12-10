# daily-skill

A collection of practical AI agent skills and standalone chatbot prompts for everyday life.

## Skills

| Skill | Description | Guide |
|---|---|---|
| [`sushiro-scraper`](skills/sushiro-scraper/SKILL.md) | Check live Sushiro Hong Kong store lists and SushiPass ticket queues directly from the public API. | [繁體中文（香港）](skills/sushiro-scraper/README.md) · [English](skills/sushiro-scraper/README.en.md) |
| [`hk-parking`](skills/hk-parking/SKILL.md) | Check live Hong Kong car park vacancies, height limits, on-street metered/sensor parking, and public EV chargers from official open data. | [繁體中文（香港）](skills/hk-parking/README.md) · [English](skills/hk-parking/README.en.md) |
| [`hk-transport`](skills/hk-transport/SKILL.md) | Check live Hong Kong public transport arrivals (MTR, Light Rail, MTR Bus, KMB/LWB, Citybus, NLB) and route/stop info from official open data. | [繁體中文（香港）](skills/hk-transport/README.md) · [English](skills/hk-transport/README.en.md) |

## Installation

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
