#!/bin/bash
# OpenClaw Coordinator - Launcher Script
# Start the OpenClaw task coordinator with proper environment setup.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WORK_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=== OpenClaw Task Coordinator ==="
echo "Working dir: $WORK_DIR"
echo "Config: $SCRIPT_DIR/config/openclaw.yaml"

# Ensure required directories
mkdir -p "$WORK_DIR/queue"
mkdir -p "$WORK_DIR/results"
mkdir -p "$WORK_DIR/logs"
mkdir -p "$WORK_DIR/.openclaw"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: python3 not found"
    exit 1
fi

echo "Python: $(python3 --version 2>&1)"

# Check PyYAML (optional)
if python3 -c "import yaml" 2>/dev/null; then
    echo "PyYAML: installed"
else
    echo "PyYAML: not installed (using defaults)"
fi

# Check queue index
if [ -f "$WORK_DIR/queue/index.json" ]; then
    echo "Queue index: exists"
    python3 -c "import json; d=json.load(open('$WORK_DIR/queue/index.json')); print(f'  Tasks: {d[\"stats\"][\"total\"]} (available: {d[\"stats\"][\"available\"]})')"
else
    echo "Queue index: creating..."
    python3 -c "import json; json.dump({'version':'1.0','updated':'$(date -u +%Y-%m-%dT%H:%M:%SZ)','tasks':[],'stats':{'total':0,'available':0,'claimed':0,'completed':0,'failed':0}}, open('$WORK_DIR/queue/index.json','w'), indent=2)"
fi

echo ""
echo "Starting coordinator..."
echo "Press Ctrl+C to stop"
echo ""

cd "$WORK_DIR"
python3 scripts/openclaw_coordinator.py "$@"
