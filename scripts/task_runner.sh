#!/bin/bash
set -e

# Determine working directory
WORK_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$WORK_DIR"

TASK_DIR="$WORK_DIR/tasks"
IPRO_DIR="$WORK_DIR/in-progress"
RESULTS_DIR="$WORK_DIR/results"

TASK_ID="$1"

if [ -z "$TASK_ID" ]; then
    echo "Available tasks:"
    ls -1 "$TASK_DIR"/*.md 2>/dev/null | while read f; do basename "$f"; done || echo "  (none)"
    exit 1
fi

# Find task file
TASK_FILE=""
for f in "$TASK_DIR"/*; do
    if [[ "$f" == *"${TASK_ID}_"* ]] && [[ "$f" == *.md ]]; then
        TASK_FILE="$f"
        break
    fi
done

if [ -z "$TASK_FILE" ] || [ ! -f "$TASK_FILE" ]; then
    echo "Error: Task $TASK_ID not found"
    exit 1
fi

# Move task to in-progress
mv "$TASK_FILE" "$IPRO_DIR/"
echo "✓ Claimed $TASK_ID"

# Print task
echo ""
echo "=== $TASK_ID ==="
cat "$IPRO_DIR/$(basename "$TASK_FILE")"

echo ""
echo "=== Next steps ==="
echo "Clone tt-metal (for TT-002):"
echo "  git clone https://github.com/tenstorrent/tt-metal.git"
echo ""
echo "After working, commit and push:"
echo "  cd $WORK_DIR"
echo "  git add -A"
echo "  git commit -m "$TASK_ID: working on it""
echo "  git push origin main"
echo "  git push origin main --tags"

# Open file in VSCode if available
if command -v code >/dev/null 2>&1; then
    code "$IPRO_DIR/$(basename "$TASK_FILE")" 2>/dev/null || true
fi
