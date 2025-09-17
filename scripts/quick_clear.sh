#!/bin/bash
set -euo pipefail

echo "Quick sandbox clear..."
rm -rf build/*.o build/*.d build/*.cpp build/*.h build/*.hash sandbox *.isam
mkdir -p build sandbox
echo "Cleared. Run 'ninja sandbox' to start fresh."
