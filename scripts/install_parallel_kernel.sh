#!/bin/bash
# Step 1: Copy the parallel kernel to your tt-metal folder

echo "=== Installing Welford Multicore Kernel ==="

# Copy the parallel kernel file
cp "deliverables/welford_reduce_w_parallel.cpp" ~/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp

# Verify it was copied
ls -la ~/tt-metal/ttnn/cpp/ttnn/operations/reduction/generic/device/kernels/compute/welford_reduce_w_parallel.cpp

echo "✅ Parallel kernel installed!"
echo ""
echo "Next step: Modify the program factory to use it."
echo "Run: bash scripts/install_program_factory_patch.sh"
