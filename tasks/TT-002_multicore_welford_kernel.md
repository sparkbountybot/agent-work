# Task: TT-002 — Multicore Welford Kernel (Step 1 of 3)

---
id: TT-002
type: coding
priority: critical
assignee: andy-pc
created: 2026-12-09T22:00Z
status: open
---

# Install the Parallel Kernel on Your PC

## Step 1: Copy the file (copy/paste these commands)

Open PowerShell and run:
```powershell
# 1. Make sure you have the deliverables folder
cd ~/agent-work
ls deliverables/

# 2. Copy the parallel kernel to your tt-metal folder
Copy-Item -Path "deliverables/welford_reduce_w_parallel.cpp" -Destination "$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp"

# 3. Verify it was copied
Test-Path "$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp"
```

## Step 2: Modify the program factory (one small change)

Open this file in VS Code or your editor:
```
$HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp
```

Find this line (around line 500-510):
```cpp
compute_kernel = reduce_w
                     ? "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp"
                     : "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_h.cpp";
```

Change it to:
```cpp
compute_kernel = reduce_w
                     ? (num_cores > 1
                          ? "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp"
                          : "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp")
                     : "ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_h.cpp";
```

That's it — just add the `num_cores > 1` check.

## Step 3: Build and test

```powershell
cd ~/tt-metal
./build_metal.sh --build-ttnn-tests --build-type Debug
```

Then run the Welford tests:
```powershell
pytest ttnn/tests/operations/reduction/test_welford.py -v -k welford
```

## If it compiles:
- Push the changes to your fork: `git push origin main` (or your fork branch)
- Create a PR to tenstorrent/tt-metal
- Link the PR to bounty issue #69121

## If it fails:
- Post the error here and I'll fix it
- Most likely the program factory needs more changes

## Resources
- Bounty: https://github.com/tenstorrent/tt-metal/issues/69121
- Parallel kernel file: deliverables/welford_reduce_w_parallel.cpp
- Program factory: $HOME/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp

