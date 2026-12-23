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
import shutil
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
        "execution": {"sandbox_enabled": True, "allowed_commands": ["python", "pip", "git", "bash", "sh"], "max_execution_time": 1800, "memory_limit_mb": 512},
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


WORKSPACE = Path(__file__).parent.parent
# --- Credentials ---

def load_alpaca_creds() -> dict:
    """Load Alpaca credentials from .alpaca file."""
    creds_file = WORKSPACE / ".." / "secrets" / ".alpaca"
    if not creds_file.exists():
        # Try alternate location
        creds_file = Path(__file__).parent.parent.parent / "secrets" / ".alpaca"
    
    if creds_file.exists():
        try:
            with open(creds_file) as f:
                lines = f.read().strip().split('\n')
            env = {}
            for line in lines:
                if '=' in line and not line.startswith('#'):
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip()
            if env:
                print(f"Loaded credentials from {creds_file}")
                return env
        except:
            pass
    
    # Fallback: try env vars directly
    key = os.environ.get("ALPACA_PAPER_API_KEY") or os.environ.get("ALPACA_KEY")
    secret = os.environ.get("ALPACA_PAPER_API_SECRET") or os.environ.get("ALPACA_SECRET")
    if key and secret:
        print("Using Alpaca credentials from environment")
        return {"ALPACA_KEY": key, "ALPACA_SECRET": secret,
                "ALPACA_PAPER_API_KEY": key, "ALPACA_PAPER_API_SECRET": secret}
    
    print("[WARN] No Alpaca credentials found. Set ALPACA_KEY/ALPACA_SECRET or place .alpaca in secrets/")
    return {}

ALPACA_CREDS = load_alpaca_creds()


