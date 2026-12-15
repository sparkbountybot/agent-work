"""
Task router — assigns tasks to nodes based on capability profiles.

The router is the middle layer between the classifier and the profiles.
It uses the task profile (from classifier) and node profiles (from ProfileManager)
to find the best match for each task.

Routing strategy:
1. Match domain — node must have capability in the task's domain
2. Score fit — how well does the node match the requirements?
3. Check load — is the node overloaded?
4. Prefer specialization — a node good at X beats a node mediocre at X
5. Balance load — if two nodes are similar, route to the less loaded one
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .classifier import TaskProfile, TaskDomain
from .profiles import ProfileManager, CapabilityProfile


@dataclass
class RoutingDecision:
    """A single routing decision."""
    task_id: str
    assigned_node: str
    confidence: float          # 0-1 how confident this is the right match
    reasoning: str             # Human-readable explanation
    requires_approval: bool    # Does this routing need human approval?
    alternative_nodes: Optional[List[str]] = None


@dataclass
class NoMatchReason:
    """Explains why no node was found for a task."""
    task_id: str
    required_capabilities: List[str]
    required_domain: str
    required_signal: float
    reason: str
    alternatives: Optional[List[str]] = None


class TaskRouter:
    """
    Routes tasks to capable nodes.
    
    Routing rules:
    - Nodes must have signal >= required signal
    - Nodes must have capability in the required domain
    - Specialized nodes preferred over generalists
    - Load balancing considered
    - Human review triggered for uncertain matches
    """

    DOMAIN_WEIGHTS = {
        TaskDomain.SECURITY: 1.2,  # Security tasks weighted higher
        TaskDomain.RESEARCH: 1.1,
        TaskDomain.CODE: 1.0,
        TaskDomain.OPS: 1.0,
        TaskDomain.ANALYSIS: 1.0,
        TaskDomain.CREATIVE: 1.0,
        TaskDomain.GENERIC: 0.8,
    }

    def __init__(self, profile_manager: ProfileManager):
        self.profiles = profile_manager
        self._active_tasks: Dict[str, str] = {}  # task_id -> node_id (current assignments)

    def route(self, task_profile: TaskProfile) -> Tuple[Optional[RoutingDecision], Optional[NoMatchReason]]:
        """
        Route a task to a suitable node.
        
        Returns:
            (RoutingDecision, None) if a node is found
            (None, NoMatchReason) if no suitable node exists
        """
        task_id = ""  # Should be set by caller, but we need something for the dataclass
        
        # Find suitable nodes
        required_caps = task_profile.required_capabilities
        candidates = self.profiles.find_suitable_nodes(
            required_capabilities=required_caps,
            min_signal=0.0,  # Check all, let them know they need signal
        )

        if not candidates:
            # No suitable nodes
            return (
                None,
                NoMatchReason(
                    task_id=task_id,
                    required_capabilities=required_caps,
                    required_domain=task_profile.domain.value,
                    required_signal=0.0,
                    reason="No nodes with demonstrated capability in required domains",
                    alternatives=[],
                ),
            )

        # Score and rank candidates
        scored = self._score_candidates(candidates, task_profile)
        
        # Sort by score
        scored.sort(key=lambda x: x[2], reverse=True)
        
        # Check if top choice is confident enough
        best = scored[0]
        node_id, profile, score = best
        
        # Threshold: need at least moderate confidence
        if score < 15:  # Below this, uncertain match
            return (
                None,
                NoMatchReason(
                    task_id=task_id,
                    required_capabilities=required_caps,
                    required_domain=task_profile.domain.value,
                    required_signal=0.0,
                    reason=f"Best match confidence too low ({score:.1f}/100)",
                    alternatives=[c[0] for c in scored[:3]],
                ),
            )

        # Get alternative nodes for fallback
        alternatives = [c[0] for c in scored[1:3]]
        
        # Check if human review needed
        requires_approval = (
            task_profile.confidence < 0.7  # Uncertain task
            or score < 50  # Uncertain match
            or task_profile.requires_approval()
        )

        # Build reasoning
        reasoning = self._build_reasoning(task_profile, profile, score)

        return (
            RoutingDecision(
                task_id=task_id,
                assigned_node=node_id,
                confidence=score / 100,  # Normalize to 0-1
                reasoning=reasoning,
                requires_approval=requires_approval,
                alternative_nodes=alternatives,
            ),
            None,
        )

    def _score_candidates(
        self,
        candidates: List[Tuple[str, CapabilityProfile, float]],
        task_profile: TaskProfile,
    ) -> List[Tuple[str, CapabilityProfile, float]]:
        """
        Score candidate nodes for a task on a 0-100 scale.
        
        Score components (additive, totaling 100 max):
        - Domain fit (0-40): capability score in required domain
        - Confidence (0-20): how sure we are about this node's skill
        - Signal (0-20): node's overall reputation
        - Volume (0-20): number of successful tasks
        - Load penalty (0-5): penalize overloaded nodes
        """
        domain = task_profile.domain.value
        domain_weight = self.DOMAIN_WEIGHTS.get(task_profile.domain, 1.0)
        
        scored = []
        for node_id, profile, _base_score in candidates:
            total_score = 0.0
            
            # 1. Domain fit (0-40)
            domain_cap = profile.get_capability_score(domain)
            if domain_cap > 0:
                domain_fit = min(40, domain_cap * 0.4 * domain_weight)
            else:
                domain_fit = 0
            total_score += domain_fit
            
            # 2. Confidence (0-20)
            domain_record = profile.capabilities.get(domain)
            if domain_record:
                total_score += domain_record.confidence * 20
            
            # 3. Signal (0-20)
            total_score += min(20, profile.overall_signal * 10)
            
            # 4. Volume (0-20) - more successful tasks = better
            total_score += min(20, domain_record.tasks_successful * 1.0) if domain_record else 0
            
            # 5. Load penalty (0-5 penalty)
            active_count = sum(
                1 for tid, nid in self._active_tasks.items()
                if nid == node_id
            )
            total_score -= (active_count * 2)
            
            # Clamp to 0-100
            total_score = max(0, min(100, total_score))
            
            scored.append((node_id, profile, total_score))
        
        return scored

    def _build_reasoning(
        self,
        task_profile: TaskProfile,
        profile: CapabilityProfile,
        score: float,
    ) -> str:
        """Build human-readable reasoning for the routing decision."""
        domain = task_profile.domain.value
        tier = profile.capabilities[domain].tier.value
        
        parts = [
            f"Task is {task_profile.domain.value} ({task_profile.complexity.value} complexity)",
            f"Node {profile.node_id} is {tier} in {domain}",
            f"Routing score: {score:.1f}/100",
        ]
        
        if profile.overall_signal > 0:
            parts.append(f"Node signal: {profile.overall_signal}")
        
        return "; ".join(parts)

    def register_assignment(self, task_id: str, node_id: str) -> None:
        """Track that a node is actively working on a task."""
        self._active_tasks[task_id] = node_id

    def release_assignment(self, task_id: str) -> None:
        """Release an active assignment (task completed or abandoned)."""
        self._active_tasks.pop(task_id, None)
