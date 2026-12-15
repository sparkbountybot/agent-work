#!/usr/bin/env python3
"""
agent-work - Task Queue API
Push and pull tasks from the distributed task queue.
This is the interface between nexus-distributed nodes and agent-work.
"""

import json
import hashlib
import uuid
import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

QUEUE_DIR = Path(__file__).parent.parent / "queue"
TASKS_DIR = Path(__file__).parent.parent / "tasks"
RESULTS_DIR = Path(__file__).parent.parent / "results"
INDEX_FILE = QUEUE_DIR / "index.json"

# NexusShield signing key (placeholder — use environment variable or vault)
SIGNING_KEY = os.environ.get("NEXUS_SIGNING_KEY", "")


def ensure_queue_dir():
    QUEUE_DIR.mkdir(exist_ok=True)
    if not INDEX_FILE.exists():
        initial = {
            "version": "1.0",
            "updated": datetime.now(timezone.utc).isoformat(),
            "tasks": [],
            "stats": {"total": 0, "available": 0, "claimed": 0, "completed": 0, "failed": 0}
        }
        save_json(INDEX_FILE, initial)


def load_index():
    ensure_queue_dir()
    return load_json(INDEX_FILE)


def save_index(index):
    index["updated"] = datetime.now(timezone.utc).isoformat()
    index["stats"]["total"] = len(index["tasks"])
    index["stats"]["available"] = sum(1 for t in index["tasks"] if t["status"] == "available")
    index["stats"]["claimed"] = sum(1 for t in index["tasks"] if t["status"] == "claimed")
    index["stats"]["completed"] = sum(1 for t in index["tasks"] if t["status"] == "completed")
    index["stats"]["failed"] = sum(1 for t in index["tasks"] if t["status"] == "failed")
    save_json(INDEX_FILE, index)


def load_json(path):
    with open(path) as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def sign_task(task):
    """Cryptographically sign a task (placeholder for real crypto)."""
    if not SIGNING_KEY:
        # No signing key — generate a simple hash for now
        task["signature"] = hashlib.sha256(
            f"{task['task_id']}:{task['created_at']}".encode()
        ).hexdigest()
    else:
        task["signature"] = f"signed:{task['task_id']}"
    return task


def push_task(title, description, command, task_type="python", priority="medium", reward=0.1):
    """Push a new task to the queue."""
    ensure_queue_dir()
    index = load_index()

    task_id = f"nexus-{str(uuid.uuid4())[:8]}"
    # Also keep the old sequential numbering for legacy compatibility
    existing_ids = [t["task_id"] for t in index["tasks"]]
    nums = []
    for eid in existing_ids:
        if eid.startswith("TASK-"):
            try:
                nums.append(int(eid.split("-")[1]))
            except (ValueError, IndexError):
                pass
    next_num = max(nums, default=0) + 1
    legacy_id = f"TASK-{next_num:03d}_{title.lower().replace(' ', '-')[:30]}"

    task = {
        "task_id": task_id,
        "legacy_id": legacy_id,
        "title": title,
        "description": description,
        "command": command,
        "task_type": task_type,
        "priority": priority,
        "min_signal": 0.0,
        "reward_signal": reward,
        "status": "available",
        "assigned_to": None,
        "created_by": "nexus-shield-core",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "claimed_at": None,
        "completed_at": None,
        "result_hash": None,
        "notes": [],
    }

    task = sign_task(task)
    index["tasks"].append(task)
    save_index(index)

    # Also create a legacy task file for backward compatibility
    task_file = TASKS_DIR / f"{legacy_id}.md"
    with open(task_file, "w") as f:
        f.write(f"""# {title}

---
id: {legacy_id}
status: pending
priority: {priority}
task_id: {task_id}
---

## What to do
{description}

## Command
```
{command}
```

## Expected result
See task_id: {task_id} in queue/index.json for verification.
""")

    print(f"Pushed: {legacy_id} ({task_id})")
    print(f"  Title: {title}")
    print(f"  Priority: {priority}")
    print(f"  Reward: {reward} signal")
    return task_id


def pull_tasks(min_signal=0.0, limit=5):
    """Pull available tasks for a node with sufficient reputation."""
    ensure_queue_dir()
    index = load_index()

    available = [
        t for t in index["tasks"]
        if t["status"] == "available" and t.get("min_signal", 0) <= min_signal
    ]

    # Sort by priority
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    available.sort(key=lambda t: priority_order.get(t.get("priority", "low"), 3))

    return available[:limit]


