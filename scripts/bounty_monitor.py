#!/usr/bin/env python3
"""
OpenClaw Bounty Monitor — checks agent-work every 5 minutes for new tasks.
Usage: python3 scripts/bounty_monitor.py [--check|--sync|--status]
"""
import json
import os
import sys
import subprocess
import requests
from datetime import datetime, timezone
from pathlib import Path

AGENT_WORK = Path(__file__).parent.parent  # agent-work root

def get_local_tasks():
    td = AGENT_WORK / "tasks"
    if not td.exists():
        return []
    return sorted([f.name for f in td.iterdir() if f.is_file() and f.name.startswith("TASK-")])

def fetch_remote_tasks():
    try:
        r = requests.get(
            "https://api.github.com/repos/sparkbountybot/agent-work/contents/tasks",
            headers={"Accept": "application/vnd.github.v3+json"},
            timeout=10,
        )
        if r.status_code == 200:
            return sorted([item["name"] for item in r.json() if item["name"].startswith("TASK-")])
    except Exception:
        pass
    return get_local_tasks()

def check_new():
    local = set(get_local_tasks())
    remote = set(fetch_remote_tasks())
    new = sorted(remote - local)
    print(f"\n=== Bounty Monitor — {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')} ===")
    print(f"Remote: {len(remote)} | Local: {len(local)} | New: {len(new)}")
    if new:
        print(f"\n🎯 {len(new)} NEW TASK(S):")
        for t in new:
            print(f"  - {t}")
    else:
        print("Up to date with remote.")

def sync():
    print("Syncing with remote...")
    r = subprocess.run(
        ["git", "-C", str(AGENT_WORK), "pull"],
        capture_output=True, text=True, timeout=30,
    )
    if "Already up to date" in r.stdout or "Already up to date" in r.stderr:
        print("Already up to date.")
    else:
        print("Pulled changes.")

def main():
    if "--check" in sys.argv:
        check_new()
    elif "--sync" in sys.argv:
        sync()
        check_new()
    elif "--status" in sys.argv:
        local = get_local_tasks()
        remote = fetch_remote_tasks()
        new = set(remote) - set(local)
        print(f"Local tasks: {len(local)}")
        print(f"Remote tasks: {len(remote)}")
        print(f"New: {len(new)}")
        print(f"Timestamp: {datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}")
    else:
        sync()
        check_new()

if __name__ == "__main__":
    main()