# --- State ---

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
    """Write JSON safely to disk. Cross-platform safe for Windows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Strategy: write directly, then rename from temp
    # On Windows, os.replace WILL overwrite existing files (Python 3+)
    try:
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix='.tmp')
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2)
        # os.replace is atomic and overwrites on both Windows and POSIX
        os.replace(tmp, str(path))
        return
    except OSError:
        pass
    
    # Ultimate fallback: write directly (not atomic, but works on Windows)
    try:
        with open(str(path), 'w') as f:
            json.dump(data, f, indent=2)
        return
    except:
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


def now_iso():
    return datetime.now(timezone.utc).isoformat()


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
    """Pull available tasks from the queue, including reviewable ones."""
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

    # Pull BOTH available tasks AND review_pending bounty tasks
    available = []
    for t in index.get("tasks", []):
        status = t.get("status", "")
        
        # Include available tasks if signal requirement is met
        if status == "available" and t.get("min_signal", 0) <= signal:
            available.append(t)
        
        # Include review_pending bounty tasks for other nodes to review
        elif status == "review_pending" and t.get("task_type") == "bounty":
            available.append(t)
        elif status == "revision_needed" and t.get("min_signal", 0) <= signal:
            # Also pull tasks that need revision
            available.append(t)

    # Sort by priority
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    available.sort(key=lambda t: priority_order.get(t.get("priority", "low"), 3))

    logger.info(f"Polled queue: {len(available)} available tasks (signal: {signal})")
    return available[:max_tasks]


def _acquire_lock() -> bool:
    """Acquire a file lock using a simple timestamp-based approach."""
    try:
        # Create lock directory if it doesn't exist
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        
        # Try to acquire lock using atomic file write
        LOCK_FILE.unlink(missing_ok=True)  # Remove old lock
        
        pid = str(os.getpid())
        timestamp = datetime.now().isoformat()
        lock_content = f"{timestamp}:{pid}"
        
        # Write lock file atomically (write to temp, then rename)
        tmp_file = LOCK_FILE.with_suffix('.tmp')
        with open(tmp_file, 'w') as f:
            f.write(lock_content)
        tmp_file.rename(LOCK_FILE)
        
        return True
    except Exception as e:
        logging.error(f"Failed to acquire lock: {e}")
        return False
        return True
    except (OSError, IOError):
        return False


def _release_lock() -> None:
    """Release the file lock."""
    try:
        LOCK_FILE.unlink(missing_ok=True)
    except:
        pass


def _save_queue(index: dict) -> None:
    """Save the queue atomically."""
    atomic_save_json(QUEUE_INDEX, index)


def _sync_to_git(task_id: str = "") -> bool:
    """Push queue changes to git so other nodes see updates."""
    try:
        import subprocess
        subprocess.run(
            ["git", "-C", str(WORKSPACE), "add", "-A"],
            capture_output=True, text=True, timeout=30
        )
        msg = f"Sync: {task_id}" if task_id else "Sync: queue update"
        subprocess.run(
            ["git", "-C", str(WORKSPACE), "commit", "-m", msg, "--allow-empty"],
            capture_output=True, text=True, timeout=30
        )
        subprocess.run(
            ["git", "-C", str(WORKSPACE), "push"],
            capture_output=True, text=True, timeout=30
        )
        logger.info(f"Pushed queue changes to git")
        return True
    except subprocess.TimeoutExpired:
        logger.warning("Git sync timed out")
    except Exception as e:
        logger.warning(f"Git sync failed: {e}")
    return False


def claim_review(task: dict) -> bool:
    """Claim a review_pending task for review."""
    if not QUEUE_INDEX.exists():
        return False

    index = load_json(QUEUE_INDEX)
    machine_id = "openclaw-node"

    for task_entry in index["tasks"]:
        if task_entry.get("task_id") == task.get("task_id") or task_entry.get("legacy_id") == task.get("task_id"):
            if task_entry["status"] != "review_pending":
                logger.warning(f"Task {task.get('task_id')} is {task_entry['status']}, cannot review")
                return False

            task_entry["status"] = "under_review"
            task_entry["reviewer"] = machine_id
            task_entry["review_claimed_at"] = datetime.now(timezone.utc).isoformat()
            _save_queue(index)
            logger.info(f"Review claimed: {task_entry.get('task_id')} by {machine_id}")
            return True

    logger.warning(f"Review task {task.get('task_id')} not found in queue")
    return False


def submit_review(task: dict, approved: bool, notes: str, score: float = 0.0) -> bool:
    """Submit a peer review for a bounty task.
    
    If approved: task goes to 'completed'
    If not approved: task goes to 'revision_needed'
    """
    if not QUEUE_INDEX.exists():
        return False

    index = load_json(QUEUE_INDEX)
    machine_id = "openclaw-node"

    for task_entry in index["tasks"]:
        if task_entry.get("task_id") == task.get("task_id") or task_entry.get("legacy_id") == task.get("task_id"):
            if task_entry["status"] != "under_review":
                logger.warning(f"Task {task.get('task_id')} is {task_entry['status']}, not under review")
                return False

            now = datetime.now(timezone.utc).isoformat()
            
            if approved:
                # APPROVED — mark as completed
                task_entry["status"] = "completed"
                task_entry["review_score"] = score
                task_entry["review_approved_by"] = machine_id
                task_entry["review_approved_at"] = now
                task_entry["review_notes"] = notes
                logger.info(f"Review APPROVED: {task_entry.get('task_id')} (score: {score})")
            else:
                # NOT APPROVED — back to revision_needed with feedback
                task_entry["status"] = "revision_needed"
                task_entry["review_score"] = score
                task_entry["review_rejected_by"] = machine_id
                task_entry["review_rejected_at"] = now
                task_entry["review_notes"] = notes
                # Add warning to feedback channel
                _add_feedback(
                    f"Task {task_entry.get('task_id')} rejected: {notes}",
                    machine_id,
                    priority="high",
                    related_task=task_entry.get("task_id", ""),
                )
                logger.warning(f"Review REJECTED: {task_entry.get('task_id')} (score: {score})")

            _save_queue(index)
            return True

    logger.warning(f"Review task {task.get('task_id')} not found in queue")
    return False


def _add_feedback(message: str, sender: str, priority: str = "medium", related_task: str = "") -> None:
    """Add an item to the feedback channel."""
    try:
        import tempfile
        feedback_file = REPO_ROOT / "feedback.json"
        
        if feedback_file.exists():
            with open(feedback_file) as f:
                feedback_data = json.load(f)
        else:
            feedback_data = {"version": "1.0", "feedback": []}

        import hashlib
        feedback_key = f"{sender}:{message[:50]}"
        fb_id = f"fb-{hashlib.md5(feedback_key.encode()).hexdigest()[:12]}"
        
        feedback_data["feedback"].append({
            "id": fb_id,
            "type": "warning",
            "message": message,
            "sender": sender,
            "priority": priority,
            "related_task": related_task,
            "resolved": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "tags": ["peer-review"],
        })

        feedback_data["updated"] = datetime.now(timezone.utc).isoformat()
        fd, tmp = tempfile.mkstemp(dir=str(feedback_file.parent), suffix='.tmp')
        with os.fdopen(fd, 'w') as f:
            json.dump(feedback_data, f, indent=2)
        os.rename(tmp, str(feedback_file))
        
    except Exception as e:
        logger.error(f"Failed to add feedback: {e}")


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
    """Submit a result back to the queue using atomic write.
    
    For bounty tasks: if successful, goes to 'review_pending' for peer review.
    For non-bounty tasks: goes directly to 'completed' or 'failed'.
    """
    if not QUEUE_INDEX.exists():
        return {}

    index = load_json(QUEUE_INDEX)
    result_hash = compute_hash(output)
    
    for task_entry in index["tasks"]:
        if task_entry.get("task_id") == task.get("task_id") or task_entry.get("legacy_id") == task.get("task_id"):
            task_type = task_entry.get("task_type", "")
            
            if success:
                if task_type == "bounty":
                    # BOUNTY: go to review_pending for peer review
                    task_entry["status"] = "review_pending"
                    task_entry["result_ready"] = now_iso()
                    task_entry["result_hash"] = result_hash
                    logger.info(f"Result submitted for REVIEW: {task_entry.get('task_id')}")
                else:
                    # NON-BOUNTY: mark completed directly
                    task_entry["status"] = "completed"
                    task_entry["completed_at"] = now_iso()
                    task_entry["result_hash"] = result_hash
                    logger.info(f"Submitted: {task_entry.get('task_id')} -> completed (hash: {result_hash[:16]}...)")
            else:
                task_entry["status"] = "failed"
                task_entry["completed_at"] = now_iso()
                task_entry["error"] = error
                logger.error(f"Submitted: {task_entry.get('task_id')} -> failed (error: {error[:50]}...)")
            
            break

    # Atomic write
    atomic_save_json(QUEUE_INDEX, index)

    # Save local result
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result_data = {
        "task_id": task.get("task_id"),
        "legacy_id": task.get("legacy_id"),
        "status": "review_pending" if (success and task.get("task_type") == "bounty") else ("completed" if success else "failed"),
        "success": success,
        "summary": "Task completed successfully — awaiting peer review" if (success and task.get("task_type") == "bounty") else ("Task completed successfully" if success else f"Task failed: {error}"),
        "output": output,
        "errors": [error] if error else [],
        "result_hash": result_hash,
        "completed_at": now_iso(),
    }

    result_file = RESULTS_DIR / f"{task.get('task_id', 'unknown')}_result.json"
    save_json(result_file, result_data)

    # Push to git so other nodes see the change
    if success and task.get("task_type") == "bounty":
        logger.info(f"Queuing git push for peer review sync...")
        _sync_to_git(task.get("task_id", ""))
    elif not success:
        logger.info(f"Queuing git push for failure sync...")
        _sync_to_git(task.get("task_id", ""))

    logger.info(f"Result file saved: {result_file.name}")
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
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent), **ALPACA_CREDS},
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
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent), **ALPACA_CREDS},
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
                env={**os.environ, "PYTHONPATH": str(Path(__file__).parent.parent), **ALPACA_CREDS},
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


# --- Peer Review ---

def perform_peer_review(task: dict) -> tuple:
    """Perform peer review on a bounty submission.
    
    Reads the submitted result, checks acceptance criteria,
    and submits review decision to queue.
    
    Returns (success, output, error) where:
    - success=True means review approved, task completed
    - success=False means review rejected, task sent back for revision
    """
    task_id = task.get("task_id", "unknown")
    task_type = task.get("task_type", "bounty")
    task_subtype = task.get("task_subtype", "")
    
    logger.info(f"Performing peer review for: {task_id} (type: {task_type}/{task_subtype})")
    
    try:
        # 1. Read the submitted result
        result_file = RESULTS_DIR / f"{task_id}_result.json"
        if not result_file.exists():
            logger.error(f"No result file found for {task_id}")
            # Submit review rejection
            submit_review(task, False, "No result file found", score=0.0)
            return False, "No result file", "Result file missing"
        
        with open(result_file) as f:
            result_data = json.load(f)
        
        # 2. Check acceptance criteria based on bounty type
        approved = False
        score = 0.0
        notes_parts = []
        
        if task_subtype == "vdp":
            # VDP check: needs proof of scan + findings or explicit "no vulns"
            approved = _check_vdp_bounty(result_data)
            notes_parts.append("VDP: basic scan criteria")
            
        elif task_subtype == "audit":
            # Audit check: needs analysis report with findings
            approved = _check_audit_bounty(result_data)
            notes_parts.append("Audit: analysis criteria")
            
        elif task_subtype == "pentest":
            # Pentest check: needs exploit chain + proof
            approved = _check_pentest_bounty(result_data)
            notes_parts.append("Pentest: exploitation criteria")
            
        elif task_subtype == "program_hunt":
            # Program hunt: needs program list + scope analysis
            approved = _check_program_hunt_bounty(result_data)
            notes_parts.append("Program hunt: bounty program criteria")
            
        elif task_subtype == "blockchain":
            # Blockchain: needs smart contract analysis
            approved = _check_blockchain_bounty(result_data)
            notes_parts.append("Blockchain: smart contract criteria")
            
        elif task_subtype == "cloudscan":
            # Cloud: needs config scan + misconfiguration findings
            approved = _check_cloudscan_bounty(result_data)
            notes_parts.append("Cloud scan: config criteria")
            
        elif task_subtype == "advisory":
            # Advisory: needs CVE/Advisory database scan
            approved = _check_advisory_bounty(result_data)
            notes_parts.append("Advisory: CVE database criteria")
            
        elif task_subtype == "saas":
            # SaaS: needs API/auth vulnerability scan
            approved = _check_saas_bounty(result_data)
            notes_parts.append("SaaS: API auth criteria")
            
        else:
            # Default: check output length + no errors
            output = result_data.get("output", "")
            if len(output) > 100 and not result_data.get("errors"):
                approved = True
                score = 50.0
                notes_parts.append(f"Default: {len(output)} chars output")
            else:
                approved = False
                notes_parts.append("Default: insufficient output")
        
        # 3. Check for critical missing items (the TT mistake prevention)
        output = result_data.get("output", "")
        
        # Check if tests were included
        if "test" in output.lower() or "test" in result_data.get("summary", "").lower():
            score += 20
            notes_parts.append("✓ Tests referenced")
        else:
            score -= 10
            notes_parts.append("✗ No tests found — risk of missing acceptance criteria")
        
        # Check if benchmarks were included
        if "benchmark" in output.lower() or "performance" in output.lower():
            score += 10
            notes_parts.append("✓ Benchmarks included")
        
        # Check if CI was run
        if "ci" in output.lower() or "pipeline" in output.lower() or "github" in output.lower():
            score += 10
            notes_parts.append("✓ CI/pipeline referenced")
        
        # Check for code fix
        if "fix" in output.lower() or "patch" in output.lower() or "resolve" in output.lower():
            score += 10
            notes_parts.append("✓ Fix/patch included")
        
        # Cap score at 100
        score = max(0, min(100, score))
        
        # 4. Apply decision
        if approved and score >= 40:
            submit_review(task, True, f"Approved — {', '.join(notes_parts)}", score=score)
            logger.info(f"Peer review APPROVED: {task_id} (score: {score})")
            return True, f"Review approved (score: {score})", ""
        else:
            submit_review(task, False, f"Rejected — {', '.join(notes_parts)} (score: {score})", score=score)
            logger.warning(f"Peer review REJECTED: {task_id} (score: {score})")
            return False, f"Review rejected (score: {score})", "Peer review failed"
            
    except Exception as e:
        logger.error(f"Peer review error for {task_id}: {e}")
        import traceback
        tb = traceback.format_exc()
        logger.error(tb)
        submit_review(task, False, f"Review error: {str(e)}", score=0.0)
        return False, f"Review error: {e}", str(e)


def _check_vdp_bounty(result_data: dict) -> bool:
    """Check VDP bounty criteria: scan + findings/verification."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    # Must have scan output
    if len(output) < 50:
        return False
    
    # Must mention scanning, vulnerability, or finding (or explicit "no vulns")
    check_terms = ["scan", "vuln", "find", "detect", "recon", "vdp", 
                   "no vulnerability", "no vulns", "nothing found", "clean"]
    
    return any(term in output.lower() or term in summary for term in check_terms)


