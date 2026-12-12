# TASK-003: Run XP Inc VDP Scanner

---
id: TASK-003
status: pending
priority: medium
---

## What to do

1. Run the scanner on your PC:
   ```
   cd /sandbox/agent-work/scripts
   ./xp_inc_scanner.ps1
   ```

2. Save the full output to: `results/TASK-003_result.json`

3. Check for any `[VULN]` lines in the output

## Files to use

From deliverables/: scripts/xp_inc_scanner.ps1

## Expected result

The scanner checks these domains:
- xp.com.br
- www.xp.com.br
- app.xp.com.br
- api.xp.com.br
- open.xp.com.br
- developer.xp.com.br
- status.xp.com.br
- blog.xp.com.br

It looks for:
- Exposed .git/config files
- Exposed .env files
- Open redirects
- Server header info leaks

## Example result.json

```json
{
  "task_id": "TASK-003",
  "status": "completed",
  "summary": "Scanner checked 8 XP Inc domains. Found 0 vulnerabilities.",
  "output": "[INFO] Server header: nginx/1.18.0\n[INFO] Server header: cloudflare",
  "errors": [],
  "next_steps": []
}
```
