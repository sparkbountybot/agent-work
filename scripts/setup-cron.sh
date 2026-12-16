#!/bin/bash
# setup-cron.sh — Install daily bounty scanning cron job
# Run this ONCE on a machine that stays on 24/7

set -e

WORKSPACE="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
SCRIPT="$WORKSPACE/scripts/bounty_scanner.py"
LOG="$WORKSPACE/logs/bounty_scan.log"

if [ ! -f "$SCRIPT" ]; then
    echo "[ERROR] bounty_scanner.py not found at $SCRIPT"
    echo "[HELP] Make sure agent-work repo is cloned: git clone https://github.com/sparkbountybot/agent-work.git"
    exit 1
fi

echo "=== Installing Daily Bounty Scanner Cron Job ==="
echo "Workspace: $WORKSPACE"
echo "Script:    $SCRIPT"
echo "Log:       $LOG"

# Add cron job — runs daily at 9am and 9pm
CRON_ENTRY="0 9,21 * * * cd $WORKSPACE && python3 $SCRIPT >> $LOG 2>&1"

# Check if already installed
if crontab -l 2>/dev/null | grep -q "bounty_scanner"; then
    echo "Cron job already exists. Updating..."
    (crontab -l 2>/dev/null | grep -v "bounty_scanner") | crontab -
fi

# Install
(crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -

echo ""
echo "Cron job installed:"
echo "  Runs at 9am and 9pm daily"
echo "  Output saved to: $LOG"
echo ""
echo "Verify with: crontab -l | grep bounty"
echo "Run manually now with: python3 $SCRIPT"
