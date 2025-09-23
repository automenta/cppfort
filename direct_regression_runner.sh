#!/bin/bash
# Direct Stage1 Regression Runner - MCP-Independent
# Runs regression tests directly without MCP mediation
# Falls back to MCP only for debugging failures

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

# Configuration
TRANSPILER_PATH="${TRANSPILER_PATH:-build/stage1_transpiler}"
TEST_DIR="${TEST_DIR:-src/test/regression-tests}"
RESULTS_DIR="build/direct_regression_$(date +%Y%m%d_%H%M%S)"
PARALLEL_JOBS="${PARALLEL_JOBS:-4}"
USE_MCP_DEBUG="${USE_MCP_DEBUG:-false}"

# Statistics
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0
SKIPPED_TESTS=0

# Create results directory
mkdir -p "$RESULTS_DIR"

# Find or build transpiler
find_transpiler() {
    # If TRANSPILER_PATH was provided and is executable, respect it
    if [[ -n "${TRANSPILER_PATH:-}" ]] && [[ -x "$TRANSPILER_PATH" ]]; then
        echo -e "${GREEN}Using provided transpiler: $TRANSPILER_PATH${NC}"
        return 0
    fi
    local candidates=(
        "./cpp2g"
        "./build/cpp2g"
        "./build/stage1_transpiler"
        "./build/bootstrap_transpiler"
        "/usr/local/bin/cppfront"
    )

    for candidate in "${candidates[@]}"; do
        if [[ -x "$candidate" ]]; then
            TRANSPILER_PATH="$candidate"
            echo -e "${GREEN}Found transpiler: $TRANSPILER_PATH${NC}"
            return 0
        fi
    done

    echo -e "${YELLOW}No transpiler found. Attempting to build...${NC}"
    if ninja stage1_transpiler 2>/dev/null; then
        TRANSPILER_PATH="./build/stage1_transpiler"
        return 0
    fi

    echo -e "${RED}Failed to find or build transpiler${NC}"
    return 1
}

# Direct test execution (no MCP)
run_test_direct() {
    local test_file=$1
    local test_name=$(basename "$test_file" .cpp2)
    local output_file="$RESULTS_DIR/${test_name}.cpp"
    local log_file="$RESULTS_DIR/${test_name}.log"
    local error_file="$RESULTS_DIR/${test_name}.err"

    echo -n "  Testing $test_name... "

    # Run transpiler. Some transpiler builds print generated C++ to stdout
    # so capture stdout into the expected output file. stderr goes to error_file.
    if timeout 5s "$TRANSPILER_PATH" "$test_file" > "$output_file" 2> "$error_file"; then
        # Mirror output into the log for diagnostics
        if [[ -s "$output_file" ]]; then
            cp "$output_file" "$log_file" 2>/dev/null || true
            # Optional: compile the output to verify it's valid C++
            if command -v g++ &> /dev/null; then
                if g++ -std=c++20 -fsyntax-only "$output_file" 2>> "$error_file"; then
                    echo -e "${GREEN}PASS${NC}"
                    ((PASSED_TESTS++))
                    return 0
                else
                    echo -e "${RED}FAIL (invalid C++)${NC}"
                    ((FAILED_TESTS++))
                    return 1
                fi
            else
                echo -e "${GREEN}PASS (transpiled)${NC}"
                ((PASSED_TESTS++))
                return 0
            fi
        else
            echo -e "${RED}FAIL (no output)${NC}"
            ((FAILED_TESTS++))
            return 1
        fi
    else
        echo -e "${RED}FAIL (transpiler error)${NC}"
        ((FAILED_TESTS++))
        return 1
    fi
}

# MCP debug fallback for failed tests
debug_with_mcp() {
    local test_file=$1

    if [[ "$USE_MCP_DEBUG" != "true" ]]; then
        return 0
    fi

    echo -e "${YELLOW}    Starting MCP debug for: $test_file${NC}"

    # Only invoke MCP for specific failure analysis
    local mcp_server="./build/mcp_debug_server"
    if [[ ! -x "$mcp_server" ]]; then
        echo -e "${YELLOW}    MCP debug server not available${NC}"
        return 1
    fi

    local session_id="debug-$(date +%s)"
    echo "{\"cmd\":\"init\",\"session\":\"$session_id\"}" | "$mcp_server" > /dev/null
    echo "{\"cmd\":\"load\",\"sess\":\"$session_id\",\"source\":\"$test_file\"}" | "$mcp_server"
    echo "{\"cmd\":\"teardown\",\"sess\":\"$session_id\"}" | "$mcp_server" > /dev/null
}

