# Task: TT-002 — Welford Multicore Optimization

---
id: TT-002
type: coding
priority: high
assignee: andy-pc  # Andy's local machine
created: 2026-12-09T21:30Z
status: open
---

# Multicore Welford Reduce for TT-Metal

## Objective
Improve TT-Metal's `ttnn.std()`/`ttnn.var()` W-reduce performance by splitting the width dimension across multiple compute cores. Current single-core implementation takes ~152 µs; target is ~36 µs (4.2x speedup).

**Bounty:** $5,000 via [tt-metal#69121](https://github.com/tenstorrent/tt-metal/issues/69121)

**Acceptance criteria from the bounty:**
- [ ] Multi-core parallelization across compute cores
- [ ] FP32 numerical accuracy maintained (variance/std dev)
- [ ] Benchmark demonstrates speedup (target 36 µs vs 152 µs baseline)
- [ ] CI tests pass for the modified operation
- [ ] Code is production-quality (not prototype)

## Deliverables
- [ ] Patch to `welford_reduce_program_factory.cpp` — enable height-sharded multicore dispatch for W-reduce
- [ ] Patch to compute kernel — split Wt tiles across cores (process Wt/n tiles per core)
- [ ] Add parallel combine step — merge partial Welford stats using Welford's parallel reduction formula:
  ```
  n_total = Σn_i
  m_total = (Σ n_i × m_i) / n_total
  M2_total = Σ (M2_i + n_i × (m_i - m_total)²)
  var = M2_total / (n_total - 1)  [Bessel correction]
  ```
- [ ] Benchmarks before/after on Blackhole hardware
- [ ] Pass existing CI tests

## Context
- The existing `welford_reduce_w.cpp` processes ALL Wt tiles sequentially on ONE compute core
- For a 32×8192 tensor, one core does 8192 tiles of work → 152 µs
- The program factory already supports two core groups (`core_group_1`, `core_group_2`)
- The fix: split Wt tiles across cores within each work unit, then combine partial stats

## Key Files to Modify
1. `ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp`
   - Change work splitting for W-reduce to distribute Wt tiles across cores
   - Add a combine phase after compute, before writer

2. `ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w.cpp`
   - Modify to process `Wt/n` tiles per core instead of `Wt` tiles
   - Output partial Welford statistics (mean, M2, count) per core

3. Add a combine kernel (or modify existing) to merge partial Welford states

## Resources
- Bounty issue: [tt-metal#69121](https://github.com/tenstorrent/tt-metal/issues/69121)
- Existing kernel: `welford_reduce_w.cpp` (read carefully — it's ~200 lines of kernel code)
- Program factory: `welford_reduce_program_factory.cpp` (774 lines — understand the work splitting logic)
- Welford's algorithm: [Wikipedia](https://en.wikipedia.org/wiki/Algorithms_for_calculating_variance#Parallel_algorithm)
- TT-Metal compute kernel API: see existing `welford_reduce_hw.cpp` for reference (it has the combine step for HW-reduce)

## Constraints
- Must maintain FP32 precision — no truncation to TF32
- Must pass all existing TT-Metal tests
- Must benchmark on real Blackhole hardware (not emulator)
- Code must be production quality (proper error handling, comments, style)

## Deadline
- Flexible — but we want to submit before other teams pick it up
- The bounty is open (as of Dec 9, 2026) with 4 comments so far

## Notes
- TT-Metal uses a custom toolchain (SFPI) — the build requires `build_metal.sh`
- Python bindings are generated via `create_venv.sh` and `uv pip install -e .`
- Tests run via `pytest ttnn/tests` in the TT-Metal repo
- The compute grid is accessed via `grid_to_cores()` and the work splitting is in `split_work_to_cores()`
