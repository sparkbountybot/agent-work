"""
Orchestrator package — the brain that directs the network.

Core responsibilities:
- Classify incoming tasks by domain and complexity
- Route tasks to capable nodes based on capability profiles
- Enforce policy (governance shell)
- Learn from outcomes and update capability scores
"""

# Lazy imports to avoid circular dependencies
def __getattr__(name):
    lazy_map = {
        "TaskOrchestrator": ".orchestrator",
        "TaskClassifier": ".classifier",
        "TaskRouter": ".router",
        "PolicyEngine": ".policy",
        "CapabilityProfile": ".profiles",
        "ProfileManager": ".profiles",
        "LearningSystem": ".learning",
    }
    if name in lazy_map:
        import importlib
        mod = importlib.import_module(lazy_map[name], __name__)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "TaskOrchestrator",
    "TaskClassifier",
    "TaskRouter",
    "PolicyEngine",
    "CapabilityProfile",
    "ProfileManager",
    "LearningSystem",
]
