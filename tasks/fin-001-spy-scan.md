# SPY Covered Call Scan

**Task ID:** fin-001-spy-scan
**Type:** python
**Priority:** medium
**Assignee:** openclaw-node

## Description
Scan SPY for covered call opportunities with 2-5% OTM, 5-15 DTE. Look for monthly or quarterly expirations with premiums > $0.50.

## Command
```bash
python3 /sandbox/agent-work/scripts/options_executor.py scan -s SPY -d call --min-premium 0.50
```

## Verification
Check results in `/sandbox/agent-work/results/fin-001-spy-scan_result.json`
