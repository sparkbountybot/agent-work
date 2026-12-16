#!/usr/bin/env python3
"""
Bounty Scanner — Daily Automated Bounty Discovery

Runs on a schedule to find new bounty opportunities.
Creates tasks in the queue automatically.
Updates tracked bounties with latest status.
Generates daily report.

Usage:
  python3 scripts/bounty_scanner.py          # Run now
  # Cron: 0 8 * * * cd /path/to/agent-work && python3 scripts/bounty_scanner.py
"""

import json
import os
import sys
import re
import subprocess
import requests
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional


# ── Configuration ─────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).parent.parent
QUEUE_FILE = REPO_ROOT / "queue" / "index.json"
TRACKING_FILE = REPO_ROOT / "bounty_tracking.json"
SCANNED_FILE = REPO_ROOT / "scanned_bounties.json"  # Dedup tracker
REPORT_FILE = REPO_ROOT / "logs" / "bounty_report.json"

# GitHub repos with active bounty programs (expand this list)
BOUNTY_REPOS = [
    "tenstorrent/tt-metal",          # AI hardware — engineering bounties
    "pomerium/pomerium",              # Zero-trust — security issues
    "hashicorp/terraform-provider-aws",  # Cloud security
    "elastic/elasticsearch",          # Open source security
    "grafana/grafana",               # Open source security
    "ansible/awx",                   # Open source security
    "theforeman/theforeman",         # Open source security
    "kubernetes/kubernetes",         # Security bounty program
    "apache/incubator-metron",       # Security
    "apache/incubator-mxnet",        # ML security
    "chaos-mesh/chaos-mesh",        # Chaos engineering security
    "open-telemetry/opentelemetry-collector",  # Open source security
    "cilium/cilium",                 # Network security
    "kubescape/kubescape",           # K8s security
    "aquasecurity/trivy",           # Container security
    "bridgecrewio/checkov",         # IaC security
    "gitleaks/gitleaks",            # Secret detection
    "wagoodman/dive",               # Container security
    "goreleaser/goreleaser",        # DevSecOps
    "mitre/cti",                    # Cyber threat intel
    "theupdateframework/python-tuf", # Supply chain security
]

# GitHub bounty scanning parameters
BOUNTY_KEYWORDS = ["bounty", "paid", "$", "reward", "compensation", "grants", "bug"]


# ── Helpers ──────────────────────────────────────────────────────────

def load_json(path: Path) -> dict:
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


def atomic_save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile, os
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


def get_github_token() -> Optional[str]:
    """Get GitHub token from environment or vault."""
    for key in ["GITHUB_TOKEN", "GH_TOKEN", "GITHUB_PAT"]:
        val = os.environ.get(key, "")
        if val:
            return val
    return None


def is_bounty_issue(issue: dict) -> tuple:
    """Check if a GitHub issue is a bounty and extract reward info."""
    title = issue.get("title", "").lower()
    body = (issue.get("body") or "").lower()
    full_text = f"{title} {body}"
    labels = [l.get("name", "").lower() for l in issue.get("labels", [])]

    is_bounty = False
    reward = None

    # Check labels
    if any(l in labels for l in ["bounty", "paid", "reward", "grants", "bug-bounty"]):
        is_bounty = True

    # Check for dollar amounts (common in bounties)
    money_matches = re.findall(r'\$(\d[\d,]*)', title) + re.findall(r'\$(\d[\d,]*)', body)
    if money_matches:
        # Filter out version numbers, etc.
        big_money = [m for m in money_matches if int(m.replace(',', '')) >= 100]
        if big_money:
            reward = f"${big_money[0]}"
            is_bounty = True

    # Check for bounty keywords when no money found
    if not is_bounty:
        bounty_phrases = ["bug bounty", "pay us", "reward for", "paid to", 
                          "compensation for", "prize for", "grant for",
                          "seeking researcher", "bounty program",
                          "hack the", "security researcher wanted",
                          "white hat", "responsible disclosure"]
        if any(phrase in full_text for phrase in bounty_phrases):
            is_bounty = True

    return is_bounty, reward


