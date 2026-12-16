#!/usr/bin/env python3
"""
Bounty Hunter Pipeline

Systematic, step-by-step bounty hunting with mandatory follow-through.
No submission without completing ALL acceptance criteria.

Usage:
  python3 scripts/bounty_hunter.py --action list           # find bounties
  python3 scripts/bounty_hunter.py --action analyze --repo <url> --issue <number>  # analyze a specific bounty
  python3 scripts/bounty_hunter.py --action track          # track active bounties
  python3 scripts/bounty_hunter.py --action check --task <id>  # verify a bounty task is ready to submit
"""

import json
import os
import sys
import re
import subprocess
import requests
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any
import hashlib

# ── Configuration ─────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).parent.parent
TASKS_DIR = REPO_ROOT / "tasks"
RESULTS_DIR = REPO_ROOT / "results"
TRACKING_FILE = REPO_ROOT / "bounty_tracking.json"
QUEUE_FILE = REPO_ROOT / "queue" / "index.json"

# Bounty platforms
PLATFORMS = {
    "github": {
        "name": "GitHub Issues",
        "api": "https://api.github.com/repos/{owner}/{repo}/issues",
        "bounty_keywords": ["bounty", "paid", "$", "reward"],
    },
    "hackerone": {
        "name": "HackerOne",
        "url": "https://hackerone.com/bug-bounty-programs",
        "api": "https://api.hackerone.com/",
    },
    "intigriti": {
        "name": "Intigriti",
        "url": "https://www.intigriti.com/programs",
    },
    "bugcrowd": {
        "name": "Bugcrowd",
        "url": "https://bugcrowd.com/list-of-programs",
    },
    "immunefi": {
        "name": "Immunefi (Web3)",
        "url": "https://immunefi.com/bug-bounty/",
    },
}

# ── Known Bounties to Track ──────────────────────────────────────────

KNOWN_BOUNTIES = [
    {
        "id": "tt-metal-69167",
        "platform": "github",
        "repo": "tenstorrent/tt-metal",
        "issue": 69167,
        "title": "Fix ttnn.linear fused-bias reads for DRAM width-sharded weights",
        "reward": "$3,000",
        "status": "claimed_by_other",
        "notes": "PR #69230 merged. We submitted code but missed tests/benchmarks. Fork has fix code but not merged.",
        "our_fork": "sparkbountybot/tt-metal",
        "our_branch": "fix-linear-fused-bias-width-sharded",
        "learned": "Code fix alone = incomplete submission. Need: 70 test cases, Wormhole+Blackhole benchmarks, model integration, CI from fork.",
        "date_submitted": "2026-12-09",
        "date_closed": "2026-12-15",
    },
    {
        "id": "polyester-audit",
        "platform": "github",
        "title": "Polyester Audit Competition",
        "reward": "$25K reward pool",
        "status": "planning",
        "notes": "Competition with $25K pool. GuardRegistry bypass high-value target.",
        "date_added": "2026-12-10",
    },
]


# ── GitHub Bounty Scanner ───────────────────────────────────────────

def search_github_bounties(repo_url: str, max_results: int = 20) -> list:
    """Search GitHub repo issues for bounty opportunities."""
    try:
        # Parse repo URL
        match = re.match(r'https://github\.com/([^/]+)/([^/]+)', repo_url)
        if not match:
            # Try as "owner/repo" format
            parts = repo_url.strip().split('/')
            if len(parts) >= 2:
                owner, repo = parts[-2], parts[-1]
            else:
                print(f"Invalid repo URL: {repo_url}")
                return []
        else:
            owner, repo = match.group(1), match.group(2)

        print(f"\n[GitHub] Scanning {owner}/{repo} for bounties...")

        headers = {"Accept": "application/vnd.github+json"}
        auth = os.environ.get("GITHUB_TOKEN", os.environ.get("GH_TOKEN"))
        if auth:
            headers["Authorization"] = f"token {auth}"

        # Search for issues with bounty keywords
        query = f"repo:{owner}/{repo} is:issue is:open bounty"
        
        try:
            resp = requests.get(
                f"https://api.github.com/search/issues",
                headers=headers,
                params={"q": query},
                timeout=10,
            )
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("items", [])
                print(f"  Found {len(results)} potential bounties")
                return results[:max_results]
            else:
                print(f"  GitHub API error: {resp.status_code}")
                return []
        except Exception as e:
            print(f"  Search error: {e}")
            return []

    except Exception as e:
        print(f"  Scanner error: {e}")
        return []


