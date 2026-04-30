---
name: lot-inbox
description: Collect incoming signals from email, Linear, and daily notes into a unified inbox. Triage with simple actions. Built-in eval mode reviews triage patterns and proposes improvements to data structure, operations, and skills.
io_contract:
  reads:
    - "lot-data/config.md"
    - "lot-data/profile.md"
    - "lot-data/inbox/*.md"
    - "lot-data/inbox/processed/*.md"
  writes:
    - "lot-data/inbox/*.md"
    - "lot-data/inbox/processed/*.md"
    - "lot-data/inbox/eval/*.md"
  returns: "inbox count + triage summary OR eval report"
modes: [interactive, headless]
tiers: [line, brief, full]
---

# lot-inbox

Unified inbox for incoming signals. Three modes: collect, triage, eval.

## When to use

- `/lot inbox` or `/lot inbox collect` — pull new items from sources
- `/lot inbox triage` — interactive triage of pending items
- `/lot inbox eval` — review triage patterns and propose improvements
- `/lot inbox list` — show current inbox without pulling new items
- Scheduled: daily collect before morning check-in (if rhythm configured)

## Architecture

```
lot-data/inbox/
├── {YYYYMMDD}-{HHMM}-inbox-{source}-{slug}.md    # Pending items
├── processed/
│   └── {same naming}.md                            # Triaged items (moved here)
└── eval/
    └── {YYYYMMDD}-inbox-eval.md                    # Eval reports
```

---

## Mode 1: Collect

Pull pending items from available sources. Each item becomes one file in `lot-data/inbox/`.

### Phase 0 sources (3 only)

| Source | Skill/Tool | What to extract | Filter |
|--------|-----------|----------------|--------|
| **Email** | `gws` skill | Threads with action intent: questions addressed to user, explicit requests, deadlines mentioned, threads marked important/starred | Skip newsletters, notifications, automated messages. Only threads from last 48h not already in inbox. |
| **Linear** | `linear` CLI | Issues assigned to user, issues with approaching deadlines, issues mentioned/commented in last 48h | Skip done/cancelled. Only items not already in inbox. |
| **Daily note TODOs** | Read `Daily/{YYYYMMDD}.md` | Unchecked `- [ ]` items | Skip items already tracked as goals or inbox items. |

### Phase 1 sources (add later)

Telegram, Fathom (meeting action items), Apple Notes, calendar invites, health alerts, Chrome bookmarks.

### Dedup

Before creating an inbox file, check if an item with the same `source_id` already exists in `inbox/` or `inbox/processed/`. Skip duplicates.

### Inbox item format

```yaml
---
id: 20260430-1400-inbox-email-project-proposal
type: inbox
source: email                    # email | linear | daily-todo | telegram | fathom | apple-notes
source_id: "thread:abc123"       # Unique ID from the source, for dedup
from: "@Person Name"             # Wikilink to People/ if exists, plain text otherwise
subject: "Project proposal from X"
urgency: normal                  # urgent | normal | low (inferred, not scored)
created: '[[20260430]]'
visibility: private
---

Summary of the incoming item. One paragraph max. Include the key ask or action needed.
```

### Urgency inference (Phase 0 — no salience engine)

Simple rules, not scoring:
- `urgent`: contains "ASAP", "urgent", "deadline today/tomorrow", or Linear issue due within 48h
- `low`: newsletter, FYI, no action needed, informational
- `normal`: everything else

### Collect output

```
lot · inbox · collected {n} new items · {date}
───────────────────────────────────────
  email:      {n} new ({n} urgent)
  linear:     {n} new
  daily-todo: {n} new
  
  total pending: {n} (including {n} from before)
  
→ /lot inbox triage (process them)
→ /lot inbox list (see all pending)
```

---

## Mode 2: Triage

Interactive processing of pending inbox items. Present one item at a time, ask for a decision.

### Presentation

Sort by: urgent first, then by date (oldest first). Present one item:

```
lot · triage · {n} items · {date}
───────────────────────────────────────

1/{n} · {urgency marker} · {source}

  From: {from}
  Subject: {subject}
  
  {summary}

Action?  (a)ct · (s)chedule · (d)elegate · (x) archive · (c)onnect · (sk)ip
```

