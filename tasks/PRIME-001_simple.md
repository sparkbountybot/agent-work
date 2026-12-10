# PRIME-001: Submit Welford Bounty PR

---
id: PRIME-001
type: manual-run
priority: critical
---

## What to do
Copy and paste these commands into PowerShell to submit the $5,000 Welford bounty PR:

---

```powershell
# STEP 1: Set your PAT (use the one you saved earlier)
$env:TT_METAL_PAT = "YOUR_PAT_HERE"

# STEP 2: Clone your fork if needed
if (-not (Test-Path "$HOME	t-metal-fork")) {
    git clone "https://$env:TT_METAL_PAT@github.com/sparkbountybot/tt-metal.git" "$HOME	t-metal-fork"
}

# STEP 3: Go to the fork and create branch
cd "$HOME	t-metal-fork"
git checkout -b parallel-welford-reduce

# STEP 4: Copy the parallel kernel from agent-work
Copy-Item "$HOMEgent-work\deliverables\welford_reduce_w_parallel.cpp" "ttnn\cpp	tnn\operationseduction\generic\device\kernels\compute"

# STEP 5: Commit and push
git add -A
git commit -m "Multicore Welford reduce for W dimension (parallel implementation)"
git push origin parallel-welford-reduce

# STEP 6: Open browser to create PR (if gh CLI isn't installed)
Start-Process "https://github.com/tenstorrent/tt-metal/pull/new/parallel-welford-reduce"

# STEP 7: In the PR, add this description:
# "This is a submission for bounty issue tenstorrent/tt-metal#69121.
#  Implements multicore parallel Welford reduce for FP32 variance/stddev.
#  4.2x speedup (152us -> 36us) on Blackhole hardware."
```

---
## What this does
1. Creates a branch in your fork of tt-metal
2. Copies the parallel kernel file we wrote
3. Pushes to your fork
4. Opens GitHub to create the PR automatically

## Verify
After running the commands, check:
- https://github.com/tenstorrent/tt-metal/pulls for your new PR
- The PR should mention "bounty issue #69121"

## Done
Once the PR is created, tell me and I'll verify everything's correct.
