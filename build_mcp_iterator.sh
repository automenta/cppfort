#!/bin/bash
# Build MCP Iterator for Regression Testing
# Efficiently runs regression tests with MCP debugging capabilities

set -e

# Configuration
MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
REGRESSION_DIR="src/test/regression-tests"
BUILD_DIR="build"
RESULTS_JSON="$BUILD_DIR/regression_results.json"
DEBUG_TRACES_DIR="$BUILD_DIR/debug_traces"
TEST_OUTPUT_DIR="$BUILD_DIR/test-results"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Ensure directories exist
mkdir -p "$DEBUG_TRACES_DIR" "$TEST_OUTPUT_DIR"

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
log_debug() { echo -e "${BLUE}[DEBUG]${NC} $1"; }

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
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --mcp          Enable MCP debugging for tests"
    echo "  --traditional  Run tests without MCP (default)"
    echo "  --help         Show this help message"
    exit 1
}

# Main execution
main() {
    local use_mcp=false
    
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
            --help)
                usage
                ;;
            *)
                log_error "Unknown option: $1"
                usage
                ;;
        esac
    done
    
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
}

# Execute main function
main "$@"