def scan_repo_issues(owner: str, repo: str) -> list:
    """Scan a GitHub repo for bounty opportunities — broad scan, not just labeled."""
    results = []
    token = get_github_token()
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    try:
        # Search for issues with money references
        search_query = f"repo:{owner}/{repo} is:open is:issue"
        
        resp = requests.get(
            f"https://api.github.com/search/issues",
            headers=headers,
            params={"q": search_query, "per_page": 30},
            timeout=15,
        )
        if resp.status_code == 200:
            search_data = resp.json()
            for issue in search_data.get("items", []):
                is_bounty, reward = is_bounty_issue(issue)
                if is_bounty:
                    results.append({
                        "repo": f"{owner}/{repo}",
                        "issue": issue.get("number"),
                        "title": issue.get("title", ""),
                        "state": issue.get("state", "open"),
                        "reward": reward,
                        "comments": issue.get("comments", 0),
                        "author": issue.get("user", {}).get("login", ""),
                        "assignee": issue.get("assignee", {}).get("login") if issue.get("assignee") else None,
                        "created": issue.get("created_at", ""),
                        "updated": issue.get("updated_at", ""),
                        "body": issue.get("body", ""),
                        "has_assignee": bool(issue.get("assignees")),
                        "labels": [l.get("name", "") for l in issue.get("labels", [])],
                        "platform": "github",
                    })
    except Exception as e:
        print(f"[WARN] Failed to scan {owner}/{repo}: {e}")

    return results


# ── Bounty Platform Scraping ─────────────────────────────────────────

def scrape_hackerone_recent() -> list:
    """Scrape HackerOne for recent active programs with bounties."""
    results = []
    try:
        resp = requests.get(
            "https://hackerone.com/bug-bounty-programs",
            headers={"Accept": "text/html"},
            timeout=15,
        )
        if resp.status_code == 200:
            # Parse program names and bounty amounts from HTML
            program_pattern = re.findall(r'class="[^"]*program-name[^"]*">([^<]+)', resp.text)
            amount_pattern = re.findall(r'\$(\d+)', resp.text)
            
            for i, program in enumerate(program_pattern[:20]):
                program = program.strip()
                results.append({
                    "repo": "hackerone",
                    "issue": f"hackerone-{i}",
                    "title": f"HackerOne: {program} Bug Bounty",
                    "state": "open",
                    "reward": f"$50+ (HackerOne program)",
                    "comments": 0,
                    "author": "",
                    "assignee": None,
                    "created": "",
                    "updated": "",
                    "body": "",
                    "has_assignee": False,
                    "platform": "hackerone",
                    "url": f"https://hackerone.com/{program.lower().replace(' ', '-')}",
                })
    except Exception as e:
        print(f"[WARN] Failed to scrape HackerOne: {e}")

    return results


def scrape_immunefi_bounties() -> list:
    """Scrape Immunefi for active web3 bounties."""
    results = []
    try:
        resp = requests.get(
            "https://immunefi.com/bug-bounty/",
            headers={"Accept": "text/html"},
            timeout=15,
        )
        if resp.status_code == 200:
            # Parse program names and amounts
            name_pattern = re.findall(r'class="[^"]*title[^"]*">([^<]+)', resp.text)
            amount_pattern = re.findall(r'\$([\d,]+)\w*(?=\s*(bounty|reward|pool))', resp.text)
            
            for i, name in enumerate(name_pattern[:20]):
                name = name.strip()
                results.append({
                    "repo": "immunefi",
                    "issue": f"immunefi-{i}",
                    "title": f"Immunefi: {name} Web3 Bounty",
                    "state": "open",
                    "reward": f"$100K+ (Web3 bounty)",
                    "comments": 0,
                    "author": "",
                    "assignee": None,
                    "created": "",
                    "updated": "",
                    "body": "",
                    "has_assignee": False,
                    "platform": "immunefi",
                })
    except Exception as e:
        print(f"[WARN] Failed to scrape Immunefi: {e}")

    return results


def scan_all_repos() -> list:
    """Scan all configured repos for bounties."""
    all_bounties = []
    seen_ids = set()

    for repo in BOUNTY_REPOS:
        parts = repo.split("/")
        if len(parts) != 2:
            continue

        print(f"[scanner] Scanning {repo}...", end=" ")
        bounties = scan_repo_issues(parts[0], parts[1])

        for b in bounties:
            key = f"{b['repo']}#{b['issue']}"
            if key not in seen_ids:
                seen_ids.add(key)
                all_bounties.append(b)

        print(f"found {len(bounties)} bounty issue(s)")

    return all_bounties


def scan_bounty_platforms() -> list:
    """Scan external bounty platforms for opportunities."""
    all_bounties = []

    print("[scanner] Checking HackerOne...", end=" ")
    hackerone = scrape_hackerone_recent()
    all_bounties.extend(hackerone)
    print(f"{len(hackerone)} programs")

    print("[scanner] Checking Immunefi...", end=" ")
    immunefi = scrape_immunefi_bounties()
    all_bounties.extend(immunefi)
    print(f"{len(immunefi)} bounties")

    return all_bounties


# ── Task Creation ─────────────────────────────────────────────────────

