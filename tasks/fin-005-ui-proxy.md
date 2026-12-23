# UI (Ubiquiti) Sector Proxy Scan

**Task ID:** fin-005-ui-proxy
**Type:** python
**Priority:** low
**Assignee:** openclaw-node

## Description
UI has no options chain yet. Scan sector proxies (SOXX, SOXL, NETL) for covered calls. UI is wifi 7 networking — strong fundamentals but no options listed.

## Command
```bash
python3 /sandbox/agent-work/scripts/options_executor.py scan -s SOXX -d call --min-premium 0.50
```

## Verification
Check results in `/sandbox/agent-work/results/fin-005-ui-proxy_result.json`
