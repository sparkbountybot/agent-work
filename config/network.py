#!/usr/bin/env python3
"""
Network Registry — tracks all machines, capabilities, heartbeats.

Stores in agent-work/config/network.json
Each machine calls update_heartbeat() on a schedule (every 5-10 min).
Coordinator reads registry to route tasks appropriately.
"""

import json
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any


REGISTRY_DIR = Path(__file__).parent / "network"


def get_registry_path() -> Path:
    return REGISTRY_DIR / "registry.json"


def load_registry() -> Dict:
    path = get_registry_path()
    if path.exists():
        with open(path) as f:
            return json.load(f)
    # Create empty registry
    return {
        "version": "1.0",
        "updated": datetime.now(timezone.utc).isoformat(),
        "nodes": [],
        "stats": {
            "total_nodes": 0,
            "online": 0,
            "offline": 0,
            "busy": 0,
            "idle": 0,
        },
        "capabilities": {},
    }


def save_registry(reg: Dict) -> None:
    path = get_registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(reg, f, indent=2)
    reg["updated"] = datetime.now(timezone.utc).isoformat()
    save_registry(reg)


def update_heartbeat(
    node_id: str,
    capabilities: List[str] = None,
    workload: str = "idle",
    current_task: str = "",
    notes: str = "",
) -> Dict:
    """
    Update heartbeat for a node.
    
    Args:
        node_id: Unique machine identifier (e.g., "andy-laptop", "openclaw-node-1")
        capabilities: List of capability strings (e.g., ["options_trading", "pentesting", "code"])
        workload: "idle", "busy", or "offline"
        current_task: ID of current task if busy
        notes: Free-form status text
    
    Returns:
        Updated registry dict
    """
    reg = load_registry()
    now = datetime.now(timezone.utc).isoformat()
    
    # Check if node exists
    existing = None
    for i, node in enumerate(reg.get("nodes", [])):
        if node["node_id"] == node_id:
            existing = i
            break
    
    node_info = {
        "node_id": node_id,
        "last_seen": now,
        "workload": workload,
        "current_task": current_task,
        "capabilities": capabilities or [],
        "notes": notes,
    }
    
    if existing is not None:
        reg["nodes"][existing] = node_info
    else:
        node_info["registered_at"] = now
        node_info["total_tasks_completed"] = 0
        node_info["total_tasks_failed"] = 0
        reg["nodes"].append(node_info)
    
    # Calculate stats
    heartbeat_threshold = 600  # 10 minutes in seconds
    now_ts = time.time()
    
    online_count = 0
    offline_count = 0
    busy_count = 0
    idle_count = 0
    
    for node in reg["nodes"]:
        if node.get("workload") == "busy":
            busy_count += 1
            online_count += 1
        else:
            # Check last_seen timestamp
            try:
                last_seen_ts = datetime.fromisoformat(node["last_seen"]).timestamp()
                if now_ts - last_seen_ts < heartbeat_threshold:
                    online_count += 1
                else:
                    offline_count += 1
            except:
                offline_count += 1
    
    idle_count = online_count - busy_count
    
    reg["stats"] = {
        "total_nodes": len(reg["nodes"]),
        "online": online_count,
        "offline": offline_count,
        "busy": busy_count,
        "idle": idle_count,
    }
    
    # Aggregate capabilities
    all_caps = {}
    for node in reg["nodes"]:
        for cap in node.get("capabilities", []):
            if cap not in all_caps:
                all_caps[cap] = []
            all_caps[cap].append(node["node_id"])
    reg["capabilities"] = all_caps
    
    save_registry(reg)
    return reg


def get_online_nodes(workload: str = None) -> List[Dict]:
    """Get nodes with current workload status."""
    reg = load_registry()
    nodes = reg.get("nodes", [])
    
    if workload:
        return [n for n in nodes if n.get("workload") == workload]
    return nodes


def get_node_by_id(node_id: str) -> Optional[Dict]:
    """Find a specific node by ID."""
    reg = load_registry()
    for node in reg.get("nodes", []):
        if node["node_id"] == node_id:
            return node
    return None


def register_node(
    node_id: str,
    capabilities: List[str] = None,
    label: str = "",
    notes: str = "",
) -> Dict:
    """
    Register a new node with capabilities.
    Returns full registry with node added.
    """
    return update_heartbeat(node_id, capabilities=capabilities, notes=notes)


