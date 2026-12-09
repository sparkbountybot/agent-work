#!/bin/bash
# agent-work task runner - for Andy's PC
# Usage: ./task_runner.sh <task_id>

set -e

TASK_DIR="$(pwd)/tasks"
IPRO_DIR="$(pwd)/in-progress"
RESULTS_DIR="$(pwd)/results"

TASK_ID="$1"

if [ -z "$TASK_ID" ]; then
    echo "Available tasks:"
    ls -1 "$TASK_DIR"/*.md 2>/dev/null || echo "  (no tasks)"
    exit 1
fi

TASK_FILE=$(ls "$TASK_DIR/${TASK_ID}_*.md" 2>/dev/null | head -1)

if [ -z "$TASK_FILE" ]; then
    echo "Error: Task $TASK_ID not found"
    exit 1
fi

# Move task to in-progress
mv "$TASK_FILE" "$IPRO_DIR/"
echo "✓ Claimed $TASK_ID"

# Clone tt-metal if needed
TT_METAL_DIR="$HOME/tt-metal"
if [ ! -d "$TT_METAL_DIR/.git" ]; then
    echo "Cloning tt-metal..."
    git clone https://github.com/tenstorrent/tt-metal.git "$TT_METAL_DIR"
fi

# Setup git
git config user.email "andy-pc@sparkbountybot.local" 2>/dev/null || true
git config user.name "andy-pc" 2>/dev/null || true

echo ""
echo "=== $TASK_ID ==="
cat "$IPRO_DIR/$TASK_FILE"

echo ""
echo "=== Working ==="
echo "Modify files in place, then commit:"
echo "  git add -A"
echo "  git commit -m '$TASK_ID: completed'"
echo "  git push origin main"
