#!/bin/bash
set -euo pipefail

WORKSPACE_ROOT="/Users/jim/work/cppfort"
BUILD_DIR="${WORKSPACE_ROOT}/build"
HARNESS_SCRIPT="${WORKSPACE_ROOT}/scripts/ci_test_harness.sh"
HARNESS_LOG="$BUILD_DIR/regression_full_run.log"
FAILED_LIST="$BUILD_DIR/regression_failures.txt"
MCP_BIN="${MCP_BIN:-${WORKSPACE_ROOT}/src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server}"
STAGE1_BIN="${STAGE1_BIN:-${BUILD_DIR}/stage1_transpiler}"
GPP_BIN="${GPP_BIN:-g++-13}"
FIFO_DIR="$BUILD_DIR/mcp_fifos"

mkdir -p "$BUILD_DIR" "$FIFO_DIR"

log() { echo "[INFO] $*"; }
err() { echo "[ERROR] $*" >&2; }

if [ ! -x "$HARNESS_SCRIPT" ]; then
  err "Harness not found or not executable: $HARNESS_SCRIPT"
  exit 1
fi

log "Running full regression harness..."
"$HARNESS_SCRIPT" > "$HARNESS_LOG" 2>&1 || true
log "Harness complete. Log: $HARNESS_LOG"

log "Extracting failing source files..."
# Parse JSON results to extract failing tests
jq -r '.tests[] | select(.status != "pass") | .test' "$BUILD_DIR/regression_results.json" | sort -u > "$FAILED_LIST" 2>/dev/null || {
  # Fallback to old text parsing if jq fails
  grep -Eo '[^[:space:]]+\.cpp2' "$HARNESS_LOG" | sort -u > "$FAILED_LIST" || true
}

if [ ! -s "$FAILED_LIST" ]; then
  log "No failures detected by heuristics. Exiting."
  exit 0
fi

log "Failures detected:"
sed -n '1,20p' "$FAILED_LIST" || true

# helper to start MCP server if not running
start_mcp() {
  if [ -x "$MCP_BIN" ]; then
    log "Starting MCP server: $MCP_BIN"
    "$MCP_BIN" < /dev/null > "$BUILD_DIR/mcp_server.log" 2>&1 &
    MCP_PID=$!
    sleep 0.2
    if kill -0 "$MCP_PID" 2>/dev/null; then
      log "MCP server started (PID=$MCP_PID)"
      return 0
    else
      err "MCP server failed to start; check $BUILD_DIR/mcp_server.log"
      return 1
    fi
  else
    err "MCP binary not found or executable: $MCP_BIN"
    return 1
  fi
}

send_mcp_cmds() {
  local session_id="$1"
  local source="$2"
  local fifo="$3"
  log "Sending MCP commands for session $session_id, source $source"
  echo '{"cmd":"init","client":"regress-runner","features":["stepping","watches"]}' > "$fifo"
  sleep 0.1
  printf '{"cmd":"load","sess":"%s","source":"%s","entry":"main"}\n' "$session_id" "$source" > "$fifo"
  sleep 0.1
  printf '{"cmd":"watch","sess":"%s","expr":"error_message"}\n' "$session_id" > "$fifo"
  printf '{"cmd":"watch","sess":"%s","expr":"backtrace"}\n' "$session_id" > "$fifo"
  sleep 0.1
  printf '{"cmd":"step","sess":"%s"}\n' "$session_id" > "$fifo"
}

# process each failed source
while read -r src; do
  [ -z "$src" ] && continue
  # resolve path
  if [ -f "$src" ]; then
    src_path="$src"
  else
    # try relative to repo
    if [ -f "$WORKSPACE_ROOT/$src" ]; then
      src_path="$WORKSPACE_ROOT/$src"
    else
      err "Cannot find source file: $src"
      continue
    fi
  fi

  log "Preparing session for $src_path"
  # Make FIFO
  ts=$(date +%s)
  fifo="$FIFO_DIR/mcp_fifo_$ts"
  resp="$BUILD_DIR/mcp_resp_$ts.txt"
  rm -f "$fifo" "$resp"
  mkfifo "$fifo" || { err "mkfifo failed"; continue; }

  # Start MCP server if needed
  start_mcp || log "Continuing in mock mode"

  # Start reading responses in background
  cat "$resp" >/dev/null 2>&1 & reader_pid=$!

  session_id="regress-$(basename "$src_path" | tr '/' '_' | tr '.' '_' )-$ts"

  # Send commands via FIFO
  send_mcp_cmds "$session_id" "$src_path" "$fifo" || true

  # Wait briefly and capture response
  sleep 0.5
  if [ -s "$resp" ]; then
    log "MCP response snippet:"
    head -n 20 "$resp" || true
  else
    log "No MCP response file; attempting to read MCP server log"
    tail -n 20 "$BUILD_DIR/mcp_server.log" 2>/dev/null || true
  fi

  # Teardown session
  printf '{"cmd":"teardown","sess":"%s"}\n' "$session_id" > "$fifo" 2>/dev/null || true

  # Cleanup fifo and reader
  sleep 0.1
  kill "$reader_pid" 2>/dev/null || true
  rm -f "$fifo" "$resp"

done < "$FAILED_LIST"

log "Regression-MCP pass complete. Artifacts in $BUILD_DIR"

exit 0