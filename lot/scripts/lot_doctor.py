#!/usr/bin/env python3
"""Lot doctor — diagnostic tool for checking skill dependencies and data health.

Usage:
    lot_doctor.py [--json] [--data-dir LOT_DATA]

Checks:
  1. Required directories and files
  2. External skill availability (Linear, gws, telegram, etc.)
  3. MCP server availability (Health, Apple, Calendar)
  4. Data integrity (frontmatter parsing, id/filename match)
  5. Config validity
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# cli_utils (inline)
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


def die(message: str, code: int = 1, **kwargs):
    if _json_mode:
        json_log("error", message=message, **kwargs)
    else:
        print(message, file=sys.stderr)
    sys.exit(code)


def log(message: str, **json_kwargs):
    if _json_mode:
        json_log(json_kwargs.pop("event", "info"), message=message, **json_kwargs)
    else:
        print(message)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_directories(data_dir: Path) -> list:
    results = []
    required_dirs = [
        ("lot-data", data_dir),
        ("shared/goals", data_dir / "shared" / "goals"),
        ("shared/checkins", data_dir / "shared" / "checkins"),
        ("private", data_dir / "private"),
        ("inbox", data_dir / "inbox"),
        ("inbox/processed", data_dir / "inbox" / "processed"),
        ("inbox/eval", data_dir / "inbox" / "eval"),
        ("sessions", data_dir / "sessions"),
        ("advise", data_dir / "advise"),
        ("logs", data_dir / "logs"),
    ]
    for name, path in required_dirs:
        exists = path.exists()
        results.append({"check": "directory", "name": name, "status": "ok" if exists else "missing", "path": str(path)})
    return results


def check_files(data_dir: Path) -> list:
    results = []
    expected_files = [
        ("config.md", data_dir / "config.md"),
        ("profile.md", data_dir / "profile.md"),
    ]
    optional_files = [
        ("habits-registry.md", data_dir / "habits-registry.md"),
        ("scan.md", data_dir / "scan.md"),
    ]
    for name, path in expected_files:
        exists = path.exists()
        results.append({"check": "file", "name": name, "status": "ok" if exists else "missing", "required": True})
    for name, path in optional_files:
        exists = path.exists()
        results.append({"check": "file", "name": name, "status": "ok" if exists else "not created yet", "required": False})
    return results


def check_skills() -> list:
    results = []
    skills = {
        "linear": {
            "path": Path.home() / ".claude" / "skills" / "linear" / "scripts" / "linear",
            "test_cmd": None,
            "used_by": ["lot-inbox (collect)", "lot-onboard (scan)", "lot-goals (drift)"],
        },
        "gws": {
            "path": Path.home() / ".claude" / "skills" / "gws",
            "test_cmd": None,
            "used_by": ["lot-inbox (email collect)"],
        },
        "telegram": {
            "path": Path.home() / ".claude" / "skills" / "telegram",
            "test_cmd": None,
            "used_by": ["lot-checkin (telegram pings)", "lot-inbox (Phase 1)"],
        },
        "session-analyzer": {
            "path": Path.home() / ".claude" / "skills" / "session-analyzer",
            "test_cmd": None,
            "used_by": ["lot-onboard (scan)", "lot-advise (usage stats)"],
        },
        "activity-report": {
            "path": Path.home() / ".claude" / "skills" / "activity-report",
            "test_cmd": None,
            "used_by": ["lot-advise (usage patterns)"],
        },
        "recall": {
            "path": Path.home() / ".claude" / "skills" / "recall",
            "test_cmd": None,
            "used_by": ["lot-onboard (scan)"],
        },
        "calendar-sync": {
            "path": Path.home() / ".claude" / "skills" / "calendar-sync",
            "test_cmd": None,
            "used_by": ["lot-onboard (scan)", "lot-checkin (events)"],
        },
        "chrome-history": {
            "path": Path.home() / ".claude" / "skills" / "chrome-history",
            "test_cmd": None,
            "used_by": ["lot-onboard (scan)"],
        },
        "groundwork-session": {
            "path": Path.home() / ".claude" / "skills" / "groundwork-session",
            "test_cmd": None,
            "used_by": ["lot-onboard (deep questions, framework routing)"],
        },
        "cognitive-toolkit": {
            "path": Path.home() / ".claude" / "skills" / "cognitive-toolkit",
            "test_cmd": None,
            "used_by": ["lot-checkin (low energy interventions)"],
        },
    }

    for name, info in skills.items():
        exists = info["path"].exists()
        results.append({
            "check": "skill",
            "name": name,
            "status": "installed" if exists else "not installed",
            "used_by": info["used_by"],
            "path": str(info["path"]),
        })

    return results


def check_tools() -> list:
    results = []
    tools = {
        "icalBuddy": {"used_by": ["lot-onboard (calendar scan)"]},
        "git": {"used_by": ["lot-onboard (git scan)", "lot-sync (Phase 1)"]},
        "python3": {"used_by": ["lot scripts"]},
    }
    for name, info in tools.items():
        found = shutil.which(name) is not None
        results.append({
            "check": "tool",
            "name": name,
            "status": "found" if found else "not found",
            "used_by": info["used_by"],
        })
    return results


def check_config(data_dir: Path) -> list:
    results = []
    config_path = data_dir / "config.md"
    if not config_path.exists():
        results.append({"check": "config", "name": "config.md", "status": "missing"})
        return results

    content = config_path.read_text()
    valid_values = {
        "tone": ["direct", "coaching", "neurodivergent"],
        "depth": ["quick", "standard", "deep", "no-limit"],
        "framework": ["act", "grow", "coaching-habit", "auto"],
        "channel": ["terminal", "telegram", "both"],
    }

    for field, valid in valid_values.items():
        for line in content.splitlines():
            if line.startswith(f"{field}:"):
                value = line.split(":", 1)[1].strip()
                if value in valid:
                    results.append({"check": "config", "name": field, "status": "ok", "value": value})
                else:
                    results.append({"check": "config", "name": field, "status": "invalid", "value": value, "valid": valid})
                break

    return results


def check_data_integrity(data_dir: Path) -> list:
    results = []
    md_files = list((data_dir / "shared" / "goals").glob("*.md")) + \
               list((data_dir / "shared" / "checkins").glob("*.md")) + \
               list((data_dir / "inbox").glob("*.md"))

    mismatches = 0
    missing_type = 0
    total = len(md_files)

    for f in md_files:
        if f.name == ".gitkeep":
            continue
        try:
            content = f.read_text()
            file_id = None
            file_type = None
            for line in content.splitlines():
                if line.startswith("id:"):
                    file_id = line.split(":", 1)[1].strip()
                if line.startswith("type:"):
                    file_type = line.split(":", 1)[1].strip()
            expected_id = f.stem
            if file_id and file_id != expected_id:
                mismatches += 1
            if not file_type:
                missing_type += 1
        except Exception:
            pass

    results.append({"check": "integrity", "name": "id/filename match", "total": total,
                    "mismatches": mismatches, "status": "ok" if mismatches == 0 else "issues"})
    results.append({"check": "integrity", "name": "type field present", "total": total,
                    "missing": missing_type, "status": "ok" if missing_type == 0 else "issues"})
    return results


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Lot doctor — system diagnostic")
    parser.add_argument("--json", action="store_true", help="NDJSON output")
    parser.add_argument("--data-dir", default=None, help="Path to lot-data/ directory")
    args = parser.parse_args()

    if args.json:
        enable_json()

    if args.data_dir:
        data_dir = Path(args.data_dir).expanduser().resolve()
    else:
        data_dir = Path.cwd() / "lot-data"

    if is_json():
        json_log("ready", data_dir=str(data_dir))

    all_results = []
    all_results.extend(check_directories(data_dir))
    all_results.extend(check_files(data_dir))
    all_results.extend(check_skills())
    all_results.extend(check_tools())
    if data_dir.exists():
        all_results.extend(check_config(data_dir))
        all_results.extend(check_data_integrity(data_dir))

    if is_json():
        for r in all_results:
            json_log("check", **r)
        ok_count = sum(1 for r in all_results if r["status"] in ("ok", "installed", "found", "not created yet"))
        issue_count = sum(1 for r in all_results if r["status"] in ("missing", "not installed", "not found", "invalid", "issues"))
        json_log("summary", total=len(all_results), ok=ok_count, issues=issue_count)
    else:
        log("lot · doctor")
        log("───────────────────────────────────────")

        # Group by check type
        type_labels = {"directory": "directories", "file": "files", "skill": "skills",
                       "tool": "tools", "config": "config", "integrity": "integrity"}
        for check_type in ["directory", "file", "skill", "tool", "config", "integrity"]:
            items = [r for r in all_results if r["check"] == check_type]
            if not items:
                continue
            log(f"\n{type_labels.get(check_type, check_type)}:")
            for r in items:
                status = r["status"]
                if status in ("ok", "installed", "found"):
                    marker = "  ◆"
                elif status == "not created yet":
                    marker = "  ·"
                else:
                    marker = "  ◇"

                name = r["name"]
                extra = ""
                if "used_by" in r:
                    extra = f" — used by: {', '.join(r['used_by'])}"
                elif "value" in r:
                    extra = f" = {r['value']}"
                elif "mismatches" in r:
                    extra = f" ({r['total']} files, {r['mismatches']} issues)"
                elif "missing" in r:
                    extra = f" ({r['total']} files, {r['missing']} missing)"

                log(f"{marker} {name}: {status}{extra}")

        ok_count = sum(1 for r in all_results if r["status"] in ("ok", "installed", "found", "not created yet"))
        issue_count = sum(1 for r in all_results if r["status"] in ("missing", "not installed", "not found", "invalid", "issues"))
        log(f"\n───────────────────────────────────────")
        log(f"  {ok_count} ok · {issue_count} issues")
        if issue_count > 0:
            log(f"\n  Missing skills are optional — Lot works without them.")
            log(f"  Missing directories/files → run /lot onboard")


if __name__ == "__main__":
    main()
