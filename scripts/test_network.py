#!/usr/bin/env python3
"""
Network Simulator — test the full system without real nodes.

Creates fake nodes with different capability profiles, routes tasks,
and verifies the orchestrator works correctly.

Usage:
  cd /sandbox/agent-work && python3 scripts/test_network.py
"""

import json
import sys
import random
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.classifier import TaskClassifier, TaskDomain, Complexity
from orchestrator.router import TaskRouter
from orchestrator.policy import PolicyEngine
from orchestrator.profiles import CapabilityProfile, ProfileManager, CapabilityRecord, TaskOutcome
from orchestrator.learning import LearningSystem


class FakeNode:
    """A simulated node with a capability profile."""
    
    def __init__(self, name: str, domain: str, level: int):
        self.name = name
        self.domain = domain
        self.level = level  # 0-5 (beginner to master)
        self.profile = CapabilityProfile(node_id=name)
        
        # Seed with simulated capability
        cap = CapabilityRecord(domain=domain)
        base_successes = level * 5 + random.randint(0, 3)
        cap.tasks_completed = base_successes
        cap.tasks_successful = base_successes - random.randint(0, 1)
        cap.avg_quality = 6.0 + (level * 0.5)
        cap.confidence = min(0.95, 0.3 + (level * 0.15))
        cap.lessons = [f"learned_{domain}_{i}" for i in range(level)]
        
        self.profile.capabilities[domain] = cap
        self.profile.overall_signal = min(2.0, 0.5 * level)
    
    def to_profile_dict(self) -> dict:
        return self.profile.to_dict()


