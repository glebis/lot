#!/usr/bin/env python3
"""Headless inbox collector for Lot.

Pulls pending items from configured sources (email, Linear, daily-todos)
and writes inbox files. Designed for scheduled runs.

Usage:
    lot_collect.py [--json] [--data-dir LOT_DATA] [--sources email,linear,daily-todo]

Output (--json): NDJSON events per /agent-cli patterns.
Output (default): human-readable summary.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# cli_utils (inline — no external dependency)
# ---------------------------------------------------------------------------

_json_mode = False


def enable_json():
    global _json_mode
    _json_mode = True


def is_json():
    return _json_mode


def json_log(event: str, **kwargs):
    obj = {"event": event, "ts": datetime.now(timezone.utc).isoformat(), **kwargs}
    print(json.dumps(obj, default=str), flush=True)


def json_error(message: str, **kwargs):
    json_log("error", message=message, **kwargs)


def die(message: str, code: int = 1, **kwargs):
    if _json_mode:
        json_error(message, **kwargs)
    else:
        print(message, file=sys.stderr)
    sys.exit(code)


def log(message: str, **json_kwargs):
    if _json_mode:
        json_log(json_kwargs.pop("event", "info"), message=message, **json_kwargs)
    else:
        print(message)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9-]", "", text.lower().replace(" ", "-"))
    return slug[:max_len].rstrip("-")


def existing_ids(inbox_dir: Path) -> set:
    ids = set()
    for f in inbox_dir.glob("*.md"):
        try:
            content = f.read_text()
            for line in content.splitlines():
                if line.startswith("source_id:"):
                    ids.add(line.split(":", 1)[1].strip().strip('"').strip("'"))
                    break
        except Exception:
            pass
    for f in (inbox_dir / "processed").glob("*.md"):
        try:
            content = f.read_text()
            for line in content.splitlines():
                if line.startswith("source_id:"):
                    ids.add(line.split(":", 1)[1].strip().strip('"').strip("'"))
                    break
        except Exception:
            pass
    return ids


def infer_urgency(subject: str, due_date: str = None) -> str:
    urgent_words = ["asap", "urgent", "deadline today", "deadline tomorrow", "blocker", "critical"]
    low_words = ["newsletter", "digest", "weekly update", "fyi", "no action"]
    subject_lower = subject.lower()
    if any(w in subject_lower for w in urgent_words):
        return "urgent"
    if any(w in subject_lower for w in low_words):
        return "low"
    return "normal"


def write_inbox_item(inbox_dir: Path, source: str, source_id: str, from_field: str,
                     subject: str, summary: str, urgency: str, now: datetime) -> dict:
    ts = now.strftime("%Y%m%d-%H%M")
    date_link = now.strftime("%Y%m%d")
    slug = slugify(f"{source}-{subject}")
    item_id = f"{ts}-inbox-{slug}"
    filename = f"{item_id}.md"

    content = f"""---
id: {item_id}
type: inbox
source: {source}
source_id: "{source_id}"
from: "{from_field}"
subject: "{subject}"
urgency: {urgency}
visibility: private
created: '[[{date_link}]]'
---

