"""
Task classifier — determines domain, complexity, and capability requirements.

Classification happens in two modes:
1. Automated: based on metadata, tags, and keywords
2. LLM-assisted: when classification is ambiguous (deferred to Hermes/other agents)

The classifier builds a task profile that the router uses to find suitable nodes.
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class TaskDomain(Enum):
    SECURITY = "security"
    RESEARCH = "research"
    CODE = "code"
    OPS = "ops"
    CREATIVE = "creative"
    ANALYSIS = "analysis"
    FINANCE = "finance"
    GENERIC = "generic"


class Complexity(Enum):
    TRIVIAL = 1
    SIMPLE = 2
    MODERATE = 3
    COMPLEX = 4
    DEEP = 5


class PolicyLevel(Enum):
    """What governance level a task needs."""
    NONE = "none"              # No review needed (benign tasks)
    AUDIT_ONLY = "audit"       # Logged but auto-approved
    HUMAN_REVIEW = "human"     # Needs human approval
    HUMAN_APPROVAL = "approval"  # Needs explicit approval before execution


@dataclass
class TaskProfile:
    """What the classifier extracts from a task."""
    domain: TaskDomain
    complexity: Complexity
    required_capabilities: List[str] = field(default_factory=list)
    scope: str = "execute"         # read | write | execute | deploy
    policy_level: PolicyLevel = PolicyLevel.AUDIT_ONLY
    estimated_effort: str = "short"  # short | medium | long
    keywords: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    confidence: float = 1.0          # 0.0-1.0 classification confidence
    needs_human_review: bool = False  # Flag: classifier is uncertain

    def requires_approval(self) -> bool:
        return self.policy_level in (PolicyLevel.HUMAN_REVIEW, PolicyLevel.HUMAN_APPROVAL)

    def is_safe(self) -> bool:
        return self.policy_level in (PolicyLevel.NONE, PolicyLevel.AUDIT_ONLY)


class TaskClassifier:
    """
    Classifies tasks by domain, complexity, and capability requirements.
    
    Uses keyword matching and pattern detection, with escalation to
    human review when confidence is low.
    """

    # Domain-specific keyword patterns
    DOMAIN_KEYWORDS: Dict[TaskDomain, List[str]] = {
        TaskDomain.SECURITY: [
            "bounty", "vulnerability", "exploit", "vdp", "pentest",
            "security", "hack", "bug", "cve", "nuclei", "scan",
            "reconnaissance", "recon", "osint", "cyber",
            "authentication", "authorization", "xss", "sql injection",
            "privilege escalation", "pwn", "ctf", "penetration test",
        ],
        TaskDomain.RESEARCH: [
            "research", "paper", "math", "crypto", "cryptographic",
            "algorithm", "protocol", "academic", "survey", "literature",
            "theoretical", "analysis", "proof", "theorem",
            "welford", "kernel", "performance", "optimization",
        ],
        TaskDomain.CODE: [
            "code", "develop", "implement", "function", "script",
            "python", "cpp", "rust", "go", "javascript", "typescript",
            "patch", "fix", "bugfix", "feature", "refactor",
            "compile", "build", "test", "unit test", "integration test",
            "docker", "container", "api", "endpoint",
        ],
        TaskDomain.OPS: [
            "deploy", "ci/cd", "github actions", "workflow",
            "server", "infrastructure", "monitoring", "alert",
            "network", "dns", "ssl", "certificate",
            "database", "backup", "migration", "pipeline",
            "netlify", "aws", "gcp", "azure",
        ],
        TaskDomain.CREATIVE: [
            "brand", "design", "marketing", "content", "social",
            "youtube", "video", "blog", "post", "tweet", "email",
            "ui", "ux", "mockup", "prototype", "narrative",
            "story", "meme", "community", "engagement",
        ],
        TaskDomain.ANALYSIS: [
            "analyze", "data", "metrics", "report", "dashboard",
            "spreadsheet", "csv", "json", "statistics", "trend",
            "benchmark", "comparison", "assessment",
        ],
        TaskDomain.FINANCE: [
            "option", "premium", "covered call", "cash-secured put",
            "call", "put", "strike", "dte", "delta", "theta", "gamma",
            "vega", "iv", "implied volatility", "scrap", "premium",
            "trading", "trader", "alpaca", "paper account", "portfolio",
            "position", "roi", "pnl", "financial", "market",
        ],
    }

    # Complexity indicators
    COMPLEXITY_MARKERS: List[Tuple[str, Complexity]] = [
        (r"deep\s+work|profound|elaborate|multi[\s-]phase", Complexity.DEEP),
        (r"complex|complicated|multiple\s+steps|multi[-\s]component", Complexity.COMPLEX),
        (r"moderate|moderately|medium|intermediate", Complexity.MODERATE),
        (r"simple|easy|quick|basic|first", Complexity.SIMPLE),
    ]

    # Policy escalation patterns (tasks that should require human review)
    POLICY_ESCALATION: List[Tuple[str, PolicyLevel]] = [
        (r"deploy\s+(to\s+)?(prod|production|main|master)", PolicyLevel.HUMAN_APPROVAL),
        (r"delete|destroy|purge|wipe", PolicyLevel.HUMAN_REVIEW),
        (r"credential|password|secret|token|key", PolicyLevel.HUMAN_REVIEW),
        (r"financial|money|cost|payment|bounty.*\$\d+", PolicyLevel.HUMAN_REVIEW),
        (r"external\s*(service|host|api|endpoint)", PolicyLevel.AUDIT_ONLY),
    ]

    def __init__(self):
        self._keyword_cache = {}

    def classify(self, task: Dict) -> TaskProfile:
        """
        Classify a task and return a TaskProfile.
        
        Args:
            task: dict with 'title', 'description', 'command', and optional metadata
            
        Returns:
            TaskProfile with domain, complexity, and requirements
        """
        title = task.get("title", "")
        description = task.get("description", "")
        command = task.get("command", "")
        metadata = task.get("metadata", {})
        
        # Combine all text for analysis
        full_text = f"{title} {description} {command}".lower()
        keywords = self._extract_keywords(full_text)
        
        # 1. Classify domain
        domain = self._classify_domain(full_text, keywords)
        
        # 2. Classify complexity
        complexity = self._classify_complexity(full_text)
        
        # 3. Determine required capabilities based on domain
        required_capabilities = self._derive_capabilities(domain, complexity, task)
        
        # 4. Determine policy level
        policy_level = self._determine_policy(full_text, metadata)
        
        # 5. Determine scope
        scope = self._determine_scope(full_text, task)
        
        # 6. Estimate effort
        effort = self._estimate_effort(complexity, task)
        
        # 7. Calculate confidence
        confidence = self._calculate_confidence(
            domain, keywords, len(full_text)
        )
        
        # 8. Check if human review needed
        needs_review = confidence < 0.7 or self._has_ambiguous_elements(full_text, task)
        
        return TaskProfile(
            domain=domain,
            complexity=complexity,
            required_capabilities=required_capabilities,
            scope=scope,
            policy_level=policy_level,
            estimated_effort=effort,
            keywords=keywords,
            metadata=metadata,
            confidence=confidence,
            needs_human_review=needs_review,
        )

    def _classify_domain(self, text: str, keywords: List[str]) -> TaskDomain:
        """Classify task into a domain based on keywords and patterns."""
        scores = {}
        
        for domain, domain_keywords in self.DOMAIN_KEYWORDS.items():
            score = 0
            for keyword in domain_keywords:
                if keyword in text:
                    score += 1
                # Also check individual words in keyword
                for word in keyword.split():
                    if len(word) > 2 and word in text:
                        score += 0.3
            scores[domain] = score
        
        # Return highest scoring domain
        if scores:
            best_domain = max(scores, key=scores.get)
            if scores[best_domain] > 0:
                return best_domain
        
        return TaskDomain.GENERIC

    def _classify_complexity(self, text: str) -> Complexity:
        """Estimate task complexity from text patterns."""
        for pattern, complexity in self.COMPLEXITY_MARKERS:
            if re.search(pattern, text, re.IGNORECASE):
                return complexity
        
        # Default based on length and structure
        if len(text) < 50:
            return Complexity.SIMPLE
        elif len(text) < 200:
            return Complexity.MODERATE
        else:
            return Complexity.COMPLEX

    def _derive_capabilities(
        self, domain: TaskDomain, complexity: Complexity, task: Dict
    ) -> List[str]:
        """Derive required capabilities from domain and complexity."""
        capabilities = []
        
        domain_capabilities = {
            TaskDomain.SECURITY: [
                "security_research", "vulnerability_assessment",
                "penetration_testing", "code_review", "tool_usage",
            ],
            TaskDomain.RESEARCH: [
                "academic_reading", "mathematical_reasoning",
                "analysis", "synthesis", "writing",
            ],
            TaskDomain.CODE: [
                "python", "cpp", "coding", "debugging",
                "testing", "git", "build_systems",
            ],
            TaskDomain.OPS: [
                "devops", "ci_cd", "deployment", "monitoring",
                "networking", "containerization",
            ],
            TaskDomain.CREATIVE: [
                "writing", "design", "marketing", "community",
                "content_creation",
            ],
            TaskDomain.ANALYSIS: [
                "data_analysis", "statistics", "visualization",
                "reporting",
            ],
            TaskDomain.FINANCE: [
                "options_trading", "market_analysis", "risk_management",
                "portfolio_management", "api_trading",
            ],
        }
        
        capabilities.extend(domain_capabilities.get(domain, []))
        
        # Add capability based on complexity
        if complexity in (Complexity.COMPLEX, Complexity.DEEP):
            capabilities.append("multi_step_planning")
        if complexity == Complexity.DEEP:
            capabilities.append("deep_work")
        
        # Check specific commands/tools mentioned
        command = task.get("command", "").lower()
        if "python" in command:
            capabilities.append("python")
        if "bash" in command or "shell" in command:
            capabilities.append("shell_scripting")
        if "git" in command:
            capabilities.append("git")
        
        return list(set(capabilities))  # Deduplicate

    def _determine_policy(self, text: str, metadata: Dict) -> PolicyLevel:
        """Determine what policy level a task requires."""
        # Check for escalation patterns
        for pattern, level in self.POLICY_ESCALATION:
            if re.search(pattern, text, re.IGNORECASE):
                return level
        
        # Check metadata hints
        if metadata.get("requires_approval"):
            return PolicyLevel.HUMAN_APPROVAL
        
        return PolicyLevel.AUDIT_ONLY

    def _determine_scope(self, text: str, task: Dict) -> str:
        """Determine the scope of actions a task can perform."""
        cmd = task.get("command", "").lower()
        
        if any(kw in cmd for kw in ["deploy", "push", "curl", "wget", "ssh", "scp", "rsync"]):
            return "deploy"
        if any(kw in cmd for kw in ["write", "open(", "create(", "generate("]):
            return "write"
        if any(kw in cmd for kw in ["run", "execute", "print(", "print "]):
            return "execute"
        
        return "execute"

    def _estimate_effort(self, complexity: Complexity, task: Dict) -> str:
        """Estimate task effort level."""
        effort_map = {
            Complexity.TRIVIAL: "short",
            Complexity.SIMPLE: "short",
            Complexity.MODERATE: "short",
            Complexity.COMPLEX: "medium",
            Complexity.DEEP: "long",
        }
        return effort_map.get(complexity, "medium")

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract meaningful keywords from text."""
        # Remove common stop words
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "be",
            "has", "have", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "can", "this",
            "that", "these", "those", "it", "its", "to", "of",
            "in", "on", "at", "for", "with", "by", "from",
        }
        
        words = re.findall(r"\b[a-z]{3,}\b", text.lower())
        return list(set(w for w in words if w not in stop_words))

    def _calculate_confidence(self, domain: TaskDomain, keywords: List[str], text_len: int) -> float:
        """Calculate classification confidence."""
        if domain == TaskDomain.GENERIC:
            return 0.4
        
        # Base confidence from keywords
        confidence = min(0.7, 0.3 + (len(keywords) * 0.05))
        
        # Bonus for longer, more descriptive tasks
        if text_len > 100:
            confidence += 0.1
        if text_len > 300:
            confidence += 0.05
        
        return min(1.0, confidence)

    def _has_ambiguous_elements(self, text: str, task: Dict) -> bool:
        """Check if the task has ambiguous elements that need human review."""
        ambiguous_patterns = [
            r"i'm\s+(not\s+)?sure",
            r"maybe",
            r"figure\s*out",
            r"explore",
            r"experiment",
            r"try",
            r"prototype",
            r"what\s+if",
            r"as\s+you",
        ]
        
        for pattern in ambiguous_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        return False
