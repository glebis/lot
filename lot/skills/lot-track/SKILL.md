---
name: lot-track
description: Track anything — habits (good or bad), media consumed, substances, symptoms, metrics, or custom items. Quick-add tracking with natural language. Queryable via Dataview. Triggers on "/lot track", "track this", "log that I", "I just watched", "I just read".
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/habits-registry.md"
    - "lot-data/shared/checkins/*.md"
    - "lot-data/tracking/*.md"
  writes:
    - "lot-data/habits-registry.md"
    - "lot-data/tracking/{YYYYMMDD}-tracking.md"
    - "lot-data/shared/checkins/*.md (frontmatter update)"
  returns: "confirmation of tracked item"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-track

Track anything with natural language. No setup required — just tell Lot what happened and it records it in the right place.

## When to use

- `/lot track` — interactive: "what do you want to track?"
- `/lot track exercise 30min` — quick log
- `/lot track coffee` — increment a counter
- `/lot track read "Thinking Fast and Slow" 3/10 chapters` — media progress
- `/lot track mood 7` — scale value
- `/lot track smoked 2` — substance with count (no judgment)
- "I just watched...", "I just read...", "I just finished..." — natural language
- `/lot track add {name}` — add a new item to the tracking registry
- `/lot track list` — show all tracked items and recent values
- `/lot track stats {item}` — show trends for a specific item

## Design principles

1. **Zero friction** — `/lot track coffee` is a complete command. No forms, no setup.
2. **No judgment** — tracking bad habits is as easy as good ones. The system records, it doesn't lecture.
3. **Natural language** — "I went for a run" = exercise logged. "Read 50 pages of X" = reading progress.
4. **Everything in one registry** — habits, media, substances, symptoms, custom items all live in `habits-registry.md`.
5. **Queryable** — all tracking data lands in YAML frontmatter, Dataview-ready.

## How tracking works

### Quick track (one command)

Parse natural language into: item ID + value + optional notes.

| Input | Parsed as |
|-------|-----------|
| `/lot track exercise 30min` | `exercise: 30` (minutes) |
| `/lot track coffee` | `caffeine_count: +1` (increment) |
| `/lot track mood 7` | `mood: 7` (scale) |
| `/lot track smoked 2` | `cannabis_joints: 2` (count) |
| `/lot track read "Atomic Habits" 120/280` | media entry: title, progress |
| `/lot track weight 78.5` | `weight: 78.5` (metric) |
| `/lot track no alcohol` | `alcohol: false` (boolean, streak) |
| `/lot track anxiety 4` | `anxiety: 4` (symptom scale) |

If the item is already in `habits-registry.md`, use its ID and type. If not, ask: "I don't have '{item}' in your registry. Want to add it?" Then classify it.

### Where data is stored

Two destinations depending on type:

**Daily tracking file** (`lot-data/tracking/{YYYYMMDD}-tracking.md`):
One file per day. Accumulates all tracking entries. YAML frontmatter + body notes.

```yaml
---
date: '{YYYYMMDD}'
type: tracking
habits:
  exercise: 30
  meditation: true
  morning_walk: true
  alcohol: false
symptoms:
  anxiety: 4
  sleep_quality: 7
substances:
  caffeine_count: 2
  cannabis_joints: 0
metrics:
  weight: 78.5
  steps: 8432
media:
  - title: "Atomic Habits"
    type: book
    progress: "120/280"
    rating: null
  - title: "The Bear S03E02"
    type: tv
    progress: "S03E02"
    rating: 8
custom:
  deep_work_hours: 3.5
owner: gleb
---

## Notes

- 14:30 Went for a run in Tiergarten, 5k
- 20:00 Finished chapter 8 of Atomic Habits
```

**Check-in frontmatter** (if a check-in exists for today):
Also update today's check-in file's `habits.*` and `symptoms.*` fields to keep both in sync.

### Adding new items (`/lot track add`)

Use AskUserQuestion:

**Question:** "What kind of item is '{name}'?"