def claim_task(task_id, machine_id):
    """Claim a task for a machine node."""
    ensure_queue_dir()
    index = load_index()

    for task in index["tasks"]:
        if task["task_id"] == task_id or task.get("legacy_id") == task_id:
            if task["status"] != "available":
                print(f"Task {task_id} is {task['status']}")
                return None
            task["status"] = "claimed"
            task["assigned_to"] = machine_id
            task["claimed_at"] = datetime.now(timezone.utc).isoformat()
            save_index(index)
            print(f"Claimed: {task_id} -> {machine_id}")
            return task

    print(f"Task {task_id} not found")
    return None


def submit_result(task_id, success, output, error=None):
    """Submit a completed result for a task."""
    ensure_queue_dir()
    index = load_index()

    result_hash = hashlib.sha256(output.encode()).hexdigest()

    for task in index["tasks"]:
        if task["task_id"] == task_id or task.get("legacy_id") == task_id:
            if task["status"] != "claimed":
                print(f"Task {task_id} is {task['status']}, cannot submit result")
                return None

            status = "completed" if success else "failed"
            task["status"] = status
            task["completed_at"] = datetime.now(timezone.utc).isoformat()
            task["result_hash"] = result_hash

            # Save to results directory
            RESULTS_DIR.mkdir(exist_ok=True)
            result_file = RESULTS_DIR / f"{task_id}_result.json"
            result_data = {
                "task_id": task_id,
                "status": status,
                "success": success,
                "summary": "Task completed successfully" if success else f"Task failed: {error}",
                "output": output,
                "errors": [error] if error else [],
                "result_hash": result_hash,
                "completed_at": task["completed_at"],
            }
            save_json(result_file, result_data)

            save_index(index)
            print(f"Submitted: {task_id} -> {status} (hash: {result_hash[:16]}...)")
            return result_data

    print(f"Task {task_id} not found")
    return None


def get_stats():
    """Get queue statistics."""
    ensure_queue_dir()
    index = load_index()
    return index["stats"]


def get_queue():
    """Return the full queue as JSON."""
    ensure_queue_dir()
    index = load_index()
    return index


def main():
    parser = argparse.ArgumentParser(description="agent-work task queue API")
    subparsers = parser.add_subparsers(dest="action", help="Command to run")

    # push
    push_parser = subparsers.add_parser("push", help="Push a new task")
    push_parser.add_argument("--title", required=True)
    push_parser.add_argument("--description", required=True)
    push_parser.add_argument("--cmd", required=True, help="Task command to execute")
    push_parser.add_argument("--type", default="python", choices=["python", "shell", "generic"])
    push_parser.add_argument("--priority", default="medium", choices=["critical", "high", "medium", "low"])
    push_parser.add_argument("--reward", type=float, default=0.1)

    # pull
    pull_parser = subparsers.add_parser("pull", help="Pull available tasks")
    pull_parser.add_argument("--signal", type=float, default=0.0, help="Node signal level")
    pull_parser.add_argument("--limit", type=int, default=5)
    pull_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # claim
    claim_parser = subparsers.add_parser("claim", help="Claim a task")
    claim_parser.add_argument("task_id")
    claim_parser.add_argument("--machine", required=True, help="Machine ID")

    # submit
    submit_parser = subparsers.add_parser("submit", help="Submit result")
    submit_parser.add_argument("task_id")
    submit_parser.add_argument("--success", action="store_true")
    submit_parser.add_argument("--output", required=True)
    submit_parser.add_argument("--error", default=None)

    # stats
    subparsers.add_parser("stats", help="Show queue stats")

    # queue
    subparsers.add_parser("queue", help="Show full queue")

    args = parser.parse_args()

    if args.action == "push":
        push_task(args.title, args.description, args.cmd, args.type, args.priority, args.reward)
    elif args.action == "pull":
        tasks = pull_tasks(args.signal, args.limit)
        if args.json:
            print(json.dumps(tasks, indent=2))
        else:
            for t in tasks:
                print(f"  {t['legacy_id']} ({t['task_id']}): {t['title']} [{t['priority']}]")
    elif args.action == "claim":
        claim_task(args.task_id, args.machine)
    elif args.action == "submit":
        submit_result(args.task_id, args.success, args.output, args.error)
    elif args.action == "stats":
        stats = get_stats()
        print(json.dumps(stats, indent=2))
    elif args.action == "queue":
        print(json.dumps(get_queue(), indent=2))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
