---
name: mcp-to-skill
description: >-
  Convert an MCP (Model Context Protocol) server repository into a standalone,
  zero-MCP-dependency agent skill in this repository (plus optional bilingual
  chatbot READMEs). Use this skill whenever the user provides a local path,
  GitHub URL, or repo name of an MCP server and asks to turn it into a skill,
  migrate an MCP to a skill, extract recipes from an MCP repo, or teach an agent
  to do what an MCP server does without running the MCP server.
---

# MCP-to-Skill Converter

Turn any MCP server repository into a self-contained skill under `skills/<skill-name>/` that teaches an agent to perform the MCP's capabilities directly — with **no MCP server, no MCP client config, and no runtime dependency on the MCP repo**.

## Workflow

### 1. Acquire and map the MCP repository

1. **Locate the source:**
   - Local path: read directly.
   - Remote GitHub URL or `owner/repo`: shallow-clone into `/tmp/mcp-to-skill-<name>` (`git clone --depth 1 <url> /tmp/mcp-to-skill-<name>`). Never clone inside this repository.
2. **Inventory the codebase:**
   - Identify language and MCP SDK (Python `mcp`/`fastmcp`, TypeScript `@modelcontextprotocol/sdk`, Go, Rust, etc.).
   - Find every registered tool (`@mcp.tool`, `server.tool`, `ListToolsRequestSchema`, `CallToolRequestSchema`, etc.), plus any resources or prompts.
   - Read the underlying client/helper modules, config files, tests, and `README.md` / `LICENSE` / `NOTICE.md` / `DISCLAIMER.md`.

### 2. Extract the full operational specification

For every MCP tool and underlying data source, extract **literal, verified details** from the code — never guess or paraphrase away edge cases:

- **Interface:** tool name, description, input parameters (types, defaults, required vs optional, validation/normalization rules), and output shape.
- **Transport & endpoints:** exact HTTP methods, base URLs, paths, query params, request bodies, required headers (`Accept`, `User-Agent`, auth headers), timeouts, and pagination mechanics.
- **Auth & secrets:** whether the upstream is public/unauthenticated or needs API keys/tokens. If auth is required, document the env var convention (never hardcode secrets).
- **Domain logic & gotchas:**
  - Sentinel values (e.g. `-1` meaning "no data", not 0 or full).
  - Enum/status code translations and field renames (`camelCase` → `snake_case`).
  - Coordinate order (`[lon, lat]` vs `[lat, lon]`), bounding-box / Haversine formulas, unit conversions.
  - Parsing quirks (UTF-8 BOM `utf-8-sig`, `json.loads(..., strict=False)`, CSV preamble rows before headers, HTML/XML selectors, empty body / HTTP 204 handling).
  - ID namespaces, joins across endpoints, and intentionally excluded/deprecated sources.
- **Rate limits & politeness:** existing throttling, concurrency/serialization locks, caching TTLs, or batching limits in the MCP server. Preserve or strengthen them.
- **Legal / upstream status:** distinguish official open data from unofficial/third-party endpoints. Note trademarks, licences, and acceptable-use constraints.

### 3. Assess MCP-free feasibility

Classify each tool before writing:

- **HTTP / REST / GraphQL / CSV / RSS / public web APIs:** translate into direct recipes + the multi-layer fallback ladder (`L0` → `L1` → `L2` → `L4` → `L5`).
- **Local CLI / filesystem / SQL / browser workflows:** translate into direct shell commands, stdlib scripts, or query recipes.
- **Genuinely server-bound capabilities** (e.g. persistent background daemons, stateful WebSocket brokers, local OAuth callback listeners, proprietary compiled binaries): do **not** invent a fake recipe. Exclude or mark them clearly and report the limitation to the user.

### 4. Probe public endpoints politely (when safe)

If the upstream is public and read-only:

- Run **one** lightweight probe per primary host (e.g. `curl -sI` or a single small GET) to verify reachability, HTTP status, and `content-type`.
- Record the verification date and result in the generated `SKILL.md`.
- Never loop/hammer endpoints, never bypass auth/CAPTCHAs/access controls, and skip live probes if the user asks for offline conversion or if endpoints require credentials you don't have.

### 5. Generate the skill files

Follow the repository conventions and skeletons in [output-templates.md](./references/output-templates.md).

Unless the user asks for `SKILL.md`-only or a different target path, create:

