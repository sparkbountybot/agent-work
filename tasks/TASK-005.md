# TASK-005: Run Multi-VDP Scanner (Zebra, Bose, DailyPay, Mueller)

---
id: TASK-005
status: pending
priority: high
---

## What to do

1. Run the scanner on your PC:
   ```
   cd /sandbox/agent-work/scripts
   ./multi_vdp_scanner.ps1
   ```

2. Save the full output to: `results/TASK-005_result.json`

3. Check for any `[VULN]` lines in the output

## Files to use

From deliverables/: scripts/multi_vdp_scanner.ps1

## Targets (All Signal 0.0)

### Zebra VDP — 95% efficiency, 1h response
- zebra.com, www.zebra.com, proflect.com (profitect), spscommerce.com

### Bose VDP — 90% efficiency, 2h response
- bose.com, www.bose.com, support.bose.com, musiccenter.bose.com, community.bose.com, mybose.com

### DailyPay VDP — 100% efficiency, 7h triage
- dailypay.com, www.dailypay.com, app.dailypay.com, api.dailypay.com, help.dailypay.com

### Mueller Water Products VDP — 100% efficiency, 1h response
- muellerwaterproducts.com, www.muellerwaterproducts.com, mwp.muellerwaterproducts.com

## Scanner checks

- Server headers (Information Disclosure)
- Exposed .git/config files
- Exposed .env files
- Open Redirects
- robots.txt misconfiguration

## Expected result

Scanner checks 17+ domains across 4 Signal 0.0 VDPs. Saves findings to results/