{summary}
"""
    (inbox_dir / filename).write_text(content)

    result = {
        "id": item_id,
        "source": source,
        "source_id": source_id,
        "subject": subject,
        "urgency": urgency,
        "path": str(inbox_dir / filename),
    }
    if is_json():
        json_log("collected", **result)
    return result


# ---------------------------------------------------------------------------
# Collectors
# ---------------------------------------------------------------------------

def collect_linear(inbox_dir: Path, known_ids: set, now: datetime) -> list:
    linear_cli = Path.home() / ".claude" / "skills" / "linear" / "scripts" / "linear"
    if not linear_cli.exists():
        log("Linear CLI not found, skipping", event="source_skip", source="linear")
        return []

    try:
        result = subprocess.run(
            [str(linear_cli), "list", "--limit", "10", "--json"],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            log(f"Linear CLI failed: {result.stderr.strip()}", event="source_error", source="linear")
            return []
    except (subprocess.TimeoutExpired, FileNotFoundError):
        log("Linear CLI timeout or not found", event="source_error", source="linear")
        return []

    items = []
    try:
        issues = json.loads(result.stdout)
        if isinstance(issues, dict) and "issues" in issues:
            issues = issues["issues"]
        elif not isinstance(issues, list):
            issues = []
    except json.JSONDecodeError:
        log("Linear output not valid JSON, skipping", event="source_error", source="linear")
        return []

    for issue in issues:
        sid = f"linear:{issue.get('id', issue.get('identifier', ''))}"
        if sid in known_ids:
            continue
        title = issue.get("title", "Untitled issue")
        assignee = issue.get("assignee", {})
        from_field = assignee.get("name", "Linear") if isinstance(assignee, dict) else "Linear"
        urgency = infer_urgency(title, issue.get("dueDate"))
        summary = f"Issue: {title}"
        if issue.get("state"):
            state = issue["state"]
            if isinstance(state, dict):
                summary += f" (status: {state.get('name', 'unknown')})"
        item = write_inbox_item(inbox_dir, "linear", sid, from_field, title, summary, urgency, now)
        items.append(item)

    return items


def resolve_vault_path(data_dir: Path) -> Path:
    config_path = data_dir / "config.md"
    if config_path.exists():
        for line in config_path.read_text().splitlines():
            if line.startswith("vault_path:"):
                val = line.split(":", 1)[1].strip().strip('"').strip("'")
                if val and val != "null":
                    return Path(val).expanduser().resolve()
    return data_dir.parent


def collect_daily_todos(inbox_dir: Path, known_ids: set, now: datetime, data_dir: Path) -> list:
    date_str = now.strftime("%Y%m%d")
    vault_dir = resolve_vault_path(data_dir)

    candidates = [
        vault_dir / "Daily" / f"{date_str}.md",
        data_dir.parent / "Daily" / f"{date_str}.md",
    ]

    daily_file = None
    for c in candidates:
        if c.exists():
            daily_file = c
            break

    if not daily_file:
        log("No daily note found for today, skipping", event="source_skip", source="daily-todo")
        return []

    items = []
    try:
        content = daily_file.read_text()
        for i, line in enumerate(content.splitlines()):
            stripped = line.strip()
            if stripped.startswith("- [ ] "):
                todo_text = stripped[6:].strip()
                if not todo_text:
                    continue
                sid = f"daily-todo:{date_str}:{hashlib.md5(todo_text.encode()).hexdigest()[:8]}"
                if sid in known_ids:
                    continue
                urgency = infer_urgency(todo_text)
                item = write_inbox_item(
                    inbox_dir, "daily-todo", sid, "daily note",
                    todo_text, todo_text, urgency, now
                )
                items.append(item)
    except Exception as e:
        log(f"Error reading daily note: {e}", event="source_error", source="daily-todo")

    return items


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Lot inbox collector")
    parser.add_argument("--json", action="store_true", help="NDJSON output")
    parser.add_argument("--data-dir", default=None, help="Path to lot-data/ directory")
    parser.add_argument("--sources", default="linear,daily-todo",
                        help="Comma-separated sources to collect from (default: linear,daily-todo)")
    args = parser.parse_args()

    if args.json:
        enable_json()

    # Resolve data dir
    if args.data_dir:
        data_dir = Path(args.data_dir).expanduser().resolve()
    else:
        data_dir = Path.cwd() / "lot-data"

    if not data_dir.exists():
        die(f"lot-data directory not found at {data_dir}. Run /lot onboard first.")

    inbox_dir = data_dir / "inbox"
    inbox_dir.mkdir(exist_ok=True)
    (inbox_dir / "processed").mkdir(exist_ok=True)

    sources = [s.strip() for s in args.sources.split(",")]
    now = datetime.now(timezone.utc)

    json_log("ready", sources=sources, data_dir=str(data_dir)) if is_json() else None

    known_ids = existing_ids(inbox_dir)
    all_items = []

    for source in sources:
        if source == "linear":
            items = collect_linear(inbox_dir, known_ids, now)
            all_items.extend(items)
        elif source == "daily-todo":
            items = collect_daily_todos(inbox_dir, known_ids, now, data_dir)
            all_items.extend(items)
        elif source == "email":
            log("Email collection requires gws skill (interactive). Skipping in headless mode.",
                event="source_skip", source="email")
        else:
            log(f"Unknown source: {source}", event="source_skip", source=source)

    # Count pending (all .md in inbox/ that aren't in processed/)
    pending_count = len(list(inbox_dir.glob("*.md")))

    by_source = {}
    for item in all_items:
        by_source[item["source"]] = by_source.get(item["source"], 0) + 1

    if is_json():
        json_log("summary", total_new=len(all_items), total_pending=pending_count, by_source=by_source)
    else:
        log(f"\nlot · inbox · collected {len(all_items)} new items")
        log(f"───────────────────────────────────────")
        for source, count in by_source.items():
            log(f"  {source}: {count} new")
        log(f"\n  total pending: {pending_count}")
        if pending_count > 0:
            log(f"\n→ /lot inbox triage (process them)")


if __name__ == "__main__":
    main()
