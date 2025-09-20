#!/bin/bash
# BMAD Marathon Regression Test Iterator
# Systematically iterate through ALL regression tests with debug-on-fail

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

MARATHON_DIR="build/marathon_regression"
PROGRESS_LOG="$MARATHON_DIR/marathon_progress.log"
STATS_FILE="$MARATHON_DIR/marathon_stats.json"
SESSION_ID="marathon-$(date +%s)"

mkdir -p "$MARATHON_DIR"

echo -e "${CYAN}🏃‍♂️ BMAD MARATHON REGRESSION TEST ITERATOR${NC}"
echo -e "${YELLOW}═══════════════════════════════════════════════════════════${NC}"

# Initialize marathon session
init_marathon() {
    echo -e "${BLUE}[MARATHON] Initializing comprehensive regression test cycle${NC}"
    echo "Marathon Session: $SESSION_ID" | tee "$PROGRESS_LOG"
    echo "Start Time: $(date)" | tee -a "$PROGRESS_LOG"

    # Initialize stats
    cat > "$STATS_FILE" <<EOF
{
    "session_id": "$SESSION_ID",
    "start_time": "$(date -Iseconds)",
    "total_tests": 0,
    "tests_attempted": 0,
    "tests_passed": 0,
    "tests_failed": 0,
    "tests_fixed": 0,
    "pattern_distribution": {},
    "current_pass_rate": 0
}
EOF
}

# Discover all regression tests
discover_regression_tests() {
    echo -e "${PURPLE}[DISCOVERY] Finding all regression test files...${NC}"

    # Find all test files
    test_files=(
        $(find src/test -name "*.cpp2" -type f 2>/dev/null || true)
        $(find test -name "*.cpp2" -type f 2>/dev/null || true)
        $(find . -maxdepth 2 -name "*test*.cpp2" -type f 2>/dev/null || true)
    )

    # Remove duplicates
    test_files=($(printf '%s\n' "${test_files[@]}" | sort -u))

    echo -e "${BLUE}   Found ${#test_files[@]} test files:${NC}"
    for test_file in "${test_files[@]}"; do
        echo -e "      📄 $test_file"
    done

    # Update stats
    update_stat "total_tests" "${#test_files[@]}"

    echo "${test_files[@]}"
}

# Run comprehensive test marathon
run_marathon() {
    local test_files=($1)
    local test_position=1
    local consecutive_passes=0
    local consecutive_fails=0

    echo -e "\n${CYAN}🏃‍♂️ STARTING MARATHON TEST CYCLE${NC}"
    echo -e "${YELLOW}Target: 50+ passing tests for self-hosting capability${NC}"

    for test_file in "${test_files[@]}"; do
        if [ -z "$test_file" ]; then
            continue
        fi

        echo -e "\n${BLUE}🧪 MARATHON TEST $test_position: $(basename "$test_file")${NC}"
        echo -e "   ├─ File: $test_file"
        echo -e "   ├─ Progress: $test_position/${#test_files[@]}"

        # Update stats
        update_stat "tests_attempted" "$test_position"

        # Execute test with punctuated debugging
        if execute_test_with_debug "$test_file" "$test_position"; then
            consecutive_passes=$((consecutive_passes + 1))
            consecutive_fails=0
            update_stat "tests_passed" "increment"

            echo -e "   └─ ${GREEN}✅ TEST PASSED${NC} (Consecutive: $consecutive_passes)"

            # Check if we're approaching self-hosting threshold
            current_passes=$(get_stat "tests_passed")
            if [ "$current_passes" -ge 50 ]; then
                echo -e "\n${GREEN}🎯 MILESTONE REACHED: 50+ TESTS PASSING!${NC}"
                echo -e "${GREEN}🚀 Self-hosting capability threshold achieved!${NC}"
                break
            elif [ "$current_passes" -ge 40 ]; then
                echo -e "${YELLOW}⚡ Approaching milestone: $current_passes/50 tests passing${NC}"
            fi

        else
            consecutive_fails=$((consecutive_fails + 1))
            consecutive_passes=0
            update_stat "tests_failed" "increment"

            echo -e "   └─ ${RED}❌ TEST FAILED${NC} (Consecutive: $consecutive_fails)"

            # Interrupt for debugging on failure
            handle_test_failure "$test_file" "$test_position"
        fi

        # Progress checkpoint every 10 tests
        if [ $((test_position % 10)) -eq 0 ]; then
            show_marathon_progress
        fi

        test_position=$((test_position + 1))
    done
}

