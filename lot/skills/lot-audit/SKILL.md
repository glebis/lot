---
name: lot-audit
description: Audit an Obsidian vault or knowledge base for structure, patterns, gaps, and best practices. Finds what's working, what's broken, and suggests improvements. Non-destructive — reads only, proposes changes.
io_contract:
  reads:
    - "{vault}/**/*.md"
    - "{vault}/.obsidian/"
    - "lot-data/profile.md"
  writes:
    - "lot-data/audit/{YYYYMMDD}-vault-audit.md"
  returns: "audit report with scored findings and recommendations"
modes: [interactive]
tiers: [line, brief, full]
---

# lot-audit

Audit an existing vault for structure, patterns, and opportunities. Finds what's working, what's broken or stale, and suggests concrete improvements. Non-destructive — reads only, writes a report.

## When to use

- `/lot audit` — full vault audit
- `/lot audit quick` — fast scan (structure + staleness only, <30 seconds)
- `/lot audit {area}` — audit a specific area (e.g., `/lot audit daily`, `/lot audit people`, `/lot audit tags`)
- After onboarding, when the user has an existing vault and wants to improve it
- Periodically (lot-heartbeat can schedule monthly audits)

## CRITICAL: EXECUTION ORDER

**First action: ask the user what vault to audit.** Default to the current working directory if it has `.obsidian/`. Never start scanning without confirming the target.

## What you do

### Phase 1 — Scope

Use AskUserQuestion:

**Question:** "What should I audit?"

**Options:**
1. "Full vault audit" — everything, takes 2-5 minutes
2. "Quick health check" — structure + staleness, 30 seconds
3. "Specific area" — I'll ask which one

If "Specific area", use AskUserQuestion:
- Options: Daily notes, People notes, Tags/folders, Links/connections, Templates, Frontmatter consistency, Stale content

### Phase 2 — Scan

Run these checks. Skip any that don't apply to the selected scope.

#### 2a. Structure analysis

| Check | What to look for | How |
|-------|-----------------|-----|
| **Folder depth** | Flat vs. deep nesting. >3 levels deep is usually a problem. | `find . -type d -mindepth 4` |
| **Folder naming** | Consistent conventions (PascalCase, kebab-case, etc.) | List top-level folders, check pattern |
| **File count per folder** | Folders with >100 files are hard to navigate | `find . -type d -exec sh -c 'echo $(ls -1 "$1" \| wc -l) "$1"' _ {} \;` |
| **Orphan folders** | Empty folders or folders with only .gitkeep | Find dirs with 0 .md files |
| **Root clutter** | Files in vault root that should be in folders | Count .md files in root |

#### 2b. Content health

| Check | What to look for | How |
|-------|-----------------|-----|
| **Stale notes** | Notes not modified in 90+ days with no inbound links | mtime + backlink check |
| **Stub notes** | Notes with <50 words or marked #stub | Word count + tag check |
| **Empty notes** | Notes with only frontmatter, no body content | Check body after frontmatter |
| **Orphan notes** | Notes with no inbound or outbound wikilinks | Parse [[links]], build graph |
| **Broken wikilinks** | Links to notes that don't exist | Parse [[links]], check file exists |
| **Duplicate titles** | Multiple files with the same name (case-insensitive) | Group filenames |

#### 2c. Daily notes health

| Check | What to look for | How |
|-------|-----------------|-----|
| **Gaps** | Missing daily notes (days with no note) | List dates in Daily/, find gaps |
| **Empty dailies** | Daily notes with no content beyond template | Check if only frontmatter/template markers |
| **Consistency** | Do daily notes follow a template? Same sections? | Compare structure across 10 recent notes |
| **Frontmatter** | Do dailies have useful frontmatter or just dates? | Parse YAML |

#### 2d. People notes health

| Check | What to look for | How |
|-------|-----------------|-----|
| **Coverage** | How many people are mentioned in notes but have no People/ file? | Grep for @Name patterns, check against People/ |
| **Staleness** | People notes not updated in 180+ days | mtime check |
| **Completeness** | People notes with only a name, no context | Word count in People/ files |
| **Link density** | People notes not linked from daily notes or projects | Backlink count |

#### 2e. Tag and folder hygiene

