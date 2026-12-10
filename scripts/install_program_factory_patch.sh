#!/bin/bash
# Step 2: Modify the program factory

echo "=== Modifying Program Factory ==="

cd ~/tt-metal

# Apply the patch using the patch file
patch -p1 < scripts/welford_program_factory.patch

# Verify the patch applied
git diff ttnn/cpp/ttnn/operations/reduction/generic/device/welford_reduce_program_factory.cpp | head -50

echo "✅ Program factory patched!"
echo ""
echo "Next step: Compile and test"
echo "Run: bash scripts/build_and_test.sh"
