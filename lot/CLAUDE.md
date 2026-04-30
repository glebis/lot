# Lot — A plumb line for what matters

Personal OS plugin for teams. Composes existing skills into goal tracking, check-ins, and context analysis.

## Commands

- `/lot` — Smart entry point: if no config, runs onboard. If configured, shows status and suggests next action.
- `/lot onboard` — Coverage-driven onboarding: scans data, interviews you, creates profile + goals. Quit anytime.
- `/lot config` — View or edit settings (tone, depth, framework, channel, rhythm). Callable anytime.
- `/lot inbox` — Collect incoming signals from email, Linear, daily TODOs. Triage interactively.
- `/lot inbox triage` — Process pending inbox items one by one.
- `/lot inbox eval` — Review triage patterns and propose system improvements.
- `/lot checkin` — Morning check-in: energy, intention, blockers (calibrated to your profile).
- `/lot goals` — Manage OKRs and behavioral goals (create, update, list, review).
- `/lot goals create` — Create a new goal.
- `/lot goals list` — List active goals with progress.
- `/lot goals update [goal-id]` — Update a goal's progress.
- `/lot goals review` — Weekly review with alignment and drift check.
- `/lot goals drift` — Lightweight drift check: declared priorities vs. actual activity.

## Data Location

Lot stores data in `lot-data/` inside the current working directory (usually your Obsidian vault). The directory is created on first run of `/lot`.

Structure:
- `lot-data/profile.md` — your profile (name, role, priorities)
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
