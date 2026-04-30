---
name: lot-daily
description: Set up, generate, and manage daily notes. Helps decide what to track, builds a template from your profile and habits, generates today's note. Integrates with check-ins, inbox, goals, and health data.
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/habits-registry.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/inbox/*.md"
  writes:
    - "lot-data/daily-template.md"
    - "{vault}/Daily/{YYYYMMDD}.md"
  returns: "path to today's daily note"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-daily

Set up and manage daily notes. A daily note is the single page you open each morning — it shows what matters today, what you're tracking, and what happened.

## When to use

- `/lot daily` — generate today's daily note (or open if it exists)
- `/lot daily setup` — configure daily note template (what sections to include)
- `/lot daily template` — show or edit the current template
- First run: if no template exists, runs setup automatically

## CRITICAL: EXECUTION ORDER

**If no `lot-data/daily-template.md` exists, run the setup wizard FIRST.** Do NOT generate a daily note without a template — the user needs to choose what goes in it.

## Setup wizard (`/lot daily setup`)

Interactive setup using AskUserQuestion. Builds a daily note template from the user's Lot data.

### Step 1: Detect existing daily notes

Check if the user already has daily notes:
- Look for `Daily/` folder in the vault (Obsidian convention)
- Check for existing template at `Templates/_Template Daily.md` or similar
- If found: "I see you already have daily notes in `Daily/`. Want to enhance your existing template with Lot data, or create a separate Lot daily note?"

Use AskUserQuestion:
- Options:
  1. "Enhance my existing daily note template" — merge Lot sections into existing template
  2. "Create a new Lot daily note" — separate file, Lot-specific
  3. "Just show me what you'd suggest" — preview without writing

### Step 2: Choose sections

Use AskUserQuestion with multiSelect. Present sections based on what's available in the user's Lot setup:

**Question:** "Which sections should your daily note include?"

**Always available:**
1. "Focus — today's top priority from your profile" (from `profile.md` `current_focus`)
2. "Intentions — space to write what you'll do today"
3. "Notes — free-form capture area"

**Available if configured:**
4. "Habits — checklist from your habits registry" (only if `habits-registry.md` exists)
5. "Goals — active goals with progress" (only if goals exist in `shared/goals/`)
6. "Inbox — pending items count and top 3" (only if inbox is in use)
7. "Health — HRV, sleep, energy from Apple Watch" (only if Health MCP available)
8. "Calendar — today's events" (only if calendar-sync available)
9. "Check-in — structured morning check-in fields" (energy, intention, blockers)
10. "Reflections — evening section for what worked/didn't"

Default selection: Focus, Intentions, Habits (if available), Check-in, Notes.

### Step 3: Choose format

Use AskUserQuestion:

**Question:** "How should habit tracking look in your daily note?"

**Options:**
1. "Checkboxes" — `- [ ] exercise`, `- [ ] meditation` (simple, Obsidian-native)
2. "YAML frontmatter" — structured data in frontmatter, Dataview-queryable (like genome vault pattern)
3. "Both" — YAML for data, checkboxes for visual (recommended if you use Dataview)

Default: Checkboxes (simplest).

### Step 4: Daily note location

Use AskUserQuestion:

**Question:** "Where should daily notes live?"

**Options:**
1. "`Daily/{YYYYMMDD}.md`" — Obsidian convention (detected: you already have this folder)
2. "`lot-data/daily/{YYYYMMDD}.md`" — inside Lot data
3. "Custom path (I'll specify)"

### Step 5: Generate template

Write `lot-data/daily-template.md` — this is the template Lot uses to generate each day's note.

Example template (all sections enabled, YAML+checkboxes format):

```markdown
---
date: '{{date}}'
type: daily
energy: null
intention: ""
blockers: ""
habits:
  exercise: false
  meditation: false
  morning_walk: false
symptoms:
  anxiety: null
  sleep_quality: null
health:
  hrv: null
  sleep_hours: null
tags:
  - daily
---

# {{date}}

## Focus

{{current_focus}}

## Intentions

- 

## Check-in

Energy: /10
Blocker: 

## Habits

- [ ] Exercise
- [ ] Meditation
- [ ] Morning walk

## Goals

{{#each active_goals}}
- {{title}}: {{current}}/{{target}} {{unit}}
{{/each}}

## Inbox

{{inbox_count}} pending items
{{#each top_inbox}}
- {{urgency_marker}} {{subject}} (from: {{source}})
{{/each}}

## Calendar

{{#each today_events}}
- {{time}} {{title}}
{{/each}}

## Notes



## Reflections

What worked:
What didn't:
```

The `{{...}}` placeholders are filled by Lot at generation time. They're NOT Obsidian template syntax — Lot generates the final note with actual values.

Confirm: "Template saved. Run `/lot daily` to generate today's note."

## Generating today's note (`/lot daily`)

### Step 1: Check date

Run `date +"%Y%m%d"` to get today's date.

### Step 2: Check if today's note exists

Look for today's file at the configured path. If it exists:
- Don't overwrite — say "Today's note already exists at {path}."
- Offer to update dynamic sections (goals progress, inbox count, calendar events) without touching user-written content.

### Step 3: Fill template

Read `lot-data/daily-template.md`. For each placeholder:

| Placeholder | Source | How to fill |
|------------|--------|-------------|
| `{{date}}` | `date` command | YYYY-MM-DD |
| `{{current_focus}}` | `profile.md` | `current_focus` field |
| `{{active_goals}}` | `shared/goals/*.md` | Read all active goals, format as list |
| `{{inbox_count}}` | `inbox/*.md` | Count pending files |
| `{{top_inbox}}` | `inbox/*.md` | Top 3 by urgency |
| `{{today_events}}` | calendar-sync or icalBuddy | Today's calendar events |
| `{{hrv}}`, `{{sleep_hours}}` | Health MCP | Latest vitals |
| Habit checkboxes | `habits-registry.md` | Generate one checkbox per active habit |

### Step 4: Write the note

Write to the configured path. If using Obsidian `Daily/` folder, follow existing naming convention.

### Step 5: Confirm

```
lot · daily · {YYYY-MM-DD}
───────────────────────────────────────
created: {path}
sections: focus, habits (3), goals (2), inbox (5 pending), calendar (4 events)
```

## Updating an existing daily note

`/lot daily update` — refresh dynamic sections without overwriting user content.

Read the existing note. Identify sections by `##` headers. For each Lot-managed section:
- **Goals**: re-read goal files, update progress numbers
- **Inbox**: re-count pending items, update top 3
- **Calendar**: re-read events
- **Health**: re-read latest vitals

Leave user-written sections (Notes, Reflections, Intentions) untouched. Never overwrite anything between `## Notes` and the next `##`.

## Integration with other Lot skills

| Skill | How it uses daily notes |
|-------|------------------------|
| `lot-checkin` | Can write check-in data INTO the daily note frontmatter (energy, intention, blockers) instead of a separate file. Config option: `checkin_target: daily-note \| separate-file` |
| `lot-inbox` | Daily note shows inbox count and top items |
| `lot-goals review` | Can read daily note frontmatter for habit/symptom data across days |
| `lot-advise` | Tracks whether daily notes are being created (usage pattern) |
| `lot-heartbeat` | Can schedule daily note generation as a morning routine |

## What you do NOT do

- Do not overwrite existing daily notes — update dynamic sections only
- Do not generate notes for past dates unless explicitly asked
- Do not require all sections — template is modular, user picks what they want
- Do not add sections the user didn't choose in setup
- Do not conflict with existing Obsidian daily note templates — offer to enhance, not replace

## Failure modes

- No template exists → run setup wizard automatically
- Daily note already exists → offer update, don't overwrite
- Profile missing → skip Focus section, use "No focus set" placeholder
- Habits registry missing → skip Habits section
- Health MCP unavailable → skip Health section
- Calendar unavailable → skip Calendar section
