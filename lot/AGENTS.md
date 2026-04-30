# Lot — A plumb line for what matters

Personal OS plugin for teams. Composes existing skills into goal tracking, check-ins, and context analysis.

## Commands

- `lot` — Smart entry point: if no config, runs onboard. If configured, shows status and suggests next action.
- `lot onboard` — Coverage-driven onboarding: scans data, interviews you, creates profile + goals. Quit anytime.
- `lot config` — View or edit settings (tone, depth, framework, channel, rhythm). Callable anytime.
- `lot config reset` — Reset all settings to defaults and re-run the setup wizard.
- `lot inbox` — Collect incoming signals from email, Linear, daily TODOs. Triage interactively.
- `lot inbox triage` — Process pending inbox items one by one.
- `lot inbox eval` — Review triage patterns and propose system improvements.
- `lot checkin` — Morning check-in: energy, intention, blockers (calibrated to your profile).
- `lot goals` — Manage OKRs and behavioral goals (create, update, list, review).
- `lot goals create` — Create a new goal.
- `lot goals list` — List active goals with progress.
- `lot goals update [goal-id]` — Update a goal's progress.
- `lot goals review` — Weekly review with alignment and drift check.
- `lot goals drift` — Lightweight drift check: declared priorities vs. actual activity.
- `lot goals stress-test` — Failure-prevention exercises: pre-mortem, future press release, inversion, fear-setting, 10/10/10, regret minimization.
- `lot advise` — Review usage patterns, score workflows, suggest what to automate/simplify/drop. Tracks last run, nudges when due.
- `lot daily` — Generate today's daily note from template. First run: setup wizard to choose sections.
- `lot daily setup` — Configure daily note template (what to track, format, location).
- `lot heartbeat` — Show all scheduled routines and their status.
- `lot heartbeat setup` — Interactive wizard to configure recurring operations.
- `lot heartbeat add {routine}` — Add a specific routine (morning-collect, weekly-review, etc.).
- `lot heartbeat pause/remove {routine}` — Pause or remove a routine.
- `lot heartbeat run {routine}` — Trigger a routine manually right now.
- `lot decide` — Context-aware decision support. Checks energy, time, sleep, decision load before you decide.
- `lot decide journal` — List past decisions with outcomes and confidence levels.
- `lot decide review` — Review decisions due for 6-month follow-up.
- `lot reason` — Structured reasoning with memory. Steelman, decision mode, Socratic, TLDR — grounded in your history.
- `lot reason steelman {idea}` — Strongest case for AND against, using your context.
- `lot reason decision {question}` — Tradeoff table + the call.
- `lot reason challenge {assumption}` — Socratic questioning, max 5 exchanges.
- `lot track` — Track anything with natural language: habits, media, substances, symptoms, metrics.
- `lot track {item} {value}` — Quick log (e.g., `lot track exercise 30min`, `lot track coffee`).
- `lot track add {name}` — Add a new item to the tracking registry.
- `lot track stats` — Overview of all tracked items with trends.
- `lot track media` — In-progress and recently finished books, shows, podcasts.
- `lot audit` — Full vault audit: structure, links, tags, stale content, best practices. Non-destructive.
- `lot audit quick` — Fast health check: structure + staleness only.
- `lot audit {area}` — Audit a specific area (daily, people, tags, links, frontmatter).
- `lot doctor` — Check skill dependencies, data integrity, config validity. Shows what's installed and what's missing.

## CLI Tools

Lot includes Python CLI scripts in `scripts/` for headless/scheduled operations. All follow `/agent-cli` patterns (--json for NDJSON output).

| Script | Purpose | Usage |
|--------|---------|-------|
| `lot_collect.py` | Headless inbox collection from Linear + daily TODOs | `python3 scripts/lot_collect.py --json --data-dir ~/lot-data` |
| `lot_doctor.py` | System diagnostic — checks skills, data, config | `python3 scripts/lot_doctor.py --json --data-dir ~/lot-data` |

These scripts have no external dependencies beyond Python 3.10+ stdlib.

## Data Location

Lot stores data in `lot-data/` inside the current working directory (usually your Obsidian vault). The directory is created on first run.

Structure:
- `lot-data/config.md` — settings (tone, depth, framework, channel, rhythm)
- `lot-data/profile.md` — your profile (focus, blockers, energy, direction)
- `lot-data/scan.md` — latest data source scan results
- `lot-data/habits-registry.md` — trackable habits with activation energy levels
- `lot-data/inbox/` — incoming signals pending triage
- `lot-data/inbox/processed/` — triaged items
- `lot-data/inbox/eval/` — eval reports
- `lot-data/sessions/` — onboarding and triage session logs
- `lot-data/shared/goals/` — OKR and behavioral goal files
- `lot-data/shared/checkins/` — daily check-in files
- `lot-data/private/` — private data, never synced

All files use Markdown with flat YAML frontmatter. Every file has an `id` field that matches the filename stem, a `type` field, a `visibility` field (shared/private), and an `owner` field.

## File Naming

Two naming patterns:

- **Time-stamped** (check-ins, interactions): `{YYYYMMDD}-{HHMM}-{type}-{slug}.md` — e.g., `20260429-0900-checkin-morning.md`
- **Date-stamped** (goals, profiles, persistent records): `{YYYYMMDD}-{type}-{slug}.md` — e.g., `20260429-okr-revenue-target.md`

If a filename would collide (same type+slug in same minute), append `-2`, `-3` etc.

## Existing Skills Used

Lot orchestrates these existing skills when available. If a skill is not installed, Lot works without it — features that depend on it are skipped gracefully.

- `recall` — semantic search across vault
- `session-analyzer` — classify recent Claude Code sessions
- `activity-report` — combine sessions + dictations + health + browsing
- `chrome-history` — browsing patterns
- `lab-checkin` — daily check-in format
- `groundwork-ask` — single coaching question
- `linear` — task management
- `calendar-sync` — calendar events
- `gws` — email access
- `telegram` — messaging
- Health MCP — health data (heart rate, HRV, sleep, activity)
- Apple MCP — Apple Notes, Calendar, Reminders

## Check Today's Date

Before creating any files with dates, always run `date +"%Y%m%d"` to get today's date. Never assume the date.

## Runtime Compatibility

Lot skills are designed for multiple runtimes:

| Runtime | Structured questions | File I/O | Scheduling | Skill format |
|---------|---------------------|----------|-----------|-------------|
| Claude Code | AskUserQuestion | Direct | `schedule` | SKILL.md (native) |
| Hermes | Numbered lists | Direct | Hermes cron | SKILL.md (compatible) |
| Gemini CLI | Numbered lists | Direct | — | SKILL.md via gemini-extension |
| Codex | Numbered lists | Direct | — | SKILL.md (compatible) |
| Other | Plain text | Emit inline if unavailable | Manual | SKILL.md |

All skills degrade gracefully: if a runtime lacks structured questions, use numbered lists. If file I/O is unavailable, emit output inline.

## CLI Tooling

Lot CLI tools follow the `/agent-cli` pattern:
- `--json` flag for NDJSON output (one JSON object per line)
- Standard event envelope: `{"event": "...", "ts": "...", ...}`
- `die()` for structured errors
- Headless mode for scheduled/automated runs
