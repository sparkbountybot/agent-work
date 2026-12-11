# TASK-001: Run ABN AMRO VDP Scanner

---
id: TASK-001
status: pending
priority: high
---

## What to do

1. Run the scanner on your PC:
   ```
   cd /sandbox/agent-work/scripts
   ./abn_amro_scanner.ps1
   ```

2. Save the full output to: `results/TASK-001_result.json`

3. Check for any `[VULN]` lines in the output

## Files to use

From deliverables/: scripts/abn_amro_scanner.ps1

## Expected result

The scanner checks these domains:
- www.abnamro.nl
- mijn.abnamro.nl
- ib.abnamro.nl
- secure.abnamro.nl
- login.abnamro.nl
- api.abnamro.nl
- www.abnamro.com
- app.abnamro.nl
- portal.abnamro.nl

It looks for:
- Exposed .git/config files
- Exposed .env files
- Open redirects
- Server header info leaks

## Example result.json

```json
{
  "task_id": "TASK-001",
  "status": "completed",
  "summary": "Scanner checked 9 ABN AMRO domains. Found 2 vulnerabilities.",
  "output": "[VULN] Exposed .git/config found on www.abnamro.nl\n[INFO] Server header: Microsoft-IIS/10.0",
  "errors": [],
  "next_steps": ["Draft report for .git/config leak"]
}
```
