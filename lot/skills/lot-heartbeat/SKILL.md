---
name: lot-heartbeat
description: Manage scheduled operations — set up, list, pause, and remove recurring routines. Uses Claude Code schedule (remote agents) for cloud execution, or local cron for on-machine tasks. Central registry for all Lot automations.
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/heartbeat.md"
  writes:
    - "lot-data/heartbeat.md"
  returns: "list of active routines with status"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-heartbeat

Central scheduler for all Lot recurring operations. Sets up, monitors, and manages routines that run on a cadence.

## When to use

- `/lot heartbeat` — show all active routines and their status
- `/lot heartbeat setup` — interactive wizard to configure routines
- `/lot heartbeat add {routine}` — add a specific routine
- `/lot heartbeat pause {routine}` — pause without deleting
- `/lot heartbeat remove {routine}` — remove a routine
- `/lot heartbeat run {routine}` — trigger a routine manually right now
- Called by `lot-advise` when it recommends automating a workflow

## CRITICAL: EXECUTION ORDER

**First action: read `lot-data/heartbeat.md` if it exists.** Show current state before offering changes. If it doesn't exist, run the setup wizard.

## Scheduling backends

Lot supports two scheduling backends. The heartbeat skill abstracts over both — the user picks routines, Lot picks the backend.

| Backend | How it works | Best for | Requires |
|---------|-------------|----------|----------|
| **Claude Code schedule** | Remote agent runs on Anthropic infrastructure on a cron. Has full Claude capabilities. | Complex operations: inbox triage, goal review, advise | Claude Code CLI, internet |
| **Local cron** | System crontab entry that runs a Python script (`lot/scripts/`) | Simple data operations: inbox collect, daily note generation | Python 3, cron/launchd |

Decision logic:
- If the routine needs LLM reasoning (triage, review, advise) → Claude Code schedule
- If the routine is mechanical (collect files, generate note from template) → local cron
- If Claude Code schedule is unavailable → fall back to local cron + reminder to run manually

## Available routines

| Routine ID | What it does | Default cadence | Backend | Script/Command |
|------------|-------------|----------------|---------|----------------|
| `morning-collect` | Run `lot_collect.py` to pull inbox items | Daily, 30 min before `rhythm_morning` | Local cron | `scripts/lot_collect.py --json` |
| `morning-daily` | Generate today's daily note from template | Daily, at `rhythm_morning` | Local cron | `/lot daily` (or script) |
| `morning-checkin` | Send check-in prompt via Telegram | Daily, at `rhythm_morning` | Claude Code schedule | `/lot checkin` via Telegram |
| `evening-reflect` | Send evening reflection prompt via Telegram | Daily, at `rhythm_evening` | Claude Code schedule | `/lot checkin evening` via Telegram |
| `weekly-review` | Run goal review with drift check | Weekly, on `rhythm_weekly` | Claude Code schedule | `/lot goals review` |
| `weekly-advise` | Run automation advisor (after 30+ days) | Every 4 weeks | Claude Code schedule | `/lot advise` |
| `inbox-eval` | Run inbox eval when threshold reached | After every 20 triaged items | Claude Code schedule | `/lot inbox eval` |

## Setup wizard (`/lot heartbeat setup`)

Read `lot-data/config.md` for rhythm settings. Present available routines based on what's configured.

### Step 1: Show what's possible

```
lot · heartbeat setup
───────────────────────────────────────
Based on your config (rhythm_morning: 08:30, channel: terminal):

Available routines:
  1. ◆ morning-collect — pull inbox items daily at 08:00
  2. ◆ morning-daily — generate daily note at 08:30
  3. ◇ morning-checkin — requires channel: telegram
  4. ◇ evening-reflect — requires rhythm_evening (not set)
  5. ◆ weekly-review — goal review on Fridays
  6. ◆ weekly-advise — automation check every 4 weeks

◆ = ready to enable  ◇ = needs config change first
```

### Step 2: Pick routines

Use AskUserQuestion with multiSelect:

**Question:** "Which routines do you want to activate?"

Options: only the ◆ items (ready to enable). For ◇ items, note what config change is needed.

### Step 3: Configure each selected routine

For each selected routine, confirm cadence:

Use AskUserQuestion:
- Question: "{routine_name} — run at {default_time}?"
- Options:
  1. "Yes, {default_time}"
  2. "Different time (I'll specify)"
  3. "Skip this one"

### Step 4: Register routines

For each confirmed routine, register with the appropriate backend:

**Claude Code schedule:**
```bash
# Example: weekly review on Fridays at 18:00
claude schedule create \
  --name "lot-weekly-review" \
  --schedule "0 18 * * 5" \
  --prompt "/lot goals review" \
  --project "~/Brains/brain"
```

