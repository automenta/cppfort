#!/bin/bash
cd "$(dirname "$0")"
# Optional mode: if ONLY_TRAP=1, skip transpilation and compilation
# and only attempt to run the LCEL trap binary.
ONLY_TRAP=${ONLY_TRAP:-1}
CPPFRONT="../../stage0_clean/cppfront"
LOG="regression_log.txt"
rm -f "$LOG"
echo "Regression test log - $(date)" > "$LOG"
echo "Using cppfront: $CPPFRONT" >> "$LOG"
num_tests=0
num_fail=0
for file in *.cpp2; do
  if [ -f "$file" ]; then
    num_tests=$((num_tests + 1))
    base="${file%.cpp2}"
    echo "Testing $file" >> "$LOG"
    # Transpile (guarded) – skip if ONLY_TRAP is enabled
    if [ "$ONLY_TRAP" -eq 0 ] && [ -x "$CPPFRONT" ]; then
      if $CPPFRONT "$file" -o "${base}.cpp" >> "$LOG" 2>&1; then
        echo "  Transpile OK" >> "$LOG"
      else
        echo "  Transpile FAILED (cppfront error)" >> "$LOG"
        num_fail=$((num_fail + 1))
        continue
      fi
    else
      echo "  cppfront not found or not executable; skipping transpile" >> "$LOG"
      echo "  Transpile SKIPPED" >> "$LOG"
      num_fail=$((num_fail + 1))
      continue
    fi
    # Compile – skip if ONLY_TRAP is enabled
    if [ "$ONLY_TRAP" -eq 0 ] && g++ -std=c++20 -O0 -g -I../../stage0_clean/include -o "$base" "${base}.cpp" >> "$LOG" 2>&1; then
      echo "  Compile OK" >> "$LOG"
      # Run C++ trap binaries if available, otherwise fallback to the compiled binary
      trap_bin="${base}_cpp"
      output_file="output_${base}.txt"
      # When ONLY_TRAP is enabled, we skip the compiled binary run and just attempt the trap
      if [ "$ONLY_TRAP" -eq 0 ]; then
        if [ -x "$trap_bin" ]; then
          if ./"$trap_bin" > "$output_file" 2>&1; then
            echo "  Trap Run OK" >> "$LOG"
          else
            echo "  Trap Run FAILED (exit code $?)" >> "$LOG"
            num_fail=$((num_fail + 1))
          fi
        else
          # Fallback to the compiled binary when trap binary missing
          if ./"$base" > "$output_file" 2>&1; then
            echo "  Run OK" >> "$LOG"
          else
            echo "  Run FAILED (exit code $?)" >> "$LOG"
            num_fail=$((num_fail + 1))
          fi
        fi
      else
        # ONLY_TRAP mode: run the trap binary directly if it exists
        if [ -x "$trap_bin" ]; then
          if ./"$trap_bin" > "$output_file" 2>&1; then
            echo "  Trap Run (ONLY_TRAP) OK" >> "$LOG"
          else
            echo "  Trap Run (ONLY_TRAP) FAILED (exit code $?)" >> "$LOG"
            num_fail=$((num_fail + 1))
          fi
        else
          echo "  Trap binary not found in ONLY_TRAP mode" >> "$LOG"
          num_fail=$((num_fail + 1))
        fi
      fi
      # Check if expected output exists
      expected="test-results/${base}.output"
      if [ -f "$expected" ]; then
        if diff "$output_file" "$expected" > /dev/null; then
          echo "  Output matches expected" >> "$LOG"
        else
          echo "  Output does not match expected" >> "$LOG"
          num_fail=$((num_fail + 1))
        fi
      else
        echo "  No expected output to compare" >> "$LOG"
      fi
    else
      echo "  Compile FAILED" >> "$LOG"
      num_fail=$((num_fail + 1))
      # Trigger LCEL trap for compilation failure
      bash "$(dirname "$0")/trap_fail.sh" "$LOG"
    fi
    echo "" >> "$LOG"
    rm -f "${base}.cpp" "$base" "$output_file"
  fi
done
echo "Total tests: $num_tests" >> "$LOG"
echo "Failures: $num_fail" >> "$LOG"
echo "Log saved to $LOG"