def propose_task(proposer_id: str, title: str, description: str, priority: str = "medium",
                 required_capabilities: List[str] = None, notes: str = "") -> Dict:
    """
    A node proposes a new task to the network.
    The coordinator can review and approve.
    """
    path = REGISTRY_DIR / "proposals.json"
    
    if path.exists():
        with open(path) as f:
            data = json.load(f)
    else:
        data = {"proposals": [], "approved": [], "rejected": []}
    
    proposal = {
        "proposal_id": f"prop-{int(time.time())}",
        "proposer": proposer_id,
        "title": title,
        "description": description,
        "priority": priority,
        "required_capabilities": required_capabilities or [],
        "notes": notes,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    
    data["proposals"].append(proposal)
    
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    
    return proposal


def approve_proposal(proposal_id: str) -> bool:
    """Approve a proposed task (moves to approved queue)."""
    path = REGISTRY_DIR / "proposals.json"
    
    if not path.exists():
        return False
    
    with open(path) as f:
        data = json.load(f)
    
    for i, p in enumerate(data["proposals"]):
        if p["proposal_id"] == proposal_id:
            approved = data["proposals"].pop(i)
            approved["status"] = "approved"
            approved["approved_at"] = datetime.now(timezone.utc).isoformat()
            data["approved"].append(approved)
            
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            return True
    
    return False


def get_proposals(status: str = "pending") -> List[Dict]:
    """Get proposals filtered by status."""
    path = REGISTRY_DIR / "proposals.json"
    
    if not path.exists():
        return []
    
    with open(path) as f:
        data = json.load(f)
    
    if status == "pending":
        return data.get("proposals", [])
    elif status == "approved":
        return data.get("approved", [])
    elif status == "rejected":
        return data.get("rejected", [])
    return data.get("proposals", [])


def network_summary() -> str:
    """Generate a human-readable summary of the network state."""
    reg = load_registry()
    nodes = reg.get("nodes", [])
    stats = reg.get("stats", {})
    
    lines = []
    lines.append("═══ NETWORK STATUS ═══")
    lines.append(f"  Total nodes: {stats.get('total_nodes', 0)}")
    lines.append(f"  Online: {stats.get('online', 0)}")
    lines.append(f"  Offline: {stats.get('offline', 0)}")
    lines.append(f"  Busy: {stats.get('busy', 0)}")
    lines.append(f"  Idle: {stats.get('idle', 0)}")
    lines.append("")
    
    if nodes:
        lines.append("═══ NODES ═══")
        for node in nodes:
            status_icon = "●" if node.get("workload") == "busy" else "○"
            lines.append(f"  {status_icon} {node['node_id']}")
            lines.append(f"     State: {node.get('workload', 'unknown')}")
            if node.get("current_task"):
                lines.append(f"     Task: {node['current_task']}")
            if node.get("capabilities"):
                lines.append(f"     Caps: {', '.join(node['capabilities'])}")
            if node.get("notes"):
                lines.append(f"     Note: {node['notes']}")
            lines.append("")
    
    # Capabilities
    caps = reg.get("capabilities", {})
    if caps:
        lines.append("═══ CAPABILITIES ═══")
        for cap, nodes_with_cap in caps.items():
            lines.append(f"  {cap}: {', '.join(nodes_with_cap)}")
        lines.append("")
    
    # Proposals
    proposals_path = REGISTRY_DIR / "proposals.json"
    if proposals_path.exists():
        with open(proposals_path) as f:
            prop_data = json.load(f)
        
        pending = prop_data.get("proposals", [])
        if pending:
            lines.append(f"═══ PENDING PROPOSALS ({len(pending)}) ═══")
            for p in pending:
                lines.append(f"  ◻️ {p['title']}")
                lines.append(f"     by {p['proposer']}: {p['description'][:80]}")
            lines.append("")
    
    return "\n".join(lines)


# CLI
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print(network_summary())
    elif sys.argv[1] == "heartbeat":
        node_id = sys.argv[2] if len(sys.argv) > 2 else "node-1"
        workload = sys.argv[3] if len(sys.argv) > 3 else "idle"
        reg = update_heartbeat(node_id, workload=workload)
        print(f"Heartbeat: {node_id} is {workload}")
        print(f"Online nodes: {reg['stats']['online']}")
    elif sys.argv[1] == "register":
        node_id = sys.argv[2] if len(sys.argv) > 2 else "node-1"
        caps = sys.argv[3].split(",") if len(sys.argv) > 3 else []
        reg = register_node(node_id, capabilities=caps)
        print(f"Registered: {node_id}")
        print(f"Capabilities: {caps}")
    elif sys.argv[1] == "summary":
        print(network_summary())
