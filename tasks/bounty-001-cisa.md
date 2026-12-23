# CISA Known Exploited Vulnerabilities Scan

**Task ID:** bounty-001-cisa
**Type:** python
**Priority:** critical
**Assignee:** openclaw-node

## Description
Scan CISA Known Exploited Vulnerabilities catalog. Report on CVEs relevant to NexusShield services.

## Command
```bash
python3 /sandbox/agent-work/scripts/bounty_executor.py scan --source cisa --known-exploited --depth medium
```

## Verification
Check results in /sandbox/agent-work/results/
