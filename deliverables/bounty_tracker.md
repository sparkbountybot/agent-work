# HackerOne VDP Bounty Tracker

**Started:** December 10, 2026  
**Goal:** Reach Signal 1.0 (3 confirmed reports) to unlock paid programs

---

## Current Signal Score

| Field | Value |
|-------|-------|
| Current Signal | 0.0 (new account) |
| Required for Paid Programs | 1.0 |
| Confirmed Reports | 0/3 needed |
| Trial Reports Used | 0 |
| Last Checked | 2026-12-10 |

## ⚠️ CRITICAL: HackerOne Changes (October 2026)

HackerOne updated their rules in Oct 2026. Important changes:

- **Signal Requirement 1.0 is now the default** for many programs (including Smartsheet)
- **Trial reports: 3 total, shared across ALL programs** — every failed submission burns one
- **Once you use all 3 trial reports, you're paused for 90 days** from those programs
- **VDPs with Signal 0.0 are our only safe targets** — they won't burn trial reports
- **ID verification required for Bug Bounty Programs only** — VDPs still open without it

## Priority Strategy

**Phase 1:** Find Signal 0.0 VDPs and submit 3 confirmed reports  
**Phase 2:** Unlock Signal 1.0 requirement → access paid programs  
**Phase 3:** Target Bug Bounty Programs (Basecamp, Okta, Shopify)

---

## Target VDP Programs (Signal 0.0 — Safe to Submit)

### Priority 1 — Best Targets
| Program | URL | Resolution Rate | Notes | Status |
|---------|-----|-----------------|-------|--------|
| **IBM** | https://hackerone.com/ibm | ~85% | 1,210 reports/90d, broad scope *.ibm.com | Not Started |
| **MUFG** | https://hackerone.com/mufg-vdp | 100% | 12h response, 2mo resolution, Gold Standard | Not Started |
| **Alibaba** | https://hackerone.com/alibaba_vdp | 76% | 4h response, wide scope | Not Started |

### Priority 2 — Signal 0.0 Options
| Program | URL | Notes | Status |
|---------|-----|-------|--------|
| DailyPay | https://hackerone.com/dailypay_vdp | Open scope | Not Started |
| Zebra | https://hackerone.com/zebra_vdp | Open scope | Not Started |
| Tines | https://hackerone.com/tines_automation_vdp | Open scope | Not Started |
| Lovable | https://hackerone.com/lovable-vdp | Startup, fast | Not Started |
| HPE | https://hackerone.com/hpe_vdp | Slow resolution (2mo) | Not Started |

### Programs We Should AVOID (Signal 1.0 — Burns Trial Reports)
| Program | Reason |
|---------|--------|
| Smartsheet | Signal 1.0 required — use trial reports |
| Basecamp | Signal 1.0 required — use trial reports |
| Okta | Signal 1.0 required — use trial reports |
| Shopify | Signal 1.0 required — use trial reports |

---

## Bug Types & Success Rates

| Bug Type | Difficulty | Acceptance Rate | Notes |
|----------|------------|-----------------|-------|
| Information Disclosure | Easy | High | Server headers, exposed files |
| Open Redirect | Easy | High | Common in login endpoints, IBM has known CVEs |
| XSS (Reflected) | Medium | Medium | Need to prove execution |
| SSRF | Medium | Medium | More complex, higher payout |
| CSRF | Medium | Medium | Requires specific conditions |
| IDOR | Hard | Low-High | Business logic required |

---

## Scanner Queue

| Task | Target | Status | Completed |
|------|--------|--------|-----------|
| TASK-001 | ABN AMRO | Pending | — |
| TASK-002 | Smartsheet | Pending | — |
| TASK-003 | XP Inc | Pending | — |
| TASK-004 | IBM | Pending | — |

---

## Submission Log

| Date | Program | Bug Type | Status | Signal Impact |
|------|---------|----------|--------|---------------|
| — | — | — | — | — |

---

## Paid Programs (Unlock at Signal 1.0)

| Program | Avg Bounty | Difficulty | Status |
|---------|------------|------------|--------|
| Basecamp | $500-$5000 | Medium | Locked (Signal 1.0) |
| Okta | $1000-$10000 | Hard | Locked (Signal 1.0) |
| Shopify | $500-$25000 | Hard | Locked (Signal 1.0) |
| Figma | $500-$10000 | Medium | Locked (Signal 1.0) |
| Uber | $100-$20000 | Hard | Locked (Signal 1.0) |
| Adobe | $500-$25000 | Hard | Locked (Signal 1.0) |
| Dropbox | $500-$10000 | Medium | Locked (Signal 1.0) |
| Yelp | $500-$5000 | Medium | Locked (Signal 1.0) |

---

## Progress Goals

- [ ] Signal Score: 0.0 → 0.3 (1 confirmed report)
- [ ] Signal Score: 0.3 → 0.6 (2 confirmed reports)
- [ ] Signal Score: 0.6 → 1.0 (3 confirmed reports) ← UNLOCK PAID PROGRAMS
- [ ] First paid submission (Basecamp)
- [ ] First paid bounty earned

---

## Research Notes

### IBM VDP Details
- **Scope**: *.ibm.com, ibmcloud.com, ibmcorp.com, redhat.com (owned by IBM)
- **Signal Requirement**: 0.0 (safe to submit)
- **Max Severity**: Critical (they accept reports up to Critical)
- **Launch**: September 2018
- **Activity**: 1,210 reports in last 90 days (~303/asset)
- **Safe Harbor**: Gold Standard
- **Known CVEs on IBM products**: 
  - CVE-2024-35133 (Open Redirect in Security Verify Access)
  - CVE-2024-6763 (Open Redirect in Jetty)
  - CVE-2024-29041 (Open Redirect in ExpressJS)

### Best Bug Targets
1. Open Redirect on OAuth flow (IBM Security Verify Access)
2. Information Disclosure (server headers, exposed files)
3. CSP misconfiguration (report-only instead of enforced)
4. Exposed .well-known/* files with sensitive data

### Trial Report Strategy
- Only submit to Signal 0.0 VDPs until we have 3 confirmed reports
- Once Signal hits 1.0, we can access ALL programs (including paid ones)
- Each confirmed report refills our 3 trial reports
- If we hit 0 trial reports, we get a 90-day pause