def create_bounty_task(bounty: dict) -> dict:
    """Create a structured task from a bounty opportunity."""
    bounty_key = f"{bounty['repo']}#{bounty['issue']}"
    task_id = f"bounty-{hashlib.md5(bounty_key.encode()).hexdigest()[:10]}"

    bounty_steps = [
        "Read bounty acceptance criteria carefully — all of them",
        "Fork the repository if required (or submit PR directly)",
        "Implement the fix/solution addressing ALL criteria",
        "Write test cases that fail on main and pass with fix",
        "Run existing tests + new tests — all must pass",
        "Run CI on fork if required",
        "Run benchmarks/prove improvement if required",
        "Write clear PR description linked to issue",
        "Respond to review comments promptly",
        "Verify PR is merged or bounty is awarded",
    ]

    task = {
        "task_id": task_id,
        "title": f"Bounty: {bounty.get('title', 'Unknown')}",
        "description": bounty.get("body", "")[:500] if bounty.get("body") else "",
        "task_type": "bounty",
        "priority": "high",
        "params": {
            "repo": bounty.get("repo", ""),
            "issue": bounty.get("issue", 0),
            "platform": bounty.get("platform", "github"),
            "reward": bounty.get("reward", "unknown"),
            "assignee": bounty.get("assignee"),
            "has_assignee": bounty.get("has_assignee", False),
        },
        "status": "available",
        "min_signal": 0.0,
        "created_at": now_iso(),
        "assigned_to": "",
        "assigned_by": "bounty-scanner",
        "steps": bounty_steps,
        "checklist": [
            {"step": "understand", "done": False, "description": "Understand all acceptance criteria"},
            {"step": "fork", "done": False, "description": "Fork or prepare submission"},
            {"step": "code", "done": False, "description": "Code fix meets ALL criteria"},
            {"step": "tests", "done": False, "description": "Required test cases written and passing"},
            {"step": "benchmarks", "done": False, "description": "Before/after benchmarks if required"},
            {"step": "ci", "done": False, "description": "CI passes on fork"},
            {"step": "integration", "done": False, "description": "Integration/model tests if required"},
            {"step": "pr", "done": False, "description": "Clear PR with description and links"},
            {"step": "review", "done": False, "description": "All review feedback addressed"},
        ],
    }

    return task


# ── Queue Integration ─────────────────────────────────────────────────

def queue_add_task(task: dict) -> bool:
    """Add a task to the queue."""
    if not QUEUE_FILE.exists():
        return False

    queue = load_json(QUEUE_FILE)
    existing_ids = {t["task_id"] for t in queue.get("tasks", [])}

    if task["task_id"] not in existing_ids:
        queue["tasks"].append(task)
        queue["updated"] = now_iso()
        atomic_save_json(QUEUE_FILE, queue)
        return True

    return False


def queue_check_status() -> dict:
    """Check current queue bounty task counts."""
    if not QUEUE_FILE.exists():
        return {"total": 0, "bounty": 0, "available": 0, "claimed": 0, "completed": 0}

    queue = load_json(QUEUE_FILE)
    tasks = queue.get("tasks", [])
    bounty_tasks = [t for t in tasks if t.get("task_type") == "bounty"]

    return {
        "total": len(tasks),
        "bounty": len(bounty_tasks),
        "bounty_available": len([t for t in bounty_tasks if t.get("status") == "available"]),
        "bounty_claimed": len([t for t in bounty_tasks if t.get("status") == "claimed"]),
        "bounty_completed": len([t for t in bounty_tasks if t.get("status") == "completed"]),
        "bounty_failed": len([t for t in bounty_tasks if t.get("status") == "failed"]),
    }


# ── Dedup & Tracking ─────────────────────────────────────────────────

def load_scanned_bounties() -> set:
    if SCANNED_FILE.exists():
        data = load_json(SCANNED_FILE)
        return set(data.get("scanned", []))
    return set()


def save_scanned_bounties(scanned: set) -> None:
    atomic_save_json(SCANNED_FILE, {"scanned": list(scanned), "last_scan": now_iso()})


def update_tracking(bounty: dict) -> bool:
    """Add bounty to tracking file."""
    tracking = load_tracking()
    key = f"{bounty['repo']}#{bounty['issue']}"

    for t in tracking:
        if t["id"] == key:
            t["last_checked"] = now_iso()
            t["state"] = bounty.get("state", t.get("state", "open"))
            t["assignee"] = bounty.get("assignee")
            t["comments"] = bounty.get("comments", t.get("comments", 0))
            atomic_save_json(TRACKING_FILE, tracking)
            return True

    tracking.append({
        "id": key,
        "repo": bounty["repo"],
        "issue": bounty["issue"],
        "title": bounty["title"][:80],
        "reward": bounty.get("reward", "unknown"),
        "state": bounty.get("state", "open"),
        "assignee": bounty.get("assignee"),
        "last_checked": now_iso(),
        "comments": bounty.get("comments", 0),
        "claimed_by": "unclaimed",
        "status": "available",
    })

    atomic_save_json(TRACKING_FILE, tracking)
    return True


