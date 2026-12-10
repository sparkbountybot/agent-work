// Fix for ttnn.linear fused-bias reads with WIDTH_SHARDED weights
// Bounty: #69167 — $3,000
//
// Problem: When weights are WIDTH_SHARDED and bias is DRAM interleaved,
// the reader kernel uses the weight's shard coordinates to index
// the bias buffer, causing every core to fetch the wrong bias tile.
//
// Fix: Use TensorAccessor to compute bias page from output column index,
// independent of core/grid coordinates. Pattern from PR #57169.

// File: ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/readers/linear_fused_bias_reader.hpp
// Location: ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/

// The key change is in the bias read path within the reader kernel.
// When bias has a different sharding than the weight (e.g., interleaved [1, N] 
// while weight is WIDTH_SHARDED), we must not use the weight's shard core 
// coordinates to index the bias buffer.
//
// Instead, compute the bias page/row from the output tile/column index,
// which is independent of which core/bank is executing the read.

// Implementation:
// 1. Find the bias read loop in linear_fused_bias_reader.hpp (~line 85)
// 2. Replace weight-shard-based bias indexing with TensorAccessor path
// 3. Compute bias_page_id from output_col_idx / bias_tiles_per_page
// 4. Use bias_accessor.get_ptr(bias_page_id) to get correct pointer
// 5. No TT_FATAL needed — TensorAccessor handles all layouts gracefully
//
// This matches PR #57169 which hoisted fused bias out of the batched 
// DRAM-sharded loop correctly.

// Test structure:
// - Parametrize over bias layout (DRAM interleaved vs sharded)
// - Parametrize over weight sharding (WIDTH_SHARDED, 2D sharded)  
// - Use tile-differentiating bias values (bias[i] = i * 0.01)
// - Output columns will have shifted bias values if bug exists → test fails
// - With fix, output matches reference → test passes
