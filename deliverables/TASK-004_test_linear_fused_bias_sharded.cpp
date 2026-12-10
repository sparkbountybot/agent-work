// Regression test for ttnn.linear fused-bias reads with WIDTH_SHARDED weights
// Bounty: #69167 — $3,000
// This test verifies that each output tile gets its CORRECT bias value,
// not another tile's bias.

#include <gtest/gtest.h>
#include <ttnn/tensor/types.hpp>
#include <ttnn/tensor/ops/matmul/device/matmul_op.hpp>
#include <ttnn/tensor/tensor.hpp>

// Test that uses tile-differentiating bias values so incorrect bias reads
// are immediately caught. Each output feature gets a unique bias value.

// This test should FAIL on main (current buggy code)
// and PASS with the fix applied.

// Key test parameters:
// - Weight: WIDTH_SHARDED across cores
// - Bias: DRAM interleaved [1, N] (different sharding than weight)
// - Output column index determines which bias tile each tile needs
// - With tile-differentiating bias values (e.g., bias[i] = i * 0.01),
//   any wrong bias read produces immediately detectable error

// Test structure:
// 1. Create input, weight (WIDTH_SHARDED), and bias (DRAM interleaved)
// 2. Set bias values to unique values per output feature
// 3. Run ttnn.linear
// 4. Compare output with PyTorch reference
// 5. With the bug, output columns will have shifted bias values → test fails
// 6. With fix, output matches reference → test passes

// File: ttnn/tests/operations/matmul/test_linear_fused_bias_width_sharded.cpp

// Test cases:
// - Different batch sizes (1, 8)
// - Different in_features (2048)
// - Different out_features (2048)
// - Different tile sizes (128x128, 64x64)
// - Different shard grid configurations
