# Teach Your AI to Check the Sushiro Queue

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (Muse, Claude Code, Codex, OpenCode, Cursor, …) to install the `sushiro-scraper` skill from this repository and check live Sushiro Hong Kong store and ticket-queue data by itself.

## See it in action

Same question — driving from Tseung Kwan O Waterfront Park, comparing parking deals — without and with the skill:

| Without the skill: no live queue data, no LOHAS store | With the skill: the AI checks live queue status itself |
|---|---|
| ![Reply without the skill](example_screenshot/before_example.png) | ![Reply with the skill](example_screenshot/after_example.png) |

## Prompt to Install the Skill

Copy the prompt below and send it to your AI assistant (e.g. **Muse**, Claude Code, Codex, OpenCode, Cursor, …) so it fetches and installs `sushiro-scraper` directly from this repo:

### English prompt

```text
Please install the `sushiro-scraper` skill from the GitHub repository https://github.com/Jaguar-Kwok/daily-skill (located at `skills/sushiro-scraper/`).
If you can run commands, install it with `npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper -g -y`; otherwise, fetch or copy `SKILL.md` and `scripts/sushiro.py` (fallback: `scripts/sushiro.sh`) from that directory into your skills folder.
Let me know once it's installed, and whenever I ask about Sushiro Hong Kong stores or ticket queues, prefer running the bundled Python script in that skill for live data.
```

## Example prompts (after installing)

**Simple:**

```text
"List Sushiro stores near Mong Kok MTR station that are still issuing tickets."
```

```text
"What number is Sushiro Yau Tong serving now?"
```

**Advanced:**

```text
I'm at Mong Kok MTR station and I'll travel by public transport. Find me the best Sushiro to go to. I want to eat ASAP
```

```text
I'm driving from Sha Tin. Find me the best Sushiro to go to right now: work out my location yourself, and I need to eat ASAP.
```

Note: travel times are estimates; queue data is live from the API but changes constantly — verify with official Sushiro channels before heading out.

## Manual installation (advanced users)

### Install with the skills CLI (easiest)

The [`skills` CLI](https://github.com/vercel-labs/skills) detects which agents you have installed (opencode, Claude Code, Codex, Cursor, …) and wires the skill in for each of them:

```bash
# guided: confirm the skill and the agents to install it for
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper

# global install (available in every project), non-interactive
npx skills add Jaguar-Kwok/daily-skill --skill sushiro-scraper -g -y
```

Update later with `npx skills update sushiro-scraper`; remove with `npx skills remove sushiro-scraper`.

### Install without Node.js (manual)

```bash
cp -r skills/sushiro-scraper ~/.agents/skills/
```

(Or symlink it: `ln -s "$(pwd)/skills/sushiro-scraper" ~/.agents/skills/sushiro-scraper`.)

The agent prefers the bundled Python script (`scripts/sushiro.py`, falling back to `scripts/sushiro.sh`) and updates the scripts from upstream API docs if anything drifts.

## What data can you get?

- **Store list** (`list-stores`) — up to 100 branches near a point, closest first: opening status, whether the branch is issuing tickets (派籌), number of groups waiting, address, area, coordinates.
- **Store queue** (`store-queue`) — one branch's live ticket queue: the upcoming ticket numbers (`storeQueue`, first element = next ticket served), split by booth/counter and reservation variants.

## Be kind to the API

The upstream (`https://sushipass.sushiro.com.hk/api/2.0`) is Sushiro Hong Kong's official public ticketing system — free, unauthenticated, and real.

- Never batch-loop over the entire store list.
- For live queue monitoring, check the queue every 15 seconds, only for stores you actually care about.
- Public data only — a login wall means stop, not bypass.

## Unofficial notice, acceptable use & licence

This is an **unofficial** educational/research project — not affiliated with, endorsed by, or sponsored by Sushiro Hong Kong (壽司郎) or the SushiPass API operator. "Sushiro"/"壽司郎"/"SushiPass" are trademarks of their respective owners, used here only to identify the service.

- Code and docs are released under the [MIT licence](../../LICENSE); the API data itself belongs to its owner — see [NOTICE.md](NOTICE.md).
- Educational and research use only. You are responsible for complying with applicable laws and the API owner's terms — see [DISCLAIMER.md](DISCLAIMER.md) (acceptable-use rules: no unauthorized access, abuse, excessive traffic, scraping fan-out, or circumvention of security controls).
- Security or takedown concerns: [SECURITY.md](SECURITY.md) / <jaguarkwokhk@gmail.com>.

## Directory layout

```text
skills/sushiro-scraper/
├── SKILL.md            # agent skill (sushiro-scraper) — for AI assistants
├── scripts/
│   ├── sushiro.py      # zero-dependency Python 3 script (preferred)
│   └── sushiro.sh      # Bash fallback script
├── README.md           # 繁體中文（香港）version + skill-install prompt
├── README.en.md        # this file: English version + skill-install prompt
├── example_screenshot/ # before/after demo screenshots
├── NOTICE.md           # unofficial notice and API data rights
├── DISCLAIMER.md       # disclaimer and acceptable-use policy
└── SECURITY.md         # security policy
```

This file and [`README.md`](README.md) are kept in sync — same content, different language (this file carries only the English prompt; the Hong Kong Chinese prompt block lives in `README.md`).