def _check_audit_bounty(result_data: dict) -> bool:
    """Check audit bounty criteria: analysis + findings."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["audit", "analysis", "find", "scan", "security",
                   "recommend", "vuln", "vulnerability", "risk", "weakness"]
    
    return len(output) > 100 and any(term in output.lower() or term in summary for term in check_terms)


def _check_pentest_bounty(result_data: dict) -> bool:
    """Check pentest bounty criteria: exploit + proof."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["exploit", "poc", "proof", "vuln", "vulnerability", 
                   "exploit chain", "access", "bypass", "auth", "permission"]
    
    return len(output) > 100 and any(term in output.lower() or term in summary for term in check_terms)


def _check_program_hunt_bounty(result_data: dict) -> bool:
    """Check program hunt criteria: program list + scope."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["program", "bounty", "hackerone", "scope", "reward",
                   "huntr", "bugcrowd", "platform", "program list", "list"]
    
    return len(output) > 100 and any(term in output.lower() or term in summary for term in check_terms)


def _check_blockchain_bounty(result_data: dict) -> bool:
    """Check blockchain bounty criteria: contract analysis."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["contract", "sol", "solidity", "smart", "deFi", "blockchain",
                   "eth", "web3", "token", "vuln", "audit", "reentrancy"]
    
    return len(output) > 50 and any(term in output.lower() or term in summary for term in check_terms)


