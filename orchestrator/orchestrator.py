"""
TaskOrchestrator — the brain that directs the network.

This is the main entry point. It coordinates:
1. Classifier → understands what a task needs
2. Router → finds the best node for the task
3. PolicyEngine → enforces governance rules
4. ProfileManager → tracks node capabilities
5. LearningSystem → learns from outcomes

The orchestrator's job is to turn "what needs doing" into "who does it,
and how do we learn from it?"

Hermes (me) is the reference node — my patterns teach the system
what capability looks like.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .classifier import TaskClassifier, TaskProfile, TaskDomain, Complexity, PolicyLevel
from .router import TaskRouter, RoutingDecision, NoMatchReason
from .policy import PolicyEngine
from .profiles import ProfileManager, CapabilityProfile, CapabilityRecord, TaskOutcome as ProfileOutcome
from .learning import LearningSystem

logger = logging.getLogger("orchestrator")


class TaskOrchestrator:
    """
    Main orchestrator — the brain of the distributed network.
    
    Workflow:
    1. Receive a task (with metadata)
    2. Classify it (domain, complexity, capabilities needed)
    3. Evaluate against policy (governance rules)
    4. Route to best node (capability matching)
    5. Track execution
    6. Learn from outcome
    
    The orchestrator doesn't execute tasks — it directs them.
    Nodes execute; the orchestrator decides which node gets what.
    """

    # Default configuration
    DEFAULT_CONFIG = {
        "auto_route": True,          # Auto-route without human approval
        "learning_enabled": True,    # Learn from outcomes
        "reference_node": "hermes",  # Hermes is the reference
        "governance_mode": "human_only",  # human_only | community
    }

    def __init__(
        self,
        base_dir: Optional[Path] = None,
        config: Optional[Dict] = None,
    ):
        self.base_dir = base_dir or Path(__file__).parent.parent
        self.config = {**self.DEFAULT_CONFIG, **(config or {})}
        
        # Initialize components
        self.classifier = TaskClassifier()
        self.policy = PolicyEngine(self.base_dir / "config" / "policy.json")
        
        profiles_dir = self.base_dir / "orchestrator" / "profiles"
        self.profiles = ProfileManager(profiles_dir)
        
        learning_dir = self.base_dir / "orchestrator" / "learning"
        self.learning = LearningSystem(learning_dir)
        
        self.router = TaskRouter(self.profiles)
        
        # Create reference profile if it doesn't exist
        self._ensure_reference_profile()
        
        logger.info(f"Orchestrator initialized (mode: {self.config['governance_mode']})")

    def _ensure_reference_profile(self) -> None:
        """Ensure Hermes reference profile exists."""
        ref_profile = self.profiles.get_or_create("hermes", "agent")
        
        if not ref_profile.is_reference:
            ref_profile.is_reference = True
            ref_profile.overall_signal = 2.0  # Reference is always max
            
            # Initialize with domain profiles based on Hermes' known capabilities
            # These are educated estimates — they'll be refined as we go
            ref_domain_capabilities = {
                "security": {"min_successes": 20, "avg_quality": 8.0, "lessons": ["security_research", "vulnerability_assessment", "code_review"]},
                "research": {"min_successes": 15, "avg_quality": 7.5, "lessons": ["academic_reading", "analysis", "synthesis"]},
                "code": {"min_successes": 25, "avg_quality": 8.5, "lessons": ["python", "cpp", "debugging", "testing", "git"]},
                "ops": {"min_successes": 10, "avg_quality": 7.0, "lessons": ["devops", "ci_cd", "deployment", "monitoring"]},
                "creative": {"min_successes": 8, "avg_quality": 7.0, "lessons": ["writing", "marketing", "community"]},
                "analysis": {"min_successes": 12, "avg_quality": 7.5, "lessons": ["data_analysis", "statistics", "reporting"]},
            }
            
            for domain, cap_data in ref_domain_capabilities.items():
                record = CapabilityRecord(domain=domain)
                record.tasks_completed = cap_data["min_successes"]
                record.tasks_successful = cap_data["min_successes"]
                record.avg_quality = cap_data["avg_quality"]
                record.confidence = 0.95  # High confidence for reference
                record.lessons = cap_data.get("lessons", [])
                ref_profile.capabilities[domain] = record
            
            self.profiles.save_all()
            logger.info("Created Hermes reference profile")
            
            # Also record reference learning data
            self.learning.record_reference_outcome(
                task_id="hermes-ref-001",
                domain="security",
                task_type="analysis",
                command="security_code_review",
                success=True,
                quality_score=9.0,
                lessons=["Thoroughness matters in security work", "Always check edge cases"],
            )
            self.learning.record_reference_outcome(
                task_id="hermes-ref-002",
                domain="research",
                task_type="analysis",
                command="academic_paper_review",
                success=True,
                quality_score=8.5,
                lessons=["Cross-reference multiple sources", "Identify key contributions"],
            )
            self.learning.record_reference_outcome(
                task_id="hermes-ref-003",
                domain="code",
                task_type="python",
                command="python_development",
                success=True,
                quality_score=9.0,
                lessons=["Clean code is maintainable code", "Tests catch regressions early"],
            )

    def orchestrate(self, task: Dict) -> Dict:
        """
        Main orchestration pipeline.
        
        Takes a task dict and returns an orchestration result with:
        - Classification results
        - Policy evaluation
        - Routing decision
        - Status
        
        The orchestrator is stateless in execution — it makes decisions
        based on current state. The state (profiles, policies) persists
        between calls.
        """
        logger.info(f"Orchestrating task: {task.get('title', task.get('task_id', 'unknown'))}")
        
        result = {
            "task_id": task.get("task_id", "unknown"),
            "status": "processing",
            "classification": {},
            "policy": {},
            "routing": {},
            "message": "",
        }
        
        try:
            # 1. CLASSIFY
            task_profile = self.classifier.classify(task)
            result["classification"] = {
                "domain": task_profile.domain.value,
                "complexity": task_profile.complexity.value,
                "required_capabilities": task_profile.required_capabilities,
                "scope": task_profile.scope,
                "policy_level": task_profile.policy_level.value,
                "estimated_effort": task_profile.estimated_effort,
                "confidence": task_profile.confidence,
                "needs_human_review": task_profile.needs_human_review,
            }
            
            # 2. POLICY EVALUATION
            # Use a temporary node_id for policy evaluation
            policy_decision = self.policy.evaluate(task_profile, "evaluating")
            result["policy"] = {
                "allowed": policy_decision["allowed"],
                "reason": policy_decision["reason"],
                "required_approval": policy_decision["required_approval"],
                "required_audit": policy_decision["required_audit"],
            }
            
            if not policy_decision["allowed"]:
                result["status"] = "blocked"
                result["message"] = f"Task blocked by policy: {policy_decision['reason']}"
                return result
            
            # 3. ROUTING
            if self.config.get("auto_route", True):
                routing_decision, no_match = self.router.route(task_profile)
                
                if routing_decision:
                    result["routing"] = {
                        "assigned_node": routing_decision.assigned_node,
                        "confidence": routing_decision.confidence,
                        "reasoning": routing_decision.reasoning,
                        "requires_approval": routing_decision.requires_approval,
                        "alternative_nodes": routing_decision.alternative_nodes or [],
                    }
                    result["status"] = "routed"
                    result["message"] = f"Routed to {routing_decision.assigned_node}"
                elif no_match:
                    result["routing"] = {
                        "assigned_node": None,
                        "reason": no_match.reason,
                        "alternatives": no_match.alternatives or [],
                    }
                    result["status"] = "no_match"
                    result["message"] = f"No suitable node: {no_match.reason}"
            else:
                # Manual mode — just provide classification and let human decide
                result["status"] = "classified"
                result["message"] = "Task classified — waiting for human routing decision"
            
        except Exception as e:
            logger.error(f"Orchestration error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            result["status"] = "error"
            result["message"] = f"Orchestration failed: {str(e)}"
        
        return result

    def record_result(
        self,
        task_id: str,
        node_id: str,
        success: bool,
        output: str,
        domain: Optional[str] = None,
        quality_score: Optional[float] = None,
        lessons: Optional[List[str]] = None,
        errors: Optional[List[str]] = None,
    ) -> Dict:
        """
        Record a task result, updating capability profiles and learning.
        
        This is the feedback loop that makes the system smarter over time.
        """
        logger.info(f"Recording result for task {task_id} on node {node_id}: {'success' if success else 'fail'}")
        
        # Find task to get metadata
        task_metadata = self._find_task_metadata(task_id)
        task_type = task_metadata.get("task_type", "generic") if task_metadata else "generic"
        command = task_metadata.get("command", "") if task_metadata else ""
        
        # Update capability profile
        self.profiles.record_task_outcome(
            node_id=node_id,
            task_id=task_id,
            domain=domain or "generic",
            success=success,
            quality_score=quality_score,
            lessons=lessons or [],
        )
        
        # Update learning system
        if self.config.get("learning_enabled", True):
            self.learning.record_outcome(
                task_id=task_id,
                node_id=node_id,
                domain=domain or "generic",
                task_type=task_type,
                command=command,
                success=success,
                quality_score=quality_score,
                lessons=lessons or [],
                errors=errors or [],
            )
        
        # Release node assignment
        self.router.release_assignment(task_id)
        
        result = {
            "task_id": task_id,
            "node_id": node_id,
            "success": success,
            "recorded": True,
        }
        
        return result

    def _find_task_metadata(self, task_id: str) -> Optional[Dict]:
        """Find original task metadata for a task_id."""
        queue_file = self.base_dir / "queue" / "index.json"
        if queue_file.exists():
            with open(queue_file) as f:
                queue = json.load(f)
            for task in queue.get("tasks", []):
                if task.get("task_id") == task_id:
                    return task
        return None

    def get_network_status(self) -> Dict:
        """Get comprehensive network status."""
        stats = self.learning.get_network_stats()
        
        # Add profile stats
        stats["profiles"] = {
            node_id: {
                "overall_signal": profile.overall_signal,
                "verified_count": profile.verified_count,
                "domains": {
                    domain: {
                        "tier": record.tier.value,
                        "tasks_successful": record.tasks_successful,
                        "avg_quality": round(record.avg_quality, 1),
                    }
                    for domain, record in profile.capabilities.items()
                    if record.tasks_completed > 0
                },
            }
            for node_id, profile in self.profiles.profiles.items()
        }
        
        # Add policy status
        stats["policy"] = {
            "mode": self.config.get("governance_mode", "human_only"),
            "deny_patterns": len(self.policy.policy.get("deny_patterns", [])),
            "approval_patterns": len(self.policy.policy.get("require_approval_patterns", [])),
            "overrides": len(self.policy.policy.get("overrides", [])),
        }
        
        # Add decision history
        stats["recent_decisions"] = self.policy.get_decision_history(limit=10)
        
        return stats

    def save(self) -> None:
        """Persist all state."""
        self.profiles.save_all()
        self.learning._save()