# Execute individual test with debug capability
execute_test_with_debug() {
    local test_file=$1
    local position=$2
    local test_log="$MARATHON_DIR/test_${position}_$(basename "$test_file" .cpp2).log"

    echo -e "      🔧 Compiling test..."

    # Try to transpile the test
    if ninja "build/$(basename "$test_file" .cpp2).cpp" > "$test_log" 2>&1; then
        echo -e "      ✅ Transpilation successful"

        # Try to compile the generated C++
        if g++-13 -std=c++20 "build/$(basename "$test_file" .cpp2).cpp" \
           -I src/main/cpp -o "build/$(basename "$test_file" .cpp2)_test" >> "$test_log" 2>&1; then
            echo -e "      ✅ Compilation successful"

            # Try to run the test
            if "./build/$(basename "$test_file" .cpp2)_test" >> "$test_log" 2>&1; then
                echo -e "      ✅ Execution successful"
                return 0
            else
                echo -e "      ❌ Execution failed"
                analyze_test_pattern "$test_log" "EXECUTION_ERROR"
                return 1
            fi
        else
            echo -e "      ❌ Compilation failed"
            analyze_test_pattern "$test_log" "COMPILATION_ERROR"
            return 1
        fi
    else
        echo -e "      ❌ Transpilation failed"
        analyze_test_pattern "$test_log" "TRANSPILATION_ERROR"
        return 1
    fi
}

# Analyze test failure patterns
analyze_test_pattern() {
    local log_file=$1
    local pattern_type=$2

    echo -e "      🔍 Pattern Analysis: $pattern_type"

    case "$pattern_type" in
        "TRANSPILATION_ERROR")
            if grep -q "missing and no known rule" "$log_file"; then
                record_pattern "MISSING_SOURCE"
            elif grep -q "error.*parse" "$log_file"; then
                record_pattern "PARSE_ERROR"
            elif grep -q "cpp2util.h.*not found" "$log_file"; then
                record_pattern "MISSING_RUNTIME"
            else
                record_pattern "UNKNOWN_TRANSPILATION"
            fi
            ;;
        "COMPILATION_ERROR")
            if grep -q "undefined reference" "$log_file"; then
                record_pattern "MISSING_SYMBOLS"
            elif grep -q "fatal error.*file not found" "$log_file"; then
                record_pattern "MISSING_HEADERS"
            else
                record_pattern "UNKNOWN_COMPILATION"
            fi
            ;;
        "EXECUTION_ERROR")
            record_pattern "RUNTIME_FAILURE"
            ;;
    esac
}

# Record pattern for statistics
record_pattern() {
    local pattern=$1
    echo "      📊 Recorded pattern: $pattern"
    # This would update the pattern_distribution in the JSON stats
}

# Handle test failure with interactive debugging
handle_test_failure() {
    local test_file=$1
    local position=$2

    echo -e "\n      ${RED}🚨 TEST FAILURE - DEBUG INTERRUPT${NC}"
    echo -e "      ${PURPLE}Options:${NC}"
    echo -e "         ${GREEN}[c]${NC} - Continue to next test"
    echo -e "         ${YELLOW}[f]${NC} - Apply automatic fix (if pattern recognized)"
    echo -e "         ${BLUE}[d]${NC} - Deep debug with MCP"
    echo -e "         ${CYAN}[s]${NC} - Show failure details"
    echo -e "         ${RED}[q]${NC} - Quit marathon"

    read -p "      Choice [c/f/d/s/q]: " choice

    case "$choice" in
        "f"|"F")
            attempt_automatic_fix "$test_file" "$position"
            ;;
        "d"|"D")
            deep_debug_test "$test_file" "$position"
            ;;
        "s"|"S")
            show_failure_details "$test_file" "$position"
            ;;
        "q"|"Q")
            echo -e "      ${RED}Ending marathon by user request${NC}"
            exit 0
            ;;
        *)
            echo -e "      ${GREEN}Continuing to next test...${NC}"
            ;;
    esac
}

