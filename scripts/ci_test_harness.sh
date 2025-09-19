#!/bin/bash

# ci_test_harness.sh - Simplified CI Test Harness for Cppfort Regression Testing
# Revived from older cppfront stage1 design (regression_test.sh, master_ab_test.sh patterns)
# Pared down for current LLM context: focuses on baseline establishment, test runs,
# and JSON results. Uses existing regression_runner.cpp and build setup.
# Usage: ./scripts/ci_test_harness.sh [baseline|test|full]

set -e  # Exit on error

# Configuration
WORKSPACE_ROOT="/Users/jim/work/cppfort"
REGRESSION_DIR="$WORKSPACE_ROOT/regression-tests"
BUILD_DIR="$WORKSPACE_ROOT/build"
RESULTS_JSON="$BUILD_DIR/regression_results.json"
STAGE1_BIN="$BUILD_DIR/stage1_transpiler"  # Assuming built stage1 transpiler binary
CLANG="clang++"  # Or g++-13, adjust as needed
CPP_FLAGS="-std=c++20 -O2"
TEST_OUTPUT_DIR="$BUILD_DIR/test-results"
BASELINE_DIR="$TEST_OUTPUT_DIR/baseline"
CURRENT_DIR="$TEST_OUTPUT_DIR/current"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Ensure directories exist
mkdir -p "$TEST_OUTPUT_DIR" "$BASELINE_DIR" "$CURRENT_DIR"

# Build regression_runner if needed
if [ ! -f "$BUILD_DIR/regression_runner" ]; then
    log_info "Building regression_runner..."
    cd "$WORKSPACE_ROOT"
    ninja -C . regression_runner  # Assuming ninja target exists; adjust if needed
fi

# Get list of test files using regression_runner
get_test_files() {
    cd "$WORKSPACE_ROOT"
    "$BUILD_DIR/regression_runner" --match ".cpp2" | grep "^  " | sed 's/^  //'
}

# Transpile a single .cpp2 file using stage1
transpile_test() {
    local input="$1"
    local output="$BUILD_DIR/$(basename "$input" .cpp2).cpp"
    log_info "Transpiling $input -> $output"
    "$STAGE1_BIN" "$input" -o "$output"
    return 0
}

# Compile transpiled .cpp to binary
compile_test() {
    local cpp_file="$1"
    local bin_name="$(basename "$cpp_file" .cpp)"
    local binary="$BUILD_DIR/$bin_name"
    log_info "Compiling $cpp_file -> $binary"
    $CLANG $CPP_FLAGS "$cpp_file" -o "$binary"
    return 0
}

# Run binary and capture output
run_test() {
    local binary="$1"
    local bin_name="$(basename "$binary")"
    local output_file="$2/${bin_name}.out"
    log_info "Running $binary -> $output_file"
    if [ -x "$binary" ]; then
        timeout 10s "$binary" > "$output_file" 2>&1 || true  # Timeout to prevent hangs
        return $?
    else
        log_error "Binary $binary not executable"
        return 1
    fi
}

# Compare two output files (simple diff, return 0 if identical)
compare_outputs() {
    local baseline="$1"
    local current="$2"
    if [ ! -f "$baseline" ] || [ ! -f "$current" ]; then
        return 1
    fi
    diff -q "$baseline" "$current" >/dev/null 2>&1
}

# Process a single test file: transpile -> compile -> run
process_test() {
    local test_file="$1"
    local mode="$2"  # baseline or current
    local out_dir="$BASELINE_DIR"  # Default to baseline
    if [ "$mode" = "current" ]; then
        out_dir="$CURRENT_DIR"
    fi

    local cpp_file="$BUILD_DIR/$(basename "$test_file" .cpp2).cpp"
    local bin_name="$(basename "$test_file" .cpp2)"
    local binary="$BUILD_DIR/$bin_name"
    local output_file="$out_dir/$bin_name.out"

    transpile_test "$test_file" || return 1
    compile_test "$cpp_file" || return 1
    run_test "$binary" "$out_dir" || return 1

    echo "Processed $test_file: success"
}

# Run all tests and collect results
run_tests() {
    local mode="$1"  # baseline or current
    local results=()
    local total=0
    local passed=0
    local failed=0

    log_info "Running tests in $mode mode..."
    for test_file in $(get_test_files); do
        ((total++))
        if process_test "$REGRESSION_DIR/$test_file" "$mode"; then
            ((passed++))
            results+=("{\"test\":\"$test_file\",\"status\":\"pass\"}")
        else
            ((failed++))
            results+=("{\"test\":\"$test_file\",\"status\":\"fail\"}")
            log_warn "Failed: $test_file"
        fi
    done

    log_info "Results: $passed/$total passed, $failed failed"

    # Save results to JSON (append mode-specific)
    local json_entry="{\"mode\":\"$mode\",\"total\":$total,\"passed\":$passed,\"failed\":$failed,\"tests\":[$(
        printf '%s,\n' "${results[@]}" | sed '$s/,$//'  # Join with commas, remove last
    )]}"
    if [ -f "$RESULTS_JSON" ]; then
        # Append to existing JSON array (simple, assumes top-level array)
        jq ". += [$json_entry]" "$RESULTS_JSON" > tmp.json && mv tmp.json "$RESULTS_JSON"
    else
        echo "[$json_entry]" > "$RESULTS_JSON"
    fi
}

# Compare baseline vs current
compare_regression() {
    log_info "Comparing baseline vs current..."
    local total=0
    local matched=0
    local differed=0

    for baseline_file in "$BASELINE_DIR"/*.out; do
        if [ -f "$baseline_file" ]; then
            local bin_name="$(basename "$baseline_file" .out)"
            local current_file="$CURRENT_DIR/$bin_name.out"
            if [ -f "$current_file" ]; then
                ((total++))
                if compare_outputs "$baseline_file" "$current_file"; then
                    ((matched++))
                    log_info "Match: $bin_name"
                else
                    ((differed++))
                    log_warn "Diff: $bin_name"
                fi
            fi
        fi
    done

    local match_rate=$(echo "scale=2; $matched / $total * 100" | bc -l 2>/dev/null || echo "0")
    log_info "Comparison: $matched/$total matched ($match_rate%), $differed differed"

    # Update JSON with comparison
    if [ -f "$RESULTS_JSON" ]; then
        jq ". += [{\"mode\":\"comparison\",\"matched\":$matched,\"total\":$total,\"differed\":$differed,\"rate\":$match_rate}]" "$RESULTS_JSON" > tmp.json && mv tmp.json "$RESULTS_JSON"
    fi
}

# Main
case "${1:-test}" in
    baseline)
        log_info "Establishing baseline..."
        rm -rf "$BASELINE_DIR"/*
        rm -f "$RESULTS_JSON"
        run_tests "baseline"
        ;;
    test)
        log_info "Running current tests..."
        rm -rf "$CURRENT_DIR"/*
        run_tests "current"
        compare_regression
        ;;
    full)
        ./scripts/ci_test_harness.sh baseline
        ./scripts/ci_test_harness.sh test
        ;;
    *)
        echo "Usage: $0 [baseline|test|full]"
        exit 1
        ;;
esac

log_info "Harness complete. Results in $RESULTS_JSON"
