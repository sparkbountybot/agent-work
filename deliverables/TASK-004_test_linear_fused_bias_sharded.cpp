// Regression test for ttnn.linear fused-bias reads with WIDTH_SHARDED weights
// Bounty: #69167 — $3,000
//
// This test verifies that each output tile gets its CORRECT bias value,
// not another tile's bias.
//
// Test should FAIL on main (buggy code) and PASS with fix applied.

// Key test parameters:
// - Weight: WIDTH_SHARDED across cores
// - Bias: DRAM interleaved [1, N] (different sharding than weight)
// - Output column index determines which bias tile each tile needs
// - With tile-differentiating bias values, any wrong bias read is
//   immediately detectable

// Test structure:
// 1. Create input, weight (WIDTH_SHARDED), and bias (DRAM interleaved)
// 2. Set bias values to unique values per output feature
// 3. Run ttnn.linear
// 4. Compare output with PyTorch reference
// 5. With bug: output columns have shifted bias → test fails
// 6. With fix: output matches reference → test passes

// File location: ttnn/tests/operations/matmul/test_linear_fused_bias_sharded.cpp

// Test cases to cover:
// - Different batch sizes: 1, 8
// - Different in_features: 2048
// - Different out_features: 2048
// - Different tile sizes: 128x128, 64x64
// - Different shard grid configurations (single core, multi-core)