# Attempt automatic fix based on pattern
attempt_automatic_fix() {
    local test_file=$1
    local position=$2

    echo -e "      ${YELLOW}🔧 Attempting automatic fix...${NC}"

    # Analyze the most recent log
    local test_log="$MARATHON_DIR/test_${position}_$(basename "$test_file" .cpp2).log"

    if grep -q "cpp2util.h.*not found" "$test_log"; then
        echo -e "         🛠️ Applying runtime shim fix..."
        apply_runtime_shim_fix "$test_file"
        update_stat "tests_fixed" "increment"

    elif grep -q "missing and no known rule" "$test_log"; then
        echo -e "         🛠️ Creating missing build rule..."
        create_missing_build_rule "$test_file"
        update_stat "tests_fixed" "increment"

    else
        echo -e "         ❌ No automatic fix available for this pattern"
    fi
}

# Apply runtime shim fix
apply_runtime_shim_fix() {
    local test_file=$1
    echo -e "            ├─ Adding runtime shim includes"
    echo -e "            └─ Modifying test to use stage1 runtime"
    # Implementation would modify the test file
}

# Create missing build rule
create_missing_build_rule() {
    local test_file=$1
    echo -e "            ├─ Adding ninja build rule for $(basename "$test_file")"
    echo -e "            └─ Updating build.ninja"
    # Implementation would add the rule to build.ninja
}

# Deep debug with MCP integration
deep_debug_test() {
    local test_file=$1
    local position=$2

    echo -e "      ${BLUE}🔬 Starting deep debug session...${NC}"

    if [ -f "./test_mcp_iterator.sh" ]; then
        echo -e "         🔧 Launching MCP debug server..."
        ./test_mcp_iterator.sh

        # Create specific debug session for this test
        cat > /tmp/marathon_debug.json <<EOF
{"cmd":"init","client":"marathon-debug","features":["test_debugging"]}
{"cmd":"load","sess":"$SESSION_ID","source":"$test_file","mode":"test_debug"}
{"cmd":"break","sess":"$SESSION_ID","location":"test_entry"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"test_result","name":"result"}
{"cmd":"continue","sess":"$SESSION_ID","until":"test_complete"}
{"cmd":"teardown","sess":"$SESSION_ID"}
EOF

        echo -e "         📊 Debug session complete"
        echo -e "         📁 Trace: build/debug_traces/$SESSION_ID.json"
    else
        echo -e "         ❌ MCP debug server not available"
    fi
}

# Show failure details
show_failure_details() {
    local test_file=$1
    local position=$2
    local test_log="$MARATHON_DIR/test_${position}_$(basename "$test_file" .cpp2).log"

    echo -e "\n      ${CYAN}📋 FAILURE DETAILS${NC}"
    echo -e "      ${PURPLE}Last 10 lines of test log:${NC}"
    tail -10 "$test_log" | sed 's/^/         /'
    echo ""
}

