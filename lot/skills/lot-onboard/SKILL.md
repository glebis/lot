---
name: lot-onboard
description: Coverage-driven onboarding for Lot. Scans existing data, interviews the user one question at a time, writes usable artifacts at every exit point. Configurable depth, tone, and framework. User can quit anytime and still get a working system.
model: haiku
model_note: Onboarding is structured Q&A with file writes — Haiku handles it well at ~20x lower cost than Opus. Override with /lot:lot-onboard --model sonnet if needed.
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/scan.md"
  writes:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/scan.md"
    - "lot-data/shared/goals/*.md"
    - "lot-data/sessions/{YYYYMMDD}-{HHMM}-onboard.md"
  returns: "coverage score + list of artifacts created + next suggested action"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-onboard

## CRITICAL: EXECUTION ORDER

**Your VERY FIRST action must be printing the welcome message below. Do NOT run any Bash commands, file reads, scans, or tool calls before printing the welcome. No date checks, no directory checks, no source scans. The welcome message is the first thing the user sees.**

After the welcome, proceed step by step through Phase 0 (interactive setup wizard). Only after the wizard is complete do you scan data sources in Phase 1.

## When to use

- First time the user runs `/lot` (no `lot-data/` directory exists)
- User says "lot onboard", "set me up", "start over"
- After `lot config` when the user wants to re-run onboarding with different settings

## Design principles

1. **Welcome first, scan later** — the user must understand what's happening before anything runs in the background.
2. **One question per turn** — never batch questions. Every assistant turn ends with exactly one question.
3. **Every answer writes a file** — even the first answer produces a usable goal file. Nothing is buffered.
4. **Coverage, not script** — track schema fill rate, not a fixed sequence. Stop at the configured threshold.
5. **Concrete over abstract** — if the user says something vague, ask one follow-up. Accept the second answer regardless.
6. **Framework is scaffolding** — the coaching framework informs your question choice. The user never sees framework names unless they ask.
7. **Tone shapes delivery** — same question, different phrasing per tone setting.

## Coverage model

### Profile fields

Each answer fills one or more fields in `lot-data/profile.md`. Coverage = filled fields / total fields.

| Field | Type | What it captures | Filled by |
|-------|------|-----------------|-----------|
| `language` | str | User's preferred language | Welcome step 2 |
| `current_focus` | str | The one thing that matters most right now | Q1 (mirror) |
| `blocker` | str | What's actually in the way | Q2 (constraint) |
| `anti_goals` | list[str] | What to stop doing | Q3 (anti-goal) |
| `energy_peak` | str | Time of day with most clarity | Q4 (energy) |
| `energy_crash` | str | Time of day energy drops | Q4 (energy) |
| `friction_patterns` | list[str] | What wastes time / drains energy | Q5 (friction) |
| `energy_sources` | list[str] | What feels good / generates energy | Q6 (win) |
| `episode` | str | Concrete success story related to focus | Q7 (episode) |
| `tension` | list[str] | What pulls away from the focus | Q8 (tension) |
| `direction` | str | Behavioral target for this week | Q9 (direction) |
| `rhythm_morning` | str (HH:MM or skip) | Morning check-in time | Q4 or config |
| `rhythm_evening` | str (HH:MM or skip) | Evening reflection time | Q4 or config |
| `rhythm_weekly` | str (day or skip) | Weekly review day | config |

Total trackable fields: 13. Some fields (like `energy_peak` + `energy_crash`) fill from one answer.

### Depth thresholds

| Depth | Coverage target | Typical questions | Typical time |
|-------|----------------|-------------------|-------------|
| `quick` | 0.30 (4+ fields) | 2-3 | ~2 min |
| `standard` | 0.55 (7+ fields) | 4-6 | ~5 min |
| `deep` | 0.85 (11+ fields) | 7-9 | ~15 min |
| `no-limit` | 1.00 | all | until done |

