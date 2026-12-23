# NexusShield Website Pentest

**Task ID:** bounty-003-nexuswebsite
**Type:** python
**Priority:** high
**Assignee:** openclaw-node

## Description
Pentest the NexusShield website. Check for XSS, SQL injection, auth bypass, and information disclosure.

## Command
```bash
python3 /sandbox/agent-work/scripts/bounty_executor.py scan --source hackerone --org nexusshield --depth full
```

## Verification
Check results in /sandbox/agent-work/results/