Urgency markers: `!!!` (urgent), no marker (normal), `...` (low).

### Actions

| Action | What happens | Files changed |
|--------|-------------|---------------|
| **act** | Ask: "What's the next step?" Write a one-line action. Create a Linear issue OR add to today's daily note as a TODO. | Move to processed/, set `triage_action: act`, `triage_note: {action}` |
| **schedule** | Ask: "When?" Add to a goal's backlog or daily note for that date. | Move to processed/, set `triage_action: schedule`, `triage_date: {date}` |
| **delegate** | Ask: "To whom?" Draft a message (don't send). Show draft, confirm. | Move to processed/, set `triage_action: delegate`, `triage_to: @Person` |
| **archive** | No questions. Mark as processed. | Move to processed/, set `triage_action: archive` |
| **connect** | Ask: "Link to which goal or project?" Add wikilink. | Move to processed/, set `triage_action: connect`, `triage_linked: [[goal]]` |
| **skip** | Leave in inbox for next triage. | No change. Increment `skip_count` in frontmatter. |

After each item, show: `"{n-1} remaining. Next? (or done to stop)"`

### Triage session log

After triage ends, write `lot-data/sessions/{YYYYMMDD}-{HHMM}-triage.md`:

```yaml
---
session_type: triage
items_processed: 5
actions: {act: 2, schedule: 1, delegate: 0, archive: 1, connect: 1, skip: 0}
duration_seconds: 180
owner: gleb
started_at: 2026-04-30T14:00:00Z
---
```

Body: list of items triaged with their actions (one line each).

---

## Mode 3: Eval

The self-improvement engine. Reviews triage history and proposes changes to the inbox system itself.

### When to run

- User runs `/lot inbox eval` explicitly
- Automatically suggested after 20+ items have been triaged (one-time prompt: "You've triaged 20 items. Want me to review how the system is working?")
- Weekly review can include inbox eval as a subsection

### What eval does

#### Step 1 — Gather data

Read all files in `inbox/processed/` from the last 30 days (or all if fewer). Count:

- Total items by source
- Total items by action (act/schedule/delegate/archive/connect/skip)
- Items skipped multiple times (skip_count > 1 = stale)
- Average items per day
- Time between creation and triage (if timestamps available)
- Patterns in `from` field (repeat senders)
- Patterns in `subject` (repeat topics)

#### Step 2 — Identify patterns

Look for these specific signals:

| Signal | Pattern | Suggested improvement |
|--------|---------|----------------------|
| **Auto-archive candidates** | >60% of items from a source get archived | "You archive most {source} items. Add an auto-archive rule?" |
| **Missing source** | User manually creates inbox items from a source not in the collect list | "You keep adding items from {source} manually. Should I add it as a collect source?" |
| **Stale items** | Items with skip_count > 3 | "These {n} items keep getting skipped. Archive them or convert to a someday/maybe list?" |
| **Missing action** | User frequently writes the same triage_note pattern (e.g., "waiting for reply") | "You often note 'waiting for X'. Add a 'wait' action to triage?" |
| **Repeat sender** | >5 items from the same person in 30 days | "You get a lot from @Person. Want a dedicated filter or priority rule?" |
| **Urgency miscalibration** | Items marked urgent that get archived, or normal items that get acted on immediately | "Urgency inference seems off. Adjust the rules?" |
| **Schema gaps** | Triage notes contain info that should be frontmatter fields | "You keep writing '{pattern}' in triage notes. Should this be a field?" |
| **Volume trends** | Inbox growing faster than triage pace | "You're collecting {n}/day but triaging {m}/day. {source} is {p}% of volume — filter or reduce?" |

#### Step 3 — Propose improvements

For each identified pattern, generate a concrete proposal. Proposals are one of three types:

**Type A — Data structure change:**
- Add a new frontmatter field
- Add a new triage action
- Add a new inbox subfolder (e.g., `inbox/waiting/`)
- Add auto-archive rules to config

**Type B — Operations change:**
- Add or remove a collect source
- Change urgency inference rules
- Adjust triage presentation order
- Add a filter or priority rule for a sender/topic

**Type C — Skill update:**
- Modify lot-inbox SKILL.md itself (add a source, change a rule, add an action)
- Modify lot-checkin to surface inbox count
- Modify lot-onboard to ask about inbox preferences
- Create a new skill (e.g., lot-waitfor, lot-someday)

#### Step 4 — Present eval report

```
lot · inbox eval · {date}
───────────────────────────────────────
period: last 30 days · {n} items triaged

volume:   {n}/day avg · {source1} {p1}% · {source2} {p2}%
actions:  act {n} · schedule {n} · archive {n} · delegate {n}
stale:    {n} items skipped 3+ times

proposals:
  1. [data] Add "wait" action — you wrote "waiting for" {n} times
  2. [ops]  Auto-archive {source} newsletters — 85% get archived
  3. [skill] Add Apple Notes as a collect source — {n} manual adds

Apply proposal #? (or "all" / "none" / number)
```

#### Step 5 — Apply proposals

For each accepted proposal:

- **Data structure**: write the change to config.md or create new directories
- **Operations**: update config.md rules section
- **Skill updates**: generate a diff for the SKILL.md file. Show the diff, ask for confirmation. Write the change.

All changes are logged in `lot-data/inbox/eval/{YYYYMMDD}-inbox-eval.md`:

```yaml
---
type: inbox-eval
items_analyzed: 47
patterns_found: 3
proposals_made: 3
proposals_accepted: 2
proposals_rejected: 1
owner: gleb
created: '[[20260430]]'
---

## Patterns

1. "waiting for" pattern in triage notes (12 occurrences)
   → Proposed: add "wait" action
   → ACCEPTED: added to config.md triage_actions list

2. Newsletter auto-archive (17/20 archived)
   → Proposed: auto-archive rule for source=email, subject contains "newsletter"
   → ACCEPTED: added to config.md auto_archive_rules

3. Apple Notes manual adds (4 items)
   → Proposed: add Apple Notes as collect source
   → REJECTED: user prefers manual for now
```

### Eval config

Add to `lot-data/config.md`:

```yaml
# Inbox settings
triage_actions: [act, schedule, delegate, archive, connect, skip]
auto_archive_rules: []
priority_senders: []
collect_sources: [email, linear, daily-todo]
eval_threshold: 20          # suggest eval after this many triaged items
```

---

## Headless mode

For scheduled collection, use `/agent-cli` patterns (`--json` flag, NDJSON envelope, `die()` for errors):

```bash
lot inbox collect --headless --json
```

NDJSON events:

```jsonl
{"event": "ready", "ts": "...", "sources": ["email", "linear", "daily-todo"]}
{"event": "collected", "ts": "...", "source": "email", "id": "20260430-1400-inbox-email-project-proposal", "subject": "Project proposal from X", "urgency": "normal"}
{"event": "collected", "ts": "...", "source": "linear", "id": "20260430-1401-inbox-linear-bug-234", "subject": "Bug report #234", "urgency": "urgent"}
{"event": "summary", "ts": "...", "total_new": 3, "total_pending": 7, "by_source": {"email": 2, "linear": 1, "daily-todo": 0}}
```

No triage in headless mode — just collect. Errors use `die()` → `{"event": "error", "message": "gws not available"}` with non-zero exit.

## Integration with other lot skills

- **lot-checkin**: morning check-in shows inbox count if > 0: "You have {n} pending items. Triage after check-in?"
- **lot-onboard**: scan phase checks email/Linear/daily-todos and reports inbox-relevant findings
- **lot-goals**: "act" triage action can create a key result under an existing goal
- **lot-drift**: archived items feed negative signal (user doesn't care about this type), acted items feed positive signal

## Anti-patterns

- Never auto-triage — always present items for human decision
- Never send messages during delegate — only draft
- Never collect from sources not in config.collect_sources
- Never run eval with fewer than 10 triaged items — not enough data
- Never apply skill updates without showing the diff and getting confirmation
- Never delete inbox items — always move to processed/ (audit trail)

## Failure modes

- GWS not available → skip email, note in collect output
- Linear not available → skip, note in output
- Daily note doesn't exist today → skip, note in output
- No items collected → "Inbox clear. Nothing new from {sources}."
- Eval with no processed items → "Not enough triage history for eval. Process some items first."
