# Task: TT-002 — Apply Welford Multicore Code Changes (Step 2)

---
id: TT-002
type: coding
priority: critical
assignee: andy-pc
created: 2026-12-09T22:00Z
status: open
---

# Step 2: Apply Code Changes and Compile

## Context
We're working on the TT-Metal $5,000 bounty: https://github.com/tenstorrent/tt-metal/issues/69121

## What to Do
I need you to make the actual code changes on your PC and compile them.

## Step 1: Update tt-metal
Go to your tt-metal folder:
```powershell
cd ~/tt-metal
```

Pull latest:
```powershell
git pull origin main
```

## Step 2: Add the Parallel Kernel Files
I've written two new files. Create these in your tt-metal folder:

### File 1: `ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp`

This file replaces the single-core compute kernel for W-reduce when using multiple cores.

### File 2: `ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_combine_w_parallel.cpp`

This is the combine kernel that merges partial Welford statistics.

## Step 3: Modify the Program Factory

Edit `ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp` to:

1. Add PARTIAL_DFB buffer for W-reduce parallel (around line 270)
2. Create the combine kernel spec (around line 580)
3. Modify work unit creation to include combine kernel
4. Add runtime args for the parallel kernels

## Step 4: Compile and Test
Run the build:
```powershell
./build_metal.sh --build-ttnn-tests --build-type Debug
```

Then run the Welford tests:
```powershell
pytest ttnn/tests/operations/reduction/test_welford.py -v
```

## Deliverables
- [ ] Parallel kernel file created
- [ ] Combine kernel file created
- [ ] Program factory modified
- [ ] Compiles without errors
- [ ] Tests pass

## Resources
- Bounty issue: https://github.com/tenstorrent/tt-metal/issues/69121
- TT-Metal repo: ~/tt-metal
- Current single-core kernel: ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp

## Notes
- This is the hardest part — making the code actually compile and work
- You have the toolchain; I don't
- The parallel kernel splits Wt tiles across cores
- The combine kernel uses Welford's parallel reduction formula
- Once it compiles and tests pass, we push to your fork and submit the PR

