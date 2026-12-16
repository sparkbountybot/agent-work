#!/usr/bin/env python3
"""
Feedback Channel — Team Communication Between Nodes

Nodes post feedback about:
- Observations (what they saw during a task)
- Questions (things they're unsure about, need help with)
- Suggestions (ideas for better approaches, new tools, improvements)
- Warnings (risk detected, something unusual)

Feedback is visible to all nodes and the operator.
Coordinator reads feedback periodically and can surface important items.

Usage:
  python3 scripts/feedback.py --post --type observation --from node --message "..."
  python3 scripts/feedback.py --read          # read all feedback
  python3 scripts/feedback.py --read --type question  # read only questions
  python3 scripts/feedback.py --read --resolved false  # read unresolved
"""

import json
import sys
import os
import hashlib
import argparse
from pathlib import Path
from datetime import datetime, timezone


# ── Configuration ─────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).parent.parent
FEEDBACK_FILE = REPO_ROOT / "feedback.json"


# ── Helpers ──────────────────────────────────────────────────────────

def load_json(path: Path) -> dict:
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


def save_json(path: Path, data: dict) -> None:
    import tempfile, os
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix='.tmp')
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2)
        os.chmod(tmp, 0o644)
        os.rename(tmp, str(path))
    except:
        try: os.unlink(tmp)
        except: pass
        raise


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def generate_id(msg: str, sender: str, timestamp: str) -> str:
    """Generate unique feedback ID."""
    raw = f"{sender}:{msg[:50]}:{timestamp}"
    return f"fb-{hashlib.md5(raw.encode()).hexdigest()[:12]}"


# ── Feedback Operations ──────────────────────────────────────────────

VALID_TYPES = ["observation", "question", "suggestion", "warning"]
VALID_LEVELS = ["low", "medium", "high", "urgent"]


def post_feedback(
    msg: str,
    sender: str = "anonymous",
    ftype: str = "observation",
    priority: str = "medium",
    related_task: str = "",
    tags: list = None,
) -> dict:
    """Post a feedback item to the channel."""
    if ftype not in VALID_TYPES:
        print(f"[ERROR] Invalid type: {ftype}. Must be one of: {VALID_TYPES}")
        return {}
    if priority not in VALID_LEVELS:
        print(f"[ERROR] Invalid priority: {priority}. Must be one of: {VALID_LEVELS}")
        return {}

    data = load_json(FEEDBACK_FILE)
    if "feedback" not in data:
        data["feedback"] = []

    feedback_item = {
        "id": generate_id(msg, sender, now_iso()),
        "type": ftype,
        "message": msg,
        "sender": sender,
        "priority": priority,
        "related_task": related_task,
        "tags": tags or [],
        "resolved": False,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }

    data["feedback"].append(feedback_item)
    data["updated"] = now_iso()
    save_json(FEEDBACK_FILE, data)

    print(f"[OK] Feedback posted:")
    print(f"  ID: {feedback_item['id']}")
    print(f"  Type: {ftype}")
    print(f"  Priority: {priority}")
    print(f"  Message: {msg[:80]}")
    print(f"  Sender: {sender}")

    return feedback_item


def read_feedback(
    ftype: str = None,
    resolved: bool = None,
    sender: str = None,
    priority: str = None,
    limit: int = 50,
) -> list:
    """Read feedback with optional filters."""
    data = load_json(FEEDBACK_FILE)
    feedbacks = data.get("feedback", [])

    if ftype:
        feedbacks = [f for f in feedbacks if f.get("type") == ftype]
    if resolved is not None:
        feedbacks = [f for f in feedbacks if f.get("resolved") == resolved]
    if sender:
        feedbacks = [f for f in feedbacks if f.get("sender") == sender]
    if priority:
        feedbacks = [f for f in feedbacks if f.get("priority") == priority]

    # Sort by created_at descending (newest first)
    feedbacks.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return feedbacks[:limit]


def resolve_feedback(feedback_id: str, resolved: bool = True) -> bool:
    """Mark a feedback item as resolved or unresolved."""
    data = load_json(FEEDBACK_FILE)
    for item in data.get("feedback", []):
        if item["id"] == feedback_id:
            item["resolved"] = resolved
            item["updated_at"] = now_iso()
            save_json(FEEDBACK_FILE, data)
            status = "resolved" if resolved else "reopened"
            print(f"[OK] {feedback_id}: {status}")
            return True

    print(f"[WARN] Feedback ID not found: {feedback_id}")
    return False