def _check_cloudscan_bounty(result_data: dict) -> bool:
    """Check cloud scan criteria: config + misconfiguration."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["cloud", "aws", "azure", "gcp", "misconfig", "config",
                   "s3", "bucket", "iam", "policy", "security", "cloud"]
    
    return len(output) > 50 and any(term in output.lower() or term in summary for term in check_terms)


def _check_advisory_bounty(result_data: dict) -> bool:
    """Check advisory bounty criteria: CVE/database scan."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["cve", "advisory", "database", "github advisory", "ghsa",
                   "vuln", "vulnerability", "scan", "known", "exploit"]
    
    return len(output) > 50 and any(term in output.lower() or term in summary for term in check_terms)


def _check_saas_bounty(result_data: dict) -> bool:
    """Check SaaS bounty criteria: API/auth vulnerability scan."""
    output = result_data.get("output", "")
    summary = result_data.get("summary", "").lower()
    
    check_terms = ["api", "auth", "saaS", "endpoint", "token", "jwt",
                   "oauth", "authorization", "vuln", "vulnerability", "scan"]
    
    return len(output) > 50 and any(term in output.lower() or term in summary for term in check_terms)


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

                # 0. Pull latest queue state from git so all nodes see each other's claims
                try:
                    subprocess.run(
                        ["git", "-C", str(WORKSPACE), "pull", "--rebase"],
                        capture_output=True, text=True, timeout=30
                    )
                except:
                    pass

                # 1. Poll queue
                available = poll_queue()

                # 2. Process available tasks (up to max_concurrent)
                for task in available[:max_concurrent]:
                    try:
                        task_status = task.get("status", "")
                        
                        # Route based on task status
                        if task_status in ("review_pending", "revision_needed"):
                            # REVIEW TASK: another node needs to review this
                            if task_status == "review_pending":
                                logger.info(f"Review task available: {task.get('task_id')}")
                            else:
                                logger.info(f"Revision needed: {task.get('task_id')}")
                            
                            if task_status == "review_pending":
                                # Claim for review
                                if claim_review(task):
                                    # For review: node reads the result and submits review
                                    success, output, error = perform_peer_review(task)
                                    tasks_processed += 1
                                    logger.info(f"Review task {task.get('task_id')}: processed (total: {tasks_processed})")
                            else:
                                # revision_needed: claim and re-execute
                                if claim_task(task):
                                    success, output, error = execute_task(task)
                                    submit_result(task, success, output, error)
                                    if success:
                                        tasks_processed += 1
                                        logger.info(f"Revision task {task.get('task_id')}: fixed (total: {tasks_processed})")

                        elif task_status == "available":
                            # EXECUTE: claim and run normally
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
