#!/usr/bin/env python3
"""
Bounty Acceptance Checklist

Before submitting any bounty PR, verify every criterion.
The $3,000 TT bounty was lost because we submitted code without
the required validation layer. This checklist prevents that.

Usage:
  python3 scripts/bounty_checklist.py --title "Fix X" --criteria-file criteria.json
  python3 scripts/bounty_checklist.py --check  # verify last submission
"""

import json
import sys
import subprocess
from pathlib import Path
from datetime import datetime

# ── Default Acceptance Criteria ─────────────────────────────────────
# Most engineering bounties require these 4 things:

DEFAULT_CRITERIA = [
    {
        "category": "fix",
        "title": "Code fix meets acceptance criteria",
        "description": "Fix addresses all listed requirements in the bounty spec",
        "required": True,
    },
    {
        "category": "tests",
        "title": "Regression tests added",
        "description": "Test cases that fail on main and pass with the fix",
        "required": True,
    },
    {
        "category": "benchmarks",
        "title": "Before/after performance validation",
        "description": "Benchmarks on required hardware/environment showing improvement",
        "required": True,
    },
    {
        "category": "integration",
        "title": "Integration / model-level verification",
        "description": "Verified against existing code/models that use the component",
        "required": True,
    },
    {
        "category": "ci",
        "title": "CI passes",
        "description": "All existing tests pass in addition to new ones",
        "required": True,
    },
]


def build_checklist(bounty_data: dict = None) -> list:
    """Build checklist from bounty data or use defaults."""
    if bounty_data and "criteria" in bounty_data:
        return bounty_data["criteria"]
    return list(DEFAULT_CRITERIA)


def check_fork_exists(repo: str = "tenstorrent/tt-metal") -> bool:
    """Check if we have a working fork."""
    result = subprocess.run(
        ["git", "ls-remote", "--heads", repo],
        capture_output=True, text=True, timeout=10,
        env={"GIT_ASKPASS": "echo"}
    )
    # Simplified check
    fork_path = Path(f"/sandbox/{repo.split('/')[-1]}")
    return fork_path.exists() and (fork_path / ".git").is_dir()


def run_tests_locally(test_path: str) -> tuple:
    """Run tests locally to verify they pass."""
    if not Path(test_path).exists():
        return False, "Test file not found"
    
    result = subprocess.run(
        ["python3", "-m", "pytest", test_path, "-v"],
        capture_output=True, text=True, timeout=300,
    )
    return result.returncode == 0, result.stderr[:200] if result.returncode != 0 else "All tests passed"


def generate_report(checklist_items: list, results: list) -> dict:
    """Generate a submission readiness report."""
    total = len(checklist_items)
    passed = sum(1 for r in results if r.get("passed"))
    failed = total - passed
    score = (passed / total * 100) if total > 0 else 0

    report = {
        "date": datetime.now().isoformat(),
        "score": f"{score:.0f}%",
        "passed": passed,
        "total": total,
        "ready_to_submit": score >= 100 and failed == 0,
        "items": [],
    }

    for item, result in zip(checklist_items, results):
        report["items"].append({
            "category": item["category"],
            "title": item["title"],
            "passed": result.get("passed", False),
            "details": result.get("details", ""),
        })

    return report


def main():
    """Generate and verify a bounty checklist."""
    print("=" * 60)
    print("Bounty Acceptance Checklist")
    print("=" * 60)

    criteria = build_checklist()

    print("\nChecklist items:")
    for i, c in enumerate(criteria, 1):
        req = "REQUIRED" if c.get("required") else "optional"
        print(f"  {i}. [{req}] {c['title']}")
        print(f"     {c['description']}")
        print()

    print("\n" + "=" * 60)
    print("LESSON FROM TT BOUNTY $3,000:")
    print("=" * 60)
    print("""
We submitted the fix but missed:
  ✗ No 70 test cases covering all bias layouts
  ✗ No Wormhole + Blackhole ttsim results  
  ✗ No Qwen2.5-32B / Qwen2.5-VL integration benchmarks
  ✗ CI didn't run from fork

The winning PR had all of these. Code alone = incomplete submission.
    """)

    print("\nTo use this checklist:")
    print("  1. Clone bounty criteria into bounty_data.json")
    print("  2. Run: python3 scripts/bounty_checklist.py")
    print("  3. Only submit when score = 100%")
    print("  4. Always run CI on your fork before submitting")


if __name__ == "__main__":
    main()
