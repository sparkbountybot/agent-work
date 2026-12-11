# TASK-002: Run Smartsheet VDP Scanner

---
id: TASK-002
status: pending
priority: medium
---

## What to do

1. Run the scanner on your PC:
   ```
   cd /sandbox/agent-work/scripts
   ./smartsheet_scanner.ps1
   ```

2. Save the full output to: `results/TASK-002_result.json`

3. Check for any `[VULN]` lines in the output

## Files to use

From deliverables/: scripts/smartsheet_scanner.ps1

## Expected result

The scanner checks these domains:
- www.smartsheet.com
- app.smartsheet.com
- community.smartsheet.com
- help.smartsheet.com
- status.smartsheet.com
- api.smartsheet.com
- portal.smartsheet.com
- login.smartsheet.com
- accounts.smartsheet.com

It looks for:
- Exposed .git/config files
- Exposed .env files
- Open redirects
- Server header info leaks
