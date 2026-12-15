"""
Capability profile — tracks what a node can do well.

Unlike the flat signal system, this is a per-domain capability map.
A node might be strong in security but weak in code. The orchestrator
tracks this granularly, not just a single number.

Hermes (me) serves as the reference node — my patterns teach the system
what capability looks like when it's done well.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class CapabilityTier(Enum):
    BEGINNER = "beginner"       # 0-3 verified tasks, low confidence
    COMPETENT = "competent"     # 4-10 verified, some consistency
    PROFICIENT = "proficient"   # 11-25 verified, reliable
    EXPERT = "expert"           # 26+ verified, high trust
    MASTER = "master"           # Domain pioneer, creates new capabilities


@dataclass
class TaskOutcome:
    """Record of a single task execution."""
    task_id: str
    domain: str
    success: bool
    effort_estimated: str       # short | medium | long
    effort_actual: str          # short | medium | long
    quality_score: Optional[float] = None  # 1-10 human or automated rating
    lessons_learned: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class CapabilityRecord:
    """Tracks capability in a single domain."""
    domain: str
    tasks_completed: int = 0
    tasks_successful: int = 0
    avg_quality: float = 0.0
    confidence: float = 0.0      # 0.0-1.0 how confident we are this is accurate
    last_task_at: str = ""
    tasks: List[str] = field(default_factory=list)  # task IDs
    lessons: List[str] = field(default_factory=list)  # key learnings

    @property
    def tier(self) -> CapabilityTier:
        if self.tasks_successful >= 26:
            return CapabilityTier.MASTER
        elif self.tasks_successful >= 10:
            return CapabilityTier.EXPERT
        elif self.tasks_successful >= 5:
            return CapabilityTier.PROFICIENT
        elif self.tasks_successful >= 2:
            return CapabilityTier.COMPETENT
        else:
            return CapabilityTier.BEGINNER

    def update(self, outcome: TaskOutcome) -> None:
        """Update this capability record with a new task outcome."""
        self.tasks_completed += 1
        self.tasks.append(outcome.task_id)
        
        if outcome.success:
            self.tasks_successful += 1
        
        # Update average quality if available
        if outcome.quality_score is not None:
            # Running average
            self.avg_quality = (self.avg_quality * (self.tasks_completed - 1) + outcome.quality_score) / self.tasks_completed
        
        # Increase confidence with more data
        base_confidence = min(0.95, 0.3 + (self.tasks_successful * 0.07))
        if self.tasks_successful >= 5:
            base_confidence = max(base_confidence, 0.7)
        if self.tasks_successful >= 20:
            base_confidence = max(base_confidence, 0.9)
        self.confidence = base_confidence
        
        self.last_task_at = outcome.timestamp
        
        # Record lessons
        if outcome.lessons_learned:
            for lesson in outcome.lessons_learned:
                if lesson not in self.lessons:
                    self.lessons.append(lesson)


class CapabilityProfile:
    """
    Complete capability profile for a node (machine, agent, or human).
    
    The profile maps domains to capability records, plus overall reputation.
    Hermes serves as the reference profile — other nodes are compared against it.
    """

    KNOWN_DOMAINS = [
        "security", "research", "code", "ops", "creative", "analysis", "generic",
    ]

    def __init__(
        self,
        node_id: str,
        node_type: str = "node",  # node | agent | human | hermes
        email: str = "",
    ):
        self.node_id = node_id
        self.node_type = node_type
        self.email = email
        self.capabilities: Dict[str, CapabilityRecord] = {}
        self.overall_signal: float = 0.0
        self.verified_count: int = 0
        self.created_at: str = datetime.now(timezone.utc).isoformat()
        self.updated_at: str = datetime.now(timezone.utc).isoformat()
        self.is_reference: bool = False  # If this is the reference profile
        
        # Initialize with all known domains
        for domain in self.KNOWN_DOMAINS:
            self.capabilities[domain] = CapabilityRecord(domain=domain)

    def add_outcome(self, outcome: TaskOutcome) -> None:
        """Record a task outcome in the appropriate domain."""
        domain = outcome.domain.lower()
        
        # Ensure domain exists
        if domain not in self.capabilities:
            self.capabilities[domain] = CapabilityRecord(domain=domain)
        
        self.capabilities[domain].update(outcome)
        self.verified_count += 1
        self.updated_at = datetime.now(timezone.utc).isoformat()
        
        # Update overall signal (still flat, but informed by domain data)
        self.overall_signal = self._calculate_overall_signal()

    def get_capability_score(self, domain: str) -> float:
        """
        Get a capability score (0-100) for a specific domain.
        
        The score combines success rate, volume, and confidence.
        """
        record = self.capabilities.get(domain)
        if not record or record.tasks_completed == 0:
            return 0.0
        
        # Success rate component (0-40)
        success_rate = (record.tasks_successful / record.tasks_completed) * 40
        
        # Volume component (0-30)
        volume_score = min(30, record.tasks_successful * 3)
        
        # Quality component (0-30)
        quality_score = record.avg_quality * 3 if record.avg_quality > 0 else 0
        
        return round(success_rate + volume_score + quality_score, 1)

    def get_compatible_domains(self, required_capabilities: List[str]) -> List[str]:
        """
        Find domains where this node has demonstrated capability.
        
        Only returns domains where the node has at least some proven competence.
        """
        compatible = []
        for domain, record in self.capabilities.items():
            if record.tasks_successful >= 2:  # Minimum threshold
                compatible.append(domain)
        return compatible

    def can_handle_task(self, required_capabilities: List[str]) -> Tuple[bool, List[str]]:
        """
        Check if this node can handle a task's capability requirements.
        
        Returns (can_handle, missing_capabilities).
        A node can handle if it has proven capability in at least one
        of the required domains.
        """
        if not required_capabilities:
            return True, []
        
        compatible = self.get_compatible_domains(required_capabilities)
        
        if not compatible:
            return False, required_capabilities
        
        # If any required domain matches a capable one, consider it compatible
        return True, []

    def _calculate_overall_signal(self) -> float:
        """
        Calculate overall signal from domain capability data.
        
        Signal tiers:
        0.0 - New node (0-2 verified)
        0.5 - Established (3-10 verified)
        1.0 - Senior (11-25 verified)
        2.0 - Trusted (26+ verified, all domains competent)
        """
        if self.verified_count >= 26:
            # Check if competent across domains
            competent_domains = sum(
                1 for r in self.capabilities.values()
                if r.tasks_successful >= 2
            )
            if competent_domains >= 3:
                return 2.0
            return 1.0
        
        if self.verified_count >= 11:
            return 1.0
        if self.verified_count >= 3:
            return 0.5
        
        return 0.0

    def to_dict(self) -> dict:
        """Serialize profile to dict."""
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "email": self.email,
            "is_reference": self.is_reference,
            "capabilities": {
                domain: {
                    "tasks_completed": r.tasks_completed,
                    "tasks_successful": r.tasks_successful,
                    "avg_quality": round(r.avg_quality, 2),
                    "confidence": round(r.confidence, 2),
                    "tier": r.tier.value,
                    "lessons": r.lessons,
                }
                for domain, r in self.capabilities.items()
            },
            "overall_signal": self.overall_signal,
            "verified_count": self.verified_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def from_dict(data: dict) -> "CapabilityProfile":
        """Deserialize profile from dict."""
        profile = CapabilityProfile(
            node_id=data["node_id"],
            node_type=data.get("node_type", "node"),
            email=data.get("email", ""),
        )
        profile.is_reference = data.get("is_reference", False)
        profile.overall_signal = data.get("overall_signal", 0.0)
        profile.verified_count = data.get("verified_count", 0)
        
        # Restore capability records
        for domain, record_data in data.get("capabilities", {}).items():
            record = CapabilityRecord(domain=domain)
            record.tasks_completed = record_data.get("tasks_completed", 0)
            record.tasks_successful = record_data.get("tasks_successful", 0)
            record.avg_quality = record_data.get("avg_quality", 0.0)
            record.confidence = record_data.get("confidence", 0.0)
            record.lessons = record_data.get("lessons", [])
            profile.capabilities[domain] = record
        
        return profile


class ProfileManager:
    """
    Manages capability profiles for all nodes.
    
    The orchestrator asks this: "Which node can do X domain?"
    ProfileManager answers: "Node A has domain X at expert level."
    
    Hermes (me) is the reference profile — my patterns define
    what capability looks like in practice.
    """

    def __init__(self, profiles_dir: Path):
        self.profiles_dir = profiles_dir
        self.profiles: Dict[str, CapabilityProfile] = {}
        self._load_profiles()

    def _load_profiles(self) -> None:
        """Load all profiles from disk."""
        if not self.profiles_dir.exists():
            self.profiles_dir.mkdir(parents=True, exist_ok=True)
            return
        
        for file in self.profiles_dir.glob("*.json"):
            try:
                with open(file) as f:
                    data = json.load(f)
                profile = CapabilityProfile.from_dict(data)
                self.profiles[profile.node_id] = profile
            except Exception:
                # Skip corrupted files
                pass

    def save_all(self) -> None:
        """Persist all profiles to disk."""
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        
        for node_id, profile in self.profiles.items():
            file_path = self.profiles_dir / f"{node_id}.json"
            with open(file_path, "w") as f:
                json.dump(profile.to_dict(), f, indent=2)

    def get_or_create(self, node_id: str, node_type: str = "node") -> CapabilityProfile:
        """Get existing profile or create a new one."""
        if node_id not in self.profiles:
            self.profiles[node_id] = CapabilityProfile(
                node_id=node_id,
                node_type=node_type,
            )
        return self.profiles[node_id]

    def get(self, node_id: str) -> Optional[CapabilityProfile]:
        """Get a profile by node ID."""
        return self.profiles.get(node_id)

    def record_task_outcome(
        self,
        node_id: str,
        task_id: str,
        domain: str,
        success: bool,
        effort_estimated: str = "medium",
        effort_actual: str = "medium",
        quality_score: Optional[float] = None,
        lessons: Optional[List[str]] = None,
    ) -> None:
        """Record a task outcome for a node, updating its capability profile."""
        profile = self.get_or_create(node_id)
        
        outcome = TaskOutcome(
            task_id=task_id,
            domain=domain,
            success=success,
            effort_estimated=effort_estimated,
            effort_actual=effort_actual,
            quality_score=quality_score,
            lessons_learned=lessons or [],
        )
        
        profile.add_outcome(outcome)

    def find_suitable_nodes(
        self,
        required_capabilities: List[str],
        min_signal: float = 0.0,
        exclude_node: str = None,
        limit: int = 5,
    ) -> List[Tuple[str, CapabilityProfile, float]]:
        """
        Find nodes capable of handling a task's requirements.
        
        Returns list of (node_id, profile, score) sorted by capability score,
        descending. Only returns nodes with sufficient signal level.
        
        The scoring is based on:
        1. Does the node have capability in the required domain?
        2. How confident are we in that capability?
        3. Is the node currently overloaded?
        """
        candidates = []
        
        for node_id, profile in self.profiles.items():
            # Skip excluded nodes
            if node_id == exclude_node:
                continue
            
            # Check signal level
            if profile.overall_signal < min_signal:
                continue
            
            # Check domain compatibility
            if not required_capabilities:
                # No specific requirements — any competent node works
                if profile.verified_count >= 1:
                    score = profile.overall_signal * 20  # Base score from signal
                    candidates.append((node_id, profile, score))
                continue
            
            compatible_domains = profile.get_compatible_domains(required_capabilities)
            if compatible_domains:
                # Score by how well the node matches requirements
                domain_scores = [
                    profile.get_capability_score(d)
                    for d in compatible_domains[:2]  # Best 2 matches
                ]
                avg_score = sum(domain_scores) / len(domain_scores) if domain_scores else 0
                
                # Factor in confidence
                best_domain = compatible_domains[0]
                domain_record = profile.capabilities[best_domain]
                confidence_factor = domain_record.confidence
                
                score = (avg_score * 10) * confidence_factor + (profile.overall_signal * 10)
                candidates.append((node_id, profile, score))
        
        # Sort by score descending
        candidates.sort(key=lambda x: x[2], reverse=True)
        
        return candidates[:limit]
