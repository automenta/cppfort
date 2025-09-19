#!/bin/bash

# ci_test_harness.sh - Enhanced CI Test Harness for Cppfort Regression Testing with g++-13
# Updates: Use g++-13, capture compile deltas, JSON enhancements for template integration tracking
# Usage: ./scripts/ci_test_harness.sh [baseline|test|full]

set -e  # Exit on error

# Configuration
WORKSPACE_ROOT="/Users/jim/work/cppfort"
REGRESSION_DIR="$WORKSPACE_ROOT/src/test/regression-tests"
BUILD_DIR="$WORKSPACE_ROOT/build"
RESULTS_JSON="$BUILD_DIR/regression_results.json"
STAGE1_BIN="$BUILD_DIR/stage1_transpiler"
GXX="g++-13"  # Updated to g++-13
CPP_FLAGS="-std=c++20 -Wall -Wextra -O2 -I$WORKSPACE_ROOT/src/main/cpp -I$WORKSPACE_ROOT/src/main/cpp2/stage1"  # Enhanced flags, added include path
TEST_OUTPUT_DIR="$BUILD_DIR/test-results"
BASELINE_DIR="$TEST_OUTPUT_DIR/baseline"
CURRENT_DIR="$TEST_OUTPUT_DIR/current"
TIMESTAMP=$(date +%Y-%m-%dT%H:%M:%S)  # For tracking changes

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

# Build stage0/stage1 toolchain and regression_runner if needed (compiled directly with g++-13)
build_stage0() {
    if [ -x "$BUILD_DIR/stage0/cppfront" ] && [ "$BUILD_DIR/stage0/cppfront" -nt "$WORKSPACE_ROOT/src/main/cpp/stage0/transpiler.cpp" ]; then
        return
    fi
    log_info "Building stage0 cppfront with g++-13..."
    mkdir -p "$BUILD_DIR/stage0"
    $GXX $CPP_FLAGS "$WORKSPACE_ROOT/src/main/cpp/stage0/transpiler.cpp" -o "$BUILD_DIR/stage0/cppfront"
}

build_stage1() {
    build_stage0
    local stage1_cpp="$BUILD_DIR/stage1/transpiler.cpp"
    local stage1_src="$WORKSPACE_ROOT/src/main/cpp2/stage1/transpiler.cpp2"
    if [ -x "$STAGE1_BIN" ] && [ "$STAGE1_BIN" -nt "$stage1_src" ]; then
        return
    fi
    log_info "Transpiling stage1 cpp2 -> C++ via stage0..."
    mkdir -p "$BUILD_DIR/stage1"
    "$BUILD_DIR/stage0/cppfront" --forward "$stage1_src" "$stage1_cpp"
    log_info "Compiling stage1 transpiler with g++-13..."
    $GXX $CPP_FLAGS "$stage1_cpp" -o "$STAGE1_BIN"
}

if [ ! -x "$BUILD_DIR/regression_runner" ] || [ "$BUILD_DIR/regression_runner" -ot "$WORKSPACE_ROOT/src/main/cpp/regression_runner.cpp" ]; then
    log_info "Building regression_runner with g++-13..."
    mkdir -p "$BUILD_DIR"
    $GXX $CPP_FLAGS "$WORKSPACE_ROOT/src/main/cpp/regression_runner.cpp" -o "$BUILD_DIR/regression_runner"
fi

build_stage1

# Get list of test files
get_test_files() {
    find "$REGRESSION_DIR" -name "*.cpp2" -type f | sort
}

# Transpile a single .cpp2 file
transpile_test() {
    local input="$1"
    local output="$BUILD_DIR/$(basename "$input" .cpp2).cpp"
    log_info "Transpiling $input -> $output"
    "$STAGE1_BIN" "$input" -o "$output"
    return 0
}

# Compile with g++-13, capture status and stderr
compile_test() {
    local cpp_file="$1"
    local bin_name="$(basename "$cpp_file" .cpp)"
    local binary="$BUILD_DIR/$bin_name"
    local stderr_file="$BUILD_DIR/$bin_name.stderr"
    log_info "Compiling $cpp_file -> $binary with g++-13"
    if $GXX $CPP_FLAGS "$cpp_file" -o "$binary" 2> "$stderr_file"; then
        rm -f "$stderr_file"  # Clean if success
        return 0
    else
        log_warn "Compile failed, stderr in $stderr_file"
        return 1
    fi
}

# Run binary and capture output/exit
run_test() {
    local binary="$1"
    local bin_name="$(basename "$binary")"
    local output_file="$2/${bin_name}.out"
    log_info "Running $binary -> $output_file"
    if [ -x "$binary" ]; then
        timeout 10s "$binary" > "$output_file" 2>&1
        local exit_code=$?
        if [ $exit_code -ne 0 ]; then
            echo "Exit code: $exit_code" >> "$output_file"
        fi
        return $exit_code
    else
        log_error "Binary $binary not executable"
        return 1
    fi
}

