---
name: lot-checkin
description: Quick morning check-in — energy, intention, blockers, optional habits. Creates a check-in file with structured YAML frontmatter in the portable Lot schema. Calibrated to user profile (energy_peak, current_focus, blocker). Triggers on "/lot checkin", "morning check-in", "drop a lot", "check in".
io_contract:
  reads:
    - "lot-data/profile.md"
    - "lot-data/config.md"
    - "lot-data/habits-registry.md"
    - "lot-data/inbox/*.md"
    - "lot-data/shared/checkins/*.md"
  writes:
    - "lot-data/shared/checkins/{YYYYMMDD}-{HHMM}-checkin-{subtype}.md"
  returns: "path to check-in file + energy trend"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-checkin

2-minute structured check-in. Creates a Markdown file with structured YAML frontmatter — habits and symptoms are Dataview-queryable fields, not free text.

## When to use

- User says `/lot checkin`, "morning check-in", "drop a lot", or "check in"
- Scheduled morning routine (when rhythm is configured)
- Any time the user wants to record their current state

## What you do

### Step 0 — Get date, time, and context

Run `date +"%Y%m%d-%H%M"` and `date +"%Y%m%d"`.

Read (all silent, all fast, skip any that fail):

- `lot-data/profile.md` — for `current_focus`, `blocker`, `energy_peak`, `energy_crash`, `direction`, tone preference
- `lot-data/config.md` — for `tone` setting
- `lot-data/habits-registry.md` — for active habits list (if exists)
- `lot-data/inbox/` — count pending items
- `lot-data/shared/checkins/` — most recent check-in (for comparison)
- Health MCP: `latest_vitals` for HRV, resting HR, sleep last night
- Calendar: today's event count

### Step 1 — Check for lot-data

If `lot-data/shared/checkins/` doesn't exist, tell user to run `/lot onboard` first.

### Step 2 — Ask the user (2-4 questions, tone-adapted)

One question per turn. Respect the tone setting from config.

**Question 1: Energy**

| Tone | Phrasing |
|------|----------|
| `direct` | "Energy? (1-10)" |
| `coaching` | "How are you feeling this morning? (1-10)" |
| `neurodivergent` | "Energy number? (1-10, no explanation needed)" |

Accept a number or word mapping: exhausted=2, tired=3-4, okay=5-6, good=7-8, great=9-10.

**Question 2: Intention**

Use `current_focus` from profile as context — don't repeat it, reference it:

| Tone | Phrasing |
|------|----------|
| `direct` | "Top intention today? (Your focus: {current_focus})" |
| `coaching` | "What would make today a win, given you're working on {current_focus}?" |
| `neurodivergent` | "One thing you'll do today:" |

**Question 3: Blockers** (conditional)

Skip if energy ≥ 7. If `blocker` from profile exists, reference it:

| Tone | Phrasing |
|------|----------|
| `direct` | "Still blocked by {blocker}? Or something new?" |
| `coaching` | "Last time you mentioned {blocker} was in the way. Still there?" |
| `neurodivergent` | "Blocked? (y/n)" |

If no profile blocker exists: "Anything blocking you?"

**Question 4: Habits** (conditional)

Only ask if `lot-data/habits-registry.md` exists with active habits. Ask as a single batch:

| Tone | Phrasing |
|------|----------|
| `direct` | "Quick habit check — exercise? meditation? morning walk? (y/n each)" |
| `coaching` | "Let's check in on your habits — did you {habit1} today?" |
| `neurodivergent` | "Habits: exercise y/n, meditation y/n, walk y/n" |

If energy ≤ 3 and habits have activation_energy levels, only ask about L1 habits. Say: "Low energy day. Just checking the small ones."

Accept batch answers ("y n y") or one at a time.

**Inbox nudge** (not a question — informational)

If `lot-data/inbox/` has pending items, note after the last question: "You have {n} items in your inbox." No action required.

### Step 3 — Write the check-in file

Filename: `{YYYYMMDD}-{HHMM}-checkin-morning.md`

```yaml
---
id: {YYYYMMDD}-{HHMM}-checkin-morning
type: checkin
subtype: morning
owner: {from profile.md}
energy: {1-10}
intention: "{intention text}"
blockers: "{blockers text or none}"
habits:
  exercise: {true/false/null}
  meditation: {true/false/null}
  morning_walk: {true/false/null}
symptoms:
  anxiety: {0-10 or null}
  sleep_quality: {0-10 or null}
health:
  hrv: {value or null}
  resting_hr: {value or null}
  sleep_hours: {value or null}
visibility: shared
nostr_kind: 30101
created: '[[{YYYYMMDD}]]'
---

{Optional additional context}
```

Habits, symptoms, and health sections use the same field IDs as `habits-registry.md`. Fields not asked about or not available = `null`.

Note: the check-in field is `blockers` (plural — what's blocking today, potentially multiple). The profile field is `blocker` (singular — the main structural blocker identified during onboard). These are semantically different: profile.blocker is persistent context, checkin.blockers is today's state.

### Step 4 — Confirm and connect

```
lot · checkin · {YYYY-MM-DD} · {subtype}
───────────────────────────────────────
energy: {N}/10 {trend vs yesterday}
intention: {text}
{if blockers:} blocker: {text}
{if habits:} habits: {done}/{total}
{if health:} hrv: {N}ms · sleep: {N}h
{if inbox:} inbox: {N} pending
───────────────────────────────────────
{if goals match intention:} connects to: {goal title}
```

Energy trend: "↑ from {N}" / "→ same" / "↓ from {N}". No editorializing.

### Subtype handling

- `morning` (default): full check-in as above
- `evening` (Phase 1): reflection — "What worked? What drained you?" + habit completion check
- `midday` (Phase 1): micro-pulse — energy only, 30 seconds

Detect subtype from time of day if not specified:
- Before 12:00 → morning
- 12:00-17:00 → midday
- After 17:00 → evening

Phase 0: morning only. Accept `/lot checkin evening` but respond: "Evening check-ins coming in Phase 1. Running morning format for now."

## Tiers

- **line**: `"checkin saved → {path}"`
- **brief**: energy + intention + trend
- **full**: the complete confirmation block

## What you do NOT do

- Do not ask more than 4 questions (3 without habits)
- Do not give advice or coaching — this is data capture, not a session
- Do not block on missing health data or habits registry — adapt to what's available
- Do not create lot-data/ — tell user to run `/lot onboard`
- Do not ask about habits if no habits-registry.md exists
- Do not ask about L2/L3 habits when energy ≤ 3 (offer L1 alternatives instead)

## Failure modes

- Profile missing → still works, just doesn't reference current_focus/blocker in questions
- Config missing → use `direct` tone as default
- Habits registry missing → skip habit questions entirely
- Health MCP unavailable → skip health enrichment, no error
- No previous check-in → skip trend comparison
