# NexusShield: HackerOne Startup Bounty Hunt

## Objective
Generate **$3,000+** to fund the VT (Little Rock Pond) and NC (Craggy Gardens) treasure hunt trips.

## Phase 1: Quick Wins (Week 1-2)
*Goal: 3-5 Bugs = $300-$1,500*

### 1. Basecamp / HEY (Primary Target)
- **Platform:** HackerOne
- **Reward:** $100 - $10,000
- **Why:** Small scope, fast triage, low competition.
- **Focus:** IDOR (Insecure Direct Object References), XSS, Access Control Bypasses.
- **Strategy:** Create 2 test accounts. Swap IDs/tokens between them. Check for data leakage.
- **Status:** **READY TO START**

## Phase 2: Expertise Plays (Week 3-4)
*Goal: 1-2 Bugs = $1,000 - $10,000*

### 2. Okta (Identity/Access Control)
- **Platform:** HackerOne
- **Reward:** Up to $1M (Realistically $1k-$25k for solo)
- **Why:** Deeply familiar with auth, MFA, OAuth. High-value targets.
- **Focus:** Session hijacking, MFA bypass, OAuth misconfigurations, Token manipulation.
- **Status:** Planning / Recon

## Phase 3: High Value Targets (Month 2+)
*Goal: 1 Big Bug = $10,000 - $50,000*

### 3. Shopify
- **Platform:** HackerOne
- **Reward:** Up to $200k (Realistically $500-$10k)
- **Why:** Massive attack surface, clear scope.
- **Focus:** Business logic, pricing manipulation, webhook abuse.
- **Status:** Planning

### 4. Vercel Sandbox
- **Platform:** HackerOne
- **Reward:** Up to $50,000
- **Why:** New program (Aug 2026), low competition.
- **Focus:** Container escapes, network isolation, privilege escalation.
- **Status:** Planning

## Execution Rules
1. **Scope First:** Never test out-of-scope assets.
2. **Proof of Concept:** Stop at PoC. Do not download or keep data.
3. **No DoS:** Do not disrupt service.
4. **Safe Harbor:** Use only test accounts. No social engineering.

## Tracking
- Status is logged in `/sandbox/agent-work/scripts/bounty_tracker.csv`
- OpenClaw checks the repo every 5 minutes. If scope changes or bounty caps increase, update this file.
