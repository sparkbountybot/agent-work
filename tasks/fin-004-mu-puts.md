# MU (Micron) Cash-Secured Put Scan

**Task ID:** fin-004-mu-puts
**Type:** python
**Priority:** medium
**Assignee:** openclaw-node

## Description
Scan MU for cash-secured put opportunities. DRAM maker with high beta (1.5-2.0) — good for premium collection when you want to accumulate shares at a discount.

## Command
```bash
python3 /sandbox/agent-work/scripts/options_executor.py scan -s MU -d put --min-premium 0.30
```

## Verification
Check results in `/sandbox/agent-work/results/fin-004-mu-puts_result.json`
