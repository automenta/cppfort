#!/usr/bin/env bash
# Smoke‑test wrapper for the compiled trap binaries.
# Executes each binary with a timeout to ensure it does not hang.
# Adjusted to use absolute paths so the binaries are found correctly.

set -euo pipefail

# Determine project root (three levels up from this script)
PROJECT_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"

# Path to the minimal test input (cpp2 source)
TEST_FILE="${PROJECT_ROOT}/src/test/simple-tests/minimal.cpp2"

# Timeout duration per binary (seconds)
TIMEOUT_SEC=5

# List of trap binaries (absolute paths)
BINARIES=(
  "${PROJECT_ROOT}/build/cas_import_handler_cpp"
  "${PROJECT_ROOT}/build/enhanced_lcel_orchestration_trap_cpp"
  "${PROJECT_ROOT}/build/evolution_iterator_cpp"
  "${PROJECT_ROOT}/build/mcp_evolve_cpp"
)

echo "Starting smoke test using timeout=${TIMEOUT_SEC}s"
echo "Test input: $TEST_FILE"
echo ""

for BIN in "${BINARIES[@]}"; do
  echo ">> Running $(basename "$BIN") ..."
  if [ ! -x "$BIN" ]; then
    echo "   [SKIP] Binary not found or not executable: $BIN"
    continue
  fi

  # Execute with timeout; capture exit status
  timeout "${TIMEOUT_SEC}s" "$BIN" "$TEST_FILE"
  STATUS=$?

  case $STATUS in
    0)
      echo "   [PASS] Executed successfully."
      ;;
    124)
      echo "   [FAIL] Timeout after ${TIMEOUT_SEC}s."
      ;;
    *)
      echo "   [FAIL] Exited with status $STATUS."
      ;;
  esac
  echo ""
done

echo "Smoke test completed."