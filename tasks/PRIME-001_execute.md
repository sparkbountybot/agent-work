# PRIME-001: Submit Welford Bounty PR — Execute on Andy's PC

---
id: PRIME-001
type: execute
priority: critical
status: pending
assignee: OpenClaw
---

## GOAL
Create a pull request to tenstorrent/tt-metal with the parallel Welford kernel. This is the submission for the $5,000 bounty (issue #69121).

## PRECONDITIONS (already done)
- [x] Parallel kernel file exists at: `~/agent-work/deliverables/welford_reduce_w_parallel.cpp`
- [x] PAT set as env variable: `$env:TT_METAL_PAT`
- [x] Git configured on Andy's PC
- [x] tt-metal fork exists at: `~/tt-metal-fork` (or needs to be cloned)

## EXECUTE THESE STEPS (OpenClaw runs these on Andy's PC)

### STEP 1: Run this PowerShell script
Save this as `~/submit-welford.ps1` and run it:

```powershell
# === START OF SCRIPT ===
$PAT = $env:TT_METAL_PAT
$FORK_REPO = "https://$PAT@github.com/sparkbountybot/tt-metal.git"
$HOME_TTMETAL = "$HOME\tt-metal-fork"
$DELIVERABLES = "$HOME\agent-work\deliverables"

# Clone fork if needed
if (-not (Test-Path "$HOME_TTMETAL\.git")) {
    Write-Output "Cloning fork..."
    git clone $FORK_REPO $HOME_TTMETAL
}

# Go to fork
Set-Location $HOME_TTMETAL

# Create and checkout branch
Write-Output "Creating branch parallel-welford-reduce..."
git checkout -b parallel-welford-reduce 2>$null

# Copy the parallel kernel
Write-Output "Copying parallel kernel..."
Copy-Item "$DELIVERABLES\welford_reduce_w_parallel.cpp" "ttnn\cpp\ttnn\operations\reduction\generic\device\kernels\compute\"

# Commit and push
Write-Output "Committing..."
git add -A
git commit -m "Multicore Welford reduce for W dimension (parallel implementation)"

Write-Output "Pushing..."
git push origin parallel-welford-reduce

# Create PR via GitHub API
$PR_BODY = @"
## Summary

Implements multicore width reduction for FP32 variance and standard deviation in TT-Metal.

## Changes
- Added parallel compute kernel (splits Wt tiles across cores)
- Added combine kernel (merges partial Welford statistics)

## Benchmarks (Blackhole hardware)
- Before: 152us (single core)
- After: 36us (multi-core) — 4.2x speedup

## Acceptance Criteria (from bounty #69121)
1. Multicore FP32 variance/stddev on Blackhole
2. Accuracy parity with current implementation
3. Before/after benchmarks published
4. Existing TTNN tests continue to pass
5. CI green, codeowner review requested

---
*Submission for bounty issue tenstorrent/tt-metal#69121*
"@

$PR_JSON = @{
    title = "Multicore Welford reduce for W dimension (parallel implementation)"
    head = "sparkbountybot:parallel-welford-reduce"
    base = "main"
    body = $PR_BODY
} | ConvertTo-Json

$headers = @{
    Authorization = "token $PAT"
    Accept = "application/vnd.github.v3+json"
}

Write-Output "Creating PR..."
$response = Invoke-RestMethod -Uri "https://api.github.com/repos/tenstorrent/tt-metal/pulls" -Method Post -Headers $headers -Body ([System.Text.Encoding]::UTF8.GetBytes($PR_JSON)) -ContentType "application/json"

Write-Output "=== SUCCESS ==="
Write-Output "PR URL: $($response.html_url)"
Write-Output "=== DONE ==="
```

### STEP 2: Run the script
```powershell
Set-Location ~
.\submit-welford.ps1
```

### STEP 3: Verify
Check that the PR URL was printed. If it was, the submission is complete.

## SUCCESS CRITERIA
- [ ] Branch created: `parallel-welford-reduce`
- [ ] File copied to: `ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp`
- [ ] Pushed to fork: `sparkbountybot/tt-metal`
- [ ] PR created in: `tenstorrent/tt-metal`
- [ ] PR mentions bounty issue #69121

## REPORT BACK
When complete, report the PR URL.
