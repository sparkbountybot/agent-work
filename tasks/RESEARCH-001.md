# IBM VDP Research Task

---
id: RESEARCH-001
status: pending
priority: high
---

## What to do

Research IBM's VDP scope and find subdomains/domains we can scan for vulnerabilities.

## Steps

1. Research IBM's VDP on HackerOne: https://hackerone.com/ibm_vdp
2. Find their in-scope domains (usually *.ibm.com, *.ibmcorp.com)
3. Research known vulnerable endpoints on IBM infrastructure
4. Identify which subdomains are most likely to have information disclosure bugs
5. Save findings to: results/RESEARCH-001_result.json

## Expected Output

```json
{
  "task_id": "RESEARCH-001",
  "status": "completed",
  "summary": "IBM VDP scope mapped",
  "domains": ["ibm.com", "ibmcorp.com", "watson.com", "..."],
  "known_endpoints": ["/login", "/api/...", "..."],
  "recommended_targets": ["subdomain1.ibm.com", "..."],
  "notes": "IBM accepts low-severity bugs, beginner friendly"
}
```
