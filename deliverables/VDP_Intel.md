# HackerOne VDP Intel — Best Targets for Signal Building

**Date:** December 10, 2026
**Source:** HackerOne 9th Annual Hacker-Powered Security Report 2025/2026

---

## HackerOne Platform Changes (October 2026)

- **Signal 1.0 is now the default** for many programs (was previously ~50%)
- **3 trial reports TOTAL** across all programs where you don't meet signal requirement
- **90-day pause** when all 3 trial reports are used
- **VDPs are unaffected by ID verification** — only Bug Bounty Programs need it
- **Resolution on ANY program refills trial reports** to 3 immediately

## Our Strategy

1. Target only Signal 0.0 VDPs (safe to submit, won't burn trial reports)
2. Focus on bug types with high acceptance rates and low competition
3. Get 3 confirmed reports → Signal 1.0 → unlock paid programs
4. After Signal 1.0, target Bug Bounty Programs (Basecamp, Okta, Shopify)

## Best Bug Types for Beginners (Based on 2025 Data)

| Bug Type | 2025 Reports | Trend | Difficulty | Why |
|----------|-------------|-------|------------|-----|
| **Misconfiguration** | 6,105 | ▲ 29% YoY | Easy | Server headers, exposed files, CSP issues — we can automate finding these |
| **Information Disclosure** | 7,900 | ▼ 2% YoY | Easy | Server versions, stack traces — very common, high acceptance |
| **Open Redirect** | 1,600 | ~stable | Easy | OAuth redirect_uri, login parameters — easy to prove, fast triage |
| **Improper Access Control** | 8,800 | ▲ 18% YoY | Medium | More complex, but rising trend |
| **IDOR** | 6,000 | ▲ 29% YoY | Medium | Rising, but harder to find automatically |
| **SSRF** | 822 | ~stable | Medium-Hard | Harder to find, but high impact |

## What's Getting Saturated (Lower Acceptance)

| Bug Type | 2025 Reports | Trend | Why Avoid |
|----------|-------------|-------|-----------|
| **SQL Injection** | 1,213 | ▼ 23% YoY | AI bots finding these everywhere, less novelty |
| **XSS** | 13,197 | ▼ 10% YoY | Very saturated, high competition, many duplicate reports |
| **Improper Authorization** | 1,168 | ▼ 43% YoY | Reclassified as "Improper Access Control" — old reports being archived |

## Best VDP Targets (Signal 0.0, Ranked)

### Tier 1 — Highest Priority (New Programs, 100% Efficiency)
| Program | Efficiency | Launched | Why Best |
|---------|-----------|----------|----------|
| **Mueller Water Products** | 100% | Nov 2025 | Newest, highest efficiency, very few researchers |
| **DailyPay** | 100% | Jan 2026 | Payroll platform — lots of sensitive endpoints to scan |
| **Taxwell** | ? | Dec 2026 | Brand new, tax software — likely weak security posture |

### Tier 2 — High Priority (90%+ Efficiency)
| Program | Efficiency | Launched | Notes |
|---------|-----------|----------|-------|
| **Bose** | 96% | Feb 2026 | Audio products, IoT devices, web apps |
| **Zebra** | 95% | May 2021 | Enterprise hardware, supply chain, multiple subdomains |

### Tier 3 — Medium Priority (Large Scope, Good Efficiency)
| Program | Notes |
|---------|-------|
| **IBM** | 1,210 reports/90d, broad scope, quantum interest |
| **Recreation.gov** | Federal agency, .gov domains, government infrastructure |
| **FanDuel** | Sports betting, financial data, high-value targets |
| **Tucows** | Domain registrar, infrastructure focus |
| **TransUnion** | Credit bureau, sensitive data, high-value |
| **Flexport** | Logistics, 90%+ efficiency, growing program |

## What to Look For (Automated Scanning Targets)

### 1. Misconfiguration (Easiest, Rising Trend)
- Server version headers (nginx/apache/IIS version disclosure)
- Exposed .git, .svn, .env files
- robots.txt returning HTML/Word docs
- Missing security headers (HSTS, CSP, X-Frame-Options)
- CORS misconfigurations

### 2. Information Disclosure (Classic, Reliable)
- Stack traces in error pages
- Internal IP addresses in responses
- Server software version numbers
- Debug endpoints left active
- API endpoints exposing user data without auth

### 3. Open Redirects (Proven, Fast Triage)
- OAuth redirect_uri parameter (IBM Security Verify Access CVE-2024-35133)
- Login/logout redirect parameters
- Callback URL parameters
- Deep links and navigation URLs

## Automated Scanner Strategy

Each scanner should check:
1. Server headers (Information Disclosure)
2. Exposed .git/config (Misconfiguration)
3. Exposed .env (Misconfiguration)
4. Open Redirects via common parameters (redirect, next, url, callback, redirect_uri, return, go, dest)
5. robots.txt content type check (Misconfiguration)
6. security.txt presence (Good practice indicator)

## Program Priorities

1. **Mueller Water** → Scanner first (newest, 100% efficiency)
2. **DailyPay** → Scanner second (payroll platform, lots of endpoints)
3. **Taxwell** → Scanner third (brand new, tax software likely weak)
4. **IBM** → Scanner fourth (quantum interest, broad scope)
5. **Bose** → Scanner fifth (consumer electronics, IoT)
6. **Zebra** → Scanner sixth (enterprise, many subdomains)

## Trial Report Safety

- Only submit to Signal 0.0 VDPs until we have 3 confirmed reports
- If Signal 0.0 VDPs keep rejecting our reports, we may need to use trial reports on Signal 1.0 VDPs
- Each confirmed report refills our 3 trial reports immediately
- Best case: 3 confirmed from Signal 0.0 VDPs → Signal 1.0 → unlock ALL programs
- Worst case: Use trial reports on best Signal 1.0 programs → get confirmed → Signal 1.0

## Key Takeaway

Misconfiguration and Information Disclosure are our best bets for Signal 1.0.
They're easy to find automatically, get confirmed quickly, and are rising trends.
Open Redirects are a close third — especially on IBM where we have known CVEs as patterns.
