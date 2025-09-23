#!/bin/bash
# BMAD Verification Engine - Anti-Sandbagging System
# Forces proof of all claims made by automation components

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_ROOT="$(pwd)"
VERIFICATION_LOG="$PROJECT_ROOT/build/bmad_verification.log"

# Logging function with verification metadata
verify_log() {
    local level=$1
    local claim=$2
    local proof=$3
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')

    echo "[$timestamp] [$level] CLAIM: $claim" | tee -a "$VERIFICATION_LOG"
    echo "[$timestamp] [$level] PROOF: $proof" | tee -a "$VERIFICATION_LOG"
}

# Verify agent actually exists before claiming it's active
verify_agent_exists() {
    local agent_name=$1

    echo -e "${YELLOW}[VERIFY] Checking if agent '$agent_name' actually exists...${NC}"

    # Check if agent is defined in JSON config
    if ! grep -q "\"$agent_name\"" "bmad-agents/core/bmad_agents.json" 2>/dev/null; then
        echo -e "${RED}[FAIL] Agent '$agent_name' not found in bmad_agents.json${NC}"
        verify_log "FAIL" "Agent $agent_name exists" "grep failed in bmad_agents.json"
        return 1
    fi

    # Check if agent has implementation
    if ! grep -q "$agent_name" "bmad-agents/integration.sh" 2>/dev/null; then
        echo -e "${RED}[FAIL] Agent '$agent_name' has no implementation in integration.sh${NC}"
        verify_log "FAIL" "Agent $agent_name has implementation" "grep failed in integration.sh"
        return 1
    fi

    echo -e "${GREEN}[VERIFIED] Agent '$agent_name' exists in config and has implementation${NC}"
    verify_log "PASS" "Agent $agent_name exists" "Found in bmad_agents.json and integration.sh"
    return 0
}

# Verify file exists before claiming it contains something
verify_file_claim() {
    local file_path=$1
    local claimed_content=$2

    echo -e "${YELLOW}[VERIFY] Checking file '$file_path' for claimed content...${NC}"

    if [ ! -f "$file_path" ]; then
        echo -e "${RED}[FAIL] File '$file_path' does not exist${NC}"
        verify_log "FAIL" "File $file_path contains $claimed_content" "File does not exist"
        return 1
    fi

    if ! grep -q "$claimed_content" "$file_path" 2>/dev/null; then
        echo -e "${RED}[FAIL] File '$file_path' does not contain '$claimed_content'${NC}"
        verify_log "FAIL" "File $file_path contains $claimed_content" "grep returned no matches"

        # Show what the file actually contains
        echo -e "${YELLOW}[ACTUAL] First 5 lines of $file_path:${NC}"
        head -5 "$file_path" 2>/dev/null || echo "Cannot read file"
        return 1
    fi

    echo -e "${GREEN}[VERIFIED] File '$file_path' contains '$claimed_content'${NC}"
    verify_log "PASS" "File $file_path contains $claimed_content" "grep found matches"
    return 0
}

# Verify process is actually running before claiming it's active
verify_process_running() {
    local process_name=$1

    echo -e "${YELLOW}[VERIFY] Checking if process '$process_name' is actually running...${NC}"

    if ! pgrep -f "$process_name" >/dev/null 2>&1; then
        echo -e "${RED}[FAIL] No process matching '$process_name' is running${NC}"
        verify_log "FAIL" "Process $process_name is running" "pgrep found no matches"

        # Show what processes are actually running
        echo -e "${YELLOW}[ACTUAL] BMAD-related processes:${NC}"
        pgrep -f bmad || echo "No BMAD processes found"
        return 1
    fi

    local pid=$(pgrep -f "$process_name" | head -1)
    echo -e "${GREEN}[VERIFIED] Process '$process_name' is running (PID: $pid)${NC}"
    verify_log "PASS" "Process $process_name is running" "pgrep found PID $pid"
    return 0
}

# Verify test results before claiming pass/fail counts
verify_test_results() {
    local results_file=$1
    local claimed_passes=$2
    local claimed_fails=$3

    echo -e "${YELLOW}[VERIFY] Checking test results in '$results_file'...${NC}"

    if [ ! -f "$results_file" ]; then
        echo -e "${RED}[FAIL] Results file '$results_file' does not exist${NC}"
        verify_log "FAIL" "Test results: $claimed_passes passes, $claimed_fails fails" "Results file missing"
        return 1
    fi

    # Count actual passes and fails
    local actual_passes=$(grep -o '"status": *"pass"' "$results_file" 2>/dev/null | wc -l | tr -d ' ')
    local actual_fails=$(grep -o '"status": *"fail"' "$results_file" 2>/dev/null | wc -l | tr -d ' ')

    if [ "$actual_passes" != "$claimed_passes" ] || [ "$actual_fails" != "$claimed_fails" ]; then
        echo -e "${RED}[FAIL] Claimed results don't match actual${NC}"
        echo -e "${RED}  Claimed: $claimed_passes passes, $claimed_fails fails${NC}"
        echo -e "${RED}  Actual:  $actual_passes passes, $actual_fails fails${NC}"
        verify_log "FAIL" "Test results: $claimed_passes passes, $claimed_fails fails" "Actual: $actual_passes passes, $actual_fails fails"

        # Show actual file contents
        echo -e "${YELLOW}[ACTUAL] Contents of $results_file:${NC}"
        cat "$results_file" 2>/dev/null | head -10
        return 1
    fi

    echo -e "${GREEN}[VERIFIED] Test results match: $actual_passes passes, $actual_fails fails${NC}"
    verify_log "PASS" "Test results: $claimed_passes passes, $claimed_fails fails" "Verified by grep count"
    return 0
}

