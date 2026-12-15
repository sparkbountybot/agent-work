# TASK-004 Fix: linear_fused_bias_reader WIDTH_SHARDED

## What was done
The fix has been applied and committed on branch: `fix-linear-fused-bias-width-sharded`

## What to do on your machine:

### Option A: Clone the branch (easiest)
```powershell
git clone https://github.com/sparkbountybot/tt-metal.git tt-metal-fix
cd tt-metal-fix
git checkout fix-linear-fused-bias-width-sharded
```

### Option B: Apply the patch
```powershell
# Clone fresh if needed
git clone https://github.com/sparkbountybot/tt-metal.git tt-metal-fix
cd tt-metal-fix

# Apply the patch
git apply fix-linear-fused-bias.patch

# Create branch and commit
git checkout -b fix-linear-fused-bias-width-sharded
git commit -am "Fix linear fused-bias reads for WIDTH_SHARDED weights (#69167)"
```

### Then compile and test on Blackhole hardware:
1. Set up tt-metal build environment
2. Compile: cmake -B build && cmake --build build -j$(nproc)
3. Run the unit tests
4. Verify Qwen2.5 passes with fused bias
5. Push and submit PR to tenstorrent/tt-metal

## The fix:
- Replaced BankView-based bias reading with TensorAccessor path
- Bias is DRAM interleaved [1, N], so it should be read by page_id from output column index
- Old code incorrectly used weight shard bank coordinates to index the bias buffer
- New code uses the existing TensorAccessor `s3` to compute correct bias pages
