# BOUNTY: Polyester Audit Competition ($25K reward pool)

## Summary
- **Platform:** Immunefi
- **Deadline:** Dec 20, 2026 (10 days)
- **Reward:** $25,000 total ($3,750-$25,000 per valid bug)
- **Scope:** Zipper bridge + FundingAccount contracts (~2,236 nSLOC)
- **Difficulty:** Medium — Solidity only, no KYC
- **Repo:** github.com/immunefi-team/audit-comp-polyester

## Contracts in scope
1. ZipperEndpoint — deposit/withdrawal requests, validation, execution
2. ValidationBatchRouter — relay validator-signed votes to endpoint
3. FundingAccount — uAsset ledger: bridge mint, zToken deposit/withdrawal
4. GuardRegistry — guard-signed approvals for allowlist changes
5. DepositBatchRouter — batched deposit submission
6. ZipperFactoryChain/Token/Key — bridge infrastructure
7. ZToken — bridge ERC-20 token
8. RepeatCallGuard — replay protection

## Top attack vectors to pursue

### 1. Double mint / deposit replay (Critical - $25K+)
Identical deposit accepted twice, or deposit both refunded AND minted. Audit ValidationBatchRouter quorum arithmetic and vote deduplication.

### 2. FundingAccount balance/zToken symmetry (Critical - $25K+)
Every balance credit must have a corresponding zToken mint. Every debit must have a burn. Find the edge case where this breaks — a permanent value creation bug.

### 3. GuardRegistry bypass (High - $5K-$25K)
Bypass guard-signed approvals on FundingAccount allowlist changes. Look for signature malleability, replay, or encoding issues.

### 4. Withdrawal double-spend (Critical)
Same withdrawal paid twice, or both paid and refunded. Audit ZipperEndpoint refund logic.

### 5. Chain/address encoding collision (Medium-High)
ZipperFactoryChain encoding bugs allowing address spoofing across bridges.

## Recommended approach
1. Clone repo and read all contracts (small codebase: ~2,236 nSLOC)
2. Focus on ValidationBatchRouter first — vote counting is where bridges get hacked
3. Trace FundingAccount balance/zToken mint-burn symmetry on every code path
4. Test GuardRegistry signature verification for replay and malleability
5. Build PoC for any valid findings

## Submission
- Platform: Immunefi (audit competition page)
- PoC required
- KYC not required
- Responds within 48 hours on weekdays
