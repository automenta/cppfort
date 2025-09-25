#!/usr/bin/env bash
# ======================================================================
# trap_fail.sh – A helper script for regression testing that attempts to
# compile each generated .cpp file.  When compilation fails, it logs the
# failure and triggers an LCEL interaction trace (placeholder) so that
# developers can iteratively improve LCEL handling of new compiler
# features.
# ======================================================================

# Log file – passed as first argument or defaults to trap_fail.log
LOG="${1:-trap_fail.log}"
echo "=== LCEL Trap Failure Trace ===" > "$LOG"
date >> "$LOG"

# Iterate over all generated .cpp files in the current directory
for cpp_file in *.cpp; do
  # Derive the executable name by stripping the .cpp extension
  exe="${cpp_file%.cpp}"

  # Skip if the executable already exists (successful prior compile)
  if [ -f "$exe" ]; then
    echo "Skipping already compiled $exe" >> "$LOG"
    continue
  fi

  # Attempt to compile the generated C++ file
  if g++ -std=c++20 -O0 -g -I../../stage0_clean/include -o "$exe" "$cpp_file" \
       >> "$LOG" 2>&1; then
    echo "Compile succeeded for $cpp_file → $exe" >> "$LOG"
  else
    echo "Compile FAILED for $cpp_file → $exe" >> "$LOG"

    # -----------------------------------------------------------------
    # LCEL Interaction Trace
    # -----------------------------------------------------------------
    # This placeholder invokes a Python snippet that would normally
    # start the LCEL agent, feed it the compilation context, and
    # capture its diagnostic interactions.  Replace the echo with
    # the actual LCEL invocation when available.
    # -----------------------------------------------------------------
    python3 - <<'PYTHON'
import subprocess
import sys
import json
# Placeholder: simulate LCEL tracing output
print("LCEL TRACE: Starting diagnostic for failed compilation.")
# In a real implementation, invoke the LCEL agent here, e.g.:
# subprocess.run(["lcelframe", "--trace", "failure"], check=False)
print("LCEL TRACE: Completed diagnostic.")
PYTHON
    echo "LCEL trace completed for $cpp_file" >> "$LOG"
  fi
done

echo "=== End of LCEL Trap Failure Trace ===" >> "$LOG"