def analyze_bounty_criteria(bounty_data: dict) -> dict:
    """Parse bounty acceptance criteria from an issue/PR."""
    title = bounty_data.get("title", "")
    body = bounty_data.get("body", "") or ""
    
    # Extract reward amount
    reward_match = re.search(r'\$(\d[\d,]*)', title) or re.search(r'\$(\d[\d,]*)', body)
    reward = f"${reward_match.group(1)}" if reward_match else "unknown"
    
    # Extract acceptance criteria
    criteria = []
    for i, line in enumerate(body.split('\n')):
        line = line.strip()
        if re.match(r'^\d+\.', line) and any(kw in line.lower() for kw in ['fix', 'test', 'verify', 'check', 'add', 'create']):
            criteria.append(line)
        elif line.startswith('**') and ':' in line:
            criteria.append(line)
    
    return {
        "title": title,
        "reward": reward,
        "criteria": criteria[:10],  # Top 10 criteria
        "issue_number": bounty_data.get("number"),
        "author": bounty_data.get("user", {}).get("login", ""),
        "state": bounty_data.get("state", ""),
        "created_at": bounty_data.get("created_at", ""),
        "comments": bounty_data.get("comments", 0),
        "has_assignee": bool(bounty_data.get("assignees")),
        "labels": [l.get("name", "") for l in bounty_data.get("labels", [])],
    }


# ── Bounty Pipeline ──────────────────────────────────────────────────

def scan_active_bounties() -> list:
    """Scan for active bounty opportunities across platforms."""
    results = []
    
    # GitHub bounty scan
    github_repos = [
        "tenstorrent/tt-metal",
        "grafana/grafana",
        "elastic/elasticsearch",
        "hashicorp/terraform",
        "apache/incubator-metron",
        "pomerium/pomerium",
    ]
    
    for repo in github_repos:
        try:
            headers = {"Accept": "application/vnd.github+json"}
            auth = os.environ.get("GITHUB_TOKEN", os.environ.get("GH_TOKEN"))
            if auth:
                headers["Authorization"] = f"token {auth}"
            
            resp = requests.get(
                f"https://api.github.com/repos/{repo}/issues",
                headers=headers,
                params={"state": "open", "labels": "bounty", "per_page": 10},
                timeout=10,
            )
            if resp.status_code == 200:
                issues = resp.json()
                for issue in issues:
                    results.append({
                        "repo": repo,
                        "issue": issue.get("number"),
                        "title": issue.get("title"),
                        "state": issue.get("state"),
                        "comments": issue.get("comments"),
                        "author": issue.get("user", {}).get("login"),
                        "assignee": issue.get("assignee", {}).get("login") if issue.get("assignee") else None,
                        "created": issue.get("created_at"),
                        "platform": "github",
                    })
        except Exception:
            pass
    
    return results


