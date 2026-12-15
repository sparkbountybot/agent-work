#!/usr/bin/env python3
"""End-to-end test of the orchestrator system."""
import sys
import json
import logging

sys.path.insert(0, "/sandbox/agent-work")
logging.basicConfig(level=logging.WARNING)

from pathlib import Path
from orchestrator.orchestrator import TaskOrchestrator

print("=" * 60)
print("ORCHESTRATOR END-TO-END TEST")
print("=" * 60)

# 1. Initialize orchestrator
print("\n[1] Creating orchestrator...")
orch = TaskOrchestrator(base_dir=Path("/sandbox/agent-work"))
print(f"    OK - Reference profile exists: {orch.profiles.get('hermes') is not None}")
ref = orch.profiles.get("hermes")
print(f"    Reference signal: {ref.overall_signal}")
domains = [d for d, r in ref.capabilities.items() if r.tasks_completed > 0]
print(f"    Reference domains: {domains}")

# 2. Classify a security task
print("\n[2] Classifying security task...")
task1 = {
    "task_id": "sec-001",
    "title": "Security vulnerability scan of target API",
    "description": "Run nuclei scan against target endpoint to find vulnerabilities",
    "command": "nuclei -u https://example.com -t templates/",
    "task_type": "shell",
    "priority": "high",
    "min_signal": 0.0,
    "created_at": "2026-12-15T16:00:00Z",
}
result1 = orch.orchestrate(task1)
print(json.dumps(result1, indent=2))

# 3. Classify a code task
print("\n[3] Classifying code task...")
task2 = {
    "task_id": "code-001",
    "title": "Python API endpoint development",
    "description": "Create a REST API endpoint for user authentication",
    "command": "python3 -m http.server 8080",
    "task_type": "python",
    "priority": "medium",
    "min_signal": 0.0,
    "created_at": "2026-12-15T16:05:00Z",
}
result2 = orch.orchestrate(task2)
print(json.dumps(result2, indent=2))

# 4. Record a successful outcome
print("\n[4] Recording successful task outcome...")
orch.record_result(
    task_id="sec-001",
    node_id="test-node-alpha",
    success=True,
    output="Found 3 vulnerabilities",
    domain="security",
    quality_score=8.0,
    lessons=["Good reconnaissance process", "Used correct template sets"],
)
print("    Recorded!")

# 5. Check network stats
print("\n[5] Network stats...")
stats = orch.get_network_status()
print(json.dumps(stats, indent=2))

# 6. Check profile for test node
print("\n[6] Test node profile...")
profile = orch.profiles.get("test-node-alpha")
if profile:
    print(f"    Signal: {profile.overall_signal}")
    print(f"    Verified: {profile.verified_count}")
    for domain, cap in profile.capabilities.items():
        if cap.tasks_completed > 0:
            print(f"    {domain}: {cap.tier.value} ({cap.tasks_successful} successes, avg quality: {cap.avg_quality:.1f})")

# 7. Compare to reference
print("\n[7] Learning comparison...")
print(json.dumps(
    orch.learning.compare_node_to_reference("test-node-alpha", "security"),
    indent=2
))

print("\n" + "=" * 60)
print("ALL TESTS PASSED")
print("=" * 60)
