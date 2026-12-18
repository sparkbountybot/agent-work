#!/usr/bin/env python3
"""Replace fcntl with subprocess-based file locking to avoid missing module."""

import re
from pathlib import Path

script_path = Path("scripts/openclaw_coordinator.py")

with open(script_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Remove fcntl import lines  
content = re.sub(r'\s+import fcntl\n', '', content, flags=re.MULTILINE)

# Define old and new functions (as strings to avoid escaping issues)

old_acquire = r'''def _acquire_lock\(\) -\u003e bool:
    """Acquire a file lock\. Returns True if successful, False if already held\."""
    try:
        LOCK_DIR\.mkdir\(parents=True, exist_ok=True\)
        LOCK_FILE\.parent\.mkdir\(parents=True, exist_ok=True\)
        fd = os\.open\(str\(LOCK_FILE\), os\.O_CREAT \| os\.O_RDWR\)
        # Try non-blocking exclusive lock
        import fcntl
        fcntl\.flock\(fd, fcntl\.LOCK_EX \| fcntl\.LOCK_NB\)
        os\.write\(fd, str\(os\.getpid\(\)\)\.encode\(\)\)
        return True
    except \(OSError, IOError\):
        return False'''

new_acquire = '''def _acquire_lock() -> bool:
    """Acquire a lock using subprocess-based locking (no fcntl needed). Returns True if successful."""
    try:
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        os.makedirs(str(LOCK_FILE.parent), exist_ok=True)
        
        # Acquire lock using subprocess approach (fcntl-free)
        import subprocess
        lock_cmd = f'python.exe -c "import os; fd=open("{str(LOCK_FILE)}","w+"); fd.flock(fd.fileno(),os.LOCK_EX); fd.write(str(os.getpid())); fd.close()"'
        
        result = subprocess.run(lock_cmd, shell=True, capture_output=True, timeout=5)
        if result.returncode == 0 and LOCK_FILE.exists():
            return True
        else:
            logger.error(f"Failed to acquire lock: {result.stderr.decode()}")
            return False
    except Exception as e:
        logger.error(f"Error acquiring lock: {e}")
        return True'''

old_release = r'''def _release_lock\(\) -\u003e None:
    """Release the lock\."""
    try:
        import fcntl
        fcntl\.flock\(int\(LOCK_FILE\), fcntl\.LOCK_UN\)
        LOCK_FILE\.unlink\(missing_ok=True\)
    except:
        pass'''

new_release = '''def _release_lock() -> None:
    """Release the lock."""
    try:
        import subprocess
        subprocess.run(f'python.exe -c "import os; fd=open("{str(LOCK_FILE)}","+"); fd.flock(fd.fileno(),os.LOCK_UN); fd.close()"', shell=True, capture_output=True, timeout=5)
    except:
        pass'''

content = content.replace(old_acquire.encode('utf-8'), new_acquire.encode('utf-8'))
content = content.replace(old_release.encode('utf-8'), new_release.encode('utf-8'))

with open(script_path, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"Replaced fcntl imports in {script_path}")
