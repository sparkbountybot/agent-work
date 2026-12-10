# Task: TT-002 — Welford Multicore Optimization ($5,000 Bounty)

---
id: TT-002
type: coding
priority: critical
assignee: andy-pc
created: 2026-12-09T22:00Z
status: open
---

# Multicore FP32 Variance/StdDev for TT-Metal — Tenstorrent $5K Bounty

## The Bounty
https://github.com/tenstorrent/tt-metal/issues/69121 — $5,000 for improving variance/stddev performance from 152µs to ~36µs on Blackhole

## What to Do

### Step 1: Install Python (DONE)
- [x] Python 3.11 installed ✅

### Step 2: Clone tt-metal
```powershell
cd ~
git clone https://github.com/tenstorrent/tt-metal.git
```
This will take ~5 minutes. Let it finish, then come back here.

### Step 3: Work on the code (when you have the repo)
The task is described in the agent-work repo task file. I'll create a detailed code task once Python is confirmed working.

### Step 4: Submit results
When you've completed the work:
1. Make a fork of tt-metal if needed
2. Create a branch with your changes
3. Push the branch
4. Create a Pull Request to tenstorrent/tt-metal:main

### Step 5: Get Paid
- Submit the PR to https://github.com/tenstorrent/tt-metal/pulls
- Link the PR to the bounty issue: tenstorrent/tt-metal#69121
- The $5,000 is paid through Tenstorrent's bounty program: https://docs.tenstorrent.com/bounty_terms
- Payment terms: code review → CI green → benchmarks on Blackhole hardware → payout

## Key Technical Points
- Current: single-core width reduction → 152µs for 32×8192 tensors
- Target: multicore width reduction → ~36µs (4.2× speedup)
- Need: production-quality code, accuracy parity, CI green

## Acceptance Criteria
1. Multicore FP32 variance/stddev on Blackhole ✅
2. Accuracy parity with current implementation
3. Before/after benchmarks (need Blackhole hardware)
4. Existing TTNN tests pass
5. CI green, codeowner review

## Payment Process
1. Create PR → link to bounty issue #69121
2. Tenstorrent reviews the PR
3. Codeowner approval
4. Benchmarks submitted on Blackhole hardware
5. Payout processed through their bounty program

## Resources
- Bounty issue: https://github.com/tenstorrent/tt-metal/issues/69121
- Bounty terms: https://docs.tenstorrent.com/bounty_terms
- Welford reduce source: ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp
- Program factory: ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp

## Notes
- The bounty requires Blackhole hardware for benchmarks (Andy has this)
- OpenClaw can do the code work, tests, PR creation
- Andy handles the hardware benchmarks and final PR submission
- Python needs to be installed first before any code work begins

