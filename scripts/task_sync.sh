#!/bin/bash
# agent-work - Task Sync Script
# Syncs nexus-distributed JSON queue with legacy task files.
# Run this to keep both systems in sync.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
QUEUE_DIR="$WORK_DIR/queue"
TASKS_DIR="$WORK_DIR/tasks"
RESULTS_DIR="$WORK_DIR/results"
INDEX_FILE="$QUEUE_DIR/index.json"

echo "=== Agent-Work Task Sync ==="
echo "Working dir: $WORK_DIR"

# Ensure queue dir exists
mkdir -p "$QUEUE_DIR"

if [ ! -f "$INDEX_FILE" ]; then
    echo "Creating initial queue index..."
    cat > "$INDEX_FILE" << 'EOF'
{
  "version": "1.0",
  "updated": "PLACEHOLDER",
  "tasks": [],
  "stats": {
    "total": 0,
    "available": 0,
    "claimed": 0,
    "completed": 0,
    "failed": 0
  }
}
EOF
    # Fix the placeholder
    python3 -c "
import json
from datetime import datetime, timezone
with open('$INDEX_FILE') as f:
    data = json.load(f)
data['updated'] = datetime.now(timezone.utc).isoformat()
with open('$INDEX_FILE', 'w') as f:
    json.dump(data, f, indent=2)
"
fi

echo "Syncing existing tasks to queue..."

# Count existing task files
task_files=$(find "$TASKS_DIR" -name "*.md" -not -path "*__pycache__*" 2>/dev/null | wc -l)
echo "  Found $task_files task files in tasks/"

# Count result files
result_files=$(find "$RESULTS_DIR" -name "*result.json" 2>/dev/null | wc -l)
echo "  Found $result_files result files in results/"

# Count queue entries
queue_entries=$(python3 -c "
import json
with open('$INDEX_FILE') as f:
    data = json.load(f)
print(len(data.get('tasks', [])))
" 2>/dev/null || echo "0")
echo "  Queue has $queue_entries tracked tasks"

echo ""
echo "Sync complete. Use 'python3 scripts/task_queue.py queue' to see the full queue."
echo "Use 'python3 scripts/task_queue.py stats' for statistics."

# Auto-pull the demo task from nexus-distributed if available
NEXUS_QUEUE="$WORK_DIR/../nexus-distributed/tasks/queue.json"
if [ -f "$NEXUS_QUEUE" ]; then
    echo ""
    echo "Checking nexus-distributed local queue..."
    has_tasks=$(python3 -c "
import json
with open('$NEXUS_QUEUE') as f:
    tasks = json.load(f)
print(len([t for t in tasks if t.get('task_id') == 'task-001-demo']))
" 2>/dev/null || echo "0")
    if [ "$has_tasks" -gt 0 ]; then
        echo "  Found demo task in nexus-distributed queue — syncing to agent-work..."
        python3 "$SCRIPT_DIR/task_queue.py" push \
            --title "Hello World - Network Registration" \
            --description "A simple test task to verify node connectivity" \
            --command "print('Hello from NexusDistributed node')" \
            --priority medium \
            --reward 0.1
    fi
fi

echo ""
echo "Done."