def load_tracking() -> list:
    if TRACKING_FILE.exists():
        data = load_json(TRACKING_FILE)
        if isinstance(data, list):
            return data
        return data.get("bounties", [])
    return []


# ── Report Generation ─────────────────────────────────────────────────

def generate_report(new_bounties: list, stats: dict) -> dict:
    report = {
        "date": now_iso(),
        "scan_time_seconds": stats.get("scan_time", 0),
        "repos_scanned": stats.get("repos_scanned", 0),
        "new_bounties_found": len(new_bounties),
        "queue_stats": stats,
        "new_bounties": [],
        "summary": {
            "total_reward": sum(int(re.sub(r'[,$]', '', b.get("reward", "0"))) for b in new_bounties if b.get("reward", "0").isdigit()),
            "unclaimed": len([b for b in new_bounties if not b.get("has_assignee")]),
            "with_assignee": len([b for b in new_bounties if b.get("has_assignee")]),
        },
    }

    for b in new_bounties:
        report["new_bounties"].append({
            "repo": b["repo"],
            "issue": b["issue"],
            "title": b["title"][:80],
            "reward": b.get("reward", "unknown"),
            "assignee": b.get("assignee", "unclaimed"),
            "comments": b.get("comments", 0),
        })

    return report


def print_report(report: dict) -> None:
    print("\n" + "=" * 60)
    print("Bounty Scanner Report")
    print("=" * 60)

    summary = report.get("summary", {})
    print(f"\n  Repos scanned: {report.get('repos_scanned', 0)}")
    print(f"  New bounties: {report.get('new_bounties_found', 0)}")
    print(f"  Unclaimed: {summary.get('unclaimed', 0)}")
    print(f"  Already assigned: {summary.get('with_assignee', 0)}")
    print(f"  In queue: {report.get('queue_stats', {}).get('bounty_available', 0)} available")

    for b in report.get("new_bounties", []):
        assignee = b.get("assignee", "unclaimed") or "unclaimed"
        print(f"\n  {'✓' if assignee == 'unclaimed' else '○'} {b['repo']} #{b['issue']}")
        print(f"    {b['title'][:70]}")
        print(f"    Reward: {b.get('reward', '?')} | Assignee: {assignee}")


# ── Main ──────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("Bounty Scanner — Daily Automated Discovery")
    print(f"Time: {now_iso()}")
    print("=" * 60)

    import time
    start_time = time.time()

    # 1. Load existing scanned bounties (dedup)
    print("\n[scanner] Loading dedup database...")
    existing_scanned = load_scanned_bounties()
    print(f"  {len(existing_scanned)} previously scanned")

    # 2. Scan all repos
    print("\n[scanner] Scanning GitHub repos...")
    all_bounties = scan_all_repos()

    # 2b. Scan bounty platforms
    print("\n[scanner] Scanning bounty platforms...")
    platform_bounties = scan_bounty_platforms()
    all_bounties.extend(platform_bounties)
    print(f"[scanner] {len(platform_bounties)} platform opportunities found")

    # 3. Filter for NEW bounties (not previously seen)
    new_bounties = []
    for b in all_bounties:
        if b.get("platform") in ("hackerone", "immunefi"):
            key = b.get("issue", "")
        else:
            key = f"{b['repo']}#{b['issue']}"
        if key not in existing_scanned:
            new_bounties.append(b)
            existing_scanned.add(key)
            print(f"  [NEW] {b['repo']} #{b['issue']}: {b['title'][:60]}")

    # 4. Update tracking for all bounties
    for b in all_bounties:
        update_tracking(b)

    # 5. Create tasks for new bounties and add to queue
    for b in new_bounties:
        task = create_bounty_task(b)
        if queue_add_task(task):
            print(f"  [task] Added to queue: {task['task_id']}")

    # 6. Save dedup database
    save_scanned_bounties(existing_scanned)

    # 7. Generate and save report
    scan_time = time.time() - start_time
    stats = {
        "scan_time": round(scan_time, 2),
        "repos_scanned": len(BOUNTY_REPOS),
        "bounty_available": queue_check_status().get("bounty_available", 0),
        "bounty_claimed": queue_check_status().get("bounty_claimed", 0),
        "bounty_completed": queue_check_status().get("bounty_completed", 0),
        "bounty_failed": queue_check_status().get("bounty_failed", 0),
    }

    report = generate_report(new_bounties, stats)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    atomic_save_json(REPORT_FILE, report)

    # 8. Print summary
    print_report(report)

    print(f"\n[scanner] Done. Scan time: {scan_time:.1f}s")
    print(f"[scanner] Report saved to: {REPORT_FILE}")
    print(f"[scanner] Queue stats: {json.dumps(stats, indent=2)}")

    return report


if __name__ == "__main__":
    main()
