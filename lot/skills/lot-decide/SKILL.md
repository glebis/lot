---
name: lot-decide
description: Context-aware decision support. Wraps the decision-toolkit with Lot data — checks energy, time of day, health state, and recent cognitive load before helping you decide. Includes decision journal with automatic review scheduling. Triggers on "/lot decide", "help me decide", "I need to make a decision".
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/decisions/*.md"
  writes:
    - "lot-data/decisions/{YYYYMMDD}-{slug}.md"
  returns: "decision record with context snapshot"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-decide

Context-aware decision support. Before helping you think through a decision, Lot checks whether NOW is a good time to decide — and tells you honestly if it isn't.

## When to use

- `/lot decide` — start a decision session
- `/lot decide journal` — review past decisions and their outcomes
- `/lot decide review` — check decisions due for 6-month review
- "help me decide", "I need to make a decision", "should I..."

## CRITICAL: Check context BEFORE the decision

**Step 0 — always runs first, silently.** Read current state from Lot data and environment:

### Context snapshot

| Signal | Source | What to check |
|--------|--------|---------------|
| **Time of day** | `date +"%H"` | Before 10:00 or after 20:00 = caution zone for big decisions |
| **Energy** | Latest check-in `energy` field | ≤4 = low, flag it |
| **Sleep** | Latest check-in `health.sleep_hours` or Health MCP | <6h = impaired judgment |
| **HRV** | Latest check-in `health.hrv` or Health MCP | Significant drop from baseline = stressed |
| **Decision load** | Count decisions in `lot-data/decisions/` from last 7 days | ≥3 this week = decision fatigue risk |
| **Cognitive load** | Today's check-in `blockers`, inbox pending count | High blockers + full inbox = distracted |
| **Caffeine window** | If profile has `energy_crash` time and current time is near it | Post-crash = reduced executive function |

### Context warning

If ANY of these fire, show a warning BEFORE starting the decision process:

```
lot · decide · context check
───────────────────────────────────────
⚠ Before we start:

  · Energy: 3/10 (from today's check-in)
  · Sleep: 5.2h last night
  · You've made 3 decisions this week already
  · It's 21:30 — late for big decisions

This doesn't mean you can't decide now, but research
shows these factors affect judgment. Options:

  1. Continue anyway (I'll note the context in the record)
  2. Just capture the decision for tomorrow morning
  3. Do a quick version (gut check only, no deep analysis)
```

Use AskUserQuestion with these 3 options.

If ALL signals are green, skip the warning and proceed directly.

**The warning is not gatekeeping.** It's information. The user can always continue. But the decision record will include the context snapshot — so in 6 months when reviewing, they can see "I made this at 11pm on 5 hours of sleep after 4 other decisions that week."

## Decision process

### Step 1: What's the decision?

Ask: "What are you trying to decide?"

Accept free text. Then use AskUserQuestion to classify:

**Question:** "What type of decision is this?"

**Options:**
1. "Go/No-Go" — should I do this or not?
2. "Which one" — choosing between 2+ options
3. "How much" — resource allocation (time, money, attention)
4. "When" — timing decision
5. "Not sure yet" — I need help framing it

### Step 2: Choose framework

Based on decision type and user's config `framework` setting, suggest the most appropriate tool:

| Decision type | Suggested frameworks |
|--------------|---------------------|
| Go/No-Go | First principles test, fear-setting, regret minimization |
| Which one | Weighted matrix, scenario analysis, opportunity cost |
| How much | Opportunity cost calculator, 10/10/10 |
| When | Timing assessment, reversibility check |
| Not sure | Problem framing questions first, then re-classify |

Use AskUserQuestion:

**Question:** "Which approach?"

**Options** (2-3 from the table above, plus):
- "Quick gut check" — just the 3 essential questions, 2 minutes
- "Full analysis" — all frameworks, 15-20 minutes

### Step 3: Run the framework

#### Quick gut check (2 min)

Three questions only:

1. "If you had to decide right now with no more information, what would you choose?"
2. "What's the one thing that could make you regret this choice?"
3. "Will this matter in 10 years?"

Write the answers and move to Step 5.

#### Full analysis

Run through the selected frameworks from the decision-toolkit. Key additions from Lot:

**Bias check with profile context:**
- If profile has `tension` field → "Your tension is '{tension}'. Is that influencing this decision?"
- If profile has `anti_goals` → "You said you'd stop '{anti_goal}'. Does this decision align with that?"
- If recent check-ins show declining energy → "Your energy has been trending down. Are you deciding from depletion or clarity?"

**Stakeholder check with People data:**
- If the decision involves people in `People/` → pull context from their notes
- "Your last interaction with @Person was {date}. What {context}."

**Goal alignment check:**
- Read active goals from `lot-data/shared/goals/`
- "Does this decision support any of your current goals? Or compete with them?"

### Step 4: Capture alternatives

Always ask: "What alternatives did you seriously consider and reject?"

This is from your Decision Journal template — the rejected alternatives are as important as the chosen one, because in 6 months you need to know what you decided AGAINST.

### Step 5: Write decision record

Write to `lot-data/decisions/{YYYYMMDD}-{slug}.md`:

```yaml
---
id: {YYYYMMDD}-{slug}
type: decision
title: "{decision title}"
decision_type: go-no-go | which-one | how-much | when
outcome: "{what was decided}"
framework_used: [first-principles, fear-setting]
confidence: high | medium | low
reversible: true | false
review_date: '[[{YYYYMMDD+180}]]'
context_snapshot:
  time: "21:30"
  energy: 3
  sleep_hours: 5.2
  decisions_this_week: 3
  hrv: 45
  inbox_pending: 12
stress_tested: false
owner: gleb
visibility: private
created: '[[{YYYYMMDD}]]'
---

## Decision

{What was decided and why — 2-3 sentences}

## Context

{The problem statement or frame}

## Variables

{Key factors that govern the situation}

## Alternatives considered

{What was seriously considered and rejected, with reasons}

## Expected outcome

{What I expect to happen and estimated probability}

## Risks

{What could go wrong — from pre-mortem or bias check}

## Review

**Review date:** [[{YYYYMMDD+180}]]

What happened:
What I learned:
```

### Step 6: Offer follow-ups

After saving the decision record:

1. "Want to stress-test this? `/lot goals stress-test` works on decisions too." (if the decision created or affects a goal)
2. "I'll remind you to review this in 6 months." (if heartbeat is configured, register a review reminder)
3. "Want to link this to a goal?" (if the decision supports an existing goal)

## Decision journal (`/lot decide journal`)

List all decisions from `lot-data/decisions/`, sorted by date:

```
lot · decision journal · {date}
───────────────────────────────────────
decisions:
  · {date} {title} — {outcome} (confidence: {level})
  · {date} {title} — {outcome} (confidence: {level})
  · {date} {title} — {outcome} (confidence: {level})

due for review:
  · {title} (decided {date}, review due {review_date})

stats:
  total: {n} · this month: {n}
  avg confidence: {level}
  avg decisions/week: {n}
```

## Decision review (`/lot decide review`)

Find decisions where `review_date` has passed. For each:

1. Read the original decision record
2. Show the context snapshot: "You decided this at {time} with energy {n}/10 and {sleep}h sleep"
3. Ask: "What happened? Did the expected outcome materialize?"
4. Ask: "What would you do differently knowing what you know now?"
5. Update the `## Review` section in the decision file
6. Add `reviewed: true` and `review_date_actual: '[[{today}]]'` to frontmatter

This creates a feedback loop — over time, you learn which conditions produce your best decisions.

## Integration with other Lot skills

| Skill | Integration |
|-------|-------------|
| `lot-checkin` | Energy + health data feeds context snapshot |
| `lot-goals` | Goal alignment check, stress-test handoff |
| `lot-heartbeat` | 6-month review reminders as scheduled routines |
| `lot-advise` | Decision frequency feeds automation advisor |
| `lot-inbox` | Inbox items requiring decisions link to decision records |
| `lot-audit` | Audit can check for unreviewed decisions past review_date |

## What you do NOT do

- Do not decide for the user — illuminate, don't choose
- Do not skip the context check — always run Step 0
- Do not gatekeep — if user wants to continue despite warnings, let them
- Do not make the user feel bad about deciding under poor conditions — just record it
- Do not require all frameworks — quick gut check is valid
- Do not lose the alternatives — always capture what was rejected
