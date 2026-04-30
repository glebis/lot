---
name: lot-advise
description: Analyze Lot usage patterns and suggest which workflows to automate, which to simplify, and which to drop. Uses the Automation Decision Matrix (Frequency x Time x Error Cost x Longevity). Tracks last run and nudges the user when enough new data exists.
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/inbox/*.md"
    - "lot-data/inbox/processed/*.md"
    - "lot-data/inbox/eval/*.md"
    - "lot-data/sessions/*.md"
    - "lot-data/advise/*.md"
  writes:
    - "lot-data/advise/{YYYYMMDD}-advise.md"
    - "lot-data/config.md (last_advise field)"
  returns: "list of recommendations with scores"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-advise

Reviews how the user actually uses Lot and suggests what to automate, simplify, or stop doing. Powered by the Automation Decision Matrix (Frequency x Time x Error Cost x Longevity).

## When to use

- User runs `/lot advise` explicitly
- Proactively suggested by other skills (see §Nudge logic)

## What makes this different from generic automation advice

This skill doesn't ask the user to estimate frequency and time — it **reads the data**. Check-in count, inbox volume, triage patterns, goal update frequency, session history — all measured, not guessed.

## What you do

### Step 1 — Gather usage data

Read all Lot data silently. Compute:

| Metric | Source | How to compute |
|--------|--------|---------------|
| Check-in frequency | `shared/checkins/*.md` | Count files per week, identify gaps |
| Check-in duration | Session logs with `session_type: checkin` | Estimate from timestamps if available |
| Inbox collect frequency | `inbox/` + `inbox/processed/` | How often new items appear |
| Inbox triage patterns | `inbox/processed/*.md` | Action distribution (act/schedule/delegate/archive), avg items per triage session |
| Goal update frequency | `shared/goals/*.md` `updated` field | Days between updates per goal |
| Goal review frequency | Session logs with `session_type: review` | How often review runs |
| Stale goals | Goals with `updated` older than 14 days | Count |
| Habits completion rate | Check-in frontmatter `habits.*` fields | % true vs false per habit |
| Data sources used | `scan.md` | Which sources are available vs. actually useful |
| Skills invoked | Session logs | Which Lot commands the user actually runs |
| Last advise run | `config.md` `last_advise` field | Date, or null if never |

### Step 2 — Score workflows

For each workflow the user has interacted with, compute an Automation Decision Matrix score:

**Score = Frequency × Time × Error Cost × Longevity**

But instead of asking the user, pre-fill from data:

| Dimension | How to estimate from data |
|-----------|--------------------------|
| **Frequency** | Count from file timestamps. Daily=5, weekly=3, monthly=1, rarely=0 |
| **Time** | Estimate from session duration or file count per session. Hours=5, 30-120min=3, 5-30min=1, <5min=0 |
| **Error Cost** | Infer from type: goals/drift = 3 (annoying if wrong), inbox triage = 1 (negligible), check-in = 1 |
| **Longevity** | If the user has done it for 2+ weeks, assume years=5. Less than a week, assume months=3 |

### Step 3 — Generate recommendations

For each workflow, produce a recommendation:

| Score | Recommendation |
|-------|---------------|
| > 40 | **AUTOMATE NOW** — set up scheduled routine, suggest specific command |
| 20-40 | **SIMPLIFY** — reduce steps, batch, or partially automate |
| < 20 | **KEEP MANUAL** or **CONSIDER DROPPING** if the user rarely does it |

Also check for these patterns:

| Pattern | Signal | Recommendation |
|---------|--------|---------------|
| Check-in gaps | >3 days without check-in, happened 2+ times | "You skip check-ins mid-week. Switch to telegram pings, or reduce to 3x/week?" |
| Inbox overflow | >15 pending items | "Inbox is piling up. Add auto-archive rules? Run eval?" |
| Stale goals | Goal not updated in 14+ days | "Goal '{title}' hasn't moved. Pause it, update it, or drop it?" |
| Habit drop-off | Habit completion <30% over 2 weeks | "You're not doing {habit}. Lower the target, switch to L1, or remove it?" |
| Unused sources | Source in scan.md marked available but no inbox items from it | "You have {source} connected but never triage items from it. Remove from collect_sources?" |
| Triage bias | >70% of items from one source get archived | "You archive most {source} items. Add auto-archive rule?" |
| Manual repetition | User runs the same command daily at the same time | "You run /lot checkin every morning around {time}. Set up a scheduled routine?" |
| Config drift | User changed tone/depth 3+ times | "You've changed {setting} several times. Current value working for you?" |

### Step 4 — Present recommendations

Use AskUserQuestion for each recommendation that requires a decision.

```
lot · advise · {date}
───────────────────────────────────────
Last run: {date or "never"}
Data analyzed: {n} check-ins, {n} inbox items, {n} goals

Recommendations:

  1. AUTOMATE: Morning inbox collect (score: 75)
     You triage inbox every morning. Set up scheduled collect at {rhythm_morning}?
     → Yes, schedule it / No, keep manual

  2. SIMPLIFY: Weekly goal review (score: 25)
     You review goals weekly but only update 1 of 4. Pause stale goals first?
     → Show stale goals / Skip

  3. DROP: Evening check-in (score: 8)
     You've done 2 evening check-ins in 3 weeks. Remove from rhythm?
     → Yes, remove / No, keep trying

  4. NOTICE: Habit drop-off
     Exercise completion: 2/14 days. Lower target or switch to L1?
     → Lower to 3x/week / Switch to L1 / Keep daily
```

### Step 5 — Apply accepted recommendations

For each accepted recommendation:

- **AUTOMATE**: register a scheduled routine (Claude Code `schedule` or Hermes cron). Record in config.md.
- **SIMPLIFY**: update config.md settings, adjust habits-registry, pause goals.
- **DROP**: remove from rhythm, archive goals, remove collect sources.
- **NOTICE**: update habits-registry targets, adjust check-in questions.

All changes are logged in `lot-data/advise/{YYYYMMDD}-advise.md`:

```yaml
---
id: {YYYYMMDD}-advise
type: advise
items_analyzed: 47
recommendations_made: 4
recommendations_accepted: 3
recommendations_rejected: 1
owner: gleb
created: '[[{YYYYMMDD}]]'
---

## Recommendations

1. AUTOMATE: Morning inbox collect (score: 75) → ACCEPTED
   Action: scheduled routine created, daily at 08:00

2. SIMPLIFY: Weekly goal review (score: 25) → ACCEPTED
   Action: paused 2 stale goals

3. DROP: Evening check-in (score: 8) → ACCEPTED
   Action: removed rhythm_evening from config

4. NOTICE: Habit drop-off (exercise 2/14) → REJECTED
   Reason: user wants to keep trying
```

### Step 6 — Update last_advise timestamp

Write `last_advise: '[[{YYYYMMDD}]]'` to `lot-data/config.md` frontmatter.

## Nudge logic

Other Lot skills should suggest `/lot advise` when conditions are met. This is NOT automatic — just a one-line suggestion at the end of output.

### When to nudge

| Skill | Condition | Nudge |
|-------|-----------|-------|
| `lot-checkin` | `last_advise` is null (never run) AND user has 10+ check-ins | "You've been using Lot for a while. Run `/lot advise` to see what could be automated?" |
| `lot-checkin` | `last_advise` is older than 30 days AND user has 20+ check-ins since last advise | "It's been a month since your last advise session. Run `/lot advise` to tune your setup?" |
| `lot-goals review` | 2+ stale goals detected | "Some goals are stale. `/lot advise` can help you decide what to keep, pause, or automate." |
| `lot-inbox eval` | Eval found 3+ automation candidates | "Inbox eval found patterns. `/lot advise` can score them and set up automations." |
| `lot-inbox triage` | User has triaged 50+ items total and never run advise | "You've triaged 50 items. `/lot advise` can spot patterns and suggest auto-archive rules." |

### How to nudge

One line at the very end of the skill's output, after the main content. Never interrupt the flow.

Format: `"→ suggestion: /lot advise — {reason}"`

Never nudge twice in a row. If the user dismissed a nudge (ran the skill again without running advise), don't nudge again for 7 days.

Track nudge state in config.md:
```yaml
last_advise: '[[20260430]]'
last_advise_nudge: '[[20260430]]'
advise_nudge_dismissed: false
```

## Minimum data requirements

Do NOT run advise if the user has fewer than:
- 5 check-ins, OR
- 7 days of Lot usage

Say: "Not enough data yet. Use Lot for a week, then run `/lot advise` to see what to tune."

## What you do NOT do

- Do not auto-apply recommendations — always ask
- Do not score workflows the user hasn't interacted with
- Do not suggest automating things that are already automated
- Do not nudge more than once per 7 days
- Do not make the user feel bad about low completion rates — frame as tuning, not failure
- Do not run advise during onboarding — wait until the user has actual usage data