**Options:**
1. "Habit (boolean)" — did/didn't do it (exercise, meditation, journaling)
2. "Habit (duration)" — how long (exercise minutes, deep work hours)
3. "Counter" — how many (coffees, cigarettes, glasses of water)
4. "Scale (0-10)" — intensity (mood, anxiety, pain, energy)
5. "Metric (number)" — measurement (weight, blood pressure, steps)
6. "Media" — books, articles, movies, TV, podcasts, courses
7. "Custom" — I'll define the format

Then ask:
- "Target?" — daily/weekly/none (e.g., "exercise: daily", "reading: 3x/week", "coffee: max 2/day")
- "Link to a goal?" — optional, connects to an existing goal for drift detection
- "Activation energy?" — L1/L2/L3 (optional, for habits only)

Add to `lot-data/habits-registry.md` under the appropriate section.

### Media tracking

Media items (books, articles, movies, TV, podcasts, courses) get richer tracking:

```yaml
media:
  - title: "Thinking Fast and Slow"
    type: book
    author: "Daniel Kahneman"
    progress: "180/500"
    started: '[[20260425]]'
    finished: null
    rating: null
    notes: "Chapter on anchoring was excellent"
    source: "recommendation from @Person"
```

**Natural language parsing:**
- "I just finished Thinking Fast and Slow, 8/10" → `finished: today, rating: 8`
- "Read 50 pages of Atomic Habits" → `progress: +50`
- "Watched The Bear S03E02" → `type: tv, progress: S03E02`
- "Listened to Huberman on sleep" → `type: podcast, title: "Huberman on sleep"`

**Media list command:** `/lot track media` — show all in-progress and recently finished media:

```
lot · media · {date}
───────────────────────────────────────
in progress:
  ◆ Thinking Fast and Slow — 180/500 (36%)
  ◆ The Bear — S03E02

recently finished:
  · Atomic Habits — 8/10 (finished Apr 25)
  · Oppenheimer — 9/10 (finished Apr 20)

stats: 3 books this month, 2 shows, 1 podcast
```

### Stats and trends (`/lot track stats`)

`/lot track stats exercise` — show trend for a specific item:

```
lot · track · exercise · last 30 days
───────────────────────────────────────
  days tracked: 18/30 (60%)
  target: daily
  streak: 3 days (best: 7)
  avg duration: 25 min
  trend: ↑ improving (was 12/30 last month)

  linked goal: "Stay active"
  goal progress: on track
```

`/lot track stats` (no item) — overview of all tracked items:

```
lot · tracking overview · {date}
───────────────────────────────────────
habits:
  ◆ exercise: 18/30 days (60%) — target: daily
  ◆ meditation: 12/30 days (40%) — target: 4x/week
  ◇ morning_walk: 5/30 days (17%) — target: daily

substances:
  · caffeine: avg 1.8/day (target: max 2)
  · alcohol: 0 days this month

media:
  · 3 books in progress, 2 finished
  · 4 shows tracked

symptoms:
  · anxiety: avg 3.8 (trend: ↓ improving)
  · sleep quality: avg 6.2 (trend: → stable)
```

## Browser history import (Phase 1)

When `chrome-history` skill is available, `/lot track import-browsing` can:
- Scan recent browser history for articles read, videos watched
- Auto-create media entries for long-form content (>5 min on page)
- Deduplicate against existing media entries
- User confirms before adding

## Integration with other Lot skills

| Skill | Integration |
|-------|-------------|
| `lot-checkin` | Habit and symptom data syncs with check-in frontmatter |
| `lot-goals` | Tracked habits link to goals for drift detection |
| `lot-advise` | Tracking frequency feeds automation advisor |
| `lot-daily` | Daily note template can embed tracking summary |
| `lot-heartbeat` | Can schedule daily tracking reminders |

## What you do NOT do

- Do not judge what the user tracks — cigarettes and meditation get equal treatment
- Do not require setup before first use — quick track works immediately
- Do not ask for unnecessary detail — `/lot track coffee` is enough
- Do not overwrite existing entries — append or update, never delete
- Do not import browser history without explicit user request and confirmation
- Do not show "streaks" for substance tracking (no gamification of bad habits)
- Do not show "missed days" for items without a target

## Failure modes

- habits-registry.md missing → create it on first track
- tracking file for today doesn't exist → create it
- item not in registry → ask to add (one question: type)
- natural language parse fails → ask: "I didn't understand. What item and what value?"
