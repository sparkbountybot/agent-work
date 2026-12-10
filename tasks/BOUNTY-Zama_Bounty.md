# BOUNTY: Zama Protocol ($250K max payout)

## Summary
- **Platform:** Immunefi
- **Live since:** Dec 8, 2026 (NEW — lowest competition phase)
- **Reward:** Up to $250,000 (Critical), $25,000-$250,000 for High, $2,000 for Medium, $1,000 for Low
- **Scope:** FHEVM host contracts, confidential token wrappers, registry (~3,000 nSLOC)
- **Difficulty:** Hard — Novel FHE attack surface, but small codebase
- **Repo:** github.com/zama-ai/zama-protocol
- **KYC:** Required

## Contracts in scope
1. ACL — FHE access control (persistent, transient, delegated, public decryption permissions)
2. KMSVerifier — verifies KMS threshold signatures on decryption results
3. InputVerifier — verifies coprocessor signatures on encrypted user inputs
4. FHEVMExecutor — orchestrates FHE computation execution and result recording
5. KMSGeneration — key generation and CRS management
6. HCULimit — enforces HCU (Hardware Compute Unit) limits
7. ProtocolConfig — protocol-wide configuration parameters
8. ConfidentialTokenWrappersRegistry — registry of valid confidential tokens
9. ConfidentialWrapper (v3.0.0, v3.1.0, hookless v3.1.0) — confidential token wrappers

## Top attack vectors to pursue

### 1. ACL permission bypass (Critical - $250K)
Granting unauthorized access to encrypted handles. Exhaustively test all four permission types (persistent, transient, delegated, public) for cross-transaction leakage, reentrancy, and permission inheritance bugs. This is the #1 target.

### 2. KMSVerifier signature bypass (Critical - $250K)
Forged or tampered decryption results accepted with fewer valid signatures than the KMS threshold. Audit verifyDecryptionEIP712KMSSignatures for signature malleability, proof format validation, and replay issues.

### 3. InputVerifier bypass (Critical - $250K)
Forged encrypted inputs accepted by verifyInput without valid coprocessor signer threshold. Verify that misattributed inputs are rejected.

### 4. Proxy takeover (Critical - $250K)
Unauthorized upgrade, re-initialization, or takeover of a proxy or ACL ownership.

### 5. Protocol bricking (Critical - $50K)
Permanently bricking the protocol so no decryption, input verification, or key rotation can succeed again.

### 6. Transient permission leak (High - $25K)
Transient permissions leaking across transactions or callers.

### 7. HCU limit bypass (High - $25K)
Bypassing HCU per-transaction, per-call-depth, or per-block limits to enable DoS or compute abuse.

## Recommended approach
1. Clone repo and read all contracts (small codebase, novel attack surface)
2. Start with ACL — exhaustively test all four permission types for cross-transaction leakage
3. Audit KMSVerifier and InputVerifier threshold signature verification logic
4. Test KMSGeneration authorization on every state-changing call
5. Check FHEVMExecutor result validation and execution pipeline
6. Test proxy upgrade guards and initializer protection
7. Trace full lifecycle of confidential token operation through ACL, wrappers, registry

## Why pursue Zama
- **Highest payout:** $250K for a single critical find
- **Low competition:** Just launched Dec 8 — few researchers have audited it yet
- **Novel attack surface:** FHE computation, threshold KMS, encrypted handles — different from standard DeFi, fewer experienced auditors
- **Live bounty (not competition):** Single critical find pays the full amount, no split

## Submission
- Platform: Immunefi (bounty page)
- PoC required
- KYC required
- Rewards paid in cUSDC on Ethereum
- Arbitration enabled