1. **`skills/<skill-name>/scripts/<script-name>.py` (preferred) + `skills/<skill-name>/scripts/<script-name>.sh` (Bash fallback)** (required for HTTP/API/CSV/local-data MCPs):
   - **Python script (`<script-name>.py`, L0 preferred):** standalone **stdlib-only Python 3 CLI** (`argparse`, `urllib.request`, `json`, `csv`, `math`, `time`, `pathlib`, etc. — **zero `pip`/`uv` installs**), exposing clean subcommands matching the converted MCP tools and printing JSON to stdout, with exact URLs, headers, normalization, deduplication, sentinel handling, `/tmp` caching, and retry backoff on 429/5xx.
   - **Bash script (`<script-name>.sh`, L1 fallback):** portable `#!/usr/bin/env bash` CLI using only `curl` (and optional `jq` when present) for environments without `python3`.
   - Mark both executable (`chmod +x`).

2. **`skills/<skill-name>/SKILL.md`** (required) — must include:
   - **Frontmatter:** lowercase hyphenated `name` and a rich, trigger-oriented `description` covering what it does, that no MCP server is required, natural English (and Chinese/local-language if relevant) trigger phrases, and `Generated from <repo>`.
   - **Provenance & upstream header:** source repo, entry file, SDK, generation date, original MCP tool names, upstream base URLs/auth, live probe note, and unofficial notice if applicable.
   - **Quick reference table:** instruct the agent to **run the bundled Python script first (L0)** whenever `python3` is available, with example commands, plus fallback order.
   - **Data conventions & gotchas:** every non-obvious rule extracted in Step 2.
   - **Per-task / per-tool recipes:** inputs (with defaults; ask if required input is missing, never guess silently), exact literal HTTP recipe (as reference and fallback), parsing/field-mapping table, return format, and known errors.
   - **Return format rules:** human-readable prose + compact markdown table by default (raw JSON only if explicitly asked), plain-text labels (avoid `**bold**` on labels for chat surfaces that print literal asterisks), cap long tables at ~10–15 rows and offer the rest, surface upstream failures transparently.
   - **Multi-layer fallback ladder:**
     - `L0`: bundled stdlib Python script (`python3 scripts/<script-name>.py ...`) — preferred whenever `python3` is available.
     - `L1`: bundled Bash script (`bash scripts/<script-name>.sh ...`) — fallback when `python3` is unavailable.
     - `L2`: direct `curl` + `jq` (fallback `python3 -m json.tool`).
     - `L4`: provider `webfetch` / `websearch` (for relocated endpoints or updated API docs).
     - `L5`: graceful degradation (cached result with age, or precise failure report).
     - Explicit escalation triggers (403/418, 429, 404/DNS, 401, 301/302 login wall, HTML-instead-of-JSON) and "one diagnosis before one retry".
   - **Politeness rules:** no N+1 fan-out loops, `/tmp/` session caching, sensible monitoring interval caps, public data only / never bypass login walls.
   - **Self-healing rule:** if the bundled scripts are outdated or fail due to an upstream API change, fetch the latest API documentation from the source (`websearch`/`webfetch`), update **all three** (`scripts/<script-name>.py`, `scripts/<script-name>.sh`, and `SKILL.md`) immediately (noting what changed and when), and re-run to verify.

3. **`skills/<skill-name>/README.md` (繁體中文（香港）) & `skills/<skill-name>/README.en.md` (English)** — keep both in sync:
   - Standalone copy-pasteable chatbot prompt with silent **Step 0 capability self-check** (`CODE-NET` → `CODE` → `FETCH` → `SEARCH` → `NONE` with exact `curl` + browser URL fallback), data conventions, recipes, return format, and politeness.
   - Simple & advanced example prompts.
   - Installation instructions (`npx skills add Jaguar-Kwok/daily-skill --skill <skill-name>` and manual `cp -r`).
   - Upstream caveats and directory layout.

4. **Legal/notice files (conditional):** if the MCP wraps an unofficial/third-party proprietary API (not official open data), add `NOTICE.md`, `DISCLAIMER.md`, and `SECURITY.md` modeled on `skills/sushiro-scraper/`.

5. **Root `README.md`:** add a row for the new skill to the `## Skills` table in [README.md](../../../README.md).

### 6. Verify and clean up

Before finishing, verify every item:

- **Zero MCP dependency:** grep the generated `SKILL.md` and READMEs to confirm there are no instructions to install, start, or call the MCP server or any `mcp_*` tool.
- **Fidelity check:** cross-check every URL, query param, header, default value, enum mapping, and edge case against the source MCP code.
- **Frontmatter & links:** confirm valid YAML frontmatter (`name` matches directory name) and working relative links between `README.md`, `README.en.md`, `SKILL.md`, and root `README.md`.
- **Clean up:** remove any temporary clone under `/tmp/mcp-to-skill-*`.
- **Report to the user:** list the created/updated files, which MCP tools were converted, any tools skipped or degraded (and why), and live probe results.
