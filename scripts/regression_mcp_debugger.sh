#!/bin/bash
# regression_mcp_debugger.sh - LCEL-powered MCP debugging wrapper like gdb
# Wraps any compilation command and opens MCP turn-taking debugging on errors

# Configuration
WORKSPACE_ROOT="/Users/jim/work/cppfort"
BUILD_DIR="$WORKSPACE_ROOT/build"
MCP_DEBUG_DIR="$BUILD_DIR/mcp_debug_live"

# If called without arguments, wrap the current build process
if [ $# -eq 0 ]; then
    # Default: wrap the regression test runner
    WRAPPED_CMD="./scripts/ci_test_harness.sh"
else
    # Use provided command
    WRAPPED_CMD="$*"
fi

# NVIDIA API Configuration for LCEL analysis
NVIDIA_API_KEY="${NVIDIA_API_KEY:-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}"
LCEL_MODEL="moonshotai/kimi-k2-instruct-0905"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_debug() { echo -e "${BLUE}[DEBUG]${NC} $1"; }

# Setup debug environment
setup_debug_env() {
    log_info "Setting up MCP regression debug environment..."

    mkdir -p "$MCP_DEBUG_DIR"
    mkdir -p "$MCP_DEBUG_DIR/sessions"
    mkdir -p "$MCP_DEBUG_DIR/traces"
    mkdir -p "$MCP_DEBUG_DIR/fixes"

    # Ensure MCP server is available
    local mcp_server="$WORKSPACE_ROOT/src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
    if [ ! -x "$mcp_server" ]; then
        log_error "MCP debug server not found: $mcp_server"
        log_error "Please build the MCP server first"
        exit 1
    fi

    log_info "MCP debug environment ready at $MCP_DEBUG_DIR"
}

# Run wrapped command and capture errors in real-time
run_with_mcp_debugging() {
    log_info "Running: $WRAPPED_CMD"
    log_info "MCP debugging will trigger on compilation errors..."

    mkdir -p "$MCP_DEBUG_DIR"

    # Run the command and capture output
    local output_file="$MCP_DEBUG_DIR/build_output.log"
    local error_count=0

    # Monitor the command output in real-time
    "$WRAPPED_CMD" 2>&1 | while IFS= read -r line; do
        echo "$line" | tee -a "$output_file"

        # Check for compilation errors
        if echo "$line" | grep -qE "(error|Error|failed|FAILED)"; then
            error_count=$((error_count + 1))

            # Extract context from error line
            local error_context=$(echo "$line" | grep -oE "[^:]*\.cpp2?:[0-9]+:" || echo "")

            if [ -n "$error_context" ]; then
                local source_file=$(echo "$error_context" | cut -d':' -f1)
                local line_num=$(echo "$error_context" | cut -d':' -f2)

                log_warn "🔍 Compilation error detected in $source_file:$line_num"

                # Trigger MCP debugging session
                open_mcp_debug_session "$source_file" "$line_num" "$line" "$error_count" &
            fi
        fi
    done

    local exit_code=$?

    if [ $exit_code -ne 0 ]; then
        log_info "⚡ Build failed - MCP debugging sessions opened for errors"
        log_info "Check $MCP_DEBUG_DIR for debug sessions"
    else
        log_info "✅ Build succeeded - no MCP debugging needed"
    fi

    return $exit_code
}

# Generate LCEL context for turn-taking cooperative debugging
generate_lcel_debug_context() {
    local test_file="$1"
    local test_index="$2"
    local total_tests="$3"

    TIMESTAMP=$(date +%s%N)
    SESSION_HASH=$(echo "$test_file" | md5sum | cut -d' ' -f1 | head -c8)
    CONTEXT_ID="lcel-regress-$SESSION_HASH-$test_index-of-$total_tests"

    cat > "$MCP_DEBUG_DIR/lcel_context_$test_index.json" << EOF
{
    "context_id": "$CONTEXT_ID",
    "turn": 0,
    "cooperative": true,
    "test_file": "$test_file",
    "test_index": $test_index,
    "total_tests": $total_tests,
    "mcp_session_type": "regression_debug",
    "lcel_model": "$LCEL_MODEL",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

    echo "$CONTEXT_ID"
}

# Send error to NVIDIA/Kimi for LCEL analysis
analyze_with_lcel() {
    local error_json="$1"
    local context_id="$2"

    log_debug "Sending error to NVIDIA/Kimi for LCEL analysis..."

    # Prepare analysis prompt
    local source_preview=$(jq -r '.cpp2_source' "$error_json" 2>/dev/null | head -20 | tr '\n' ' ')
    local error_msg=$(jq -r '.error_message' "$error_json" 2>/dev/null)

    local prompt="Analyze this CPPFort/C++2 parsing failure:

Source code preview: $source_preview

Error: $error_msg

Provide:
1. Root cause (tokenizer/parser/semantic issue)
2. Specific grammar rule that's missing or broken
3. Exact fix for src/main/cpp/syntax/tokenizer.h or parser
4. Test validation approach

Keep response concise and actionable."

    # Call NVIDIA API
    local response=$(curl -s -X POST "https://integrate.api.nvidia.com/v1/chat/completions" \
        -H "Authorization: Bearer $NVIDIA_API_KEY" \
        -H "Content-Type: application/json" \
        -d "{
            \"model\": \"$LCEL_MODEL\",
            \"messages\": [{\"role\": \"user\", \"content\": \"$prompt\"}],
            \"temperature\": 0.2,
            \"max_tokens\": 1024
        }" 2>/dev/null)

    if [ $? -eq 0 ] && echo "$response" | jq -e '.choices[0].message.content' >/dev/null 2>&1; then
        local analysis=$(echo "$response" | jq -r '.choices[0].message.content')
        log_debug "LCEL analysis received (${#analysis} chars)"
        echo "$analysis"
    else
        log_warn "LCEL API call failed, using fallback analysis"
        echo "FALLBACK ANALYSIS: Grammar issue detected in $source_preview. Error: $error_msg. Requires manual parser inspection."
    fi
}

# Debug single regression test with MCP session
debug_single_test() {
    local test_file="$1"
    local test_index="$2"
    local total_tests="$3"

    log_info "[$test_index/$total_tests] Debugging: $test_file"

    # Generate LCEL context
    local context_id=$(generate_lcel_debug_context "$test_file" "$test_index" "$total_tests")

    # Check if test file exists
    if [ ! -f "$test_file" ]; then
        log_warn "Test file not found: $test_file"
        return
    fi

    local session_dir="$MCP_DEBUG_DIR/sessions/session_$test_index"
    mkdir -p "$session_dir"

    local error_json="$session_dir/error.json"
    local trace_file="$session_dir/mcp_trace.json"
    local analysis_file="$session_dir/lcel_analysis.txt"

    # Try to transpile and capture error
    local output_file="$session_dir/debug_output.cpp"
    local error_output=""

    log_debug "Attempting transpilation..."
    if error_output=$(timeout 10s "$STAGE1_BIN" "$test_file" -o "$output_file" 2>&1); then
        log_debug "Transpilation succeeded, trying C++ compilation..."
        if error_output=$(timeout 10s g++-13 -std=c++20 -I"$WORKSPACE_ROOT/src/main/cpp" "$output_file" -o "$session_dir/test_binary" 2>&1); then
            log_warn "Both transpilation and compilation succeeded - test may be fixed"
            return
        fi
    fi

    # Create error context JSON
    cat > "$error_json" << EOF
{
    "test_file": "$test_file",
    "context_id": "$context_id",
    "error_output": "$(echo "$error_output" | jq -R -s .)",
    "cpp2_source": $(cat "$test_file" | jq -R -s .),
    "cpp_output": $(cat "$output_file" 2>/dev/null | jq -R -s . || echo '""'),
    "error_message": "$(echo "$error_output" | grep -E "(error|Error)" | head -1 | jq -R -s .)",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

    # Start MCP session for detailed debugging
    local mcp_server="$WORKSPACE_ROOT/src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
    local mcp_fifo="$session_dir/mcp_fifo"
    local mcp_response="$session_dir/mcp_response.txt"

    rm -f "$mcp_fifo" "$mcp_response" 2>/dev/null || true
    mkfifo "$mcp_fifo" 2>/dev/null || return

    # Start MCP server in background
    "$mcp_server" < "$mcp_fifo" > "$mcp_response" 2>&1 &
    local mcp_pid=$!

    sleep 0.1

    # Quick MCP session for trace capture
    if kill -0 $mcp_pid 2>/dev/null; then
        local session_id="regress-$test_index-$(date +%s)"

        # Send MCP commands
        echo '{"cmd":"init"}' > "$mcp_fifo"
        sleep 0.05
        echo "{\"cmd\":\"load\",\"sess\":\"$session_id\",\"source\":\"$test_file\",\"entry\":\"main\"}" > "$mcp_fifo"
        sleep 0.05
        echo "{\"cmd\":\"step\",\"sess\":\"$session_id\"}" > "$mcp_fifo"
        sleep 0.05
        echo "{\"cmd\":\"teardown\",\"sess\":\"$session_id\"}" > "$mcp_fifo"
        sleep 0.1

        # Capture MCP trace
        if [ -f "$mcp_response" ]; then
            cp "$mcp_response" "$trace_file"
            log_debug "MCP trace captured"
        fi

        kill $mcp_pid 2>/dev/null || true
    fi

    rm -f "$mcp_fifo" "$mcp_response"

    # Get LCEL analysis
    local lcel_analysis=$(analyze_with_lcel "$error_json" "$context_id")
    echo "$lcel_analysis" > "$analysis_file"

    log_info "[$test_index/$total_tests] Debug complete - Context: $context_id"

    # Extract key insights for summary
    echo "$test_file|$context_id|$(echo "$lcel_analysis" | head -2 | tr '\n' ' ')" >> "$MCP_DEBUG_DIR/debug_summary.txt"
}

# Process all failing tests with MCP debugging
process_all_failing_tests() {
    log_info "Starting systematic MCP debugging of failing regression tests..."

    local failing_tests_file="$MCP_DEBUG_DIR/failing_tests.txt"
    local total_tests=$(wc -l < "$failing_tests_file")
    local test_index=0

    # Clear previous summary
    echo "test_file|context_id|analysis_preview" > "$MCP_DEBUG_DIR/debug_summary.txt"

    while IFS= read -r test_file; do
        test_index=$((test_index + 1))

        # Skip empty lines
        [ -n "$test_file" ] || continue

        debug_single_test "$test_file" "$test_index" "$total_tests"

        # Brief pause to avoid overwhelming the system
        [ $((test_index % 10)) -eq 0 ] && sleep 0.5

        # Progress indicator
        [ $((test_index % 25)) -eq 0 ] && log_info "Progress: $test_index/$total_tests tests debugged"

    done < "$failing_tests_file"

    log_info "Completed debugging $test_index regression tests"
}

# Generate consolidated debugging report
generate_debug_report() {
    log_info "Generating consolidated debugging report..."

    local report_file="$MCP_DEBUG_DIR/regression_debug_report.md"

    cat > "$report_file" << EOF
# MCP Regression Debug Report

Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)
Total Tests Debugged: $(wc -l < "$MCP_DEBUG_DIR/debug_summary.txt")
Debug Sessions: $MCP_DEBUG_DIR/sessions/

## Summary of Issues

$(tail -n +2 "$MCP_DEBUG_DIR/debug_summary.txt" | head -20)

## LCEL Analysis Patterns

Most common issues found:
$(find "$MCP_DEBUG_DIR/sessions" -name "lcel_analysis.txt" -exec grep -l "tokenizer" {} \; | wc -l) tokenizer issues
$(find "$MCP_DEBUG_DIR/sessions" -name "lcel_analysis.txt" -exec grep -l "parser" {} \; | wc -l) parser grammar issues
$(find "$MCP_DEBUG_DIR/sessions" -name "lcel_analysis.txt" -exec grep -l "semantic" {} \; | wc -l) semantic analysis issues

## Next Steps

1. Review session traces in: $MCP_DEBUG_DIR/sessions/
2. Apply top priority fixes identified by LCEL analysis
3. Re-run regression tests to validate improvements
4. Iterate on remaining failures

## MCP Integration Success

- MCP sessions created: $(find "$MCP_DEBUG_DIR/sessions" -name "mcp_trace.json" | wc -l)
- LCEL analyses completed: $(find "$MCP_DEBUG_DIR/sessions" -name "lcel_analysis.txt" | wc -l)
- Turn-taking contexts generated: $(find "$MCP_DEBUG_DIR" -name "lcel_context_*.json" | wc -l)

EOF

    log_info "Debug report generated: $report_file"
    echo "$report_file"
}

# Main execution
main() {
    log_info "🔬 Starting LCEL-powered MCP regression debugging"
    log_info "Using NVIDIA/Kimi model: $LCEL_MODEL"

    setup_debug_env
    load_failing_tests
    process_all_failing_tests

    local report_file=$(generate_debug_report)

    log_info "✅ MCP regression debugging complete!"
    log_info "📊 Debug report: $report_file"
    log_info "🗂️  Session details: $MCP_DEBUG_DIR/sessions/"
    log_info "📋 Summary: $MCP_DEBUG_DIR/debug_summary.txt"

    # Quick stats
    local sessions_created=$(find "$MCP_DEBUG_DIR/sessions" -name "error.json" | wc -l)
    local lcel_analyses=$(find "$MCP_DEBUG_DIR/sessions" -name "lcel_analysis.txt" | wc -l)

    log_info "📈 Statistics: $sessions_created debug sessions, $lcel_analyses LCEL analyses"
}

# Run if executed directly
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi