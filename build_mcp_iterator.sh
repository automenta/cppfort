#!/bin/bash
# Adaptive MCP Build Iterator - Forward/Retry/Backward navigation with LCEL
# Intelligently navigates build issues using LCEL to decide resolution strategy

set -e

# Configuration
MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
REGRESSION_DIR="src/test/regression-tests"
BUILD_DIR="build"
RESULTS_JSON="$BUILD_DIR/regression_results.json"
DEBUG_TRACES_DIR="$BUILD_DIR/debug_traces"
TEST_OUTPUT_DIR="$BUILD_DIR/test-results"
ITERATOR_DIR="$BUILD_DIR/mcp_iterator"
NVIDIA_API_KEY="${NVIDIA_API_KEY:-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}"

# Iterator state
CURRENT_TARGET=""
ITERATION_COUNT=0
MAX_ITERATIONS=10
STRATEGY_HISTORY=()

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Ensure directories exist
mkdir -p "$DEBUG_TRACES_DIR" "$TEST_OUTPUT_DIR" "$ITERATOR_DIR"

log_info() { echo -e "${GREEN}[ITER-$ITERATION_COUNT]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[ITER-$ITERATION_COUNT]${NC} $1"; }
log_error() { echo -e "${RED}[ITER-$ITERATION_COUNT]${NC} $1"; }
log_debug() { echo -e "${BLUE}[ITER-$ITERATION_COUNT]${NC} $1"; }

