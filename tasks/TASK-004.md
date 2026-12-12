# TASK-004: Run IBM VDP Scanner

---
id: TASK-004
status: pending
priority: high
---

## What to do

1. Run the scanner on your PC:
   ```
   cd /sandbox/agent-work/scripts
   ./ibm_scanner.ps1
   ```

2. Save the full output to: `results/TASK-004_result.json`

3. Check for any `[VULN]` lines in the output

## Files to use

From deliverables/: scripts/ibm_scanner.ps1

## Target

IBM VDP - https://hackerone.com/ibm
- Signal Requirement: 0.0 (no trial report risk)
- Scope: *.ibm.com, *.ibmcloud.com, ibmcorp.com, redhat.com (owned)
- No bounty (VDP only) — but "Confirmed" status builds Signal
- 1,210 reports submitted in last 90 days
- Launch date: Sep 2018

## Scanner checks

- Server headers (Information Disclosure)
- Exposed .git/config files
- Exposed .env files
- Open Redirects (especially OAuth redirect_uri — IBM Security Verify Access has CVE-2024-35133)
- robots.txt misconfiguration
- security.txt presence
- CSP misconfiguration (report-only / unsafe-inline)

## Domains scanned

ibm.com, www.ibm.com, developer.ibm.com, cloud.ibm.com, watson.ibm.com,
analytics.ibm.com, data.ibm.com, ibmcloud.com, login.ibm.com,
security.ibm.com, watson.com, redhat.com, ibmcorp.com

## Example result.json

```json
{
  "task_id": "TASK-004",
  "status": "completed",
  "summary": "IBM VDP scan complete. X domains checked, Y vulnerabilities found.",
  "output": "[VULN] Open Redirect found on login.ibm.com?redirect_uri=https://evil.com\n[INFO] Server header: Apache/2.4.41",
  "errors": [],
  "next_steps": ["Draft report for open redirect", "Try next vulnerability class"]
}
```
