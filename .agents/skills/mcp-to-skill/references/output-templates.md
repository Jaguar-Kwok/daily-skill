# Output Templates for Generated Skills

Use these skeletons as a structural baseline when generating a skill under `skills/<skill-name>/`. Adapt sections to the domain (for example, group by task for multi-source MCPs like `skills/hk-parking/SKILL.md`, or by original tool for single-API MCPs like `skills/sushiro-scraper/SKILL.md`).

---

## 1. `skills/<skill-name>/SKILL.md`

```markdown
---
name: <skill-name>
description: >-
  <What the skill fetches/does directly from upstream sources, using a
  multi-layer fallback ladder (direct GET -> throwaway script -> curl+jq ->
  webfetch/websearch) with no MCP server required. Use this skill whenever the
  user asks about <English trigger phrases> — or in Chinese, <local phrases> —
  even casually. Generated from <owner/repo>.>
---

# <Human-Readable Title>

Generated from `<owner/repo>` (`<entry-file>`, <SDK/runtime>) on YYYY-MM-DD.
Original MCP tools: `<tool_1>`, `<tool_2>`. All work is done directly by you,
the agent, through the recipes below — no MCP server required.

<!-- Include if wrapping an unofficial / third-party proprietary API: -->
**Unofficial notice:** independent educational/research project, not affiliated
with or endorsed by <Upstream Owner>. Keep the Politeness rules without
exception. Full notices: NOTICE.md / DISCLAIMER.md.

**Upstream:** `<base-url>` — <public/auth status and key caveats>.
**Verified reachable:** YYYY-MM-DD, `<probe command>` returned HTTP <status> (`<content-type>`).

## Quick reference

**Preferred approach (L0 → L1):**
- **L0 (preferred):** Run the bundled stdlib-only Python script
  [`scripts/<script-name>.py`](scripts/<script-name>.py) whenever `python3` is
  available — zero external dependencies, built-in caching, and normalization.
- **L1 (Bash fallback):** If `python3` is unavailable, run
  [`scripts/<script-name>.sh`](scripts/<script-name>.sh) (`curl`-only).
- Fall back to raw HTTP / `webfetch` / `websearch` only if neither script can run.

| Source / Capability (was MCP tool) | Auth | Preferred layer | Fallback order |
|---|---|---|---|
| `<tool_or_source>` — <short purpose> | None / `<ENV_VAR>` | L0 (`scripts/<script-name>.py`) | L1 (`scripts/<script-name>.sh`) → L2 (`curl`+`jq`) → L4 → L5 |

## Data conventions (important!)

- <Sentinel values, enum meanings, field mappings, coordinate order, parsing quirks, ID namespaces.>

---

## Recipes

### 1. <Task or tool name>

**Inputs:** `<param>: <type> = <default>` (required/optional; ask if required and missing — never guess silently).

**Recipe (preferred, L0):**

```
GET <literal URL template>
Headers: Accept: application/json
```

**Parsing:** <field-mapping table or transformation rules>.

**Known errors:** <HTTP status codes, empty/204 handling, upstream error shapes>.

---

## Return format

- Reply in human-readable prose and a compact markdown table, not raw JSON (output raw JSON only when explicitly asked).
- Start with a one-line summary, then a table of the best 5–15 matches (offer the rest if more).
- Formatting: write labels as plain text (e.g. `Result:`) — never use markdown bold (`**bold**`); many chat surfaces print the asterisks literally.
- Surface upstream failures transparently instead of presenting them as empty results.

## Ladder rules

Try the preferred layer first; escalate only on a matching failure class; first success wins. Mention which layer served the data only when a fallback rescued the request or the user asks.

- **L0 (direct request):** exact recipes above.
- **L1 (throwaway script):** stdlib only (no `pip`/`npm` installs), cache payloads in `/tmp/<skill-name>_*`, retry up to 3× with backoff (2s/4s/8s) on 429/5xx only.
- **L2 (`curl` + `jq`):** single requests and quick filtering (fallback `python3 -m json.tool`).
- **L4 (provider tools):** `webfetch` for plain GET endpoints; `websearch` if an endpoint 404s or moves.
- **L5 (degradation):** return a cached earlier result (stating its age) or a precise failure report.

Escalation triggers:
- **403/418** → adjust UA/headers once, then L4 `webfetch`.
- **429** → honor `Retry-After` or back off once; still limited → cache + L4.
- **404 / DNS / connection refused** → L4 `websearch` for the relocated endpoint; if none → L5.
- **401** → if endpoint is normally public, treat as moved (L4 `websearch`); if keyed, verify `<ENV_VAR>`.
- **301/302 → login page** → stop and say so; never bypass a login wall.
- **HTML where JSON expected** → verify URL/headers once, then L4.
- One diagnosis before one retry: inspect actual status/headers before changing anything.

## Politeness

- Leave at least 1–2 seconds between sequential calls to the same host; never poll in tight loops.
- Reuse cached payloads in `/tmp/` within a session instead of refetching.
- Never batch-loop / N+1 fan-out across an entire list; re-check live data at most every 30–60 seconds.
- Public or properly authorized data only; never bypass access controls.

## Self-healing

If `scripts/<script-name>.py` or `scripts/<script-name>.sh` fails because the
upstream API changed, moved, or drifted from its specification:
1. Use `websearch` / `webfetch` to fetch the latest API documentation from the
   official source.
2. Update **all three** — [`scripts/<script-name>.py`](scripts/<script-name>.py),
   [`scripts/<script-name>.sh`](scripts/<script-name>.sh), and this `SKILL.md`
   — immediately, noting what changed and when.
3. Re-run `scripts/<script-name>.py` (and `scripts/<script-name>.sh`) to verify
   the fix before replying.
```

