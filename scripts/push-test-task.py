#!/usr/bin/env python3
"""
Push a test bounty task to the queue for pipeline verification.

Usage: python3 scripts/push-test-task.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).parent.parent
QUEUE_FILE = REPO_ROOT / "queue" / "index.json"


def push_task(title: str, description: str, task_type: str = "bounty",
              action: str = "", target: str = "",
              priority: str = "medium", min_signal: float = 0.0) -> bool:
    """Push a task to the queue."""
    if not QUEUE_FILE.exists():
        print(f"[ERROR] Queue file not found at {QUEUE_FILE}")
        return False

    # Generate unique task ID
    task_id = f"bounty-test-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    task = {
        "task_id": task_id,
        "title": title,
        "task_type": task_type,
        "task_subtype": action,
        "priority": priority,
        "min_signal": min_signal,
        "params": {
            "action": action,
            "target": target,
        },
        "status": "available",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "assigned_to": "",
        "assigned_by": "push-test-task",
        "steps": [
            "Run the bounty executor against the target",
            "Collect findings",
            "Generate a report",
            "Submit results back to queue",
        ],
        "description": description,
    }

    with open(QUEUE_FILE) as f:
        queue = json.load(f)

    queue["tasks"].append(task)
    queue["updated"] = datetime.now(timezone.utc).isoformat()

    with open(QUEUE_FILE, "w") as f:
        json.dump(queue, f, indent=2)

    print(f"[OK] Task pushed:")
    print(f"  ID: {task_id}")
    print(f"  Title: {title}")
    print(f"  Type: {task_type}")
    print(f"  Action: {action}")
    print(f"  Target: {target}")
    print(f"  Status: available")
    print(f"  Queue now has {len(queue['tasks'])} tasks")

    return True


def main():
    if len(sys.argv) > 1:
        action = sys.argv[1]
    else:
        # Default: run a bounty scan
        action = "vdp"

    description = (
        f"Scan for {action} vulnerabilities and security issues. "
        "Follow the standard bounty hunter workflow: discover, analyze, validate, report."
    )

    success = push_task(
        title=f"Test Bounty: {action} Scanner",
        description=description,
        task_type="bounty",
        action=action,
        target="github.com",
        priority="medium",
        min_signal=0.0,
    )

    if success:
        print(f"\n[INFO] Next step: have a node run:")
        print(f"  python3 scripts/openclaw_coordinator.py")
        print(f"\n[INFO] The coordinator will pick up this task automatically.")


if __name__ == "__main__":
    main()
