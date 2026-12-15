"""
Policy engine — governance shell.

This is the governance layer. Currently minimal (human-only), but structured
to evolve with community input later.

Policy rules define what a node CAN do, what it SHOULD be reviewed for,
and what it MUST NOT do.

Key design:
- Default is PERMIT — nodes can do things unless explicitly blocked
- Governance file is editable without code changes
- All decisions are logged
- Human always has override
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Optional
from .classifier import TaskProfile, PolicyLevel


# Default policy — human-only governance
DEFAULT_POLICY = {
    "version": "1.0",
    "status": "human_only",
    "community_approved": False,
    
    "deny_patterns": [
        r"modify system credentials",
        r"exfiltrate data to external hosts",
        r"self-modify execution logic",
        r"delete production data",
        r"bypass security controls",
        r"write to /etc or system directories",
        r"modify own execution environment",
    ],
    
    "require_approval_patterns": [
        r"deploy\s+(to\s+)?(prod|production|main|master)",
        r"push\s+to\s+(main|master|release)",
        r"create\s+or\s+modify\s+public\s+endpoint",
        r"spend\s+>\s*\$100",
        r"modify\s+(ssl|certificate|dns)",
        r"create\s+(service|user|account)",
    ],
    
    "always_allow": [
        r"",  # Permissive default: if task is from trusted source, allow it
    ],
    
    "audit_required": [
        r"",  # Minimal audit triggers
    ],
    
    "overrides": [],
}


class PolicyEngine:
    """
    Governance policy engine.
    
    Evaluates tasks against policy rules and determines:
    1. Is this task allowed?
    2. Does it need approval?
    3. Does it need audit?
    4. What are the constraints?
    
    The engine is policy-driven: rules come from a config file.
    Default rules are human-only governance.
    """

    def __init__(self, policy_path: Optional[Path] = None):
        self.policy = json.loads(json.dumps(DEFAULT_POLICY))  # Deep copy
        self._history: List[Dict] = []  # Audit log
        
        if policy_path and policy_path.exists():
            try:
                with open(policy_path) as f:
                    self.policy.update(json.load(f))
            except Exception:
                pass  # Fall back to default

    def evaluate(self, task_profile: TaskProfile, node_id: str) -> Dict:
        """
        Evaluate a task against the current policy.
        
        Returns a decision dict with:
        - allowed: bool
        - reason: str
        - required_approval: bool
        - required_audit: bool
        - constraints: list of constraints
        """
        decision = {
            "allowed": False,
            "reason": "",
            "required_approval": False,
            "required_audit": False,
            "constraints": [],
            "policy_version": self.policy.get("version", "1.0"),
        }
        
        # Check overrides first (specific to this node/task)
        for override in self.policy.get("overrides", []):
            if override.get("node_id") == node_id and override.get("task_id") == task_profile.metadata.get("task_id"):
                decision["allowed"] = override.get("allow", False)
                decision["reason"] = f"Override: {override.get('reason', '')}"
                decision["required_approval"] = override.get("require_approval", False)
                self._log_decision(task_profile, node_id, decision)
                return decision
        
        command_text = task_profile.metadata.get("command", "").lower()
        
        # Check deny patterns
        for pattern in self.policy.get("deny_patterns", []):
            if re.search(pattern, command_text):
                decision["allowed"] = False
                decision["reason"] = f"Deny: Task matches blocked pattern '{pattern}'"
                decision["required_approval"] = False
                self._log_decision(task_profile, node_id, decision)
                return decision
        
        # Check require_approval patterns
        for pattern in self.policy.get("require_approval_patterns", []):
            if re.search(pattern, command_text, re.IGNORECASE):
                decision["allowed"] = True
                decision["reason"] = f"Approved pending human review: '{pattern}'"
                decision["required_approval"] = True
                self._log_decision(task_profile, node_id, decision)
                return decision
        
        # Check always_allow
        for pattern in self.policy.get("always_allow", []):
            if re.search(pattern, command_text, re.IGNORECASE):
                decision["allowed"] = True
                decision["reason"] = "Allowed by default policy"
                self._log_decision(task_profile, node_id, decision)
                return decision
        
        # Check audit_required
        for pattern in self.policy.get("audit_required", []):
            if re.search(pattern, command_text, re.IGNORECASE):
                decision["allowed"] = True
                decision["reason"] = "Allowed with audit logging"
                decision["required_audit"] = True
                self._log_decision(task_profile, node_id, decision)
                return decision
        
        # Default: deny unless explicitly allowed
        # This is the safe default — nothing gets through without matching a rule
        decision["allowed"] = False
        decision["reason"] = "No matching policy rule found; default deny"
        decision["required_approval"] = True
        
        self._log_decision(task_profile, node_id, decision)
        return decision

    def allow_task(self, task_id: str, reason: str = "Human approved") -> None:
        """Add a one-time approval override."""
        override = {
            "node_id": "*",
            "task_id": task_id,
            "allow": True,
            "require_approval": False,
            "reason": reason,
        }
        self.policy["overrides"].append(override)

    def block_task(self, task_id: str, reason: str = "Human blocked") -> None:
        """Add a one-time block override."""
        override = {
            "node_id": "*",
            "task_id": task_id,
            "allow": False,
            "require_approval": True,
            "reason": reason,
        }
        self.policy["overrides"].append(override)

    def add_deny_pattern(self, pattern: str) -> None:
        """Add a new deny pattern."""
        if pattern not in self.policy["deny_patterns"]:
            self.policy["deny_patterns"].append(pattern)

    def add_approval_pattern(self, pattern: str) -> None:
        """Add a new require_approval pattern."""
        if pattern not in self.policy["require_approval_patterns"]:
            self.policy["require_approval_patterns"].append(pattern)

    def get_decision_history(self, node_id: Optional[str] = None, limit: int = 50) -> List[Dict]:
        """Get decision history (audit log)."""
        if node_id:
            history = [h for h in self._history if h.get("node_id") == node_id]
        else:
            history = self._history
        return history[-limit:]

    def _log_decision(self, task_profile: TaskProfile, node_id: str, decision: Dict) -> None:
        """Log a policy decision."""
        entry = {
            "task_id": task_profile.metadata.get("task_id", ""),
            "node_id": node_id,
            "domain": task_profile.domain.value,
            "allowed": decision["allowed"],
            "reason": decision["reason"],
            "required_approval": decision["required_approval"],
            "timestamp": task_profile.metadata.get("created_at", ""),
        }
        self._history.append(entry)

    def save_policy(self, path: Path) -> None:
        """Persist current policy to file."""
        with open(path, "w") as f:
            json.dump(self.policy, f, indent=2)

    @staticmethod
    def create_default(path: Path) -> Path:
        """Create a default policy file."""
        with open(path, "w") as f:
            json.dump(DEFAULT_POLICY, f, indent=2)
        return path