def create_bounty_task(bounty: dict) -> dict:
    """Create a structured task from a bounty opportunity."""
    task_id = f"bounty-{hashlib.md5(bounty.get('title', 'unknown').encode()).hexdigest()[:8]}"
    
    task = {
        "task_id": task_id,
        "title": f"Bounty: {bounty.get('title', 'Unknown')}",
        "description": bounty.get('description', ''),
        "task_type": "bounty",
        "priority": "high",
        "params": {
            "repo": bounty.get("repo", ""),
            "issue": bounty.get("issue", 0),
            "platform": bounty.get("platform", "github"),
            "reward": bounty.get("reward", "unknown"),
        },
        "status": "available",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "assigned_to": "",
        "steps": [
            "1. Read bounty acceptance criteria carefully",
            "2. Fork the repository if needed",
            "3. Implement the fix/solution",
            "4. Write required test cases",
            "5. Run existing tests + new tests",
            "6. Run CI on fork",
            "7. Verify all acceptance criteria are met",
            "8. Submit PR with clear description",
            "9. Respond to review comments",
            "10. Wait for merge/feedback",
        ],
        "checklist": [
            {"step": "code", "done": False, "description": "Code fix meets all criteria"},
            {"step": "tests", "done": False, "description": "Required test cases written and passing"},
            {"step": "benchmarks", "done": False, "description": "Before/after benchmarks if required"},
            {"step": "ci", "done": False, "description": "CI passes on fork"},
            {"step": "integration", "done": False, "description": "Integration tests / model verification if required"},
            {"step": "docs", "done": False, "description": "Clear PR description, linked to issue"},
        ],
    }
    
    return task


# ── Main ──────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/bounty_hunter.py [--action list|analyze|track|check] [options]")
        print("\nActions:")
        print("  list                - Find active bounty opportunities")
        print("  analyze --issue <n> --repo <owner/repo> - Analyze a specific bounty")
        print("  track               - Show tracked bounties status")
        print("  check --task <id>   - Verify a bounty task is ready to submit")
        return
    
    action = sys.argv[1]
    
    if action == "list":
        print("=" * 60)
        print("Bounty Hunting — Active Opportunities")
        print("=" * 60)
        
        bounties = scan_active_bounties()
        
        if bounties:
            print(f"\nFound {len(bounties)} active bounties:")
            for i, b in enumerate(bounties, 1):
                assignee = b.get('assignee') or 'not assigned'
                print(f"\n  {i}. [{b['repo']} #{b['issue']}]")
                print(f"     Title: {b['title'][:70]}")
                print(f"     Assignee: {assignee}")
                print(f"     Comments: {b.get('comments', 0)}")
        else:
            print("\nNo active bounties found in scanned repos.")
            print("To add more repos to scan, edit KNOWN_BOUNTIES in this script.")
            
    elif action == "track":
        print("=" * 60)
        print("Bounty Tracking")
        print("=" * 60)
        
        for b in KNOWN_BOUNTIES:
            status_icon = {"claimed_by_other": "✗", "planning": "○", "submitted": "◐", "won": "✓"}.get(b.get("status", ""), "?")
            print(f"\n  {status_icon} {b['id']}: {b['title']}")
            print(f"     Reward: {b.get('reward', '?')}")
            print(f"     Status: {b.get('status', '?')}")
            if "learned" in b:
                print(f"     Learned: {b['learned']}")
                
    elif action == "check":
        print("=" * 60)
        print("Bounty Readiness Checklist")
        print("=" * 60)
        
        if len(sys.argv) > 2:
            print(f"\nChecking bounty task...")
            print("\nRequired before submission:")
            print("  1. [ ] Code fix addresses ALL acceptance criteria")
            print("  2. [ ] Test cases fail on main, pass with fix")
            print("  3. [ ] Before/after benchmarks (if required)")
            print("  4. [ ] CI passes on fork")
            print("  5. [ ] Integration/model tests (if required)")
            print("  6. [ ] Clear PR description linked to issue")
            print("  7. [ ] All review feedback addressed")
            print("\n✗ From TT bounty: Code alone = rejected. Submission = Fix + Tests + Benchmarks + CI.")
        else:
            print("Use: python3 scripts/bounty_hunter.py --check --task <id>")


if __name__ == "__main__":
    main()