# Compare outputs, now with compile status
compare_outputs() {
    local baseline="$1"
    local current="$2"
    if [ ! -f "$baseline" ] || [ ! -f "$current" ]; then
        return 1
    fi
    diff -q "$baseline" "$current" >/dev/null 2>&1
}

# Process test with compile status
process_test() {
    local test_file="$1"
    local mode="$2"
    local out_dir="$BASELINE_DIR"
    if [ "$mode" = "current" ]; then
        out_dir="$CURRENT_DIR"
    fi

    local cpp_file="$BUILD_DIR/$(basename "$test_file" .cpp2).cpp"
    local bin_name="$(basename "$test_file" .cpp2)"
    local binary="$BUILD_DIR/$bin_name"
    local output_file="$out_dir/$bin_name.out"
    local compile_status="pass"
    local run_status="pass"
    local stderr=""

    transpile_test "$test_file" || { run_status="transpile-fail"; return 1; }
    if ! compile_test "$cpp_file"; then
        compile_status="fail"
        stderr=$(cat "$BUILD_DIR/$bin_name.stderr" 2>/dev/null || echo "Compile error")
        run_status="compile-fail"
    else
        run_status=$(run_test "$binary" "$out_dir" && echo "pass" || echo "run-fail")
    fi

    # Overall status
    status="$run_status"
    if [ "$compile_status" = "fail" ]; then status="compile-fail"; fi

    echo "Processed $test_file: $status (compile: $compile_status, run: $run_status)"

    # For JSON delta: add compile_status, stderr snippet
    results+=("{\"test\":\"$test_file\",\"status\":\"$status\",\"compile_status\":\"$compile_status\",\"run_status\":\"$run_status\",\"stderr_snippet\":\"$(echo $stderr | cut -c1-100)\"}")
}

# Run tests with enhanced JSON
run_tests() {
    local mode="$1"
    local results=()
    local total=0
    local passed=0
    local failed=0

    log_info "Running tests in $mode mode with g++-13..."
    for test_file in $(get_test_files); do
        ((total++))
        process_test "$REGRESSION_DIR/$test_file" "$mode"
        if [ "$status" = "pass" ]; then
            ((passed++))
        else
            ((failed++))
        fi
    done

    log_info "Results: $passed/$total passed, $failed failed"

    local json_entry="{\"mode\":\"$mode\",\"timestamp\":\"$TIMESTAMP\",\"compiler\":\"g++-13\",\"total\":$total,\"passed\":$passed,\"failed\":$failed,\"tests\":[${results[*]}]}"
    if [ -f "$RESULTS_JSON" ]; then
        jq ".results += [$json_entry]" "$RESULTS_JSON" > tmp.json && mv tmp.json "$RESULTS_JSON"
    else
        echo "{\"results\": [$json_entry]}" > "$RESULTS_JSON"
    fi
}

# Enhanced comparison with compile deltas
compare_regression() {
    log_info "Comparing baseline vs current with g++-13 deltas..."
    local total=0
    local matched=0
    local differed=0
    local compile_delta=0

    for baseline_file in "$BASELINE_DIR"/*.out; do
        if [ -f "$baseline_file" ]; then
            local bin_name="$(basename "$baseline_file" .out)"
            local current_file="$CURRENT_DIR/$bin_name.out"
            if [ -f "$current_file" ]; then
                ((total++))
                if compare_outputs "$baseline_file" "$current_file"; then
                    ((matched++))
                else
                    ((differed++))
                fi
            fi
            # Check compile deltas via JSON or stderr presence
            if [ -f "$BUILD_DIR/$bin_name.stderr" ]; then ((compile_delta++)); fi
        fi
    done

    local match_rate=$(echo "scale=2; $matched / $total * 100" | bc -l 2>/dev/null || echo "0")
    log_info "Comparison: $matched/$total matched ($match_rate%), $differed differed, $compile_delta compile deltas"

    jq ".results += [{\"mode\":\"comparison\",\"timestamp\":\"$TIMESTAMP\",\"matched\":$matched,\"total\":$total,\"differed\":$differed,\"compile_delta\":$compile_delta,\"rate\":$match_rate}]" "$RESULTS_JSON" > tmp.json && mv tmp.json "$RESULTS_JSON"
}

# Main
case "${1:-test}" in
    baseline)
        log_info "Establishing baseline with g++-13..."
        rm -rf "$BASELINE_DIR"/*
        rm -f "$RESULTS_JSON"
        run_tests "baseline"
        ;;
    test)
        log_info "Running current tests with g++-13..."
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