**Local cron:**
```bash
# Example: morning collect at 08:00
# Read vault_path from config.md and plugin_path from the skill's install location.
# Replace {vault_path}, {plugin_path}, and {lot_data_path} with actual resolved values.
(crontab -l 2>/dev/null; echo "0 8 * * * cd {vault_path} && python3 {plugin_path}/scripts/lot_collect.py --json --data-dir {lot_data_path} >> {lot_data_path}/logs/collect.log 2>&1") | crontab -
```

### Step 5: Write heartbeat registry

Write `lot-data/heartbeat.md`:

```yaml
---
id: heartbeat
type: heartbeat
owner: gleb
schema_version: 1
created: '[[20260430]]'
updated: '[[20260430]]'
---

## Active Routines

| ID | Cadence | Backend | Last Run | Status |
|----|---------|---------|----------|--------|
| morning-collect | daily 08:00 | local cron | — | active |
| morning-daily | daily 08:30 | local cron | — | active |
| weekly-review | fri 18:00 | claude schedule | — | active |
| weekly-advise | every 4 weeks | claude schedule | — | active |

## Paused Routines

(none)

## Log

- 2026-04-30: initial heartbeat setup (morning-collect, morning-daily, weekly-review, weekly-advise)
```

## Showing status (`/lot heartbeat`)

Read `heartbeat.md` and check actual routine status:

- For Claude Code schedule: run `claude schedule list` and match by name
- For local cron: run `crontab -l` and grep for lot-related entries
- Compare registry vs. actual: flag routines that are registered but not running, or running but not registered

```
lot · heartbeat · {date}
───────────────────────────────────────
active:
  ◆ morning-collect   daily 08:00   local cron    last: today 08:00
  ◆ morning-daily     daily 08:30   local cron    last: today 08:30
  ◆ weekly-review     fri 18:00     schedule      last: 2026-04-25
  ◆ weekly-advise     4 weeks       schedule      last: never

paused:
  (none)

issues:
  (none)

→ /lot heartbeat add {routine} — add a new routine
→ /lot heartbeat pause {routine} — pause a routine
→ /lot heartbeat run {routine} — trigger now
```

## Adding a routine from lot-advise

When `lot-advise` recommends automating something and the user accepts, it calls heartbeat to register the routine:

1. Advise determines the routine ID and cadence
2. Advise calls: "Register routine `morning-collect` at `08:00` via local cron"
3. Heartbeat writes the cron entry and updates `heartbeat.md`

The user doesn't need to run `/lot heartbeat setup` — advise handles it.

## Manual trigger (`/lot heartbeat run {routine}`)

Run a routine immediately, outside its schedule. Useful for testing.

- For local cron routines: execute the script directly
- For Claude Code schedule routines: invoke the command

## Pause and remove

**Pause** (`/lot heartbeat pause {routine}`):
- Local cron: comment out the crontab entry
- Claude Code schedule: pause the routine
- Update `heartbeat.md`: move from Active to Paused
- The routine still exists, just doesn't fire

**Remove** (`/lot heartbeat remove {routine}`):
- Local cron: delete the crontab entry
- Claude Code schedule: delete the routine
- Update `heartbeat.md`: remove from both tables
- Add to Log: "removed {routine} on {date}"

Both require confirmation via AskUserQuestion.

## Logs

Local cron routines write logs to `lot-data/logs/{routine}.log`. Heartbeat status shows the last line of each log.

Create `lot-data/logs/` directory on first routine registration.

## Integration with other skills

| Skill | Integration |
|-------|-------------|
| `lot-onboard` | After setup, offer: "Want to set up morning routines? Run `/lot heartbeat setup`" |
| `lot-config` | When rhythm changes, suggest updating heartbeat cadences |
| `lot-advise` | Directly registers routines when automation is accepted |
| `lot-daily` | `morning-daily` routine generates the daily note |
| `lot-inbox` | `morning-collect` routine runs headless collection |
| `lot-checkin` | `morning-checkin` and `evening-reflect` routines send Telegram prompts |
| `lot-goals` | `weekly-review` routine triggers goal review |
| `lot-doctor` | Checks heartbeat registry vs. actual cron/schedule state |

## What you do NOT do

- Do not register routines without user confirmation
- Do not modify crontab without showing the entry first
- Do not assume Claude Code schedule is available — check first, fall back to cron
- Do not schedule routines that require interactive input (triage) — only non-interactive operations
- Do not overwrite existing crontab entries — append only
- Do not schedule more than 10 routines (information overload)

## Failure modes

- Claude Code schedule unavailable → offer local cron instead
- Crontab not writable → show the entry, ask user to add manually
- Routine fails at runtime → log the error, don't retry automatically, surface in next `/lot heartbeat` status
- Heartbeat.md missing → create fresh on first run
- Routine registered but not in crontab (removed externally) → flag as "registered but not running" in status
