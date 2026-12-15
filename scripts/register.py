#!/usr/bin/env python3
"""
Node Registration — join the network.

Run this on your laptop to register as a network node.
Creates your capability profile, registers with the network,
and starts you polling for tasks.

Usage:
  python3 register.py --name "andy-laptop" --email andy@nexusshield.io
"""

import json
import uuid
import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime, timezone

NODE_CONFIG_DIR = Path("~/.nexus-nodes").expanduser()


def generate_machine_id():
    """Generate a unique machine identifier."""
    return str(uuid.uuid4())


def get_hardware_info():
    """Collect hardware identifiers for the node."""
    info = {
        "os": os.uname().sysname,
        "os_version": os.uname().release,
        "arch": os.uname().machine,
        "hostname": os.uname().nodename,
    }
    
    # Try to get more details
    try:
        import platform
        info["python_version"] = platform.python_version()
        info["platform"] = platform.platform()
    except Exception:
        pass
    
    return info


def register_node(name: str, email: str, hardware_info: dict) -> dict:
    """Register a node in the network."""
    machine_id = generate_machine_id()
    now = datetime.now(timezone.utc).isoformat()
    
    profile = {
        "machine_id": machine_id,
        "name": name,
        "email": email,
        "hardware": hardware_info,
        "created_at": now,
        "capabilities": {
            "security": {"level": 0, "verified": 0, "confidence": 0.0},
            "research": {"level": 0, "verified": 0, "confidence": 0.0},
            "code": {"level": 0, "verified": 0, "confidence": 0.0},
            "ops": {"level": 0, "verified": 0, "confidence": 0.0},
            "creative": {"level": 0, "verified": 0, "confidence": 0.0},
            "analysis": {"level": 0, "verified": 0, "confidence": 0.0},
        },
        "overall_signal": 0.0,
        "status": "registered",  # registered | active | idle | offline
        "last_seen": now,
        "tasks_completed": 0,
        "tasks_successful": 0,
    }
    
    return profile


def save_profile(profile: dict) -> Path:
    """Save node profile to local storage."""
    NODE_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    
    # Save profile
    profile_path = NODE_CONFIG_DIR / f"{profile['machine_id']}.json"
    with open(profile_path, "w") as f:
        json.dump(profile, f, indent=2)
    
    # Also save a "current" pointer
    current_path = NODE_CONFIG_DIR / "current.json"
    with open(current_path, "w") as f:
        json.dump({"machine_id": profile["machine_id"]}, f, indent=2)
    
    return profile_path


def publish_profile(profile: dict) -> bool:
    """Publish profile to the agent-work network."""
    import requests
    
    try:
        # Push profile to network registry
        resp = requests.post(
            f"https://raw.githubusercontent.com/sparkbountybot/agent-work/main/network/registry.json",
            json={"action": "register", "profile": profile},
            headers={"Authorization": f"token {os.environ.get('GITHUB_TOKEN', '')}"},
            timeout=10,
        )
        return resp.status_code == 200
    except Exception:
        return False


def bootstrap_node(name: str, email: str) -> dict:
    """
    Bootstrap a new node. Creates profile, saves locally, 
    and initializes the local environment.
    """
    print("=" * 60)
    print("NODE REGISTRATION")
    print("=" * 60)
    print()
    
    # Get hardware info
    print("[1/4] Detecting hardware...")
    hardware = get_hardware_info()
    print(f"  OS: {hardware.get('os', 'unknown')} {hardware.get('os_version', '')}")
    print(f"  Arch: {hardware.get('arch', 'unknown')}")
    print(f"  Python: {hardware.get('python_version', 'unknown')}")
    
    # Create profile
    print("[2/4] Generating profile...")
    profile = register_node(name, email, hardware)
    print(f"  Machine ID: {profile['machine_id']}")
    print(f"  Name: {profile['name']}")
    print(f"  Email: {profile['email']}")
    
    # Save locally
    print("[3/4] Saving profile locally...")
    profile_path = save_profile(profile)
    print(f"  Saved to: {profile_path}")
    print(f"  Current pointer: {NODE_CONFIG_DIR / 'current.json'}")
    
    # Set up git for the node
    print("[4/4] Setting up git identity...")
    try:
        subprocess.run(
            ["git", "config", "--global", "user.name", profile["name"]],
            check=True, capture_output=True, text=True,
        )
        subprocess.run(
            ["git", "config", "--global", "user.email", profile["email"]],
            check=True, capture_output=True, text=True,
        )
        print("  Git identity set")
    except Exception as e:
        print(f"  Git setup skipped: {e}")
    
    print()
    print("=" * 60)
    print("NODE REGISTERED")
    print("=" * 60)
    print()
    print("Next steps:")
    print(f"  1. Run: cd ~/agent-work && python3 scripts/openclaw_coordinator.py")
    print(f"  2. Profile saved to: {profile_path}")
    print()
    print("Your node is ready. Start the coordinator to begin polling for tasks.")
    print()
    
    return profile


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Register a node in the NexusDistributed network")
    parser.add_argument("--name", required=True, help="Node name (e.g., 'andy-laptop')")
    parser.add_argument("--email", required=True, help="Your email")
    parser.add_argument("--skip-gui", action="store_true", help="Skip the setup GUI")
    
    args = parser.parse_args()
    profile = bootstrap_node(args.name, args.email)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
