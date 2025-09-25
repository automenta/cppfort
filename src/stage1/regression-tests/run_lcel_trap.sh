#!/usr/bin/env bash
# =============================================================================
# run_lcel_trap.sh – Launch LCEL “trap” binaries for each .cpp2 test file.
# This script purposefully skips transpilation and compilation; it only
# attempts to execute the pre‑built trap binary (${base}_cpp) associated with
# each test case and records the outcome.
# =============================================================================

LOG="lcel_trap_log.txt"
rm -f "$LOG"
echo "LCEL trap execution log - $(date)" > "$LOG"

# Counter for overall results
total=0
failed=0

# Iterate over every .cpp2 source file in this directory
for file in *.cpp2; do
  [ -e "$file" ] || continue  # Skip if no matching files
  total=$((total + 1))
  base="${file%.cpp2}"
  trap_bin="${base}_cpp"
  output_file="lcel_output_${base}.txt"

  echo "Testing LCEL trap for $file" >> "$LOG"

  if [ -x "$trap_bin" ]; then
    if "./$trap_bin" > "$output_file" 2>&1; then
      echo "  LCEL trap executed successfully (output in $output_file)" >> "$LOG"
    else
      echo "  LCEL trap FAILED (exit code $?) – output in $output_file" >> "$LOG"
      failed=$((failed + 1))
    fi
  else
    echo "  LCEL trap binary not found for $file (expected $trap_bin)" >> "$LOG"
    failed=$((failed + 1))
  fi
  echo "" >> "$LOG"
done

echo "LCEL trap run summary: $total attempted, $failed failures" >> "$LOG"
echo "Log saved to $LOG"