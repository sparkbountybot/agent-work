# linear_fused_bias_reader fix — ready to apply

## Status
The fix is committed on branch: fix-linear-fused-bias-width-sharded
Commit: 245822ee
Patch file: /sandbox/fix_linear_fused_bias.patch

## What to do on your machine:

### Step 1: Clone the repo
```powershell
git clone https://$env:GH_TOKEN@github.com/your-username/tt-metal.git tt-metal-fix
cd tt-metal-fix
```

### Step 2: Apply the fix
Copy the patch file from `/sandbox/fix_linear_fused_bias.patch` to your machine, then:
```powershell
git apply fix_linear_fused_bias.patch
```

### Step 3: Commit and create branch
```powershell
git add -A
git commit -m "Fix ttnn.linear fused-bias reads for WIDTH_SHARDED weights (#69167)

- Bias is DRAM interleaved [1, N]; use TensorAccessor to compute
  the correct bias page from the output column index (unlike in1
  which is WIDTH_SHARDED and requires bank-level addressing).
- Replaced BankView-based bias reading with TensorAccessor path

Bounty: tenstorrent/tt-metal#69167 ($3,000)"
```

### Step 4: Push and create PR
```powershell
git push origin fix-linear-fused-bias-width-sharded

gh pr create --base main --head fix-linear-fused-bias-width-sharded `
  --title "Fix ttnn.linear fused-bias reads for WIDTH_SHARDED weights (#69167)" `
  --body "## Summary
Fixes ttnn.linear fused-bias reads when weights are WIDTH_SHARDED.

## The Bug
When weights are WIDTH_SHARDED and bias is DRAM interleaved [1, N], the reader kernel used BankView-based bias reading with bank coordinates from weight sharding. This caused every core to fetch the wrong bias tile because bias is NOT sharded - it's interleaved.

## The Fix
Replaced BankView-based bias reading with TensorAccessor path that reads bias by page_id from the output column index (unlike in1 which is WIDTH_SHARDED and requires bank-level addressing). The TensorAccessor s3 was already defined for this purpose but wasn't being used in the WIDTH_SHARDED path.

## Technical Details
- File: ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/reader_bmm_tile_layout_in1_sender_writer_padding.cpp
- Changed: Replaced ~40 lines of BankView-based bias reading with TensorAccessor path
- Lines: 14 insertions, 41 deletions

## Bounty: tenstorrent/tt-metal#69167 ($3,000)"
```

### Step 5: Compile and test on Blackhole hardware
```powershell
cd tt-metal-fix
cmake -B build
cmake --build build -j16
```

Then run the matmul tests to verify the fix.

## The fix in plain English
- Old code: Used weight's bank coordinates to read bias (wrong because bias is interleaved, not sharded)
- New code: Uses TensorAccessor to compute bias page from output column index (correct)
