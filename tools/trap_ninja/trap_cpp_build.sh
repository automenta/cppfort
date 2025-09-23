#!/usr/bin/env bash
# Tiny build wrapper that runs a C++ compiler command, tees output, captures stderr tail for stacktraces,
# writes a JSON trace file and invokes the LCEL bridge via environment variable `LCEL_MCP_JSON_FILE`.

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <compiler-and-args...>" >&2
  exit 2
fi

CMD=("$@")
TMP_OUT=$(mktemp /tmp/trap_out.XXXXXX)
TMP_ERR=$(mktemp /tmp/trap_err.XXXXXX)
TRACE_FILE=$(mktemp /tmp/lcel_trace.XXXXXX.json)

# Run command, teeing stdout and stderr into files while also displaying them live
{
  "${CMD[@]}" 2> >(tee "$TMP_ERR" >&2) | tee "$TMP_OUT"
} || EXIT_CODE=$?

EXIT_CODE=${EXIT_CODE:-0}

if [ $EXIT_CODE -eq 0 ]; then
  rm -f "$TMP_OUT" "$TMP_ERR" "$TRACE_FILE"
  exit 0
fi

# Use Python to safely create JSON (handles newlines and escaping properly)
export TMP_OUT TMP_ERR TRACE_FILE EXIT_CODE
export CMD_STR="${CMD[*]}"
python3 - <<PY > "$TRACE_FILE"
import json,uuid,os
tmp_out = os.environ['TMP_OUT']
tmp_err = os.environ['TMP_ERR']
cmd = os.environ.get('CMD_STR','')
exit_code = int(os.environ.get('EXIT_CODE','1'))
with open(tmp_out,'r',errors='replace') as f:
    out = f.read()
with open(tmp_err,'r',errors='replace') as f:
    err = f.read()
trace = {
  'trace_id': str(uuid.uuid4()),
  'metadata': {
    'command': cmd,
    'exit_code': exit_code,
    'stderr_tail': err[-20000:],
    'stdout_sample': out[:10000],
    'working_dir': os.getcwd()
  }
}
print(json.dumps(trace))
PY


export LCEL_MCP_JSON_FILE="$TRACE_FILE"

echo "Compiler failed (exit $EXIT_CODE). Invoking LCEL bridge with trace: $TRACE_FILE" >&2

# Compute repo root based on script location (two levels up from this script)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Prefer calling the repo shim which will delegate to installed package or local implementation
if command -v python3 >/dev/null 2>&1; then
  python3 "$REPO_ROOT/lcel_mcp_bridge.py" || true
else
  echo "Python3 not available to invoke LCEL bridge" >&2
fi

# Keep the stderr tail visible to user
echo "---- stderr tail (last 200 lines) ----" >&2
tail -n 200 "$TMP_ERR" >&2

rm -f "$TMP_OUT" "$TMP_ERR" "$TRACE_FILE"
exit $EXIT_CODE
#!/usr/bin/env bash
# Tiny build wrapper that runs a C++ compiler command, captures stdout/stderr and exit code,
# and when the compiler fails produces a JSON trace and invokes the LCEL MCP bridge for analysis.

set -u

if [ $# -lt 1 ]; then
  echo "Usage: $0 <compiler-and-args...>" >&2
  exit 2
fi

COMP_CMD=("$@")
TMP_OUT=$(mktemp)
TMP_ERR=$(mktemp)
CWD=$(pwd)

"${COMP_CMD[@]}" >"$TMP_OUT" 2>"$TMP_ERR"
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
  # Print compiler stdout (if any) and exit success
  cat "$TMP_OUT"
  rm -f "$TMP_OUT" "$TMP_ERR"
  exit 0
fi

# Failure: prepare trace JSON and call LCEL bridge
TRACE_JSON=$(python3 - <<PY
import json,sys,uuid,time
cmd = sys.argv[1]
cwd = sys.argv[2]
exit_code = int(sys.argv[3])
outf = sys.argv[4]
errf = sys.argv[5]
with open(outf,'r') as f:
    out = f.read()
with open(errf,'r') as f:
    err = f.read()
trace = {
  'trace_id': str(uuid.uuid4()),
  'metadata': {
    'command': cmd,
    'working_dir': cwd,
    'exit_code': exit_code,
    'stdout': out,
    'stderr': err,
    'timestamp': int(time.time())
  }
}
print(json.dumps(trace))
PY
"${COMP_CMD[*]}" "$CWD" "$EXIT_CODE" "$TMP_OUT" "$TMP_ERR")

# Try to invoke the LCEL bridge (repo shim or installed package)
if command -v python3 >/dev/null 2>&1; then
  python3 -c "import sys,subprocess; print('Invoking LCEL bridge for analysis...', file=sys.stderr); subprocess.run([sys.executable, '${PWD%/}/lcel_mcp_bridge.py', sys.stdin.read()])" <<<"$TRACE_JSON"
else
  echo "Python3 not available to invoke LCEL bridge" >&2
fi

echo "Compiler exited with code $EXIT_CODE" >&2
echo "See LCEL analysis above (if any)." >&2

rm -f "$TMP_OUT" "$TMP_ERR"
exit $EXIT_CODE