# Parallel test execution
run_tests_parallel() {
    local test_files=("$@")
    local pids=()

    for test_file in "${test_files[@]}"; do
        # Limit parallel jobs
        while (( ${#pids[@]} >= PARALLEL_JOBS )); do
            for i in "${!pids[@]}"; do
                if ! kill -0 "${pids[$i]}" 2>/dev/null; then
                    unset 'pids[$i]'
                fi
            done
            pids=("${pids[@]}")  # Reindex array
            sleep 0.1
        done

        # Start test in background
        (
            run_test_direct "$test_file"
            if [[ $? -ne 0 ]] && [[ "$USE_MCP_DEBUG" == "true" ]]; then
                debug_with_mcp "$test_file"
            fi
        ) &
        pids+=($!)
        ((TOTAL_TESTS++))
    done

    # Wait for remaining jobs
    for pid in "${pids[@]}"; do
        wait "$pid" 2>/dev/null || true
    done
}

# Generate summary report
generate_report() {
    local report_file="$RESULTS_DIR/summary.md"
    local pass_rate=0

    if (( TOTAL_TESTS > 0 )); then
        pass_rate=$(( PASSED_TESTS * 100 / TOTAL_TESTS ))
    fi

    cat > "$report_file" <<EOF
# Direct Regression Test Report

## Summary
- **Total Tests**: $TOTAL_TESTS
- **Passed**: $PASSED_TESTS ($pass_rate%)
- **Failed**: $FAILED_TESTS
- **Skipped**: $SKIPPED_TESTS
- **Timestamp**: $(date)
- **Transpiler**: $TRANSPILER_PATH

## Configuration
- Parallel Jobs: $PARALLEL_JOBS
- MCP Debug: $USE_MCP_DEBUG
- Results Directory: $RESULTS_DIR

## Failed Tests
EOF

    if (( FAILED_TESTS > 0 )); then
        for err_file in "$RESULTS_DIR"/*.err; do
            if [[ -s "$err_file" ]]; then
                local test_name=$(basename "$err_file" .err)
                echo "### $test_name" >> "$report_file"
                echo '```' >> "$report_file"
                head -20 "$err_file" >> "$report_file"
                echo '```' >> "$report_file"
                echo "" >> "$report_file"
            fi
        done
    else
        echo "None - all tests passed!" >> "$report_file"
    fi

    echo -e "${GREEN}Report generated: $report_file${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}=== Direct Stage1 Regression Runner ===${NC}"
    echo -e "${BLUE}MCP-Independent Testing with Optional Debug Fallback${NC}\n"

    # Find transpiler
    if ! find_transpiler; then
        echo -e "${RED}Cannot proceed without transpiler${NC}"
        exit 1
    fi

    # Find test files
    local test_files=()
    if [[ -d "$TEST_DIR" ]]; then
        mapfile -t test_files < <(find "$TEST_DIR" -name "*.cpp2" -type f | sort)
    else
        # Fallback: find any .cpp2 files that look like tests
        mapfile -t test_files < <(find . -name "*test*.cpp2" -o -name "*regression*.cpp2" | head -20)
    fi

    if [[ ${#test_files[@]} -eq 0 ]]; then
        echo -e "${YELLOW}No test files found${NC}"
        exit 0
    fi

    echo -e "${BLUE}Found ${#test_files[@]} test files${NC}\n"

    # Run tests
    if [[ "$PARALLEL_JOBS" -gt 1 ]]; then
        echo -e "${BLUE}Running tests in parallel (${PARALLEL_JOBS} jobs)...${NC}\n"
        run_tests_parallel "${test_files[@]}"
    else
        echo -e "${BLUE}Running tests sequentially...${NC}\n"
        for test_file in "${test_files[@]}"; do
            ((TOTAL_TESTS++))
            run_test_direct "$test_file"
            if [[ $? -ne 0 ]] && [[ "$USE_MCP_DEBUG" == "true" ]]; then
                debug_with_mcp "$test_file"
            fi
        done
    fi

    # Generate report
    echo ""
    generate_report

    # Exit code based on failures
    if (( FAILED_TESTS > 0 )); then
        echo -e "\n${RED}Regression testing failed with $FAILED_TESTS failures${NC}"
        exit 1
    else
        echo -e "\n${GREEN}All regression tests passed!${NC}"
        exit 0
    fi
}

# Command line interface
case "${1:-run}" in
    "run")
        main
        ;;
    "debug")
        USE_MCP_DEBUG=true
        main
        ;;
    "sequential")
        PARALLEL_JOBS=1
        main
        ;;
    "help")
        echo "Usage: $0 [run|debug|sequential|help]"
        echo ""
        echo "Options:"
        echo "  run        - Run tests in parallel without MCP (default)"
        echo "  debug      - Run tests with MCP debugging for failures"
        echo "  sequential - Run tests one at a time"
        echo "  help       - Show this help message"
        echo ""
        echo "Environment variables:"
        echo "  TRANSPILER_PATH - Path to cpp2 transpiler"
        echo "  TEST_DIR        - Directory containing test files"
        echo "  PARALLEL_JOBS   - Number of parallel test jobs (default: 4)"
        echo "  USE_MCP_DEBUG   - Enable MCP debugging (true/false)"
        ;;
    *)
        echo "Unknown command: $1"
        exit 1
        ;;
esac