def print_feedback_list(feedbacks: list) -> None:
    """Pretty-print feedback items."""
    if not feedbacks:
        print("No feedback items found.")
        return

    for i, fb in enumerate(feedbacks):
        status_icon = "✓" if fb.get("resolved") else "◉"
        type_icon = {"observation": "👁", "question": "❓", "suggestion": "💡", "warning": "⚠"}.get(fb.get("type", ""), "?")

        print(f"\n[{i+1}] {status_icon} {type_icon} [{fb.get('type', '?').upper()}] {fb.get('priority', '?').upper()}")
        print(f"    ID: {fb.get('id', '?')}")
        print(f"    From: {fb.get('sender', '?')}")
        print(f"    Message: {fb.get('message', '')[:100]}")
        if fb.get('related_task'):
            print(f"    Related task: {fb['related_task']}")
        if fb.get('tags'):
            print(f"    Tags: {', '.join(fb['tags'])}")


# ── Coordinator Integration ──────────────────────────────────────────

def check_feedback_for_coordinator() -> list:
    """
    Return high-priority unresolved feedback that the coordinator
    should surface to nodes. This is called by the coordinator
    periodically (every few cycles).
    """
    unresolved = read_feedback(resolved=False, limit=20)

    # Prioritize: warnings and urgent items first
    urgent_items = []
    for fb in unresolved:
        if fb.get("priority") in ("urgent", "high") and fb.get("type") == "warning":
            urgent_items.append(fb)

    if urgent_items:
        return urgent_items

    # Then all unresolved items, sorted by timestamp
    return unresolved


# ── Main ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Feedback Channel — Team communication between nodes")
    parser.add_argument("--post", action="store_true", help="Post a new feedback item")
    parser.add_argument("--read", action="store_true", help="Read feedback items")
    parser.add_argument("--resolve", type=str, help="Resolve a feedback item by ID")
    parser.add_argument("--type", choices=VALID_TYPES, help="Filter by type")
    parser.add_argument("--resolved", type=str, choices=["true", "false"], help="Filter by resolution status")
    parser.add_argument("--priority", choices=VALID_LEVELS, help="Filter by priority")
    parser.add_argument("--message", "-m", help="Feedback message (required with --post)")
    parser.add_argument("--sender", "-s", default="anonymous", help="Sender identity")
    parser.add_argument("--task", help="Related task ID")
    parser.add_argument("--tags", help="Comma-separated tags")
    parser.add_argument("--limit", type=int, default=20, help="Max items to display")

    args = parser.parse_args()

    if args.post:
        if not args.message:
            print("[ERROR] --message is required with --post")
            sys.exit(1)
        tags = [t.strip() for t in args.tags.split(",")] if args.tags else []
        post_feedback(
            msg=args.message,
            sender=args.sender,
            ftype=args.type or "observation",
            priority=args.priority or "medium",
            related_task=args.task or "",
            tags=tags,
        )

    elif args.read:
        resolved_arg = None
        if args.resolved:
            resolved_arg = args.resolved == "true"
        feedbacks = read_feedback(
            ftype=args.type,
            resolved=resolved_arg,
            sender=args.sender,
            priority=args.priority,
            limit=args.limit,
        )
        print_feedback_list(feedbacks)

    elif args.resolve:
        resolve_feedback(args.resolve, resolved=True)

    else:
        print("=" * 60)
        print("Feedback Channel — Team Communication")
        print("=" * 60)
        print("\nUsage:")
        print("  post feedback:")
        print('    python3 scripts/feedback.py --post -m "Found a vulnerability pattern in X" -s my-node -t observation --tags recon,vuln')
        print("\n  read feedback:")
        print("    python3 scripts/feedback.py --read")
        print("    python3 scripts/feedback.py --read --type question --resolved false")
        print("\n  resolve:")
        print("    python3 scripts/feedback.py --resolve fb-xxxxxxxxxxxx")
        print("\n  coordinator integration:")
        print("    check_feedback_for_coordinator() — returns high-priority items")
        print("\nTypes:", VALID_TYPES)
        print("Priority:", VALID_LEVELS)


if __name__ == "__main__":
    main()
