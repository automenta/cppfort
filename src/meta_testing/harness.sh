#!/usr/bin/env bash
# Meta‑Agent A/B Testing Harness
# ----------------------------------------------------
# Usage: ./harness.sh PROMPT_FILE
#   PROMPT_FILE – markdown file containing the test prompt.
#
# The script runs the same prompt against two agent
# configurations (Variant A and Variant B) and produces:
#   - Two raw response files
#   - A markdown diff report with quantitative metrics
#   - An entry appended to the evolution log
#
# Prerequisites:
#   - Python 3.9+ with `bmad` package available.
#   - Agent configuration files at:
#       src/meta_testing/agents/a/config.yaml
#       src/meta_testing/agents/b/config.yaml
# ----------------------------------------------------

set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Usage: $0 PROMPT_FILE"
  exit 1
fi

PROMPT_FILE="$1"
TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
OUTDIR="src/meta_testing/reports"
LOGFILE="src/meta_testing/logs/meta-agent-evolution.log"

mkdir -p "$OUTDIR"
mkdir -p "$(dirname "$LOGFILE")"

# Run Variant A
python -m bmad.run --config src/meta_testing/agents/a/config.yaml --input "$PROMPT_FILE" &> "$OUTDIR/${TIMESTAMP}_A.txt"

# Run Variant B
python -m bmad.run --config src/meta_testing/agents/b/config.yaml --input "$PROMPT_FILE" &> "$OUTDIR/${TIMESTAMP}_B.txt"

# Compare and generate a markdown report
python src/meta_testing/compare.py "$OUTDIR/${TIMESTAMP}_A.txt" "$OUTDIR/${TIMESTAMP}_B.txt" \
  > "$OUTDIR/${TIMESTAMP}_report.md"

# Append a summary to the evolution log
{
  echo "=== $TIMESTAMP ==="
  cat "$OUTDIR/${TIMESTAMP}_report.md"
  echo ""
} >> "$LOGFILE"

echo "A/B test completed. Report saved to $OUTDIR/${TIMESTAMP}_report.md"