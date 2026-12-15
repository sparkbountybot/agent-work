# OpenClaw Task: Run VDP Scanner (ABN AMRO)
# Auto-execute: Check if scanner has results, if not, run it and save results

TASK_ID: vdp-scan-abn-amro-20261210
STATUS: pending
PRIORITY: high
TARGET: ABN AMRO VDP (hackerone.com/abn_amro_vdp)
SCRIPT: scripts/abn_amro_scanner.ps1

EXECUTION:
1. Check if /sandbox/agent-work/results/abn_amro_scan.txt exists with data
2. If not: Run ./scripts/abn_amro_scanner.ps1
3. Save output to results/abn_amro_scan.txt
4. Check for [VULN] findings
5. If VULN found: Draft report, move to in-progress/
6. If no VULN: Log result, retry in next cycle

NOTES:
- This runs on the user's PC (not sandbox) where DNS works
- Scanner checks for: .git leaks, .env leaks, open redirects, info disclosure
- Results saved to results/ folder
- Do NOT ask user for confirmation — just execute and report