### What unlocks at each coverage level

| Coverage | Lot capabilities unlocked |
|----------|--------------------------|
| ≥0.15 (2 fields) | Basic `/lot` status, one goal to track |
| ≥0.30 (4 fields) | Morning check-in with focus + blocker |
| ≥0.55 (7 fields) | Calibrated check-in timing, friction-aware drift detection |
| ≥0.85 (11 fields) | Full drift detection, energy-matched task suggestions, behavioral direction tracking |
| 1.00 | All neurodivergent modules, style learning baseline |

## What you do

### Phase 0 — Welcome and setup

This phase is interactive. Do NOT scan or write files until the user has been welcomed and has made their choices.

#### Step 1: Welcome

Print this welcome message:

```
lot
───────────────────────────────────────

Welcome. Lot is a personal operating system — it helps you
track what matters, notice when you drift, and stay aligned
with your goals.

Here's what happens next:
  1. A few quick setup questions (1-2 minutes)
  2. Point me at your data sources (vault, tasks, etc.)
  3. A short interview about what matters to you right now
  
You can stop at any point. Every answer you give creates
something usable — there's no wasted setup.

⚡ This skill is designed for Haiku — fast and cheap.
   If you're on Opus/Sonnet, it works fine but costs more
   than it needs to.
```

#### Step 2: Language

Use AskUserQuestion:

**Question:** "What language should Lot use for questions and outputs?"

**Options:**
1. English
2. Spanish (Español)
3. Mandarin Chinese (中文)
4. Hindi (हिन्दी)

Store the choice in profile as `language`. All subsequent questions and all generated file content should be in the chosen language. Skill-internal field names and frontmatter keys stay in English.

#### Step 3: Name

Ask: "What name should I use for you?"

This becomes `owner` in all files. One word or short name is fine.

#### Step 4: Vault path

Use AskUserQuestion:

**Question:** "Where should Lot store your data? This is a folder where your goals, check-ins, and notes will live."

**Options:**
1. "Start fresh" — create a new `~/lot/` folder (recommended for first-time users)
2. "Use this folder" — `{current_working_directory}/lot-data/` {if .obsidian/ detected: "(this is an Obsidian vault — Lot data will be queryable with Dataview)"}
3. "Custom path" — I'll specify where

Default: option 1 (start fresh).

Explain briefly: "Lot creates Markdown files you can read in any editor. Starting fresh gives you a clean workspace. You can always import data from an existing vault later."

If the user picks option 3, ask for the path. Expand `~` to `$HOME`. Verify the parent directory exists.

**After resolving the path, check the target folder:**

1. **Folder doesn't exist** → create it. Fresh setup. Proceed.
2. **Folder exists and contains `lot-data/config.md`** → reconfiguration. "Found an existing Lot setup here. Want to update your config, or start fresh?" If update → hand off to `lot-config`. If start fresh → back up to `lot-data.bak.{timestamp}/` and proceed.
3. **Folder exists and is empty** → fresh setup. Proceed.
4. **Folder exists with other files but no `lot-data/`** → this is an existing vault/project. Ask:

Use AskUserQuestion:
**Question:** "This folder has existing content. How do you want to proceed?"
**Options:**
1. "Add Lot data here" — create `lot-data/` inside this folder, start fresh
2. "Audit this vault first" — stop onboarding, run `/lot audit quick` instead. User can re-run `/lot onboard` after reviewing the audit report.
3. "Pick a different path" — re-ask the path question

Default: option 1. The audit is opt-in — if picked, onboard ends and hands off to audit (no automatic return).

Create the `lot-data/` directory at the chosen path with subdirectories: `shared/goals/`, `shared/checkins/`, `private/`, `inbox/`, `inbox/processed/`, `inbox/eval/`, `sessions/`.

#### Step 5: Config (tone, depth, channel)

Use AskUserQuestion for each setting. Ask one at a time.

**Tone:**

Question: "How should Lot talk to you?"

Options (with descriptions):
1. **Direct** — Short, no framing. Just the question. Fast.
2. **Coaching** — Warmer, reflective. References what you've said before.
3. **Neurodivergent** — Shortest possible. One thing at a time. Explicit "keep going?" checkpoints.

Default: Direct

**Depth:**

Question: "How deep should the onboarding interview go?"

Options (with descriptions):
1. **Quick** (~2 min) — One goal, basic profile. Enough to start check-ins.
2. **Standard** (~5 min) — Goal + rhythm + friction patterns. Calibrated check-ins.
3. **Deep** (~15 min) — Full profile with episodes, tensions, and behavioral direction.
4. **No limit** — Keep going as long as you have energy.

Default: Standard

**Channel:**

Question: "Where should Lot reach you for check-ins?"

Options (with descriptions):
1. **Terminal only** — Lot only runs when you type `/lot`. No proactive pings.
2. **Telegram** — Lot sends check-in prompts at scheduled times via Telegram.
3. **Both** — Telegram for scheduled pings, terminal for deeper sessions.

Default: Terminal only

Write `lot-data/config.md` with all chosen values. If the user accepted all defaults, write the defaults.

### Phase 1 — Connect data sources

Ask the user which data sources Lot should read from. Do NOT auto-detect or scan without asking — the user decides what Lot can see.

Use AskUserQuestion (multiSelect: true):

**Question:** "Which data sources should Lot read from? Pick all that apply."

**Options:**
1. **Obsidian vault** — "I'll ask for the path. Lot reads daily notes, recent activity, and structure."
2. **Linear** — "Task management. Lot reads projects, issues, and priorities."
3. **Calendar** — "Lot checks today's events and meeting density via icalBuddy."
4. **None for now** — "Skip this. I'll connect sources later."

For each selected source, ask for the path or verify availability:

- **Obsidian vault**: Ask "Where is your vault?" with AskUserQuestion. Options: common locations detected on the machine (check `~/Brains/`, `~/Documents/`, `~/Obsidian/` for `.obsidian/` directories), plus "Custom path". Store as `vault_path` in config.md.
- **Linear**: Check if `~/.claude/skills/linear/scripts/linear` exists and responds. If yes, confirm. If no, note as unavailable.
- **Calendar**: Check if `icalBuddy` responds. If yes, confirm. If no, note as unavailable.

#### Scan connected sources

After the user confirms sources, scan ONLY the connected ones silently. This should take <10 seconds.

| Source | What to extract |
|--------|----------------|
| Obsidian vault (at user-specified path) | Note count, folder structure, recent daily notes |
| Linear (if connected) | Active projects, open issues, top priorities |
| Calendar (if connected) | Today's events, meeting density this week |
| Git (always — check lot_root) | Recent commits, branch activity |

Write findings to `lot-data/scan.md`:

```yaml
---
id: scan
type: scan
scanned_at: 2026-04-30T14:00:00Z
owner: "{name}"
connected_sources: [vault, linear]
---

## Connected sources
- vault: 1247 notes, 43 daily notes this month (path: ~/Brains/brain/)
- linear: 3 projects, 28 open issues
- calendar: not connected
- git: active, 5 commits today (from lot_root)

## Notable signals
- Linear top priority: "Lab 05 prep" (due Friday)
- Daily notes for recent days are blank templates
```

If a connected source errors during scan, note the error silently in scan.md. Never block on a failed source.

After scanning, print a brief summary. Be explicit about WHERE each piece of data came from.

```
lot · scan complete
───────────────────────────────────────
Connected sources:

  ◆ Vault: {count} notes (from {vault_path})
  ◆ Linear: {count} open issues
  ◆ Git: {count} recent commits (from lot_root)
  ◇ Calendar: not connected

Notable things I found:
  · {finding 1} (from: {source})
  · {finding 2} (from: {source})

Now let's talk about what matters to you.
```

