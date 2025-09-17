#!/bin/bash
# run_harness.sh - Script to launch curl_couch_harness, control processes, warm JIT, collect coverage
# Usage: ./tests/run_harness.sh [clean|gcov]
# Assumes: ninja curl_couch_harness built; local CouchDB at http://localhost:5984/testdb
# Separate processes: harness, mocks (quic/ipfs/http), oo_repl
# Control: Trap SIGINT to kill children; logs to harness.log
# Coverage: Optional gcov (add -fprofile-arcs to compile)

set -euo pipefail

CLEAN=${1:-}
HARNESS="./build/curl_couch_harness"
LOG="harness.log"
PIDS=()

# Function to kill children
cleanup() {
    echo "Shutting down..." | tee -a $LOG
    for pid in "${PIDS[@]}"; do
        kill $pid 2>/dev/null || true
    done
    wait
    echo "Cleanup complete." | tee -a $LOG
}
trap cleanup SIGINT SIGTERM

# Ensure CouchDB db exists (via curl)
echo "Ensuring CouchDB testdb..." | tee $LOG
curl -X PUT http://localhost:5984/testdb 2>/dev/null || echo "DB exists or start CouchDB"

# Build if needed
if [[ ! -f $HARNESS ]]; then
    echo "Building harness..." | tee -a $LOG
    ninja curl_couch_harness
fi

# Launch mocks as separate processes (simple stubs; in real, build quic_mock etc.)
# For now, echo mocks (extend with real exes)
quic_mock() { echo "[MOCK] QUIC running..."; sleep 60; }
ipfs_mock() { echo "[MOCK] IPFS running..."; sleep 60; }
http_mock() { echo "[MOCK] HTTP running..."; sleep 60; }

# Spawn mocks in background
echo "Spawning mocks..." | tee -a $LOG
quic_mock & PIDS+=($!)
ipfs_mock & PIDS+=($!)
http_mock & PIDS+=($!)

# Build and spawn REPL if needed (oo_repl from repl_oo.cpp2)
if [[ ! -f "./build/oo_repl" ]]; then
    echo "Building oo_repl..." | tee -a $LOG
    ninja oo_repl  # Assume added to build.ninja
fi
./build/oo_repl --test-orbit L1 & PIDS+=($!)  # Background REPL test

# Launch harness (choreographs curl/Couch + mocks via system())
echo "Launching harness..." | tee -a $LOG
$HARNESS >> $LOG 2>&1 &
PIDS+=($!)
wait ${PIDS[-1]}  # Wait for harness

# Optional coverage
if [[ $CLEAN == "gcov" ]]; then
    echo "Generating gcov coverage..." | tee -a $LOG
    gcov build/curl_couch_harness.gcda  # Assume coverage flags added
    # Or perf for JIT map: perf record -e cycles:u $HARNESS; perf report
fi

echo "Harness complete. Log: $LOG" | tee -a $LOG
