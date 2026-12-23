# QAQ Cash-Secured Put Scan

**Task ID:** fin-002-gaq-scan
**Type:** python
**Priority:** medium
**Assignee:** openclaw-node

## Description
Scan QAQ for cash-secured put opportunities - high volatility tech ETF. Look for strikes 3-5% OTM, 15-30 DTE.

## Command
```bash
python3 /sandbox/agent-work/scripts/options_executor.py scan -s QAQ -d put --min-premium 0.30
```

## Verification
Check results in `/sandbox/agent-work/results/fin-002-gaq-scan_result.json`
