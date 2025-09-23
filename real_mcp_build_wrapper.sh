#!/bin/bash
# Real MCP Build Wrapper - Captures actual build failures for analysis
# No simulation - only real Stage1 transpiler problems

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

FAILURES_DIR="build/real_failures"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$FAILURES_DIR"

capture_build_failure() {
    local target=$1
    local build_log=$2
    local exit_code=$3

    echo -e "${RED}[FAILURE] Captured real build failure for $target${NC}"

    # Create structured failure log
    cat > "$FAILURES_DIR/failure_${target}_${TIMESTAMP}.log" << EOF
Real Build Failure Report
Target: $target
Timestamp: $(date -Iseconds)
Exit Code: $exit_code
Build Command: ninja $target

Build Output:
$(cat "$build_log")

Analysis Required:
- Real Stage1 transpiler issue
- Not simulation or mock data
- Requires actual AST/parser fix
EOF

    echo -e "${BLUE}[CAPTURED] Real failure logged to: $FAILURES_DIR/failure_${target}_${TIMESTAMP}.log${NC}"
}

test_real_builds() {
    echo -e "${BLUE}=== Testing Real Build Targets ===${NC}"

    # Test actual build targets that might fail
    local targets=(
        "build/test_simple"
        "build/test_double_delete"
        "build/stage1_parsing_test"
        "build/bootstrap_transpiler"
    )

    for target in "${targets[@]}"; do
        echo -e "${YELLOW}Testing real build: $target${NC}"

        local log_file="/tmp/build_${target//\//_}.log"

        if ! ninja "$target" > "$log_file" 2>&1; then
            capture_build_failure "$target" "$log_file" $?
        else
            echo -e "${GREEN}✓ $target builds successfully${NC}"
        fi
    done
}

test_real_cpp2_files() {
    echo -e "${BLUE}=== Testing Real Cpp2 Files ===${NC}"

    # Find actual cpp2 files that might have issues
    local cpp2_files=(
        "test_template_failure.cpp2"
        "test_real.cpp2"
    )

    for cpp2_file in "${cpp2_files[@]}"; do
        if [[ -f "$cpp2_file" ]]; then
            echo -e "${YELLOW}Testing real transpilation: $cpp2_file${NC}"

            local log_file="/tmp/transpile_${cpp2_file//\./_}.log"
            local output_file="${cpp2_file%.cpp2}.cpp"

            if ! ./build/bootstrap_transpiler "$cpp2_file" "$output_file" > "$log_file" 2>&1; then
                capture_build_failure "transpile_$cpp2_file" "$log_file" $?
            else
                echo -e "${GREEN}✓ $cpp2_file transpiles successfully${NC}"

                # Try to compile the result
                if ! g++ -std=c++20 -c "$output_file" > "${log_file}.compile" 2>&1; then
                    echo -e "${RED}[C++] Generated C++ doesn't compile${NC}"
                    capture_build_failure "compile_$output_file" "${log_file}.compile" $?
                fi
            fi
        fi
    done
}

analyze_real_failures() {
    echo -e "${BLUE}=== Analyzing Real Failures ===${NC}"

    local failure_count=$(find "$FAILURES_DIR" -name "failure_*.log" -newer "build" 2>/dev/null | wc -l)

    if [[ $failure_count -eq 0 ]]; then
        echo -e "${GREEN}No new real failures captured${NC}"
        echo -e "${YELLOW}This means either:${NC}"
        echo -e "${YELLOW}  1. Everything builds successfully (good!)${NC}"
        echo -e "${YELLOW}  2. We need to test more complex cpp2 syntax${NC}"
        echo -e "${YELLOW}  3. Stage1 transpiler needs more comprehensive testing${NC}"
        return 0
    fi

    echo -e "${RED}Found $failure_count real build failures${NC}"

    # Process each real failure
    for failure_log in "$FAILURES_DIR"/failure_*.log; do
        if [[ -f "$failure_log" ]]; then
            echo -e "${BLUE}Processing real failure: $(basename "$failure_log")${NC}"

            # Extract key information
            local target=$(grep "Target:" "$failure_log" | cut -d' ' -f2-)
            local exit_code=$(grep "Exit Code:" "$failure_log" | cut -d' ' -f3-)

            echo "  Target: $target"
            echo "  Exit Code: $exit_code"

            # This would feed to MCP for real analysis
            echo "  → Ready for MCP analysis (no simulation)"
        fi
    done
}

create_real_test_cases() {
    echo -e "${BLUE}=== Creating Real Test Cases ===${NC}"

    # Create cpp2 files that should expose real Stage1 limitations
    cat > "real_test_bounds.cpp2" << 'EOF'
// Real bounds safety test - should expose Stage1 parsing gaps
main: () -> int = {
    arr: std::array<int, 5> = ();

    // This might not parse correctly in Stage1
    for i in 0..arr.size() {
        arr[i] = i;
    }

    // Bounds checking that Stage1 might not handle
    assert(arr.size() > 0);

    return arr[0];
}
EOF

    cat > "real_test_templates.cpp2" << 'EOF'
// Real template test - should expose Stage1 template limitations
template<typename T>
max_value: (a: T, b: T) -> T = {
    if a > b return a;
    else return b;
}

main: () -> int = {
    return max_value(10, 20);
}
EOF

    cat > "real_test_concepts.cpp2" << 'EOF'
// Real concept test - should expose Stage1 concept limitations
template<typename T>
concept Comparable = requires(T a, T b) {
    a < b;
    a > b;
};

compare: (a: Comparable auto, b: Comparable auto) -> bool = {
    return a < b;
}

main: () -> int = {
    return compare(5, 10) ? 1 : 0;
}
EOF

    echo -e "${GREEN}Created real test cases that should expose Stage1 limitations${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}=== Real MCP Build Wrapper - No Simulation ===${NC}"
    echo -e "${BLUE}Capturing actual Stage1 transpiler failures${NC}\n"

    # Create test cases that should fail
    create_real_test_cases

    # Test real builds
    test_real_builds

    # Test real cpp2 transpilation
    test_real_cpp2_files

    # Analyze any real failures found
    analyze_real_failures

    echo -e "\n${GREEN}=== Real Build Testing Complete ===${NC}"
    echo -e "Real failures captured in: $FAILURES_DIR"
    echo -e "Ready for MCP analysis of actual problems"
}

main "$@"