# LCEL strategy decision engine
decide_iteration_strategy() {
    local issue_type="$1"
    local build_output="$2"
    local previous_strategies="$3"

    log_info "🤖 Consulting LCEL for iteration strategy..."

    local prompt="Adaptive build iterator for C++2 compiler. Choose strategy:

ISSUE: $issue_type
OUTPUT: $(echo "$build_output" | head -5)
TRIED: $previous_strategies

Strategies: FORWARD|RETRY|BACKWARD|LCEL_FIX|MCP_ADJUST|NINJA_REBUILD

JSON response: {\"strategy\": \"CHOSEN_STRATEGY\", \"reason\": \"why\"}"

    local response=$(curl -s -X POST "https://integrate.api.nvidia.com/v1/chat/completions" \
        -H "Authorization: Bearer $NVIDIA_API_KEY" \
        -H "Content-Type: application/json" \
        -d "{
            \"model\": \"moonshotai/kimi-k2-instruct-0905\",
            \"messages\": [{\"role\": \"user\", \"content\": \"$prompt\"}],
            \"temperature\": 0.3,
            \"max_tokens\": 256
        }" 2>/dev/null)

    if echo "$response" | jq -e '.choices[0].message.content' >/dev/null 2>&1; then
        local decision=$(echo "$response" | jq -r '.choices[0].message.content')
        local strategy=$(echo "$decision" | jq -r '.strategy // "RETRY"' 2>/dev/null || echo "RETRY")
        local reason=$(echo "$decision" | jq -r '.reason // "Default"' 2>/dev/null || echo "LCEL parsing failed")

        log_info "🎯 LCEL Decision: $strategy - $reason"
        echo "$strategy"
    else
        log_warn "🤖 LCEL decision failed, defaulting to RETRY"
        echo "RETRY"
    fi
}

# Adaptive iteration strategies
iterate_forward() {
    local target="$1"
    log_info "⏭️ FORWARD iteration on target: $target"
    ninja "$target" > "$ITERATOR_DIR/forward_$ITERATION_COUNT.log" 2>&1
}

iterate_retry() {
    local target="$1"
    log_info "🔄 RETRY iteration on target: $target"
    ninja -t clean "$target" 2>/dev/null || true
    sleep 1
    ninja "$target" > "$ITERATOR_DIR/retry_$ITERATION_COUNT.log" 2>&1
}

iterate_backward() {
    local target="$1"
    log_info "⏪ BACKWARD iteration - reducing scope"

    local simpler_targets=("tokenizer" "parser" "ast" "stage0")
    for simple_target in "${simpler_targets[@]}"; do
        log_info "📉 Trying simpler target: $simple_target"
        if ninja "$simple_target" > "$ITERATOR_DIR/backward_${simple_target}_$ITERATION_COUNT.log" 2>&1; then
            log_info "✅ Backward iteration found working target: $simple_target"
            CURRENT_TARGET="$simple_target"
            return 0
        fi
    done
    return 1
}

iterate_lcel_fix() {
    log_info "🧠 LCEL_FIX - Meta-debugging the LCEL system"
    local test_response=$(curl -s -X POST "https://integrate.api.nvidia.com/v1/chat/completions" \
        -H "Authorization: Bearer $NVIDIA_API_KEY" \
        -H "Content-Type: application/json" \
        -d '{"model": "moonshotai/kimi-k2-instruct-0905", "messages": [{"role": "user", "content": "Test"}], "temperature": 0.1, "max_tokens": 50}' 2>/dev/null)

    if echo "$test_response" | jq -e '.choices[0].message.content' >/dev/null 2>&1; then
        log_info "✅ LCEL connection is working"
        return 0
    else
        log_error "❌ LCEL connection failed"
        return 1
    fi
}

iterate_mcp_adjust() {
    log_info "🔧 MCP_ADJUST - Adjusting MCP server parameters"
    local mcp_test=$(echo '{"cmd":"init"}' | $MCP_SERVER 2>/dev/null)
    if echo "$mcp_test" | grep -q '"status":"ok"'; then
        log_info "✅ MCP server is responsive"
        return 0
    else
        log_error "❌ MCP server not responding"
        return 1
    fi
}

iterate_ninja_rebuild() {
    log_info "🏗️ NINJA_REBUILD - Rebuilding ninja configuration"
    cp build.ninja "$ITERATOR_DIR/build.ninja.backup_$ITERATION_COUNT" 2>/dev/null || true
    if [ -f "configure.sh" ]; then
        ./configure.sh > "$ITERATOR_DIR/ninja_rebuild_$ITERATION_COUNT.log" 2>&1
        return $?
    else
        log_warn "⚠️ No configure script found"
        return 1
    fi
}

# Check if MCP server exists, build if needed
ensure_mcp_server() {
    if [ ! -f "$MCP_SERVER" ]; then
        log_info "Building MCP debug server..."
        ninja -C src/main/cpp2/stage1/parts/mcp_debug_server || {
            log_error "Failed to build MCP server"
            exit 1
        }
    fi
}

# Get list of regression test files
get_regression_tests() {
    find "$REGRESSION_DIR" -name "*.cpp2" -type f | sort
}

# Run a single test with MCP debugging
run_test_with_mcp() {
    local test_file="$1"
    local test_name=$(basename "$test_file" .cpp2)
    local session_id="regression-$(date +%s)-$$"
    
    log_info "Running test: $test_name with MCP debugging"
    
    # Create MCP session commands
    local mcp_commands="[
        {\"cmd\":\"init\",\"client\":\"regression-test\",\"features\":[\"stepping\",\"watches\"]},
        {\"cmd\":\"load\",\"sess\":\"$session_id\",\"source\":\"$test_file\",\"entry\":\"main\"},
        {\"cmd\":\"break\",\"sess\":\"$session_id\",\"where\":\"main\"},
        {\"cmd\":\"continue\",\"sess\":\"$session_id\"},
        {\"cmd\":\"step\",\"sess\":\"$session_id\"},
        {\"cmd\":\"step\",\"sess\":\"$session_id\"},
        {\"cmd\":\"step\",\"sess\":\"$session_id\"},
        {\"cmd\":\"step\",\"sess\":\"$session_id\"},
        {\"cmd\":\"step\",\"sess\":\"$session_id\"},
        {\"cmd\":\"teardown\",\"sess\":\"$session_id\"}
    ]"
    
    # Execute MCP session
    echo "$mcp_commands" | $MCP_SERVER > "$TEST_OUTPUT_DIR/${test_name}_mcp_out.json" 2> "$TEST_OUTPUT_DIR/${test_name}_mcp_err.txt"
    
    # Check if debugging was successful
    if grep -q '"status":"ok"' "$TEST_OUTPUT_DIR/${test_name}_mcp_out.json"; then
        log_info "MCP debugging successful for $test_name"
        return 0
    else
        log_warn "MCP debugging issues for $test_name, check $TEST_OUTPUT_DIR/${test_name}_mcp_err.txt"
        return 1
    fi
}

# Run regression test without MCP (traditional way)
run_test_traditional() {
    local test_file="$1"
    local test_name=$(basename "$test_file" .cpp2)
    
    log_info "Running test: $test_name (traditional)"
    
    # Transpile with stage1
    local cpp_output="$BUILD_DIR/${test_name}.cpp"
    if ! timeout 10s "$BUILD_DIR/stage1_transpiler" "$test_file" -o "$cpp_output" 2> "$TEST_OUTPUT_DIR/${test_name}_transpile.stderr"; then
        log_warn "Transpilation failed for $test_name"
        return 1
    fi
    
    # Compile with g++
    local binary="$BUILD_DIR/$test_name"
    if ! timeout 30s g++-13 -std=c++20 -I src/main/cpp -I src/main/cpp2/stage1 "$cpp_output" -o "$binary" 2> "$TEST_OUTPUT_DIR/${test_name}_compile.stderr"; then
        log_warn "Compilation failed for $test_name"
        return 1
    fi
    
    # Run the test
    if timeout 10s "$binary" > "$TEST_OUTPUT_DIR/${test_name}_run.stdout" 2> "$TEST_OUTPUT_DIR/${test_name}_run.stderr"; then
        log_info "Test $test_name passed"
        return 0
    else
        log_warn "Test $test_name failed"
        return 1
    fi
}

# Run all regression tests
run_all_regression_tests() {
    local use_mcp=${1:-false}
    local test_files=($(get_regression_tests))
    local passed=0
    local failed=0
    local total=${#test_files[@]}
    
    log_info "Running $total regression tests..."
    
    # Initialize results JSON if it doesn't exist
    if [ ! -f "$RESULTS_JSON" ]; then
        echo '{"tests": []}' > "$RESULTS_JSON"
    fi
    
    for test_file in "${test_files[@]}"; do
        local test_name=$(basename "$test_file" .cpp2)
        local test_result="unknown"
        
        if [ "$use_mcp" = true ]; then
            if run_test_with_mcp "$test_file"; then
                test_result="pass"
                ((passed++))
            else
                test_result="fail"
                ((failed++))
            fi
        else
            if run_test_traditional "$test_file"; then
                test_result="pass"
                ((passed++))
            else
                test_result="fail"
                ((failed++))
            fi
        fi
        
        # Update results JSON
        local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
        local test_entry="{\"name\":\"$test_name\",\"result\":\"$test_result\",\"timestamp\":\"$timestamp\",\"mcp_enabled\":$use_mcp}"
        
        # Update JSON (simple approach - in production, we'd use jq for proper JSON manipulation)
        if [ "$test_result" = "pass" ]; then
            echo "$test_entry" >> "$RESULTS_JSON.tmp"
        else
            echo "$test_entry" >> "$RESULTS_JSON.tmp"
        fi
    done
    
    log_info "Regression testing complete: $passed passed, $failed failed out of $total tests"
    
    # Generate summary report
    echo "{
    \"summary\": {
        \"total_tests\": $total,
        \"passed\": $passed,
        \"failed\": $failed,
        \"mcp_enabled\": $use_mcp,
        \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\"
    }
}" > "$TEST_OUTPUT_DIR/regression_summary.json"
    
    # Show summary
    cat "$TEST_OUTPUT_DIR/regression_summary.json"
}

# Show usage
usage() {
    echo "Usage: $0 [options] [target]"
    echo "Options:"
    echo "  --mcp          Enable MCP debugging for tests"
    echo "  --traditional  Run tests without MCP (default)"
    echo "  --adaptive     Use adaptive LCEL-powered iteration"
    echo "  --help         Show this help message"
    echo "Targets:"
    echo "  all            Build all targets (default)"
    echo "  stage1         Build stage1 transpiler"
    echo "  tests          Build test suite"
    exit 1
}

# Adaptive iteration main loop
run_adaptive_iterator() {
    local initial_target="${1:-all}"
    CURRENT_TARGET="$initial_target"

    log_info "🚀 Starting adaptive MCP build iterator on target: $CURRENT_TARGET"

    while [ $ITERATION_COUNT -lt $MAX_ITERATIONS ]; do
        ITERATION_COUNT=$((ITERATION_COUNT + 1))
        log_info "🔄 Iteration $ITERATION_COUNT/$MAX_ITERATIONS - Target: $CURRENT_TARGET"

        # Try building current target
        local build_log_file="$ITERATOR_DIR/build_attempt_$ITERATION_COUNT.log"
        ninja "$CURRENT_TARGET" > "$build_log_file" 2>&1
        local build_result=$?
        local build_output=$(cat "$build_log_file")

        log_debug "Build output: $build_output"
        log_debug "Build result: $build_result"

        if [ $build_result -eq 0 ]; then
            log_info "🎉 Build succeeded on iteration $ITERATION_COUNT!"
            echo "✅ SUCCESS: Target '$CURRENT_TARGET' built after $ITERATION_COUNT iterations"
            return 0
        fi

        # Build failed - analyze and decide strategy
        log_warn "❌ Build failed on iteration $ITERATION_COUNT"

        # Determine issue type
        local issue_type="unknown"
        if echo "$build_output" | grep -q "error.*\.cpp2:"; then
            issue_type="compilation_error"
        elif echo "$build_output" | grep -q "ninja: error: unknown target"; then
            issue_type="unknown_target"
        elif echo "$build_output" | grep -q "ninja: error:"; then
            issue_type="ninja_config_error"
        elif echo "$build_output" | grep -q "No rule to make"; then
            issue_type="missing_target"
        elif echo "$build_output" | grep -q "No such file"; then
            issue_type="missing_file"
        fi

        log_debug "Detected issue type: $issue_type"

        # Get LCEL strategy decision
        local strategy=$(decide_iteration_strategy "$issue_type" "$build_output" "${STRATEGY_HISTORY[*]}")
        STRATEGY_HISTORY+=("$strategy")

        # Execute chosen strategy
        case "$strategy" in
            "FORWARD")    iterate_forward "$CURRENT_TARGET" ;;
            "RETRY")      iterate_retry "$CURRENT_TARGET" ;;
            "BACKWARD")   iterate_backward "$CURRENT_TARGET" ;;
            "LCEL_FIX")   iterate_lcel_fix ;;
            "MCP_ADJUST") iterate_mcp_adjust ;;
            "NINJA_REBUILD") iterate_ninja_rebuild ;;
            *)            iterate_retry "$CURRENT_TARGET" ;;
        esac

        sleep 1
    done

    log_error "❌ Build iterator exhausted $MAX_ITERATIONS iterations"
    echo "❌ FAILURE: Could not build '$initial_target' after $MAX_ITERATIONS iterations"
    echo "🔍 Strategy history: ${STRATEGY_HISTORY[*]}"
    return 1
}

# Show iterator status
show_iterator_status() {
    echo "📊 Adaptive MCP Build Iterator Status:"
    echo "   Target: $CURRENT_TARGET"
    echo "   Iteration: $ITERATION_COUNT/$MAX_ITERATIONS"
    echo "   Strategies: ${STRATEGY_HISTORY[*]}"
    echo "   Logs: $ITERATOR_DIR/"
}

# Main execution
main() {
    local use_mcp=false
    local use_adaptive=false
    
    local target="all"

    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --mcp)
                use_mcp=true
                shift
                ;;
            --traditional)
                use_mcp=false
                shift
                ;;
            --adaptive)
                use_adaptive=true
                shift
                ;;
            --help)
                usage
                ;;
            -*)
                log_error "Unknown option: $1"
                usage
                ;;
            *)
                target="$1"
                shift
                ;;
        esac
    done
    
    if [ "$use_adaptive" = true ]; then
        echo "🎯 Adaptive MCP Build Iterator"
        echo "   Target: $target"
        echo "   Max iterations: $MAX_ITERATIONS"
        echo "   LCEL model: moonshotai/kimi-k2-instruct-0905"
        echo ""

        run_adaptive_iterator "$target"
        RESULT=$?
        echo ""
        show_iterator_status
        exit $RESULT
    else
        log_info "=== Build MCP Iterator for Regression Testing ==="

        # Ensure prerequisites
        ensure_mcp_server

        # Check if stage1_transpiler exists
        if [ ! -f "$BUILD_DIR/stage1_transpiler" ]; then
            log_error "stage1_transpiler not found. Please build it first."
            exit 1
        fi

        # Run tests
        if [ "$use_mcp" = true ]; then
            log_info "Running regression tests with MCP debugging enabled"
            run_all_regression_tests true
        else
            log_info "Running regression tests in traditional mode"
            run_all_regression_tests false
        fi

        log_info "Regression testing complete. Results in $RESULTS_JSON"
    fi
}

# Execute main function
main "$@"