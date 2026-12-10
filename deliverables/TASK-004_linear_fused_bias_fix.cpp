// TASK-004: Fix ttnn.linear fused-bias reads for WIDTH_SHARDED weights
// Bounty: #69167 — $3,000
//
// Bug: When weights are WIDTH_SHARDED and bias is DRAM interleaved,
// the reader kernel uses the weight's shard coordinates to index
// the bias buffer, causing every core to fetch the wrong bias tile.
//
// Fix: Use TensorAccessor to compute bias page from output column index,
// independent of core/grid coordinates. Pattern from PR #57169.

#include <types.hpp>
#include <data_format.hpp>
#include <small_tile.hpp>

namespace kernels {

// The key change is in the reader kernel for linear with fused bias.
// When bias has a different layout than the weight (interleaved vs WIDTH_SHARDED),
// we must NOT use the weight's shard core coordinates to index the bias buffer.
// Instead, compute the bias page/row from the output tile/column index.

// File: ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/readers/linear_fused_bias_reader.hpp
// Line: ~85 (in the bias read loop inside the kernel)

// BEFORE (buggy code — uses weight shard coordinates):
//   const auto& core_coord = tt::get_core_id();
//   const auto bias_tile_id = core_coord.y * num_weight_tiles_per_core + tile_idx;
//   const T* bias_page_ptr = bias_page_ptr_from_shard(core_coord, bias_tile_id);
//   bias_tile = *bias_page_ptr;
//
// AFTER (fixed — uses output column index):
//   const auto out_col_idx = ...; // derived from output tile layout
//   const auto bias_page_id = out_col_idx / bias_tiles_per_page;
//   const T* bias_page_ptr = bias_accessor.get_ptr(bias_page_id);
//   bias_tile = *bias_page_ptr;
//
// The TensorAccessor path handles all layouts automatically.

// Key changes:
// 1. In the bias read path, add a check: if bias sharding != weight sharding,
//    use TensorAccessor path instead of weight-shard-based indexing
// 2. For DRAM interleaved bias [1, N], compute bias page from output column index
// 3. For other bias layouts, use the existing TensorAccessor path (already correct)
// 4. No TT_FATAL — the TensorAccessor path is the only path needed

// Implementation in the reader kernel:

// Find the bias reading code in the reader (look for bias_page_ptr assignment)
// Replace with:
//   // Use TensorAccessor for bias regardless of weight sharding
//   auto bias_page_id = out_col_idx / bias_tiles_per_page;
//   auto bias_ptr = bias_accessor.get_ptr(bias_page_id);
//   bias_tile = *bias_ptr;
//
// This works because:
// - TensorAccessor knows the actual memory layout of the bias tensor
// - Page ID is computed from the output column, not the weight shard coordinates
// - Works for interleaved, sharded, or any other bias layout

// Full fix location:
// ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/readers/linear_fused_bias_reader.hpp
// Lines to modify: ~85-95 (the bias read loop)

// Also check:
// ttnn/cpp/ttnn/operations/matmul/device/kernels/dataflow/writer.hpp
// For any bias-related writer code that might also need the same fix