# Verify transpiler binary exists and works before claiming success
verify_transpiler_functional() {
    local transpiler_path=$1

    echo -e "${YELLOW}[VERIFY] Checking if transpiler '$transpiler_path' actually works...${NC}"

    if [ ! -f "$transpiler_path" ]; then
        echo -e "${RED}[FAIL] Transpiler binary '$transpiler_path' does not exist${NC}"
        verify_log "FAIL" "Transpiler $transpiler_path is functional" "Binary file missing"
        return 1
    fi

    if [ ! -x "$transpiler_path" ]; then
        echo -e "${RED}[FAIL] Transpiler binary '$transpiler_path' is not executable${NC}"
        verify_log "FAIL" "Transpiler $transpiler_path is functional" "Binary not executable"
        return 1
    fi

    # Test with a minimal cpp2 file
    cat > /tmp/verify_test.cpp2 <<'EOF'
main: () -> int = {
    return 0;
}
EOF

    if ! "$transpiler_path" /tmp/verify_test.cpp2 /tmp/verify_test.cpp 2>/dev/null; then
        echo -e "${RED}[FAIL] Transpiler '$transpiler_path' failed on simple test${NC}"
        verify_log "FAIL" "Transpiler $transpiler_path is functional" "Failed on simple test file"
        return 1
    fi

    if [ ! -f "/tmp/verify_test.cpp" ]; then
        echo -e "${RED}[FAIL] Transpiler '$transpiler_path' produced no output${NC}"
        verify_log "FAIL" "Transpiler $transpiler_path is functional" "No output file generated"
        return 1
    fi

    echo -e "${GREEN}[VERIFIED] Transpiler '$transpiler_path' works correctly${NC}"
    verify_log "PASS" "Transpiler $transpiler_path is functional" "Successfully transpiled test file"
    return 0
}

# Main verification interface
verify_claim() {
    local claim_type=$1
    shift

    case "$claim_type" in
        "agent_exists")
            verify_agent_exists "$1"
            ;;
        "file_contains")
            verify_file_claim "$1" "$2"
            ;;
        "process_running")
            verify_process_running "$1"
            ;;
        "test_results")
            verify_test_results "$1" "$2" "$3"
            ;;
        "transpiler_works")
            verify_transpiler_functional "$1"
            ;;
        *)
            echo -e "${RED}[ERROR] Unknown verification type: $claim_type${NC}"
            return 1
            ;;
    esac
}

# Generate verification report
generate_verification_report() {
    echo -e "\n${BLUE}=== BMAD Verification Report ===${NC}"

    if [ -f "$VERIFICATION_LOG" ]; then
        local total_checks=$(grep "CLAIM:" "$VERIFICATION_LOG" | wc -l | tr -d ' ')
        local passed_checks=$(grep "\\[PASS\\]" "$VERIFICATION_LOG" | wc -l | tr -d ' ')
        local failed_checks=$(grep "\\[FAIL\\]" "$VERIFICATION_LOG" | wc -l | tr -d ' ')

        echo "Total verification checks: $total_checks"
        echo -e "${GREEN}Passed: $passed_checks${NC}"
        echo -e "${RED}Failed: $failed_checks${NC}"

        if [ "$failed_checks" -gt 0 ]; then
            echo -e "\n${RED}FAILED VERIFICATIONS:${NC}"
            grep -A1 "\\[FAIL\\]" "$VERIFICATION_LOG" | grep "CLAIM:" | sed 's/.*CLAIM: /- /'
        fi

        echo -e "\nFull log: $VERIFICATION_LOG"
    else
        echo "No verification log found"
    fi
}

# Command interface
case "${1:-help}" in
    "agent")
        verify_claim "agent_exists" "$2"
        ;;
    "file")
        verify_claim "file_contains" "$2" "$3"
        ;;
    "process")
        verify_claim "process_running" "$2"
        ;;
    "tests")
        verify_claim "test_results" "$2" "$3" "$4"
        ;;
    "transpiler")
        verify_claim "transpiler_works" "$2"
        ;;
    "report")
        generate_verification_report
        ;;
    "help")
        echo "BMAD Verification Engine - Anti-Sandbagging System"
        echo ""
        echo "Usage:"
        echo "  $0 agent <agent_name>                    # Verify agent exists"
        echo "  $0 file <file_path> <content>            # Verify file contains content"
        echo "  $0 process <process_name>                # Verify process is running"
        echo "  $0 tests <results_file> <passes> <fails> # Verify test results"
        echo "  $0 transpiler <binary_path>              # Verify transpiler works"
        echo "  $0 report                                # Generate verification report"
        echo ""
        echo "Examples:"
        echo "  $0 agent transpiler-analyst"
        echo "  $0 file bmad-agents/integration.sh activate_agent"
        echo "  $0 process bmad_automation_engine"
        echo "  $0 tests build/regression_results.json 5 2"
        echo "  $0 transpiler build/bootstrap_transpiler"
        ;;
    *)
        echo "Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac