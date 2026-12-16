#!/usr/bin/env python3
"""
OpenClaw Agent — Task Queue Coordinator

This script runs inside an OpenClaw sandbox. It:
1. Polls agent-work queue for available tasks
2. Claims and executes tasks
3. Verifies results
4. Submits results back to the queue
5. Updates local reputation
"""

import json
import hashlib
import subprocess
import sys
import os
import time
import tempfile
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Dict, List

# --- Lock file for single-instance protection ---
LOCK_DIR = Path(__file__).parent.parent / ".openclaw"
LOCK_FILE = LOCK_DIR / "coordinator.lock"

# --- Configuration ---

CONFIG_PATH = Path(__file__).parent / "config" / "openclaw.yaml"

# Defaults (can be overridden by config file)
CONFIG = {
    "openclaw": {
        "gateway": {"enabled": True, "url": "http://localhost:3000", "health_check_interval": 30},
        "polling": {"interval_seconds": 300, "auto_claim": True, "max_concurrent_tasks": 3, "task_timeout_seconds": 1800},
        "model": {"primary": "nvidia/Qwen3.6-35B-A3B-NVFP4", "fallback": "llama3.1:8b"},
        "execution": {"sandbox_enabled": True, "allowed_commands": ["python3", "pip", "git", "bash"], "max_execution_time": 1800, "memory_limit_mb": 512},
        "results": {"auto_verify": True, "hash_verification": True, "submit_to_queue": True},
        "reputation": {"sync_interval_seconds": 3600, "auto_upgrade": True, "tiers": {
            "new": {"signal": 0.0, "label": "NEW NODE", "max_tasks": 5},
            "established": {"signal": 0.5, "label": "ESTABLISHED", "max_tasks": 20},
            "senior": {"signal": 1.0, "label": "SENIOR", "max_tasks": 100},
            "trusted": {"signal": 2.0, "label": "TRUSTED", "max_tasks": 999}
        }},
    },
    "nexus": {
        "network_id": "nexus-shield-main",
        "task_queue_url": "https://github.com/sparkbountybot/agent-work",
        "verify_repo": "https://github.com/sparkbountybot/nexus-distributed",
    },
}

# Load config file if present
if CONFIG_PATH.exists():
    try:
        import yaml
        with open(CONFIG_PATH) as f:
            file_config = yaml.safe_load(f)
        if file_config:
            CONFIG.update(file_config)
    except ImportError:
        print("[WARN] PyYAML not installed — using defaults")
    except Exception as e:
        print(f"[WARN] Could not load config: {e}")


# --- State ---

WORKSPACE = Path(__file__).parent.parent
QUEUE_INDEX = WORKSPACE / "queue" / "index.json"
TASKS_DIR = WORKSPACE / "tasks"
RESULTS_DIR = WORKSPACE / "results"
LOG_DIR = WORKSPACE / "logs"

# --- Logging ---

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "coordinator.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("openclaw-coordinator")


# --- Helpers ---

def atomic_save_json(path: Path, data: dict) -> None:
    """Write JSON atomically: temp file then rename (safe across instances)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix='.tmp')
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2)
        os.chmod(tmp, 0o644)
        os.rename(tmp, str(path))  # atomic on same filesystem
    except:
        try:
            os.unlink(tmp)
        except:
            pass
        raise


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    """Deprecated — use atomic_save_json for queue/index.json."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def compute_hash(content: str) -> str:
    return hashlib.sha256(content.encode()).hexdigest()


def get_current_signal(machine_id: str) -> float:
    """Get current reputation signal for this machine."""
    state_file = WORKSPACE / ".openclaw" / "state.json"
    if state_file.exists():
        state = load_json(state_file)
        return state.get("reputation", {}).get("current_signal", 0.0)
    return 0.0


def update_signal(machine_id: str, new_signal: float, verified_count: int) -> None:
    """Update reputation state."""
    state_dir = WORKSPACE / ".openclaw"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_file = state_dir / "state.json"
    state = {
        "machine_id": machine_id,
        "network_id": CONFIG.get("nexus", {}).get("network_id", "nexus-shield-main"),
        "reputation": {
            "current_signal": new_signal,
            "verified_count": verified_count,
            "last_sync": datetime.now(timezone.utc).isoformat(),
        },
        "last_seen": datetime.now(timezone.utc).isoformat(),
    }
    save_json(state_file, state)
    logger.info(f"Signal updated: {new_signal} (verified: {verified_count})")


