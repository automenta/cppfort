#!/bin/bash
# Trap Wrapper for Ninja Build Errors
# Handles both transpile_cpp2 and cxx rules with meta-agent invocation on failure

set -e

PART="$1"
RULE="$2"
STAGE1_BIN="$3"
INPUT_FILE="$4"
OUTPUT_FILE="$5"
CXX="$6"
CXXFLAGS="$7"

ERROR_LOG="/tmp/stderr.log"
TIMESTAMP=$(date -Iseconds)

echo "Trap Wrapper: Part=$PART, Rule=$RULE" >&2

# Run the appropriate command based on the rule
if [ "$RULE" = "transpile_cpp2" ]; then
    echo "Transpiling $INPUT_FILE to $OUTPUT_FILE" >&2
    "$STAGE1_BIN" --forward "$INPUT_FILE" "$OUTPUT_FILE" 2> "$ERROR_LOG"
    EXIT_CODE=$?
elif [ "$RULE" = "cxx" ]; then
    echo "Compiling $INPUT_FILE to $OUTPUT_FILE" >&2
    "$CXX" $CXXFLAGS -I../../../src/main/cpp2 "$INPUT_FILE" -o "$OUTPUT_FILE" 2> "$ERROR_LOG"
    EXIT_CODE=$?
else
    echo "Unknown rule: $RULE" >&2
    exit 1
fi

# Check if command failed
if [ $EXIT_CODE -ne 0 ]; then
    echo "Command failed with exit code $EXIT_CODE" >&2
    ERROR_CONTENT=$(cat "$ERROR_LOG" | sed 's/"/\\"/g' | tr -d '\n')
    
    # Log the error to regression results
    LOG_ENTRY="{\"part\":\"$PART\",\"rule\":\"$RULE\",\"input\":\"$INPUT_FILE\",\"output\":\"$OUTPUT_FILE\",\"error\":\"$ERROR_CONTENT\",\"timestamp\":\"$TIMESTAMP\",\"handler\":\"meta_agent\"}"
    
    # Ensure regression_results.json exists
    mkdir -p ../../../../../../../../build
    if [ ! -f ../../../../../../../../build/regression_results.json ]; then
        echo "[]" > ../../../../../../../../build/regression_results.json
    fi
    
    # Append the log entry using jq if available, or simple append
    if command -v jq >/dev/null 2>&1; then
        jq --argjson entry "$LOG_ENTRY" '. += [$entry]' ../../../../../../../../build/regression_results.json > ../../../../../../../../build/regression_results.tmp
        mv ../../../../../../../../build/regression_results.tmp ../../../../../../../../build/regression_results.json
    else
        echo "$LOG_ENTRY" >> ../../../../../../../../build/regression_results.json
    fi
    
    echo "Error logged to ../../../../../../../../build/regression_results.json" >&2
    
    # Invoke meta-agent in background
    echo "Invoking meta-agent for error diagnosis..." >&2
    ../../../../../../scripts/meta_agent.sh "$PART" "$RULE" "$INPUT_FILE" "$OUTPUT_FILE" "$ERROR_LOG" &
    
    # Exit with original error code
    exit $EXIT_CODE
fi

echo "Command completed successfully" >&2
exit 0