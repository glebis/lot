---
name: lot-config
description: View or edit Lot configuration. Manages tone, depth, framework, channel, and rhythm settings. Callable anytime — changes take effect on next Lot interaction.
io_contract:
  reads:
    - "lot-data/config.md"
  writes:
    - "lot-data/config.md"
  returns: "current config summary"
modes: [interactive, headless]
tiers: [line, brief, full]
---

# lot-config

View or edit `lot-data/config.md`. All Lot skills read this file to adapt behavior.

## When to use

- User runs `/lot config` — show current settings, offer to change
- User runs `/lot config tone coaching` — direct field update
- User runs `/lot config reset` — restore defaults
- Called inline by `lot-onboard` when no config exists
- Detected by `lot-onboard` when the target folder already has `lot-data/config.md` (reconfiguration, not fresh setup)

## Settings

### Tone

How Lot talks to the user. Affects question phrasing, check-in format, and output verbosity.

| Value | Behavior |
|-------|----------|
| `direct` | Short, no framing. "What matters most right now?" Minimal acknowledgment after answers. |
| `coaching` | Warmer, slight mirroring. "I noticed X. What feels most alive?" Brief reflections. |
| `neurodivergent` | Shortest possible. One thing at a time. Explicit continue/stop checkpoints every 2 interactions. Body-doubling energy. |

Default: `direct`

### Depth

How much onboarding collects before stopping. Also controls how deep `/lot session` goes.

| Value | Coverage target | Typical time | Best for |
|-------|----------------|-------------|---------|
| `quick` | 0.30 | ~2 min | "Just give me something that works" |
| `standard` | 0.55 | ~5 min | Most users on first run |
| `deep` | 0.85 | ~15 min | Users who want full profile before starting |
| `no-limit` | 1.00 | until done | Completionists, deep sessions |

Default: `standard`

### Framework

Which coaching/questioning toolkit informs deep questions (Q7-Q9 in onboarding, `/lot session`).

| Value | Style | Best for |
|-------|-------|---------|
| `act` | ACT values clarification. Peak moments, behavior tests, direction-not-goal. Concrete, episode-driven. | People who need to connect actions to values |
| `grow` | Goal/Reality/Options/Will. Structured, step-by-step. Clear decision outputs. | People who like structure and clear steps |
| `coaching-habit` | 7 essential questions. Open-ended, exploratory. "What's on your mind?" → "What's the real challenge?" | People who need space to think out loud |
| `auto` | System picks based on context: ACT for first sessions, GROW for decisions, Coaching Habit for check-ins. | Power users, or "I don't know, just pick" |

Default: `act`

### Channel

Where Lot reaches the user for check-ins and scheduled interactions.

| Value | Behavior |
|-------|----------|
| `terminal` | Only when user runs `/lot`. No proactive pings. |
| `telegram` | Proactive check-ins via Telegram bot at configured times. |
| `both` | Telegram for scheduled pings, terminal for deep sessions. |

Default: `terminal`

### Rhythm

When Lot shows up. Only active if `channel` includes `telegram` or a scheduled runtime.

| Field | Format | Default | What it controls |
|-------|--------|---------|-----------------|
| `rhythm_morning` | HH:MM or `skip` | null | Morning check-in time |
| `rhythm_evening` | HH:MM or `skip` | null | Evening reflection time |
| `rhythm_weekly` | day name or `skip` | null | Weekly review day |

Rhythm fields can be set during onboarding (inferred from energy answers) or directly via config.

## What you do

### View mode (no arguments)

Print current config as a compact block:

```
lot · config
───────────────────────────────────────
tone:      direct
depth:     standard
framework: act
channel:   terminal
rhythm:    morning skip · evening skip · weekly skip
```

Then: "Change anything? (or press enter to keep)"

### Edit mode (with arguments)

Accept direct field updates:

```
/lot config tone coaching
/lot config depth deep
/lot config framework auto
/lot config channel telegram
/lot config rhythm morning 08:30
/lot config rhythm weekly fri
```

Write the change, confirm with one line: `"tone → coaching"`

### Interactive mode (no arguments, user wants to change)

Use AskUserQuestion for each setting. Present one at a time. Skip settings the user doesn't want to change.

**Tone** — use AskUserQuestion:
- Question: "How should Lot talk to you? (currently: {current_value})"
- Options:
  1. "Direct — Short, no framing. Just the question."
  2. "Coaching — Warmer, reflective. References what you've said before."
  3. "Neurodivergent — Shortest possible. One thing at a time. Explicit checkpoints."
  4. "Keep current"

**Depth** — use AskUserQuestion:
- Question: "How deep should sessions go? (currently: {current_value})"
- Options:
  1. "Quick (~2 min) — One goal, basic profile."
  2. "Standard (~5 min) — Goal + rhythm + friction patterns."
  3. "Deep (~15 min) — Full profile with episodes and tensions."
  4. "No limit — Keep going as long as you have energy."
  5. "Keep current"

**Framework** — use AskUserQuestion:
- Question: "Which questioning approach? (currently: {current_value})"
- Options:
  1. "ACT — Concrete, episode-driven. Connects actions to values."
  2. "GROW — Structured steps. Goal/Reality/Options/Will."
  3. "Coaching Habit — Open-ended, exploratory. Space to think."
  4. "Auto — System picks based on context."
  5. "Keep current"

**Channel** — use AskUserQuestion:
- Question: "Where should Lot reach you? (currently: {current_value})"
- Options:
  1. "Terminal only — Only when you type /lot."
  2. "Telegram — Proactive check-in pings at scheduled times."
  3. "Both — Telegram for pings, terminal for deep sessions."
  4. "Keep current"

After each choice, confirm with one line: `"tone → coaching"`. After all settings, show the full config block.

### Reset

`/lot config reset` — restore all defaults and re-run the config wizard.

1. Ask for confirmation: "This will reset all settings to defaults and re-run the setup wizard. Continue?"
2. If yes: delete `lot-data/config.md`, then run the full interactive config wizard (same as Phase 0 Step 5 in lot-onboard: tone, depth, channel via AskUserQuestion with descriptions)
3. Write new `lot-data/config.md` with chosen values
4. Confirm: "Config reset. New settings applied."

This is useful when the user wants to start fresh or picked wrong settings during onboard.

## Headless mode

Use `/agent-cli` patterns (`--json` flag, NDJSON envelope, `die()` for errors):

```bash
lot config --headless --json <<'EOF'
{"tone": "coaching", "depth": "deep", "framework": "auto", "channel": "both", "rhythm_morning": "08:30"}
EOF
```

NDJSON events:

```jsonl
{"event": "ready", "ts": "..."}
{"event": "config_updated", "ts": "...", "field": "tone", "old": "direct", "new": "coaching"}
{"event": "config_updated", "ts": "...", "field": "depth", "old": "standard", "new": "deep"}
{"event": "summary", "ts": "...", "changes": 5, "path": "lot-data/config.md"}
```

Write without prompting. Validation errors use `die()`.

## Config file format

`lot-data/config.md`:

```yaml
---
id: config
type: config
lot_root: "~/lot"
vault_path: null
connected_sources: []
tone: direct
depth: standard
framework: act
channel: terminal
rhythm_morning: null
rhythm_evening: null
rhythm_weekly: null
schema_version: 1
created: '[[20260430]]'
updated: '[[20260430]]'
---

## Changelog

- 2026-04-30: initial config (onboard)
```

`lot_root` is the absolute path to the folder containing `lot-data/`. Set during onboarding Step 4. All Lot skills resolve paths relative to this root.

Changelog is append-only. Every change adds a line with date and what changed. This feeds the self-learning loop — if the user keeps changing tone, Lot notices.

## Validation

- `tone` must be one of: `direct`, `coaching`, `neurodivergent`
- `depth` must be one of: `quick`, `standard`, `deep`, `no-limit`
- `framework` must be one of: `act`, `grow`, `coaching-habit`, `auto`
- `channel` must be one of: `terminal`, `telegram`, `both`
- `rhythm_morning` / `rhythm_evening` must match HH:MM or be null/`skip`
- `rhythm_weekly` must be a day name (mon-sun) or null/`skip`

Reject invalid values with a one-line error and the valid options.

## Failure modes

- Config file missing → create with defaults
- Config file has unknown fields → preserve them (forward compatibility), warn once
- Invalid value → reject, show valid options, don't touch the file
