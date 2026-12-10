# Task: TT-002 — Install Multicore Welford Kernel

---
id: TT-002
type: coding
priority: critical
assignee: andy-pc
created: 2026-12-10T01:00Z
status: open
---

# TT-002: Install Multicore Welford Kernel for TT-Metal

## Context
- $5,000 bounty from Tenstorrent: https://github.com/tenstorrent/tt-metal/issues/69121
- Current W-reduce: 152µs (single core) → Target: ~36µs (multi-core)

## Step 1: Pull latest from agent-work
```powershell
cd ~/agent-work
git pull origin main
```

## Step 2: Check for deliverables
```powershell
ls ~/agent-work/deliverables/
```
You should see `welford_reduce_w_parallel.cpp`

## Step 3: Copy the parallel kernel to tt-metal
```powershell
Copy-Item -Path "$HOME/agent-work/deliverables/welford_reduce_w_parallel.cpp" -Destination "$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp" -Force
Test-Path "$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp"
```

## Step 4: Modify the program factory (ONE LINE CHANGE)
Open this file in VS Code or Notepad:
```powershell
notepad "$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp"
```

Find this line (around line 500-510):
```
compute_kernel = reduce_w
                     ? "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp"
```

Change it to:
```
compute_kernel = reduce_w
                     ? (num_cores > 1
                          ? "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp"
                          : "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp")
```

Save the file.

## Step 5: Build tt-metal
```powershell
cd ~/tt-metal
./build_metal.sh --build-ttnn-tests --build-type Debug
```
This takes ~10-20 minutes. Wait for it to finish.

## Step 6: Run Welford tests
```powershell
pytest ttnn/tests/operations/reduction/test_welford.py -v -k welford
```

## Step 7: If tests pass — push to your fork
```powershell
cd ~/tt-metal
git branch parallel-welford_reduce_w
git checkout parallel-welford_reduce_w
git add -A
git commit -m "Multicore Welford reduce for W dimension"
git push origin parallel-welford_reduce_w
```

Then create a PR at https://github.com/tenstorrent/tt-metal/pulls and link to bounty issue #69121.

## Resources
- Parallel kernel file: deliverables/welford_reduce_w_parallel.cpp
- Program factory: ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp
- Bounty issue: https://github.com/tenstorrent/tt-metal/issues/69121
- Bounty terms: https://docs.tenstorrent.com/bounty_terms

## Notes
- The parallel kernel splits Wt tiles across multiple compute cores
- Each core processes my_Wt tiles (Wt / num_cores) instead of all Wt tiles
- The combine kernel (separate file) merges partial statistics from all cores
- The program factory change enables the parallel kernel when num_cores > 1
- After compiling and testing, push to your fork and submit the PR to get paid

