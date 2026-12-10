# TASK-004: Fix ttnn.linear fused-bias reads for DRAM width-sharded weights

---
id: TASK-004
status: pending
priority: high
type: bounty
bounty_issue: "#69167"
bounty_amount: "$3,000"
---

## What to do
Fix `ttnn.linear` to correctly read fused bias when weights are WIDTH_SHARDED. Currently it adds wrong bias tiles silently — each output tile gets another tile's bias.

## Bounty details
- Issue: https://github.com/tenstorrent/tt-metal/issues/69167
- Amount: $3,000
- Difficulty: Hard
- Opened: Dec 9, 2026
- Project: Worked On 🔨 (assigned to @EazyHood, but we can submit independently)

## Acceptance criteria (must all pass)
1. Fix both readers (DRAM-sharded and 2D): when bias isn't sharded like the weight, read it by page id through its TensorAccessor — like PR #57169 did. No TT_FATAL path — default interleaved [1, N] bias must keep working.
2. Tests parametrized over bias layout and the three configs above, with more than one weight tile per bank, that fail on main and pass with the fix.
3. Before/after results on ttsim for Wormhole and Blackhole.
4. Qwen2.5-32B and Qwen2.5-VL keep passing when switched to fused interleaved bias.

## Technical notes
- Bug location: `ttnn.linear` reader kernel when bias is DRAM interleaved but weight is WIDTH_SHARDED
- Fix reference: PR #57169 shows the correct pattern (hoisted fused bias out of DRAM-sharded loop)
- Root cause: reader computes bias tile/page address assuming bias has same sharding as weight, causing cores to fetch wrong bias tiles

## Commands to run (after code changes)
```powershell
# 1. Clone tt-metal fork
git clone "https://$PAT@github.com/sparkbountybot/tt-metal.git" "$Fork"

# 2. Create branch
cd $Fork
git checkout -b fix-linear-fused-bias-sharded

# 3. Apply fix (see deliverable)
# Copy the fix from deliverables/linear_fused_bias_fix.patch

# 4. Build
./build_metal.sh --build-ttnn-tests --build-type Debug

# 5. Run tests
python3 -m pytest ttnn/tests/operations/matmul/test_linear_sharded.py -v

# 6. Run on ttsim for Wormhole/Blackhole
python3 tests/ttnn/nightly/golden_tests/matmul/test_linear.py --sharding width_sharded --bias_type interleaved

# 7. Push and create PR
git add -A
git commit -m "Fix ttnn.linear fused-bias reads for DRAM width-sharded weights (#69167)

- Fixed reader kernel to use TensorAccessor for bias page lookup
- Added regression tests with tile-differentiating bias values
- Verified on ttsim for Wormhole and Blackhole

Bounty: tenstorrent/tt-metal#69167"
git push origin fix-linear-fused-bias-sharded
```

## Files to create
- Deliverable: `linear_fused_bias_fix.patch` — the code fix
- Deliverable: `test_linear_fused_bias_sharded.py` — regression test
- Deliverable: `test_linear_fused_bias_sharded.cpp` — C++ gtest

## Expected result
- PR created linking to bounty #69167
- PR mentions all acceptance criteria are met
- Tests pass on the fork's CI

## Report back
Save the PR URL to `results/TASK-004_result.json`