def get_current_tier(machine_id: str) -> str:
    """Get current reputation tier."""
    signal = get_current_signal(machine_id)
    tiers = CONFIG.get("openclaw", {}).get("reputation", {}).get("tiers", {})
    for tier_name, tier_config in sorted(tiers.items(), key=lambda x: x[1]["signal"], reverse=True):
        if signal >= tier_config["signal"]:
            return tier_config.get("label", tier_name.upper())
    return "NEW NODE"


# --- Queue Operations ---

def poll_queue() -> list:
    """Pull available tasks from the queue."""
    if not QUEUE_INDEX.exists():
        logger.info("No queue index found — creating empty one")
        save_json(QUEUE_INDEX, {
            "version": "1.0",
            "updated": datetime.now(timezone.utc).isoformat(),
            "tasks": [],
            "stats": {"total": 0, "available": 0, "claimed": 0, "completed": 0, "failed": 0},
        })
        return []

    index = load_json(QUEUE_INDEX)
    signal = get_current_signal("this-node")
    max_tasks = 5  # Default max pull limit

    available = [
        t for t in index.get("tasks", [])
        if t.get("status") == "available" and t.get("min_signal", 0) <= signal
    ]

    # Sort by priority
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    available.sort(key=lambda t: priority_order.get(t.get("priority", "low"), 3))

    logger.info(f"Polled queue: {len(available)} available tasks (signal: {signal})")
    return available[:max_tasks]


def _acquire_lock() -> bool:
    """Acquire a file lock. Returns True if successful, False if already held."""
    try:
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_RDWR)
        # Try non-blocking exclusive lock
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.write(fd, str(os.getpid()).encode())
        return True
    except (OSError, IOError):
        return False


def _release_lock() -> None:
    """Release the file lock."""
    try:
        import fcntl
        fcntl.flock(int(LOCK_FILE), fcntl.LOCK_UN)
        LOCK_FILE.unlink(missing_ok=True)
    except:
        pass


def claim_task(task: dict) -> bool:
    """Claim a task with atomic read-modify-write.
    Reads queue, finds first available task, claims it, writes back atomically.
    Returns True if task was claimed, False if nothing available.
    """
    if not QUEUE_INDEX.exists():
        return False

    index = load_json(QUEUE_INDEX)
    machine_id = "openclaw-node"

    # Find first available task
    claimed = None
    for task_entry in index["tasks"]:
        if task_entry.get("task_id") == task.get("task_id") or task_entry.get("legacy_id") == task.get("task_id"):
            if task_entry["status"] != "available":
                logger.warning(f"Task {task.get('task_id')} is {task_entry['status']}, cannot claim")
                return False
            claimed = task_entry
            break

    if not claimed:
        logger.warning(f"Task {task.get('task_id')} not found in queue")
        return False

    claimed["status"] = "claimed"
    claimed["assigned_to"] = machine_id
    claimed["claimed_at"] = datetime.now(timezone.utc).isoformat()
    claimed["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Use atomic write so other instances can't see a torn write
    atomic_save_json(QUEUE_INDEX, index)
    logger.info(f"Claimed: {claimed.get('task_id')}")
    return True


def submit_result(task: dict, success: bool, output: str, error: str = "") -> dict:
    """Submit a result back to the queue using atomic write."""
    if not QUEUE_INDEX.exists():
        return {}

    index = load_json(QUEUE_INDEX)
    result_hash = compute_hash(output)
    status = "completed" if success else "failed"

    for task_entry in index["tasks"]:
        if task_entry.get("task_id") == task.get("task_id") or task_entry.get("legacy_id") == task.get("task_id"):
            task_entry["status"] = status
            task_entry["completed_at"] = datetime.now(timezone.utc).isoformat()
            task_entry["result_hash"] = result_hash
            task_entry["updated_at"] = datetime.now(timezone.utc).isoformat()
            break

    # Atomic write
    atomic_save_json(QUEUE_INDEX, index)

    # Save local result
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result_data = {
        "task_id": task.get("task_id"),
        "legacy_id": task.get("legacy_id"),
        "status": status,
        "success": success,
        "summary": "Task completed successfully" if success else f"Task failed: {error}",
        "output": output,
        "errors": [error] if error else [],
        "result_hash": result_hash,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }

    result_file = RESULTS_DIR / f"{task.get('task_id', 'unknown')}_result.json"
    save_json(result_file, result_data)

    logger.info(f"Submitted: {task.get('task_id')} -> {status} (hash: {result_hash[:16]}...)")
    return result_data


# --- Execution ---

def execute_finance_task(task: dict) -> tuple:
    """
    Execute a finance/bounty task — options scanning, chain analysis, strategy generation,
    bounty hunting, security scanning.
    Returns (success: bool, output: str, error: str).
    """
    task_id = task.get("task_id", "unknown")
    params = task.get("params", {})
    symbol = params.get("symbol", "")
    action = params.get("action", "scan")
    direction = params.get("direction", "")
    
    # Bounty tasks may store their action type in task_subtype or task_type
    task_subtype = task.get("task_subtype", "")
    task_type = task.get("task_type", "")
    
    # Determine if this is a bounty action — check all possible fields
    bounty_actions = {"vdp", "audit", "pentest", "program_hunt", "api_security",
                      "cloudscan", "advisory", "blockchain", "saas"}
    
    is_bounty = (task_type == "bounty" or task_subtype.lower() in bounty_actions 
                 or direction.lower() in bounty_actions)
    # Use task_subtype as the bounty action if available, otherwise direction
    bounty_action = task_subtype.lower() if task_subtype.lower() in bounty_actions else direction.lower()

    logger.info(f"Executing finance/bounty task {task_id}: action={action} type={task_type} subtype={task_subtype} is_bounty={is_bounty}")

    scripts_dir = Path(__file__).parent
    options_script = scripts_dir / "options_executor.py"
    bounty_script = scripts_dir / "bounty_executor.py"

    # Determine which executor to use based on action type
    finance_actions = {"scan", "trade", "monitor", "account", "positions"}
    bounty_actions = {"vdp", "audit", "pentest", "program_hunt", "api_security",
                      "cloudscan", "advisory", "blockchain", "saas"}

    if is_bounty:
        # Use bounty executor
        if not bounty_script.exists():
            logger.error(f"Bounty executor not found at {bounty_script}")
            return False, "", "bounty_executor.py not found"

        try:
            cmd = [
                "python3", str(bounty_script),
                "--action", bounty_action if bounty_action else "vdp",
                "--target", symbol or params.get("notes", "") or "",
                "--compact",
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)},
            )

            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

            logger.info(f"Bounty task {task_id} ({bounty_action}) result: {'OK' if success else 'FAIL'}")
            return success, output, error

        except subprocess.TimeoutExpired:
            logger.error(f"Bounty task {task_id} timed out")
            return False, "", "Task timed out after 180s"
        except Exception as e:
            logger.error(f"Bounty task {task_id} error: {e}")
            import traceback
            tb = traceback.format_exc()
            logger.error(tb)
            return False, "", str(e)

    elif direction in finance_actions or action in finance_actions:
        # Use options executor
        if not options_script.exists():
            logger.error(f"Options executor not found at {options_script}")
            return False, "", "options_executor.py not found"

        try:
            cmd = [
                "python3", str(options_script),
                "--action", action, "-s", symbol if symbol else "SPY",
                "-d", direction if direction else "call",
                "--min-premium", str(params.get("min_premium", 0.50)),
                "--max-moneyness", str(params.get("max_moneyness", 0.05)),
                "--min-dte", str(params.get("min_dte", 5)),
                "--max-dte", str(params.get("max_dte", 30)),
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)},
            )

            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

            logger.info(f"Finance task {task_id} ({action}) result: {'OK' if success else 'FAIL'}")
            return success, output, error

        except subprocess.TimeoutExpired:
            logger.error(f"Finance task {task_id} timed out")
            return False, "", "Task timed out after 120s"
        except Exception as e:
            logger.error(f"Finance task {task_id} error: {e}")
            import traceback
            tb = traceback.format_exc()
            logger.error(tb)
            return False, "", str(e)

    else:
        # Default: try options executor with direction as action
        if not options_script.exists():
            logger.error(f"Options executor not found at {options_script}")
            return False, "", "options_executor.py not found"

        try:
            cmd = [
                "python3", str(options_script),
                "--action", direction, "-s", symbol if symbol else "SPY",
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent)},
            )

            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

            logger.info(f"Default finance task {task_id} result: {'OK' if success else 'FAIL'}")
            return success, output, error

        except subprocess.TimeoutExpired:
            logger.error(f"Finance task {task_id} timed out")
            return False, "", "Task timed out after 120s"
        except Exception as e:
            logger.error(f"Finance task {task_id} error: {e}")
            import traceback
            tb = traceback.format_exc()
            logger.error(tb)
            return False, "", str(e)