| Check | What to look for | How |
|-------|-----------------|-----|
| **Tag sprawl** | >50 unique tags, many used only once | Parse all #tags, count usage |
| **Similar tags** | Tags that look like duplicates (#meeting vs #meetings, #ai vs #AI) | Fuzzy match |
| **Folder/tag overlap** | Folders and tags doing the same job | Compare folder names to tag names |
| **Uncategorized** | Notes with no tags and no folder assignment | Check for notes in root with no tags |

#### 2f. Frontmatter consistency

| Check | What to look for | How |
|-------|-----------------|-----|
| **Schema drift** | Same type of note using different frontmatter fields | Group by `type` field, compare keys |
| **Missing required fields** | Notes of a type that should have `type`, `created_date`, etc. | Check against expected schema per type |
| **Date format inconsistency** | Mixed formats: `2026-04-30` vs `[[20260430]]` vs `April 30` | Parse date fields |
| **Encoding issues** | Invalid YAML in frontmatter | Try parsing frontmatter |

#### 2g. Link graph analysis

| Check | What to look for | How |
|-------|-----------------|-----|
| **Hub notes** | Notes with >20 outbound links (potential MoCs) | Count outbound [[links]] |
| **Island clusters** | Groups of notes that link to each other but not to the rest | Connected components in link graph |
| **Dead ends** | Notes with inbound links but no outbound links | In-degree > 0, out-degree = 0 |
| **Bridge notes** | Notes that connect otherwise separate clusters | Betweenness centrality (approximate) |

### Phase 3 — Score and prioritize

For each finding, assign:

| Severity | Meaning | Examples |
|----------|---------|---------|
| **High** | Actively hurting usability or data integrity | Broken links, duplicate files, corrupt frontmatter |
| **Medium** | Reduces value but not urgent | Stale content, stub notes, tag sprawl |
| **Low** | Opportunity for improvement | Missing MoCs, orphan notes, empty dailies |

### Phase 4 — Present report

Use AskUserQuestion to let the user choose detail level:

**Question:** "How should I present the audit results?"

**Options:**
1. "Summary only" — top 5 findings, one line each
2. "Full report" — all findings grouped by category
3. "Actionable only" — just the things I can fix right now

Then present:

```
lot · vault audit · {date}
───────────────────────────────────────
vault: {path} · {total_notes} notes · {total_folders} folders

health score: {score}/100

high priority:
  · 23 broken wikilinks (top offenders: {file1}, {file2})
  · 3 duplicate filenames (case-insensitive)
  · Daily notes: 12 gaps in last 30 days

medium:
  · 147 stale notes (not modified in 90+ days, no inbound links)
  · 34 stub notes (#stub or <50 words)
  · Tag sprawl: 87 tags, 41 used only once

low:
  · 15 People notes with no context (name only)
  · No MoC for "Research" cluster (18 notes, 0 hub)
  · Root has 23 files that could be organized

recommendations:
  1. Fix broken links → /lot audit fix-links (auto-fixable)
  2. Archive stale notes → move 147 notes to Archive/
  3. Merge similar tags → #meeting + #meetings → #meeting
  4. Create Research MoC → hub note linking 18 related notes
  5. Set up daily note template → /lot daily setup

→ Pick a recommendation to act on (1-5), or "save" to keep the report
```

### Phase 5 — Act on recommendations (optional)

If the user picks a recommendation:

| Action | What Lot does |
|--------|---------------|
| **Fix broken links** | Scan for broken [[links]], suggest fixes (closest filename match), apply with confirmation |
| **Archive stale notes** | Move to `Archive/` folder, preserve all links. Show list first, confirm. |
| **Merge tags** | Rename tags across all files. Show affected files, confirm. Use `trash` for backups. |
| **Create MoC** | Generate a Map of Content linking related notes. Write to suggested location. |
| **Set up daily template** | Hand off to `/lot daily setup` |

All destructive actions require confirmation. File moves use the vault's rename script if available (`scripts/obsidian_move.py`).

### Phase 6 — Save report

Write to `lot-data/audit/{YYYYMMDD}-vault-audit.md`:

```yaml
---
id: {YYYYMMDD}-vault-audit
type: audit
scope: full
vault: "{path}"
total_notes: 1247
total_folders: 34
health_score: 72
high_count: 3
medium_count: 3
low_count: 3
owner: gleb
created: '[[{YYYYMMDD}]]'
---
```

Body: full findings with file lists and recommendations.

## Best practices Lot looks for

Beyond problems, the audit also identifies what's working well:

| Pattern | What it means | Example |
|---------|--------------|---------|
| **Hub-and-spoke** | Well-organized with MoC notes | "Your People/ folder has a clean MoC with 87% coverage" |
| **Consistent frontmatter** | Same fields across same-type notes | "All 43 project notes have type, status, and created_date" |
| **Active daily practice** | Regular daily notes with content | "27 of 30 daily notes this month have substantive content" |
| **Healthy link density** | Notes connect to each other | "Average 3.2 outbound links per note (good range: 2-5)" |
| **Clean naming** | Consistent file naming conventions | "People/ uses @Name.md consistently" |

These are reported as "strengths" at the top of the audit report.

## Integration with other skills

| Skill | Integration |
|-------|-------------|
| `lot-onboard` | Scan phase can trigger a quick audit to inform recommendations |
| `lot-heartbeat` | Monthly vault audit as a scheduled routine |
| `lot-advise` | Vault health score feeds into advise recommendations |
| `lot-daily` | Audit daily notes section informs template improvements |

## What you do NOT do

- Do not modify files without explicit confirmation per action
- Do not delete files — use `trash` command or move to Archive/
- Do not scan `.obsidian/`, `.git/`, `.smart-env/`, `node_modules/`, `.trash/`
- Do not audit vaults larger than 10,000 notes without asking (can be slow)
- Do not judge content quality — only structure, links, and metadata
- Do not recommend reorganizing a working system ("if it ain't broke...")
