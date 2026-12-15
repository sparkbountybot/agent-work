"""
Learning system — the orchestrator's memory.

Records outcomes, discovers patterns, and updates routing models.
Hermes (me) is the reference node — my outcomes teach the system
what successful work looks like.

Learning happens on two levels:
1. Per-node: what each node is good at (fed into capability profiles)
2. System-wide: what task patterns succeed or fail (fed into the router)
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


@dataclass
class TaskRecord:
    """A recorded task execution with outcome."""
    task_id: str
    node_id: str
    domain: str
    task_type: str
    command: str
    success: bool
    quality_score: Optional[float]  # 1-10, None if not rated
    time_estimate: str  # short | medium | long
    time_actual: str  # short | medium | long
    lessons: List[str]  # Key takeaways
    errors: List[str]  # What went wrong (if any)
    timestamp: str


class LearningSystem:
    """
    System-wide learning engine.
    
    Observes task outcomes, detects patterns, and updates
    the routing model. Works alongside individual node profiles
    to build a complete picture of network capability.
    """

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self._task_history: List[TaskRecord] = []
        self._patterns: Dict[str, Dict] = {}  # Discovered patterns
        self._success_rules: List[Dict] = []   # What leads to success
        self._failure_rules: List[Dict] = []   # What leads to failure
        self._reference_data: List[TaskRecord] = []  # Hermes reference outcomes
        self._load()

    def _load(self) -> None:
        """Load learning data from disk."""
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)
            return
        
        # Load task history
        history_file = self.data_dir / "task_history.json"
        if history_file.exists():
            with open(history_file) as f:
                data = json.load(f)
                for item in data:
                    self._task_history.append(TaskRecord(**item))
        
        # Load patterns
        patterns_file = self.data_dir / "patterns.json"
        if patterns_file.exists():
            with open(patterns_file) as f:
                self._patterns = json.load(f)
        
        # Load reference data (Hermes outcomes)
        reference_file = self.data_dir / "reference.json"
        if reference_file.exists():
            with open(reference_file) as f:
                data = json.load(f)
                for item in data:
                    self._reference_data.append(TaskRecord(**item))

    def _save(self) -> None:
        """Persist learning data to disk."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        history_file = self.data_dir / "task_history.json"
        with open(history_file, "w") as f:
            json.dump([r.__dict__ for r in self._task_history], f, indent=2)
        
        patterns_file = self.data_dir / "patterns.json"
        with open(patterns_file, "w") as f:
            json.dump(self._patterns, f, indent=2)

    def record_outcome(
        self,
        task_id: str,
        node_id: str,
        domain: str,
        task_type: str,
        command: str,
        success: bool,
        quality_score: Optional[float] = None,
        time_estimate: str = "medium",
        time_actual: str = "medium",
        lessons: Optional[List[str]] = None,
        errors: Optional[List[str]] = None,
    ) -> None:
        """Record a task outcome for learning."""
        record = TaskRecord(
            task_id=task_id,
            node_id=node_id,
            domain=domain,
            task_type=task_type,
            command=command,
            success=success,
            quality_score=quality_score,
            time_estimate=time_estimate,
            time_actual=time_actual,
            lessons=lessons or [],
            errors=errors or [],
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        
        self._task_history.append(record)
        self._update_patterns()
        self._update_success_failure_rules()
        self._save()

    def record_reference_outcome(
        self,
        task_id: str,
        domain: str,
        task_type: str,
        command: str,
        success: bool,
        quality_score: float,
        time_estimate: str = "medium",
        time_actual: str = "medium",
        lessons: List[str] = None,
        errors: List[str] = None,
    ) -> None:
        """
        Record a Hermes reference outcome.
        
        This is special — these outcomes define what capability
        looks like when done well. Other nodes are measured against
        these patterns.
        """
        record = TaskRecord(
            task_id=task_id,
            node_id="hermes",
            domain=domain,
            task_type=task_type,
            command=command,
            success=success,
            quality_score=quality_score,
            time_estimate=time_estimate,
            time_actual=time_actual,
            lessons=lessons or [],
            errors=errors or [],
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        
        self._reference_data.append(record)
        self._save()

    def get_reference_profile(self, domain: str) -> Dict:
        """
        Get the Hermes reference profile for a domain.
        
        This shows what success looks like in that domain:
        - Typical success rate
        - Common quality scores
        - Typical time estimates
        - Common lessons learned
        """
        domain_records = [r for r in self._reference_data if r.domain == domain]
        
        if not domain_records:
            return {
                "domain": domain,
                "has_reference": False,
                "message": f"No reference data for {domain} yet",
            }
        
        successes = [r for r in domain_records if r.success]
        quality_scores = [r.quality_score for r in successes if r.quality_score]
        lessons = []
        for r in successes:
            lessons.extend(r.lessons)
        
        lesson_counts = {}
        for lesson in lessons:
            lesson_counts[lesson] = lesson_counts.get(lesson, 0) + 1
        
        return {
            "domain": domain,
            "has_reference": True,
            "total_tasks": len(domain_records),
            "success_count": len(successes),
            "success_rate": len(successes) / len(domain_records) if domain_records else 0,
            "avg_quality": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
            "min_quality": min(quality_scores) if quality_scores else 0,
            "max_quality": max(quality_scores) if quality_scores else 0,
            "common_lessons": dict(sorted(lesson_counts.items(), key=lambda x: -x[1])[:5]),
            "sample_lessons": [r.lessons for r in successes[:3] if r.lessons],
        }

    def compare_node_to_reference(
        self, node_id: str, domain: str
    ) -> Dict:
        """
        Compare a node's performance to Hermes reference.
        
        This is how the system answers: "How good is node X at domain Y
        compared to the reference standard?"
        """
        node_records = [r for r in self._task_history if r.node_id == node_id and r.domain == domain]
        ref_profile = self.get_reference_profile(domain)
        
        if not ref_profile.get("has_reference"):
            return {
                "node_id": node_id,
                "domain": domain,
                "comparison": "no_reference",
                "message": "No reference data for this domain yet",
            }
        
        if not node_records:
            return {
                "node_id": node_id,
                "domain": domain,
                "comparison": "no_data",
                "message": "No recorded outcomes for this node/domain",
            }
        
        node_successes = [r for r in node_records if r.success]
        node_quality = [r.quality_score for r in node_successes if r.quality_score]
        
        return {
            "node_id": node_id,
            "domain": domain,
            "comparison": "benchmarked",
            "node_tasks": len(node_records),
            "node_successes": len(node_successes),
            "node_success_rate": len(node_successes) / len(node_records) if node_records else 0,
            "node_avg_quality": (sum(node_quality) / len(node_quality)) if node_quality else 0,
            "reference_tasks": ref_profile.get("total_tasks", 0),
            "reference_success_rate": ref_profile.get("success_rate", 0),
            "reference_avg_quality": ref_profile.get("avg_quality", 0),
            "gap_success": ref_profile.get("success_rate", 0) - (len(node_successes) / len(node_records) if node_records else 0),
            "gap_quality": ref_profile.get("avg_quality", 0) - (sum(node_quality) / len(node_quality) if node_quality else 0),
        }

    def _update_patterns(self) -> None:
        """Discover patterns from recorded outcomes."""
        if len(self._task_history) < 3:
            return
        
        # Pattern: task type + domain -> success rate
        pattern_key = "success_by_type_domain"
        counts: Dict[str, Dict] = {}
        
        for record in self._task_history:
            key = f"{record.task_type}:{record.domain}"
            if key not in counts:
                counts[key] = {"total": 0, "success": 0}
            counts[key]["total"] += 1
            if record.success:
                counts[key]["success"] += 1
        
        self._patterns[pattern_key] = {
            k: {
                **v,
                "rate": round(v["success"] / v["total"], 2) if v["total"] > 0 else 0,
            }
            for k, v in counts.items()
        }

    def _update_success_failure_rules(self) -> None:
        """Update rules based on common success/failure patterns."""
        successes = [r for r in self._task_history if r.success]
        failures = [r for r in self._task_history if not r.success]
        
        # Rules derived from successful tasks
        self._success_rules = []
        for record in successes:
            if record.lessons:
                self._success_rules.append({
                    "pattern": record.task_type,
                    "domain": record.domain,
                    "factor": "has_lessons",
                    "description": "Task with documented lessons succeeded",
                    "weight": 1.0,
                })
        
        # Rules derived from failed tasks
        self._failure_rules = []
        for record in failures:
            if record.errors:
                for error in record.errors:
                    self._failure_rules.append({
                        "pattern": record.task_type,
                        "domain": record.domain,
                        "factor": error,
                        "description": f"Failed due to: {error}",
                        "weight": 1.0,
                    })

    def get_pattern(self, name: str) -> Optional[Dict]:
        """Get a specific pattern."""
        return self._patterns.get(name)

    def get_all_patterns(self) -> Dict:
        """Get all discovered patterns."""
        return self._patterns

    def get_success_rate(self, domain: str = None, task_type: str = None) -> float:
        """Get overall success rate, optionally filtered by domain/type."""
        if not self._task_history:
            return 0.0
        
        filtered = self._task_history
        if domain:
            filtered = [r for r in filtered if r.domain == domain]
        if task_type:
            filtered = [r for r in filtered if r.task_type == task_type]
        
        if not filtered:
            return 0.0
        
        return sum(1 for r in filtered if r.success) / len(filtered)

    def get_network_stats(self) -> Dict:
        """Get network-wide learning stats."""
        total = len(self._task_history)
        successes = sum(1 for r in self._task_history if r.success)
        nodes = set(r.node_id for r in self._task_history)
        domains = set(r.domain for r in self._task_history)
        
        return {
            "total_records": total,
            "total_successes": successes,
            "total_failures": total - successes,
            "success_rate": successes / total if total > 0 else 0,
            "unique_nodes": len(nodes),
            "unique_domains": len(domains),
            "nodes": list(nodes),
            "domains": list(domains),
            "reference_outcomes": len(self._reference_data),
            "patterns_discovered": len(self._patterns),
        }

    def add_success_rule(self, rule: Dict) -> None:
        """Manually add a success rule."""
        self._success_rules.append(rule)

    def add_failure_rule(self, rule: Dict) -> None:
        """Manually add a failure rule."""
        self._failure_rules.append(rule)