def execute_task(task: dict) -> tuple:
    """
    Execute a task. Returns (success: bool, output: str, error: str).
    Supports 'python', 'shell', 'finance', and 'generic' task types.
    """
    task_id = task.get("task_id", "unknown")
    task_type = task.get("task_type", "generic")

    logger.info(f"Executing task {task_id} ({task_type})")

    # Finance tasks get special handling
    if task_type == "finance":
        return execute_finance_task(task)

    command = task.get("command", "")
    timeout = CONFIG.get("openclaw", {}).get("execution", {}).get("task_timeout_seconds", 1800)

    try:
        if task_type == "python":
            result = subprocess.run(
                ["python3", "-c", command],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

        elif task_type == "shell":
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

        else:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = result.stdout
            error = result.stderr
            success = result.returncode == 0

        logger.info(f"Task {task_id} result: {'OK' if success else 'FAIL'}")
        return success, output, error

    except subprocess.TimeoutExpired:
        logger.error(f"Task {task_id} timed out after {timeout}s")
        return False, "", f"Task timed out after {timeout}s"
    except Exception as e:
        logger.error(f"Task {task_id} error: {e}")
        return False, "", str(e)


# --- Main Loop ---

def main():
    """Main coordinator loop."""
    # Acquire exclusive lock — prevents overlapping instances
    if not _acquire_lock():
        logger.warning("Another coordinator instance is already running — exiting")
        sys.exit(0)

    try:
        logger.info("=" * 60)
        logger.info("OpenClaw Task Coordinator Starting")
        logger.info(f"Machine ID: openclaw-node")
        logger.info(f"Network: {CONFIG.get('nexus', {}).get('network_id', 'unknown')}")
        logger.info(f"Signal: {get_current_signal('openclaw-node')}")
        logger.info(f"Tier: {get_current_tier('openclaw-node')}")
        logger.info("=" * 60)

        # Ensure dirs
        QUEUE_INDEX.parent.mkdir(parents=True, exist_ok=True)
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        TASKS_DIR.mkdir(parents=True, exist_ok=True)

        # Initialize queue if not exists
        if not QUEUE_INDEX.exists():
            atomic_save_json(QUEUE_INDEX, {
                "version": "1.0",
                "updated": datetime.now(timezone.utc).isoformat(),
                "tasks": [],
                "stats": {"total": 0, "available": 0, "claimed": 0, "completed": 0, "failed": 0},
            })
            logger.info("Created initial queue index")

        interval = CONFIG.get("openclaw", {}).get("polling", {}).get("interval_seconds", 300)
        max_concurrent = CONFIG.get("openclaw", {}).get("polling", {}).get("max_concurrent_tasks", 3)
        tasks_processed = 0

        try:
            while True:
                logger.info(f"Polling for tasks (interval: {interval}s, processed: {tasks_processed})")

                # 1. Poll queue
                available = poll_queue()

                # 2. Process available tasks (up to max_concurrent)
                for task in available[:max_concurrent]:
                    try:
                        # Claim the task
                        if claim_task(task):
                            # Execute
                            success, output, error = execute_task(task)

                            # Submit result
                            submit_result(task, success, output, error)

                            # Update reputation based on success
                            if success:
                                old_signal = get_current_signal("openclaw-node")
                                state_file = WORKSPACE / ".openclaw" / "state.json"
                                if state_file.exists():
                                    state = load_json(state_file)
                                    verified = state.get("reputation", {}).get("verified_count", 0) + 1
                                    # Calculate new signal
                                    if verified >= 10:
                                        new_signal = 1.0
                                    elif verified >= 3:
                                        new_signal = 0.5
                                    else:
                                        new_signal = 0.0
                                    update_signal("openclaw-node", new_signal, verified)

                            tasks_processed += 1
                            logger.info(f"Task {task.get('task_id')}: processed (total: {tasks_processed})")

                    except Exception as e:
                        logger.error(f"Error processing task {task.get('task_id')}: {e}")
                        import traceback
                        logger.error(traceback.format_exc())

                # 3. Wait for next poll
                logger.info(f"Sleeping {interval}s until next poll...")
                time.sleep(interval)

        except KeyboardInterrupt:
            logger.info("Coordinator stopped by user")
        except Exception as e:
            logger.error(f"Coordinator error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            sys.exit(1)

    finally:
        _release_lock()


if __name__ == "__main__":
    main()