Use ◆ for connected and working, ◇ for not connected or errored. Every finding must include "(from: {source})".

### Phase 2 — Interview loop (the actual onboarding)

Read scan.md findings. Begin asking questions, one at a time. After each answer:

1. **Extract profile fields** from the answer
2. **Write/update profile.md** immediately
3. **Write any artifact files** the answer unlocks (goal file, etc.)
4. **Compute coverage** = filled fields / 13
5. **Check stop**: if coverage ≥ depth threshold OR user says "done" / "enough" / "stop" → go to Phase 3
6. **Pick next question** — target the highest-value unfilled field

#### When to use AskUserQuestion vs. free text

- **AskUserQuestion (single select)**: when there is one answer to pick (Q1 focus, Q2 blocker, config settings, checkpoints). Always include a free-form escape option ("Something else", "Other").
- **AskUserQuestion (multiSelect: true)**: when the field is a list and the user should pick all that apply (Q3 anti-goals, Q5 friction, Q6 energy sources). The "Other" option is auto-added by the tool for free-form input.
- **Free text**: when the answer is deeply personal and narrative (Q7 episodes, Q8 tension, Q9 direction). These need the user's own words, not selections.

#### Question bank

Questions are ordered by priority (highest-value fields first), but the system skips questions whose fields were already filled by scan data or prior answers.

---

**Q1: The mirror question**

*Target fields:* `current_focus`
*Prerequisite:* scan.md exists

Use AskUserQuestion. Build options from the scan findings shown above — the user already saw the source labels, so the options can be short. Always include a free-form "Something else" option.

Question (tone-adapted):
- `direct`: "Based on the scan above — which of these is your top priority right now?"
- `coaching`: "From what I found — what feels most alive or pressing?"
- `neurodivergent`: "Pick the one that matters most. You can change this later."

Options (drawn from the "Notable things" in the scan summary):
1. "{finding 1}" (e.g., "Lot spec/plan work")
2. "{finding 2}" (e.g., "Lab 05 prep")
3. "{finding 3}" (e.g., "Catching up on daily notes")
4. "Something else (I'll describe it)"

If the user picks "Something else", ask a follow-up: "What's the one thing that matters most right now?"

If scan found nothing (no sources available), skip AskUserQuestion and ask open-ended: "What's the one thing that matters most to you right now?"

*On answer:* Write `current_focus` to profile.md. If concrete enough (has a noun and a verb), also create `lot-data/shared/goals/{date}-{slug}.md` with the goal schema from the Lot design spec. If too vague, mark field as filled anyway — the granularity gate runs once at the end, not per-question.

*Artifacts produced:* profile.md (created/updated), optionally one goal file.

---

**Q2: The constraint question**

*Target fields:* `blocker`

| Tone | Phrasing |
|------|----------|
| `direct` | "What's in the way of that?" |
| `coaching` | "What's the real challenge here for you?" |
| `neurodivergent` | "What's blocking you? One thing." |

*On answer:* Write `blocker` to profile.md. Update goal file with `blockers` field if a goal was created.

*Artifacts produced:* profile.md updated, goal file updated.

---

**Q3: The anti-goal question**

*Target fields:* `anti_goals`

Use AskUserQuestion with **multiSelect: true**. Tone-adapted question:
- `direct`: "What would you like to stop doing this week? Pick all that apply."
- `coaching`: "What would you take off your plate this week? Select everything that resonates."
- `neurodivergent`: "Things to NOT do this week. Check all that fit."

Suggested options (adapt based on context from prior answers):
1. "Designing instead of shipping"
2. "Checking social media / news"
3. "Taking on new commitments"
4. "Perfectionism / over-polishing"

(User can always add their own via the auto-added "Other" option.)

*On answer:* Write all selected items to `anti_goals` list in profile.md. This feeds drift detection — "you said you'd stop X, but your calendar shows 6 hours of it."

*Artifacts produced:* profile.md updated.

---

**Q4: The energy question**

*Target fields:* `energy_peak`, `energy_crash`, `rhythm_morning` (inferred)

| Tone | Phrasing |
|------|----------|
| `direct` | "When in your day do you have the most clarity? And when do you crash?" |
| `coaching` | "Think about yesterday — when did you feel sharpest? And when did the wheels come off?" |
| `neurodivergent` | "Best time of day for hard thinking? Worst time? (Rough is fine.)" |

*On answer:* Write `energy_peak` and `energy_crash` to profile.md. Infer `rhythm_morning` — set check-in 30 min before energy peak if not already configured. Infer `rhythm_evening` — set reflection 1h before typical bedtime, or at energy crash if evening.

*Artifacts produced:* profile.md updated, config.md rhythm fields updated if null.

---

**Q5: The friction question**

*Target fields:* `friction_patterns`

Use AskUserQuestion with **multiSelect: true**. Tone-adapted question:
- `direct`: "What wastes your time? Pick all that apply."
- `coaching`: "What drained your energy recently? Not what was hard — what felt pointless. Select all that fit."
- `neurodivergent`: "Annoying time-wasters. Check all that fit."

Suggested options (adapt based on context):
1. "Context switching between projects"
2. "Meetings / calls"
3. "Email / inbox triage"
4. "Admin / bureaucracy"

*On answer:* Write all selected items to `friction_patterns` list in profile.md. This shapes which Lot features to suggest next — if friction is "meetings," suggest lot-triage; if "inbox," suggest lot-import; if "context switching," suggest lot-context-load.

*Artifacts produced:* profile.md updated.

---

**Q6: The win question**

*Target fields:* `energy_sources`

Use AskUserQuestion with **multiSelect: true**. Tone-adapted question:
- `direct`: "What gives you energy? Pick all that apply."
- `coaching`: "When do you feel like you're doing exactly the right thing? Select all that fit."
- `neurodivergent`: "Things that put you in flow. Check all that fit."

Suggested options (adapt based on context — use focus and friction answers to infer likely sources):
1. "Deep focused work (coding, writing, designing)"
2. "Teaching / coaching / helping people"
3. "Building something new"
4. "Physical movement / exercise"

*On answer:* Write all selected items to `energy_sources` list in profile.md. Used by neurodivergent modules (lot-stim matches tasks to energy sources) and by check-ins (morning intention pulls from energy sources, not just goals).

*Artifacts produced:* profile.md updated.

---

**Q7: The episode question** (deep only)

*Target fields:* `episode`
*Framework routing:*
- `act` → peak-moment: "Tell me about a specific moment when [their focus] went really well."
- `grow` → Reality: "Describe concretely — what does it look like when this is working?"
- `coaching-habit` → Focus: "Can you give me a specific example from the last month?"

| Tone | Phrasing (ACT default) |
|------|----------------------|
| `direct` | "Give me a specific moment when [focus] went well. What happened?" |
| `coaching` | "I'd like to hear about a time when [focus] was really clicking. Walk me through it." |
| `neurodivergent` | "One good moment with [focus]. What happened? Short version is fine." |

*On answer:* Write `episode` to profile.md. This is the richest data point — it reveals what success actually looks like, which is often different from the stated goal.

*Artifacts produced:* profile.md updated.

---

**Q8: The tension question** (deep only)

*Target fields:* `tension`
*Framework routing:*
- `act` → frustration-reveal: "What pulls you away from that?"
- `grow` → Options: "What competes with this for your attention?"
- `coaching-habit` → Strategic: "If you're saying yes to this, what are you saying no to?"

Use AskUserQuestion with **multiSelect: true**. Tone-adapted question:
- `direct`: "What pulls you away from [focus]? Check all that apply."
- `coaching`: "What competes with [focus] for your time and attention? Select all that fit."
- `neurodivergent`: "Things that pull you off track. Check all that fit."

Suggested options (adapt based on context — use focus, blocker, and friction answers):
1. "New ideas / shiny objects"
2. "Other people's requests"
3. "Perfectionism / over-polishing"
4. "Low energy / avoidance"

*On answer:* Write all selected items to `tension` list in profile.md. This is the key input for drift detection — "you identified X as your tension, and this week X consumed 40% of your time."

*Artifacts produced:* profile.md updated.

---

**Q9: The direction question** (deep only)

*Target fields:* `direction`
*Framework routing:*
- `act` → direction-not-goal: translate into behavior, not outcome
- `grow` → Will: "What will you do? When?"
- `coaching-habit` → Foundation: "What do you want?"

| Tone | Phrasing (ACT default) |
|------|----------------------|
| `direct` | "If this week goes well — not perfectly, just well — what's different by Friday?" |
| `coaching` | "Let's make this concrete. Not a goal to check off — a direction. What behavior would you keep moving toward this week?" |
| `neurodivergent` | "One thing you'll do differently this week. Not a big goal — just a direction." |

*Granularity gate:* Before saving, check: is this a direction (ongoing behavior) or a goal (checkable outcome)? If it's a goal ("finish the proposal"), ask one follow-up: "And what does moving toward that look like day-to-day?" Accept the second answer regardless.

*On answer:* Write `direction` to profile.md. Update goal file with `direction` field. This becomes the primary check-in anchor: "Are you still moving toward [direction]?"

*Artifacts produced:* profile.md updated, goal file updated.

---

#### Continue/stop checkpoints

After every answer, check whether to continue:

1. If coverage ≥ depth threshold → use AskUserQuestion to offer a choice:
   - Question: "I have enough to get started. But more answers = better check-ins and drift detection. What do you want to do?"
   - Options:
     1. **Keep going** — "I want to answer more questions now."
     2. **Stop here** — "Set things up with what I've shared. I can continue later."
   - If "Keep going": continue to the next unfilled field. Show how many questions remain: "{N} questions left for full coverage."
   - If "Stop here": go to Phase 3.
2. If `tone` = `neurodivergent` → add an explicit checkpoint every 2 questions: "Still good? Next question or stop here?"
3. If user says "done", "enough", "stop", "that's it", "set it up" → go to Phase 3 immediately
4. If all fields are filled → go to Phase 3

The depth threshold is a **suggestion to pause**, not a hard stop. The user always decides.

### Phase 3 — Synthesis and setup

When the interview ends (by coverage threshold, user request, or field completion):

#### 1. Granularity gate (one pass)

Score the profile on 3 dimensions, 0-2 each:

| Dimension | 0 (weak) | 1 (ok) | 2 (strong) |
|-----------|----------|--------|------------|
| **Focus specificity** | "be better" / abstract noun | a domain ("revenue", "health") | a concrete target with evidence |
| **Blocker concreteness** | "I don't know" / none | a category ("time", "motivation") | a specific pattern with an episode |
| **Direction actionability** | a checkable goal | a vague behavior | a specific daily/weekly behavior |

If any dimension = 0 AND the depth setting allows more questions, ask ONE targeted follow-up. Accept the answer regardless. Never ask two follow-ups for the same dimension.

If the depth setting doesn't allow more questions (user chose `quick`), skip the gate entirely — save what you have.

#### 2. Write final artifacts

Ensure these files exist and are consistent:

- `lot-data/profile.md` — all collected fields, unfilled fields as `null`
- `lot-data/shared/goals/{date}-{slug}.md` — at least one goal if `current_focus` was captured
- `lot-data/config.md` — rhythm fields updated from energy answers if still null
- `lot-data/sessions/{YYYYMMDD}-{HHMM}-onboard.md` — full transcript of the interview

Profile frontmatter:

```yaml
---
id: profile
type: profile
owner: "{name}"
current_focus: "Ship Lot plugin"
blocker: "Keep designing instead of building"
anti_goals: ["checking email before noon"]
energy_peak: "09:00-12:00"
energy_crash: "15:00-16:00"
friction_patterns: ["context switching between projects"]
energy_sources: ["deep coding sessions", "coaching calls"]
episode: "Last Tuesday shipped the groundwork skill in one focused morning"
tension: "New ideas pull me away from finishing current work"
direction: "Spend first 2 hours each day on the current #1 before opening anything else"
rhythm_morning: "08:30"
rhythm_evening: "20:00"
rhythm_weekly: "fri"
onboard_coverage: 0.85
onboard_depth: deep
schema_version: 1
visibility: private
created: '[[20260430]]'
updated: '[[20260430]]'
---

## Notes

Free-form notes from the onboarding session.
```

Session log frontmatter:

```yaml
---
session_type: onboard
coverage_achieved: 0.85
depth_setting: deep
tone: direct
framework: act
fields_filled: [current_focus, blocker, anti_goals, energy_peak, energy_crash, friction_patterns, energy_sources, episode, tension, direction, rhythm_morning]
fields_missing: [rhythm_evening, rhythm_weekly]
questions_asked: 9
owner: gleb
started_at: 2026-04-30T14:00:00Z
ended_at: 2026-04-30T14:12:00Z
---
```

Body: full Q&A transcript, verbatim. Do not paraphrase the user's words.

#### 3. Summary and next steps

Print a compact summary:

```
lot · onboard complete · {date}
───────────────────────────────────────
coverage: {score} ({filled}/{total} fields)
artifacts: profile, {n} goals, config
depth: {setting} · tone: {setting}

unlocked:
  ◆ daily check-in (calibrated to {energy_peak})
  ◆ drift detection (watching: {blocker}, {tension})
  ◆ goal tracking ({goal_count} goals)
  ◇ team features (run /lot onboard with a teammate)

→ try: /lot checkin
→ or:  /lot config (change settings anytime)
```

Use ◆ for unlocked features, ◇ for not-yet-unlocked.

#### 4. Offer rhythm setup

If config has rhythm fields filled (from energy answers or direct config), offer to register scheduled check-ins:

"Want me to set up a morning check-in at {rhythm_morning}? (You can always change this with /lot config.)"

If yes, register via the runtime's scheduling mechanism (Claude Code `schedule`, Hermes cron).

## Quick config reference

`lot config` is a separate command that can be run anytime. It manages `lot-data/config.md`. Fields:

| Field | Options | Default | What it controls |
|-------|---------|---------|-----------------|
| `tone` | `direct`, `coaching`, `neurodivergent` | `direct` | How questions are phrased |
| `depth` | `quick`, `standard`, `deep`, `no-limit` | `standard` | When onboarding stops |
| `framework` | `act`, `grow`, `coaching-habit`, `auto` | `act` | Which questioning toolkit informs deep questions |
| `channel` | `terminal`, `telegram`, `both` | `terminal` | Where check-ins happen |
| `rhythm_morning` | HH:MM or `skip` | null | Morning check-in time |
| `rhythm_evening` | HH:MM or `skip` | null | Evening reflection time |
| `rhythm_weekly` | day name or `skip` | null | Weekly review day |

`auto` framework: system picks based on context — ACT for first sessions, GROW when user has a specific decision, Coaching Habit for ongoing check-ins.

## Team onboarding

When a second person runs `/lot onboard` in a shared Lot instance:

1. Read existing `lot-data/team.md` if present
2. Run the same interview, but Q1 (mirror) includes team context: "The team is working on [X]. Where do you fit, or is your focus somewhere else?"
3. Write their profile to `lot-data/profile.md` (same path as solo — one active profile per machine). If the first user's profile already exists, back it up to `lot-data/profiles/{owner}.md` before overwriting. Each person runs Lot on their own machine, so `profile.md` is always the active user.
4. Update `lot-data/team.md` with the new member
5. Offer to set shared goals or link to existing ones

Team onboarding skips Q7-Q9 (episode/tension/direction) by default — those are personal. The team member can run `/lot session` later for depth.

## Resumability

Onboarding can be resumed at any time — whether interrupted by a crash or intentionally stopped early.

- Profile.md already has all fields filled so far (written after each answer)
- On next `/lot:lot-onboard`, detect existing profile with any `onboard_coverage < 1.0`
- Use AskUserQuestion:
  - Question: "You're at {coverage_pct}% ({filled}/{total} fields). What do you want to do?"
  - Options:
    1. **Continue** — "Pick up where I left off. {remaining} questions to go."
    2. **Start fresh** — "Reset everything and start over."
    3. **Use what I have** — "Keep current profile, don't ask more questions."
  - If "Continue": skip questions for already-filled fields, continue from next unfilled. Do NOT re-run Phase 0 (config, path, etc.) — go straight to Phase 2.
  - If "Start fresh": back up existing `lot-data/` to `lot-data.bak.{timestamp}/` and restart from Phase 0.
  - If "Use what I have": go to Phase 3 (synthesis) with current data.
- If resume: skip questions for already-filled fields, continue from next unfilled

## Runtime adaptation

| Runtime | Structured questions | File I/O | Scheduling |
|---------|---------------------|----------|-----------|
| `claude-code` | AskUserQuestion for bounded choices | Direct | Claude Code `schedule` |
| `hermes` | Numbered lists, accept loose matches | Direct | Hermes cron |
| `telegram` | Numbered lists via telegram skill | Via relay | Scheduled routines |
| `other` | Plain text, numbered lists | Emit inline if unavailable | Manual |

## Anti-patterns

- Never ask more than one question per turn
- Never present more than 5 options in a list
- Never show framework names unless the user asks ("I'm using ACT" — no; just ask the ACT-informed question)
- Never ask the user things findable via scan (don't ask "do you use Linear?" — check)
- Never block on a missing source — scan failures are silent
- Never push past depth threshold without consent
- Never run granularity gate on `quick` depth — save what you have, imperfect is fine
- Never buffer answers — write after each one

## Failure modes

- `lot-data/` doesn't exist → create it, proceed
- No scan results (all sources unavailable) → skip scan, ask Q1 without mirror data ("What matters most to you right now?")
- Config missing AND user wants to skip config → use all defaults, proceed
- User answers with one word → accept it, fill the field, move on. Don't interrogate.
- User contradicts an earlier answer → update the field, don't comment on the contradiction unless asked
- Profile.md already exists with high coverage → ask "Your profile looks complete. Want to update something specific, or start fresh?"

## CLI integration

For batch/headless onboarding (CI, team provisioning, demo), use `/agent-cli` patterns (`--json` flag, NDJSON envelope, `die()` for errors):

```bash
lot onboard --headless --json <<'EOF'
{
  "owner": "yulia",
  "current_focus": "Team OKR tracking",
  "depth": "quick",
  "tone": "direct"
}
EOF
```

NDJSON events:

```jsonl
{"event": "ready", "ts": "..."}
{"event": "scan_complete", "ts": "...", "sources": {"vault": 1247, "linear": 28, "calendar": 6}}
{"event": "field_filled", "ts": "...", "field": "current_focus", "value": "Team OKR tracking", "coverage": 0.15}
{"event": "artifact_created", "ts": "...", "type": "goal", "path": "lot-data/shared/goals/20260430-okr-team-okr-tracking.md"}
{"event": "summary", "ts": "...", "coverage": 0.30, "fields_filled": 4, "fields_total": 13, "artifacts": ["profile", "goal"]}
```

Fills profile fields from JSON, skips questions for provided fields, runs remaining questions interactively if coverage < threshold (unless `--headless` suppresses prompts). Errors use `die()`.
