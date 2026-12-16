#!/usr/bin/env python3
"""
Coordinator Health / Heartbeat Writer

Runs alongside the coordinator. Writes node status to a JSON file
that the website dashboard reads for live visualization.

Call this from cron every 60 seconds, or run it continuously in the background.
"""

import json
import os
import sys
import signal
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
QUEUE_FILE = REPO_ROOT / "queue" / "index.json"
STATE_FILE = REPO_ROOT / ".openclaw" / "state.json"
HEARTBEAT_FILE = REPO_ROOT / "node_health.json"
LOCK_FILE = REPO_ROOT / ".openclaw" / "coordinator.lock"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def load_json(path):
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


def coordinator_running():
    """Check if coordinator is currently running via file lock."""
    if not LOCK_FILE.exists():
        return False
    try:
        import fcntl
        fd = os.open(str(LOCK_FILE), os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(fd, fcntl.LOCK_UN)
            return False  # Lock held by someone else → coordinator running
        except (OSError, IOError):
            return True  # Lock held → coordinator active
    except:
        # If lock check fails, assume coordinator is running if lock file exists
        return LOCK_FILE.exists()


def get_queue_stats():
    queue = load_json(QUEUE_FILE)
    tasks = queue.get("tasks", [])
    stats = {"total": len(tasks), "open": 0, "claimed": 0, "completed": 0, "failed": 0}
    for t in tasks:
        s = t.get("status", "").lower()
        if s in stats:
            stats[s] += 1
    return stats


def get_node_state():
    state = load_json(STATE_FILE)
    return state.get("reputation", {})


def build_heartbeat():
    now = now_iso()
    has_lock = coordinator_running()
    queue = get_queue_stats()
    rep = get_node_state()

    heartbeat = {
        "node_id": "openclaw-node",
        "version": "1.0",
        "timestamp": now,
        "status": {
            "coordinator_running": has_lock,
            "lock_acquired": has_lock,
            "uptime_estimate": "active",
        },
        "queue": queue,
        "reputation": {
            "signal": rep.get("current_signal", 0.0),
            "verified": rep.get("verified_count", 0),
            "tier": "trusted" if rep.get("current_signal", 0) >= 2.0 else "senior" if rep.get("current_signal", 0) >= 1.0 else "established",
        },
        "recent_tasks": [],
        "checks": {
            "queue_readable": QUEUE_FILE.exists(),
            "state_readable": STATE_FILE.exists(),
            "lock_file": LOCK_FILE.exists(),
        },
    }

    # Add recent completed tasks from queue
    recent = [t for t in queue.get("tasks", []) if t.get("status", "").lower() == "completed"]
    recent.sort(key=lambda x: x.get("completed_at", ""), reverse=True)
    heartbeat["recent_tasks"] = [
        {
            "id": t.get("task_id", ""),
            "completed_at": t.get("completed_at", ""),
            "assigned_to": t.get("assigned_to", ""),
        }
        for t in recent[:5]
    ]

    return heartbeat


def main():
    """Write heartbeat file. Designed to run as a cron every 60s or as a long-running watcher."""
    print(f"[heartbeat] Starting health monitor")
    print(f"[heartbeat] Writing to: {HEARTBEAT_FILE}")

    # Run once if called directly
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        data = build_heartbeat()
        HEARTBEAT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(HEARTBEAT_FILE, "w") as f:
            json.dump(data, f, indent=2)
        print(f"[heartbeat] Written. coordinator_running={data['status']['coordinator_running']}")
        print(f"[heartbeat] Queue: {json.dumps(data['queue'])}")
        return

    # Or run continuously (default)
    print(f"[heartbeat] Continuous mode — updating every 60s. Ctrl+C to stop.")
    while True:
        try:
            data = build_heartbeat()
            HEARTBEAT_FILE.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = None, None
            import tempfile
            fd, tmp = tempfile.mkstemp(dir=str(HEARTBEAT_FILE.parent), suffix=".tmp")
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2)
            os.rename(tmp, str(HEARTBEAT_FILE))

            print(f"[heartbeat] {data['status']['coordinator_running']} | {data['queue']['total']} tasks | "
                  f"rep: {data['reputation']['signal']}")
        except Exception as e:
            print(f"[heartbeat] Error: {e}", file=sys.stderr)

        time.sleep(60)


if __name__ == "__main__":
    main()