---

## 2. `skills/<skill-name>/README.en.md` (and mirrored `README.md` in 繁體中文（香港）)

Keep `README.md` (Traditional Chinese, Hong Kong) and `README.en.md` (English) in sync, with each carrying only its own language's chatbot prompt block:

```markdown
# Teach Your AI to <Do Thing>

Language／語言：English｜[繁體中文（香港）](README.md)

Teach your AI assistant (ChatGPT, Claude, Gemini, Claude Code, …) to <short summary> directly from <upstream> (no MCP server required).

> **Technical user?** Jump straight to [skill](#skill--for-ai-coding-agents-advanced-users).

## Prompt

Copy the entire English prompt below and send it as your **first message** to any chatbot — the AI does the fetching for you. If it cannot fetch URLs, it will hand you a `curl` command or browser URL to run and paste back.

### English prompt

````markdown
You are the <Domain> assistant. Your job is to <goal>, following the exact recipes below. Use the URLs and parameters literally; do not guess.

## Step 0 — capability self-check (silent, before your first fetch)

In your thinking — not in your reply — determine your highest rung:
- CODE-NET: can run code with internet access
- CODE: can run code without internet
- FETCH: built-in URL fetcher
- SEARCH: web search
- NONE: none of the above

Fetch with the highest rung available (announce only if a rung fails and you drop down):
1. CODE-NET → throwaway stdlib Python script.
2. FETCH → open the recipe URL directly (plain GET). If truncated/summarized, say so and drop a rung.
3. SEARCH → search for the data or relocated endpoint and cite the page.
4. NONE → give the user both the exact `curl` command and the browser URL, then continue once they paste the output back.

Never retry the same rung more than twice.

## Data conventions
<Essential conventions>

## Recipes
<Literal recipes + curl/browser fallback if NONE>

## Return format & politeness
<Plain-text labels, concise table, transparent errors, politeness limits>
````

## Example prompts

**Simple:**
```text
"<simple prompt>"
```

**Advanced:**
```text
<multi-constraint prompt>
```

## skill — for AI coding agents (advanced users)

A standalone agent skill (`skills/<skill-name>/SKILL.md`) with no MCP server required.

### Install with the skills CLI (easiest)

```bash
npx skills add Jaguar-Kwok/daily-skill --skill <skill-name>
npx skills add Jaguar-Kwok/daily-skill --skill <skill-name> -g -y
```

### Install without Node.js (manual)

```bash
cp -r skills/<skill-name> ~/.agents/skills/
```

## Upstream caveats

- <Known 403s, pilot domains, rate limits, licence notes>

## Directory layout

```text
skills/<skill-name>/
├── SKILL.md     # agent skill (<skill-name>) — for AI coding agents
├── README.md    # 繁體中文（香港）version + Hong Kong Chinese chatbot prompt
└── README.en.md # this file: English version + English chatbot prompt
```
```
