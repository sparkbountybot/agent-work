# MU (Micron) Volatility Scan

**Task ID:** fin-003-mu-scan
**Type:** python
**Priority:** medium
**Assignee:** openclaw-node

## Description
Scan MU for covered calls and cash-secured puts. High DRAM cycle volatility makes MU ideal for premium selling. Look for 2-5% OTM strikes, 7-30 DTE.

## Command
```bash
python3 /sandbox/agent-work/scripts/options_executor.py scan -s MU -d call --min-premium 0.50
```

## Verification
Check results in `/sandbox/agent-work/results/fin-003-mu-scan_result.json`
