#!/usr/bin/env python3
"""
Network Dashboard — see what the network is doing.

Queries the network state and shows:
- All registered nodes
- What they're working on
- Their capability profiles
- Network-wide stats
- Recent decisions and tasks

Usage:
  python3 dashboard.py              # Interactive dashboard
  python3 dashboard.py --json       # JSON output for automation
  python3 dashboard.py --node hermes # View specific node
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

AGENT_WORK_DIR = Path(__file__).parent.parent


class NetworkDashboard:
    """CLI dashboard for the network."""
    
    def __init__(self):
        self.base_dir = AGENT_WORK_DIR
        self.profile_dir = self.base_dir / "orchestrator" / "profiles"
        self.learning_dir = self.base_dir / "orchestrator" / "learning"
        self.queue_file = self.base_dir / "queue" / "index.json"
        self.results_dir = self.base_dir / "results"
        self.orchestrator = self._load_orchestrator()
    
    def _load_orchestrator(self):
        """Load the orchestrator instance."""
        try:
            from orchestrator.orchestrator import TaskOrchestrator
            return TaskOrchestrator(base_dir=self.base_dir)
        except ImportError:
            return None
    
    def get_profiles(self) -> dict:
        """Load all node profiles."""
        profiles = {}
        if self.profile_dir.exists():
            for file in self.profile_dir.glob("*.json"):
                try:
                    with open(file) as f:
                        data = json.load(f)
                    profiles[data.get("node_id", file.stem)] = data
                except Exception:
                    pass
        return profiles
    
    def get_profile_dict(self) -> dict:
        """Get profile dict from disk."""
        return self.get_profiles()
    
    def get_network_stats(self) -> dict:
        """Get network-wide statistics."""
        stats = {
            "total_nodes": 0,
            "total_tasks_completed": 0,
            "total_success_rate": 0,
            "nodes_by_tier": {"new": 0, "established": 0, "senior": 0, "trusted": 0},
            "domains": {},
            "recent_tasks": [],
        }
        
        profiles = self.get_profiles()
        stats["total_nodes"] = len(profiles)
        
        # Count by tier
        for node_id, profile in profiles.items():
            signal = profile.get("overall_signal", 0)
            if signal >= 2.0:
                stats["nodes_by_tier"]["trusted"] += 1
            elif signal >= 1.0:
                stats["nodes_by_tier"]["senior"] += 1
            elif signal >= 0.5:
                stats["nodes_by_tier"]["established"] += 1
            else:
                stats["nodes_by_tier"]["new"] += 1
            
            stats["total_tasks_completed"] += profile.get("verified_count", 0)
            
            # Domain stats
            for domain, cap in profile.get("capabilities", {}).items():
                if cap.get("tasks_successful", 0) > 0:
                    if domain not in stats["domains"]:
                        stats["domains"][domain] = {
                            "nodes": set(),
                            "tasks": 0,
                            "avg_quality": 0,
                            "total_quality": 0,
                        }
                    stats["domains"][domain]["nodes"].add(node_id)
                    stats["domains"][domain]["tasks"] += cap.get("tasks_completed", 0)
                    stats["domains"][domain]["total_quality"] += cap.get("avg_quality", 0) * cap.get("tasks_successful", 0)
        
        # Average domain quality
        for domain, data in stats["domains"].items():
            if data["tasks"] > 0:
                data["avg_quality"] = round(data["total_quality"] / data["tasks"], 1)
            data["nodes"] = list(data["nodes"])
        
        # Success rate
        if stats["total_tasks_completed"] > 0:
            # Approximate from profiles
            success_count = sum(
                p.get("capabilities", {}).get("security", {}).get("tasks_successful", 0) +
                p.get("capabilities", {}).get("code", {}).get("tasks_successful", 0) +
                p.get("capabilities", {}).get("research", {}).get("tasks_successful", 0)
                for p in profiles.values()
            )
            stats["total_success_rate"] = round(success_count / max(1, stats["total_tasks_completed"]), 2)
        
        return stats
    
    def get_active_tasks(self) -> list:
        """Get currently active tasks from queue."""
        if not self.queue_file.exists():
            return []
        
        with open(self.queue_file) as f:
            queue = json.load(f)
        
        active = []
        for task in queue.get("tasks", []):
            if task.get("status") in ("claimed",):
                active.append({
                    "task_id": task.get("task_id"),
                    "title": task.get("title", ""),
                    "assigned_to": task.get("assigned_to", "unassigned"),
                    "priority": task.get("priority", "medium"),
                    "claimed_at": task.get("claimed_at", ""),
                })
        
        return active
    
    def get_recent_results(self, limit: int = 10) -> list:
        """Get recent task results."""
        results = []
        if not self.results_dir.exists():
            return []
        
        for file in self.results_dir.glob("*_result.json"):
            try:
                with open(file) as f:
                    data = json.load(f)
                results.append(data)
            except Exception:
                pass
        
        # Sort by completed_at descending
        results.sort(key=lambda r: r.get("completed_at", ""), reverse=True)
        return results[:limit]
    
    def print_dashboard(self):
        """Print the interactive dashboard."""
        stats = self.get_network_stats()
        profiles = self.get_profiles()
        active_tasks = self.get_active_tasks()
        recent_results = self.get_recent_results(5)
        
        print("\n" + "=" * 70)
        print("  NEXUS DASHBOARD — Network State")
        print("=" * 70)
        
        # Network stats
        print(f"\n  Network: {stats['total_nodes']} nodes | {stats['total_tasks_completed']} tasks completed")
        print(f"  Tiers: New: {stats['nodes_by_tier']['new']} | Established: {stats['nodes_by_tier']['established']} | Senior: {stats['nodes_by_tier']['senior']} | Trusted: {stats['nodes_by_tier']['trusted']}")
        
        # Active tasks
        if active_tasks:
            print(f"\n  Active Tasks ({len(active_tasks)}):")
            for task in active_tasks:
                status_icon = "🔄" if task.get("assigned_to") else "📋"
                print(f"    {status_icon} {task['task_id']} — {task.get('assigned_to', 'unassigned')} [{task.get('priority', 'medium').upper()}]")
        
        # Domain breakdown
        if stats["domains"]:
            print(f"\n  Domains:")
            for domain, data in sorted(stats["domains"].items()):
                print(f"    {domain}: {len(data['nodes'])} nodes, {data['tasks']} tasks, avg quality {data['avg_quality']}")
        
        # Node profiles
        print(f"\n  Nodes:")
        for node_id, profile in sorted(profiles.items()):
            name = profile.get("name", node_id)
            signal = profile.get("overall_signal", 0)
            verified = profile.get("verified_count", 0)
            capabilities = profile.get("capabilities", {})
            
            # Find top domains
            top_caps = [
                (d, c.get("tier", "N/A"))
                for d, c in capabilities.items()
                if c.get("tasks_successful", 0) > 0
            ]
            top_caps.sort(key=lambda x: x[1] != "N/A", reverse=True)
            
            cap_str = ", ".join(f"{d}={t}" for d, t in top_caps[:3]) if top_caps else "no data yet"
            
            print(f"    {node_id[:12]}... ({name})")
            print(f"      Signal: {signal} | Verified: {verified}")
            print(f"      Capabilities: {cap_str}")
            
            # Show if reference node
            if profile.get("is_reference"):
                print(f"      ⭐ REFERENCE NODE (Hermes)")
        
        # Recent results
        if recent_results:
            print(f"\n  Recent Results:")
            for result in recent_results:
                task_id = result.get("task_id", "?")
                success = result.get("success", False)
                status = "✅" if success else "❌"
                completed = result.get("completed_at", "")[:19]
                print(f"    {status} {task_id} — {completed}")
        
        print("\n" + "=" * 70)
    
    def print_json(self):
        """Print JSON output."""
        data = {
            "stats": self.get_network_stats(),
            "profiles": self.get_profiles(),
            "active_tasks": self.get_active_tasks(),
            "recent_results": self.get_recent_results(10),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        print(json.dumps(data, indent=2))


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="NexusDistributed Network Dashboard")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--refresh", action="store_true", help="Force refresh from disk")
    
    args = parser.parse_args()
    
    dashboard = NetworkDashboard()
    
    if args.json:
        dashboard.print_json()
    else:
        dashboard.print_dashboard()


if __name__ == "__main__":
    main()