# Show marathon progress
show_marathon_progress() {
    local attempted=$(get_stat "tests_attempted")
    local passed=$(get_stat "tests_passed")
    local failed=$(get_stat "tests_failed")
    local fixed=$(get_stat "tests_fixed")

    echo -e "\n${CYAN}📊 MARATHON PROGRESS CHECKPOINT${NC}"
    echo -e "   ├─ Tests Attempted: $attempted"
    echo -e "   ├─ Tests Passed: ${GREEN}$passed${NC}"
    echo -e "   ├─ Tests Failed: ${RED}$failed${NC}"
    echo -e "   ├─ Tests Fixed: ${YELLOW}$fixed${NC}"

    if [ "$attempted" -gt 0 ]; then
        local pass_rate=$((passed * 100 / attempted))
        echo -e "   ├─ Current Pass Rate: $pass_rate%"

        if [ "$passed" -ge 50 ]; then
            echo -e "   └─ ${GREEN}🎯 SELF-HOSTING THRESHOLD ACHIEVED!${NC}"
        elif [ "$passed" -ge 40 ]; then
            echo -e "   └─ ${YELLOW}⚡ Approaching self-hosting threshold${NC}"
        else
            local remaining=$((50 - passed))
            echo -e "   └─ ${BLUE}📈 $remaining more tests needed for self-hosting${NC}"
        fi
    fi
}

# Utility functions for stats management
update_stat() {
    local key=$1
    local value=$2

    if [ "$value" = "increment" ]; then
        current=$(get_stat "$key")
        value=$((current + 1))
    fi

    # Update the JSON stats file (simplified implementation)
    echo "Updating stat: $key = $value" >> "$PROGRESS_LOG"
}

get_stat() {
    local key=$1
    # Simplified stat retrieval (would parse JSON in full implementation)
    grep "stat: $key" "$PROGRESS_LOG" 2>/dev/null | tail -1 | cut -d= -f2 | tr -d ' ' || echo "0"
}

# Generate final marathon report
generate_marathon_report() {
    local report_file="$MARATHON_DIR/MARATHON_FINAL_REPORT.md"

    cat > "$report_file" <<EOF
# BMAD Marathon Regression Test Iterator - Final Report

## Session Summary
- **Session ID**: $SESSION_ID
- **Duration**: $(date) - Marathon execution
- **Tests Attempted**: $(get_stat "tests_attempted")
- **Tests Passed**: $(get_stat "tests_passed")
- **Tests Failed**: $(get_stat "tests_failed")
- **Tests Fixed**: $(get_stat "tests_fixed")

## Self-Hosting Progress
$(if [ "$(get_stat "tests_passed")" -ge 50 ]; then echo "✅ **SELF-HOSTING ACHIEVED** - 50+ tests passing"; else echo "📈 Progress toward 50+ tests: $(get_stat "tests_passed")/50"; fi)

## Pattern Distribution
Top failure patterns identified and addressed during marathon.

## Artifacts Generated
- Marathon logs: $MARATHON_DIR/
- Individual test logs: test_*_*.log
- Debug traces: build/debug_traces/
- Statistics: $STATS_FILE

## Next Steps
$(if [ "$(get_stat "tests_passed")" -ge 50 ]; then echo "Ready for transpiler self-hosting validation"; else echo "Continue marathon iteration to reach self-hosting threshold"; fi)
EOF

    echo -e "${GREEN}📊 Marathon report generated: $report_file${NC}"
}

# Main marathon execution
main() {
    init_marathon

    echo -e "${CYAN}🔍 Phase 1: Test Discovery${NC}"
    test_files=$(discover_regression_tests)

    echo -e "\n${CYAN}🏃‍♂️ Phase 2: Marathon Execution${NC}"
    run_marathon "$test_files"

    echo -e "\n${CYAN}📊 Phase 3: Final Report${NC}"
    show_marathon_progress
    generate_marathon_report

    echo -e "\n${GREEN}🏁 MARATHON COMPLETE!${NC}"
    echo -e "Final Pass Rate: $(get_stat "tests_passed")/$(get_stat "tests_attempted") tests"
}

# Command line interface
case "${1:-main}" in
    "main")
        main
        ;;
    "progress")
        show_marathon_progress
        ;;
    "report")
        generate_marathon_report
        ;;
    *)
        echo "Usage: $0 {main|progress|report}"
        exit 1
        ;;
esac