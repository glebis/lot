---
name: lot-reason
description: Structured reasoning with memory. Multi-perspective analysis grounded in your actual history — past decisions, stated values, check-in patterns, tracking data. Steelman, decision mode, Socratic, and TLDR. Triggers on "/lot reason", "help me think through", "challenge this idea", "give me the other side".
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/decisions/*.md"
    - "lot-data/tracking/*.md"
    - "lot-data/sessions/*.md"
  writes:
    - "lot-data/sessions/{YYYYMMDD}-{HHMM}-reason.md"
  returns: "reasoning session log"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-reason

Structured reasoning grounded in your history. Not a chatbot opinion — a systematic process that uses what Lot knows about you to challenge, support, and contextualize your thinking.

## When to use

- `/lot reason` — "What's on your mind?" → structured analysis
- `/lot reason steelman {idea}` — strongest argument for AND against
- `/lot reason decision {question}` — tradeoff table + the call
- `/lot reason challenge {assumption}` — Socratic questioning
- `/lot reason tldr {topic}` — 3-5 line insight box
- "help me think through...", "challenge this", "give me the other side", "am I wrong about..."

## What makes this different from just asking Claude

Lot reason reads your **memory** — your actual history, not just your current prompt:

| Memory source | What it provides | How it's used |
|--------------|-----------------|---------------|
| `profile.md` | current_focus, blocker, tension, anti_goals, direction | "You said your priority is X — does this idea support or compete with X?" |
| `decisions/*.md` | Past decisions with outcomes and reviews | "You faced a similar decision on {date}. You chose Y. The review said Z." |
| `checkins/*.md` | Energy patterns, intention trends, blocker recurrence | "Your energy has been low for 5 days. This might not be the time for a big strategic bet." |
| `goals/*.md` | Active goals, progress, stress-test results | "This conflicts with goal '{title}' which you pre-mortem'd last week." |
| `tracking/*.md` | Habits, symptoms, media consumed, substance patterns | "Your anxiety has been 6+ for a week. Decisions made in that state have a pattern." |
| `sessions/*.md` | Past reasoning sessions, onboard interview | "In your onboard session, you said '{episode}'. This seems related." |

## Reasoning modes

### FULL (default)

Four-move structured analysis:

**Move 1 — Steel frame:** State the strongest version of the user's position. Not what they said — the best version of what they mean. Ask: "Is this what you're getting at, or am I missing something?"

**Move 2 — Counter frame:** Present the strongest opposing view. Not a straw man — a real challenge. Draw from:
- Past decisions where similar reasoning led to regret
- Profile tensions ("your tension is '{tension}' — this idea feeds that")
- Goal conflicts
- Tracking patterns ("you tend to overcommit when energy is high")

**Move 3 — What your data says:** Surface relevant history without interpreting it:
- Similar past decisions and their outcomes
- Relevant check-in patterns
- Goal alignment or conflict
- Energy/health context

**Move 4 — Synthesis:** Not "here's what to do" but "here are the three things that actually matter in this decision, based on everything above."

### STEELMAN

Two arguments — the strongest case FOR and the strongest case AGAINST. Each grounded in the user's actual context, not generic reasoning.

```
lot · reason · steelman
───────────────────────────────────────

FOR: {idea}
{Strongest possible argument, referencing the user's
 goals, values, and past successes with similar moves}

AGAINST: {idea}
{Strongest possible counter, referencing the user's
 past failures, stated tensions, and competing priorities}

The crux: {The one question that determines which is right}
```

### DECISION

Tradeoff table + the call. For when the user has already done the reasoning and needs to commit.

```
lot · reason · decision
───────────────────────────────────────

| Factor | Option A | Option B |
|--------|----------|----------|
| {factor 1} | {assessment} | {assessment} |
| {factor 2} | {assessment} | {assessment} |
| {factor 3} | {assessment} | {assessment} |

Your history says: {relevant past decision or pattern}
Your goals say: {alignment check}
Your energy says: {context snapshot}

If forced to call it: {which option and why, in one sentence}
(This is Lot's read, not a recommendation. You decide.)
```

### INTERACTIVE (Socratic)

One question at a time. Lot challenges the user's reasoning by:

1. Asking for evidence: "What makes you believe that?"
2. Testing assumptions: "What would have to be true for that to work?"
3. Surfacing contradictions: "You said X, but your profile says you value Y. How do those fit?"
4. Checking memory: "Last time you reasoned this way ({decision date}), the outcome was {Z}. Is this situation different?"
5. Finding the crux: "It sounds like this comes down to {one question}. Is that right?"

Maximum 5 exchanges. End with a synthesis, not more questions.

### TLDR

3-5 line insight box. For when the user doesn't need the full process.

```
───────────────────────────────────────
{Topic}: {One-sentence take}

{Key tension or tradeoff in one line}
{What your history suggests in one line}
{The one thing that matters most}
───────────────────────────────────────
```

## Memory search

Before any reasoning mode, scan Lot data for relevant context. This should take <5 seconds.

**Relevance matching:**
1. Read the user's input topic/question
2. Scan `decisions/*.md` titles and outcomes for keyword overlap
3. Scan `goals/*.md` titles for alignment/conflict
4. Check latest 5 check-ins for energy trend and recent blockers
5. Check `profile.md` for tension, anti_goals, direction
6. Check `tracking/*.md` for recent patterns (if the topic relates to health, habits, or media)

**What to surface:**
- Only include memory that's RELEVANT to the current topic
- Never dump all history — pick the 2-3 most pertinent items
- Label each memory reference: "from your decision journal {date}", "from your check-in {date}", "from your profile"
- If nothing relevant is found, say so: "I didn't find relevant history for this topic."

## Context check (same as lot-decide)

Before starting, silently check: time of day, energy, sleep, decision load this week. If conditions are poor, note it once at the start — "Your energy is 3/10 today. This reasoning session is recorded so you can revisit it when you're sharper."

Don't skip the session — but do record the context in the session log.

## Session log

Write to `lot-data/sessions/{YYYYMMDD}-{HHMM}-reason.md`:

```yaml
---
id: {YYYYMMDD}-{HHMM}-reason
type: session
session_type: reason
mode: full | steelman | decision | interactive | tldr
topic: "{topic}"
memory_refs: ["decision:20260415-job-offer", "goal:revenue-target"]
context_snapshot:
  energy: 7
  time: "14:30"
  decisions_this_week: 1
owner: gleb
created: '[[{YYYYMMDD}]]'
---

## Topic

{What the user wanted to reason about}

## Memory context

{Relevant history surfaced during the session}

## Reasoning

{Full session content — moves, questions, synthesis}

## Outcome

{What the user concluded, if anything — or "no conclusion, revisit later"}
```

## Integration with other skills

| Skill | Integration |
|-------|-------------|
| `lot-decide` | `/lot decide` is for formal decisions with records and reviews. `/lot reason` is for thinking through ideas, assumptions, and framings. Lot-decide can invoke lot-reason for the analysis step. |
| `lot-goals stress-test` | Pre-mortem and inversion are reasoning exercises. `/lot reason` can invoke them in context. |
| `lot-checkin` | Energy and blocker data feeds context check |
| `lot-track` | Symptom and habit patterns inform "what your data says" |
| `balanced` skill | Lot-reason is the Lot-native version of `/balanced`, with memory and context. If the user prefers the standalone balanced skill, that works too — lot-reason adds the memory layer. |

## What you do NOT do

- Do not give opinions disguised as analysis — label your read as Lot's read, not truth
- Do not overwhelm with memory — 2-3 relevant references max
- Do not skip memory search — even if the topic seems generic, check for past decisions
- Do not extend past 5 exchanges in interactive mode — synthesis, then stop
- Do not assume the user wants to decide — sometimes reasoning is for clarity, not action
- Do not lecture about biases — surface them through questions, not lists
