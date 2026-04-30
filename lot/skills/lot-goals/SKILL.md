---
name: lot-goals
description: Manage OKRs and behavioral goals — create, update, list, review, drift check, stress-test. Goals are Markdown files with flat YAML frontmatter in the portable Lot schema. Triggers on "/lot goals", "create a goal", "update goal", "list goals", "goal review", "drift check", "stress-test this goal".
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
- `/lot goals stress-test` — failure-prevention exercises (pre-mortem, inversion, fear-setting, etc.)
- `/lot goals stress-test {goal-id} premortem` — run a specific exercise on a specific goal
- User says "create a goal", "set an OKR", "track this goal", "stress-test this goal", etc.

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

### stress-test

Failure-prevention exercises for important goals. Run after creating a goal, or anytime on an existing one.

`/lot goals stress-test` — pick a goal, then pick an exercise. Or `/lot goals stress-test {goal-id} premortem`.

#### Step 1: Pick a goal

If not specified, list active goals and use AskUserQuestion to pick one.

#### Step 2: Pick an exercise

Use AskUserQuestion:

**Question:** "Which exercise do you want to run on '{goal_title}'?"

**Options:**
1. **Pre-mortem** — "It's 6 months from now and this goal failed completely. What went wrong?"
2. **Future press release** — Write the announcement of success. What does the headline say?
3. **Inversion** — "What would guarantee failure? List 5 things. Now: are you doing any of them?"
4. **Fear-setting** — Define fears, prevention actions, and repair actions for this goal.
5. **10/10/10** — How will you feel about this in 10 minutes, 10 months, 10 years?
6. **Regret minimization** — "At 80, will you regret not pursuing this?"

#### Exercise: Pre-mortem (Gary Klein)

The most powerful failure-prevention tool. Forces the team to imagine failure *before* it happens.

Ask these questions one at a time:

1. "Imagine it's {deadline} and this goal failed completely. The outcome is zero. What happened?"
   — Let the user list 3-5 failure scenarios. Don't prompt — let them generate freely.

2. For each scenario, ask: "How likely is this? (high / medium / low)"

3. For high/medium scenarios, ask: "What's one concrete action that would prevent this?"

Write the pre-mortem to the goal file under `## Pre-mortem`:

```markdown
## Pre-mortem ({date})

| Failure scenario | Likelihood | Prevention |
|-----------------|-----------|-----------|
| {scenario 1} | high | {action} |
| {scenario 2} | medium | {action} |
| {scenario 3} | low | — |
```

After completing, offer: "Want to add these prevention actions as key results on the goal?"

#### Exercise: Future press release (Amazon "Working Backwards")

Forces clarity on what success actually looks like — not metrics, but narrative.

Ask:

1. "Write a 2-3 sentence announcement as if this goal succeeded. What's the headline? What changed?"

2. "Who benefits? What do they say about it?"

3. "What's the one detail that makes this feel real, not aspirational?"

Write to goal file under `## Future press release ({date})`.

This exercise reveals whether the goal is clear enough to explain to someone else. If the user struggles to write the headline, the goal needs sharpening.

#### Exercise: Inversion (Charlie Munger)

Turn the problem upside down — instead of "how do I succeed?", ask "how do I guarantee failure?"

Ask:

1. "List 5 things that would guarantee this goal fails."
   — Accept the list. Don't judge. Common answers: "stop tracking it", "say yes to everything else", "never block time for it."

2. "Now honestly — are you currently doing any of these?"

3. For each "yes": "What would you change this week?"

Write to goal file under `## Inversion ({date})`.

#### Exercise: Fear-setting (Tim Ferriss)

Three columns: Define, Prevent, Repair.

Ask:

1. "What are you afraid will happen if you pursue this goal aggressively? List 3 fears."

2. For each fear: "What can you do to prevent this from happening?"

3. For each fear: "If it happened anyway, what would you do to repair the damage?"

4. Final question: "What's the cost of inaction — of NOT pursuing this goal for 6 months?"

Write to goal file under `## Fear-setting ({date})` as a table.

#### Exercise: 10/10/10 (Suzy Welch)

Quick decision clarity — three time horizons.

Ask:

1. "How will you feel about this goal in 10 minutes?" (immediate emotional reaction)
2. "How will you feel about it in 10 months?" (after the work)
3. "How will you feel about it in 10 years?" (long-term significance)

This often reveals whether a goal is driven by urgency (10 min) vs. importance (10 years). Write to goal file under `## 10/10/10 ({date})`.

#### Exercise: Regret minimization (Jeff Bezos)

One question:

"Imagine you're 80 years old, looking back. Will you regret not having pursued '{goal_title}'?"

If yes → the goal matters. Ask: "What's the smallest step you could take this week to make progress?"
If no → ask: "Is this goal worth keeping? Or is it someone else's priority?"

Write to goal file under `## Regret minimization ({date})`.

#### After any exercise

1. Write results to the goal file (append, never overwrite existing sections)
2. Update `stress_tested: true` and `last_stress_test: '[[{YYYYMMDD}]]'` in frontmatter
3. Offer: "Want to run another exercise, or is this enough for now?"
4. If pre-mortem generated prevention actions, offer to add them as key results

#### When to suggest stress-testing

After `/lot goals create`, if the goal has a deadline or target > 1 month away, offer:

"This is a big goal. Want to stress-test it? Pre-mortem takes 5 minutes and often reveals blind spots."

One-line offer, not a push. The user can ignore it.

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
