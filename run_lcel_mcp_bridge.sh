#!/usr/bin/env bash
# Wrapper to run the LCEL MCP Bridge with PYTHONWARNINGS set to suppress
# the urllib3 NotOpenSSLWarning that appears when Python is linked to LibreSSL.

set -euo pipefail

# Run the bridge robustly with PYTHONWARNINGS handling:
# 1) Try a targeted suppression for urllib3.NotOpenSSLWarning
# 2) If the interpreter reports an invalid -W option, fall back to global ignore
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

try_targeted() {
	PYTHONWARNINGS="ignore::urllib3.exceptions.NotOpenSSLWarning" \
		python3 "$SCRIPT_DIR/lcel_mcp_bridge.py" "$@" 2> "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" > "$SCRIPT_DIR/tmp/_bridge_stdout.tmp" || true
	# If stderr contains the invalid -W option message, return failure code 2
	if grep -q "Invalid -W option" "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" >/dev/null 2>&1; then
		return 2
	fi
	# Otherwise, print captured streams and return the command's exit status
	cat "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" >&2 || true
	cat "$SCRIPT_DIR/tmp/_bridge_stdout.tmp" || true
	return 0
}

mkdir -p "$SCRIPT_DIR/tmp"

# First try targeted suppression
if try_targeted "$@"; then
	# success (output already forwarded)
	exit 0
else
	# If targeted form failed due to invalid -W option, fall back to global ignore
	if [ -f "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" ] && grep -q "Invalid -W option" "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" >/dev/null 2>&1; then
		# Rerun with global ignore
		export PYTHONWARNINGS="ignore"
		python3 "$SCRIPT_DIR/lcel_mcp_bridge.py" "$@"
		exit $?
	else
		# Some other failure; print captured stderr and stdout for debugging
		cat "$SCRIPT_DIR/tmp/_bridge_stderr.tmp" >&2 || true
		cat "$SCRIPT_DIR/tmp/_bridge_stdout.tmp" || true
		exit 1
	fi
fi
