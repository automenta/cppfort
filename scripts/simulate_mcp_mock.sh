#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MCP_BIN="$ROOT_DIR/src/main/cpp2/stage1/parts/mcp_debug_server/mcp_debug_server"
OUT_LOG="$ROOT_DIR/build/mcp_server.out.log"
IN_FIFO="/tmp/mcp_in.$$"
MANIFEST="$ROOT_DIR/build/manifest_sim.txt"
mkdir -p "$ROOT_DIR/build"

cat > "$MANIFEST" <<'MAN'
# manifest for simulate
build/nonexistent_target
MAN

if [ ! -x "$MCP_BIN" ]; then
  echo "mcp binary not found at $MCP_BIN"
  echo "Build it with: (cd src/main/cpp2/stage1/parts/mcp_debug_server && ninja)"
  exit 1
fi

# Create FIFO and start server
rm -f "$IN_FIFO"
mkfifo "$IN_FIFO"
"$MCP_BIN" < "$IN_FIFO" > "$OUT_LOG" 2>&1 &
MCP_PID=$!
echo "Started mcp_debug_server (pid=$MCP_PID), logging to $OUT_LOG"

cleanup() {
  echo "Cleaning up"
  kill "$MCP_PID" 2>/dev/null || true
  rm -f "$IN_FIFO"
}
trap cleanup EXIT

send_cmd() {
  local cmd="$1"
  printf "%s\n" "$cmd" > "$IN_FIFO"
}

read_resp() {
  # wait for a line in log file and print last json line
  sleep 0.2
  tail -n 20 "$OUT_LOG" | sed -n '$p'
}

echo "Initializing session..."
send_cmd '{"cmd":"init"}'
sleep 0.3
SID=$(tail -n 50 "$OUT_LOG" | sed -n 's/.*"session_id":"\([^"]*\)".*/\1/p' | tail -n1)
if [ -z "$SID" ]; then
  echo "Failed to obtain session id. Dumping log:"
  tail -n 200 "$OUT_LOG"
  exit 1
fi
echo "Session id: $SID"

echo "Building agenda from manifest..."
send_cmd "{\"cmd\":\"build_agenda\",\"manifest\":\"build/manifest_sim.txt\",\"sess\":\"$SID\"}"
sleep 0.5
tail -n 50 "$OUT_LOG"

echo "Starting build_next loop (dry run, expecting ninja to fail and trigger mock load)..."
while true; do
  send_cmd "{\"cmd\":\"build_next\",\"sess\":\"$SID\"}"
  sleep 0.6
  L=$(tail -n 50 "$OUT_LOG" | sed -n '$p')
  echo "-> $L"
  if echo "$L" | grep -q '"status":"failed"'; then
    echo "Build failed; extracting failing target and hint..."
    TARGET=$(echo "$L" | sed -n 's/.*"target":"\([^"]*\)".*/\1/p' | tail -n1)
    echo "Failed target: $TARGET"
    echo "Now invoking load with mock fallback (transpiler absent) to open mock debugger."
    # Use a representative source path that exists or not; load will fallback to mock if transpiler missing
    send_cmd "{\"cmd\":\"load\",\"sess\":\"$SID\",\"source\":\"src/test/mock_fail.cpp2\",\"entry\":\"main\"}"
    sleep 0.5
    tail -n 80 "$OUT_LOG"
    echo "Issuing a 'continue' to let MockBackend populate locals and capture trace..."
    send_cmd "{\"cmd\":\"continue\",\"sess\":\"$SID\"}"
    sleep 0.5
    tail -n 80 "$OUT_LOG"
    echo "Tearing down session to write trace file..."
    send_cmd "{\"cmd\":\"teardown\",\"sess\":\"$SID\"}"
    sleep 0.5
    tail -n 80 "$OUT_LOG"
    break
  fi
  if echo "$L" | grep -q '"status":"complete"'; then
    echo "Agenda completed successfully."
    break
  fi
done

echo "Simulation finished. Check build/debug_traces for generated trace files and $OUT_LOG for server log."

exit 0