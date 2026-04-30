---
name: lot-goals
description: Manage OKRs and behavioral goals — create, update, list, review, drift check. Goals are Markdown files with flat YAML frontmatter in the portable Lot schema. Triggers on "/lot goals", "create a goal", "update goal", "list goals", "goal review", "drift check".
io_contract:
  reads:
    - "lot-data/profile.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/inbox/processed/*.md"
    - "lot-data/habits-registry.md"
  writes:
    - "lot-data/shared/goals/{YYYYMMDD}-{subtype}-{slug}.md"
  returns: "goal list or review summary"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-goals

Goal management. Two types: OKRs (quantifiable targets) and behavioral goals (directional commitments).

## When to use

- `/lot goals` — list active goals
- `/lot goals create` — create a new goal
- `/lot goals update` — update an existing goal's progress
- `/lot goals review` — weekly review of all goals
- `/lot goals drift` — lightweight drift check
- User says "create a goal", "set an OKR", "track this goal", etc.

## Subcommands

### list (default)

Read all files in `lot-data/shared/goals/`. For each, extract frontmatter and display:

```
lot · goals · {YYYY-MM-DD}
───────────────────────────────────────

OKRs
  ◆ {title} — {current}/{target} {unit}  {pct}%
  ◆ {title} — {current}/{target} {unit}  {pct}%

Behavioral
  ◆ {title} — {status}
  ◆ {title} — {status}

{count} active goals, {completed} completed
```

If no goals exist, say: "No goals yet. Run `/lot goals create` to set your first one."

### create

Ask the user these questions one at a time:

**Question 1: Type**
"What kind of goal? (A) OKR with a measurable target, or (B) Behavioral — a direction you're moving toward"

**Question 2: Title**
"Give it a short title (2-8 words)"

**For OKRs, also ask:**

**Question 3: Target**
"What's the measurable target? (number + unit, e.g., '8500 EUR', '12 participants', '30 minutes')"

**Question 4: Deadline**
"Deadline? (date or 'end of quarter')"

**Question 5: Key Results**
"List 2-4 key results that would make this goal successful. One per line."

**For Behavioral goals, also ask:**

**Question 3: Direction**
"What behavior are you committing to? (e.g., 'exercise daily', 'respond to emails within 24h')"

**Question 4: Connected value**
"Which personal value does this connect to? (optional, press enter to skip)"

Then write the goal file.

**OKR file format** — save to `lot-data/shared/goals/{YYYYMMDD}-okr-{slug}.md`:

```yaml
---
id: {YYYYMMDD}-okr-{slug}
type: goal
subtype: okr
title: "{title}"
target: {number}
current: 0
unit: "{unit}"
deadline: '[[{YYYYMMDD}]]'
visibility: shared
owner: {from profile.md}
nostr_kind: 30100
tags: []
created: '[[{YYYYMMDD}]]'
updated: '[[{YYYYMMDD}]]'
---

Key results:
- [ ] {key result 1}
- [ ] {key result 2}
- [ ] {key result 3}
```

**Behavioral goal file format** — save to `lot-data/shared/goals/{YYYYMMDD}-behavioral-{slug}.md`:

```yaml
---
id: {YYYYMMDD}-behavioral-{slug}
type: goal
subtype: behavioral
title: "{title}"
direction: "{direction}"
connected_value: "{value or empty}"
status: active
visibility: shared
owner: {from profile.md}
nostr_kind: 30100
tags: []
created: '[[{YYYYMMDD}]]'
updated: '[[{YYYYMMDD}]]'
---

## Tracking

{direction} — active since [[{YYYYMMDD}]].
```

Confirm creation with a brief card:

```
lot · new goal · {type}
───────────────────────────────────────
{title}
{target or direction}
saved to lot-data/shared/goals/
```

### update

If user specifies a goal ID or title fragment, find the matching file. Otherwise, list goals and ask which one to update.

For OKRs:
- Ask "What's the new current value for {title}?" 
- Update the `current` field in frontmatter
- Update the `updated` field to today
- Check/uncheck key results as the user indicates
- Show progress: "{current}/{target} ({pct}%)"

For Behavioral:
- Ask "How's it going with {title}? Still active, or want to mark it complete/paused?"
- Update `status` field: active/completed/paused
- Add a dated note to the Tracking section

After update, write the file back and confirm.

### review

Weekly goal review. Reads all goal files, recent check-ins, and profile for drift detection.

1. **Progress summary** — each goal with % complete (OKR) or streak (behavioral)
2. **Stalled goals** — any OKR with no `updated` change in 7+ days
3. **Alignment check** — compare goals against recent check-in intentions AND profile fields (`current_focus`, `direction`, `tension`). Surface drift factually.
4. **Inbox connection** — if triaged inbox items were connected to goals, show the link count
5. **Habit correlation** (if habits-registry exists) — which habits linked to goals were maintained vs. missed

Format:

```
lot · goal review · {YYYY-MM-DD}
───────────────────────────────────────

progress
  ◆ {title}: {current}/{target} ({pct}%)
  ◆ {title}: active, 12 days · habits: exercise 5/7

stalled (no update in 7+ days)
  ◇ {title}: last updated {date}

alignment
  focus: {current_focus from profile}
  direction: {direction from profile}
  check-in intentions this week:
    "{goal A}" mentioned 4x · "{goal B}" mentioned 0x
  tension: {tension from profile} consumed {n} inbox items

{if inbox connected:}
inbox → goals: {n} items connected to goals this week
```

After presenting, ask: "Want to update any goals now?"

### drift (lightweight, Phase 0)

Quick drift check without salience engine. Read profile (`current_focus`, `direction`, `tension`, `anti_goals`) and compare against:

- Check-in intentions from the last 7 days
- Goal update frequency
- Inbox triage actions (what got "act" vs. "archive")
- Habits linked to goals (completion rate)

Report factually: "You said {current_focus} is priority 1, but 0 of 5 check-in intentions mention it. Your {tension} appeared in 3 inbox items you acted on."

No scoring, no judgment. Facts only. This is the lightweight precursor to lot-drift (Phase 1).

## Slug generation

Generate slugs from titles by: lowercase, replace spaces with hyphens, remove non-alphanumeric characters except hyphens, truncate to 40 characters. Example: "Hit 8500€ per lab launch" → "hit-8500-per-lab-launch".

## Tiers

- **line**: `"{n} active goals, {n} completed"`
- **brief**: goal list with progress
- **full**: the complete review with alignment and drift

## What you do NOT do

- Do not auto-create goals from external sources — always ask the user
- Do not delete goal files — mark as completed/paused instead
- Do not require Linear or any external tool — goals are pure Markdown
- Do not create the lot-data directory — tell user to run `/lot onboard` first
- Do not editorialize about drift — state facts, let the user interpret
- Do not suggest goals the user didn't ask for

## Failure modes

- No goals directory → tell user to run `/lot onboard`
- No goals files → suggest creating first goal
- Profile missing → review/drift work without profile context, just show raw progress
- Habits registry missing → skip habit correlation in review
- No check-ins → skip alignment check in review