def run_simulation():
    """Run a full network simulation."""
    print("=" * 70)
    print("  NEXUS NETWORK SIMULATION")
    print("  Testing orchestrator with fake nodes")
    print("=" * 70)
    
    random.seed(42)  # Reproducible
    
    # Setup
    base_dir = Path("/sandbox/agent-work")
    classifier = TaskClassifier()
    profile_manager = ProfileManager(base_dir / "orchestrator" / "profiles")
    policy = PolicyEngine()
    learning = LearningSystem(base_dir / "orchestrator" / "learning")
    router = TaskRouter(profile_manager)
    
    # Create fake nodes with different specializations
    nodes = [
        FakeNode("security-expert", "security", 4),
        FakeNode("security-scout", "security", 2),
        FakeNode("code-master", "code", 5),
        FakeNode("ops-engineer", "ops", 3),
        FakeNode("research-grad", "research", 2),
        FakeNode("creative-writer", "creative", 3),
        FakeNode("jack-of-all", "analysis", 1),
    ]
    
    print(f"\n[1] Created {len(nodes)} fake nodes:")
    for node in nodes:
        print(f"    {node.name}: {node.domain} level {node.level} ({node.profile.overall_signal:.1f} signal)")
    
    # Add to profile manager
    for node in nodes:
        profile = profile_manager.get_or_create(node.name, "node")
        profile.overall_signal = node.profile.overall_signal
        for domain, cap in node.profile.capabilities.items():
            profile.capabilities[domain] = cap
    
    profile_manager.save_all()
    
    # Create test tasks
    tasks = [
        {
            "task_id": "sim-sec-001",
            "title": "Vulnerability scan of web API",
            "description": "Run security scan on target API endpoint",
            "command": "python3 -c 'print(\"scan complete\")'",
            "task_type": "shell",
            "priority": "high",
            "min_signal": 0.0,
            "metadata": {"created_at": datetime.now(timezone.utc).isoformat()},
        },
        {
            "task_id": "sim-code-001",
            "title": "Implement REST endpoint",
            "description": "Create Python API endpoint for user auth",
            "command": "python3 -m http.server 8080",
            "task_type": "python",
            "priority": "medium",
            "min_signal": 0.0,
            "metadata": {"created_at": datetime.now(timezone.utc).isoformat()},
        },
        {
            "task_id": "sim-ops-001",
            "title": "Deploy staging environment",
            "description": "Deploy application to staging server",
            "command": "deploy.sh --env staging",
            "task_type": "shell",
            "priority": "medium",
            "min_signal": 0.5,
            "metadata": {"created_at": datetime.now(timezone.utc).isoformat()},
        },
        {
            "task_id": "sim-research-001",
            "title": "Research quantum crypto",
            "description": "Analyze recent papers on post-quantum cryptography",
            "command": "python3 -c 'print(\"analysis complete\")'",
            "task_type": "python",
            "priority": "low",
            "min_signal": 0.0,
            "metadata": {"created_at": datetime.now(timezone.utc).isoformat()},
        },
        {
            "task_id": "sim-creative-001",
            "title": "Write marketing blog post",
            "description": "Create engaging blog post about cybersecurity trends",
            "command": "python3 -c 'print(\"article written\")'",
            "task_type": "python",
            "priority": "low",
            "min_signal": 0.0,
            "metadata": {"created_at": datetime.now(timezone.utc).isoformat()},
        },
    ]
    
    print(f"\n[2] Creating {len(tasks)} test tasks...")
    
    # Route all tasks
    print(f"\n[3] Routing tasks...")
    routed = {}
    for task in tasks:
        task_profile = classifier.classify(task)
        decision, no_match = router.route(task_profile)
        
        if decision:
            routed[task["task_id"]] = decision
            print(f"    {task['task_id']} -> {decision.assigned_node} (score: {decision.confidence:.2f})")
            print(f"      Domain: {task_profile.domain.value}, Complexity: {task_profile.complexity.value}")
        elif no_match:
            print(f"    {task['task_id']} -> NO MATCH: {no_match.reason}")
    
    # Execute simulated tasks (with success/failure)
    print(f"\n[4] Simulating task execution...")
    outcomes = {}
    
    # Re-classify tasks to get correct domains
    routed_tasks = []
    for task in tasks:
        tp = classifier.classify(task)
        routed_tasks.append((task, tp))
    
    for task, tp in routed_tasks:
        task_id = task["task_id"]
        decision = routed.get(task_id)
        if not decision:
            continue
        node_name = decision.assigned_node
        
        # Get the task's domain from the profile we just computed
        task_domain = tp.domain
        
        # Simulate execution (70-90% success rate)
        success = random.random() < 0.75
        quality = round(random.uniform(5.0, 9.5), 1) if success else round(random.uniform(2.0, 5.0), 1)
        lessons = ["task_complete", "verified_output"] if success else ["incomplete", "timeout"]
        errors = ["task_timeout_exceeded"] if not success else []
        
        outcomes[task_id] = {
            "success": success,
            "quality": quality,
            "lessons": lessons,
            "errors": errors,
        }
        
        status = "✅" if success else "❌"
        domain_name = task_domain.value
        print(f"    {task_id} on {node_name} ({domain_name}): {status} (quality: {quality})")
        
        # Record outcome in profiles
        profile_manager.record_task_outcome(
            node_id=node_name,
            task_id=task_id,
            domain=domain_name,
            success=success,
            quality_score=quality,
            lessons=lessons,
        )
        
        # Record outcome in learning system
        learning.record_outcome(
            task_id=task_id,
            node_id=node_name,
            domain=domain_name,
            task_type=task.get("task_type", "generic"),
            command=task.get("command", ""),
            success=success,
            quality_score=quality,
            lessons=lessons,
            errors=errors,
        )
    
    profile_manager.save_all()
    
    # Show results
    print(f"\n[5] Network results:")
    print(f"    Tasks routed: {len(routed)}/{len(tasks)}")
    successes = sum(1 for o in outcomes.values() if o["success"])
    print(f"    Successful: {successes}/{len(outcomes)}")
    
    # Show node profiles after
    print(f"\n[6] Updated node profiles:")
    profiles_dir = base_dir / "orchestrator" / "profiles"
    if profiles_dir.exists():
        for file in sorted(profiles_dir.glob("*.json")):
            if file.name in ("hermes.json",):
                continue
            try:
                with open(file) as f:
                    profile = json.load(f)
                node_id = profile.get("node_id", file.stem)
                print(f"    {node_id}:")
                print(f"      Signal: {profile.get('overall_signal', 0):.1f} | Verified: {profile.get('verified_count', 0)}")
                for domain, cap in profile.get("capabilities", {}).items():
                    if cap.get("tasks_completed", 0) > 0:
                        print(f"      {domain}: {cap.get('tier', 'N/A')} ({cap.get('tasks_successful', 0)} success, quality: {cap.get('avg_quality', 0):.1f})")
            except Exception:
                pass
    
    # Show learning stats
    learning_stats = learning.get_network_stats()
    print(f"\n[7] Learning stats:")
    print(f"    Records: {learning_stats['total_records']}")
    print(f"    Success rate: {learning_stats['success_rate']:.1%}")
    print(f"    Nodes: {learning_stats['unique_nodes']}")
    print(f"    Domains: {learning_stats['unique_domains']}")
    print(f"    Reference outcomes: {learning_stats['reference_outcomes']}")
    
    print("\n" + "=" * 70)
    print("  SIMULATION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    run_simulation()
