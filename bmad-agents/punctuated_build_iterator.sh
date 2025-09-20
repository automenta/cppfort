#!/bin/bash
# BMAD Punctuated Build Iterator - Interrupt on Fail with Debug
# Builds targets sequentially, automatically debugging each failure

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
SESSION_ID="punct-build-$(date +%s)"
DEBUG_DIR="build/punctuated_debug"
INTERRUPT_LOG="$DEBUG_DIR/interrupts.log"

mkdir -p "$DEBUG_DIR"

# Initialize punctuated build session
init_punctuated_session() {
    echo -e "${BLUE}[PUNCT-BUILD] Initializing punctuated build session: $SESSION_ID${NC}"

    if [ ! -f "$MCP_SERVER" ]; then
        echo -e "${YELLOW}[BUILD] Building MCP debug server first...${NC}"
        ninja -C src/main/cpp2/stage1/parts/mcp_debug_server
    fi

    # Start session with debug-on-fail capability
    cat > /tmp/punct_init.json <<EOF
{"cmd":"init","client":"bmad-punctuated","features":["build_iteration","debug_on_fail","interrupt_mode"],"session":"$SESSION_ID"}
EOF

    echo "[INIT] Starting punctuated session..."
    $MCP_SERVER < /tmp/punct_init.json
}

# Load build agenda for full iteration
load_build_agenda() {
    echo -e "${PURPLE}[AGENDA] Loading full build agenda...${NC}"

    cat > /tmp/punct_agenda.json <<EOF
{"cmd":"build_agenda","sess":"$SESSION_ID"}
EOF

    echo "[AGENDA] Requesting build targets..."
    agenda_response=$($MCP_SERVER < /tmp/punct_agenda.json)
    echo "$agenda_response" | tee "$DEBUG_DIR/agenda.log"

    # Extract target count for progress tracking
    target_count=$(echo "$agenda_response" | grep -o '"agenda_size":[0-9]*' | cut -d: -f2)
    echo -e "${BLUE}[AGENDA] Found $target_count targets to build${NC}"
}

# Main punctuated build loop with debug interrupts
punctuated_build_loop() {
    echo -e "${BLUE}[LOOP] Starting punctuated build iteration...${NC}"

    local target_position=1
    local continue_building=true

    while [ "$continue_building" = true ]; do
        echo -e "\n${YELLOW}=== BUILD STEP $target_position ===${NC}"

        # Attempt next build target
        if build_next_target; then
            echo -e "${GREEN}  ✓ Target $target_position succeeded${NC}"
            target_position=$((target_position + 1))
        else
            echo -e "${RED}  ✗ Target $target_position FAILED - INTERRUPTING FOR DEBUG${NC}"

            # INTERRUPT: Debug the failure
            debug_build_failure "$target_position"

            # Ask user how to proceed
            prompt_continue_decision "$target_position"

            if [ "$continue_building" = true ]; then
                target_position=$((target_position + 1))
            fi
        fi

        # Check if we've completed all targets
        if check_build_complete; then
            echo -e "${GREEN}[COMPLETE] All targets processed${NC}"
            break
        fi
    done
}

# Build next target in sequence
build_next_target() {
    echo -e "${YELLOW}  [BUILD] Executing next target...${NC}"

    cat > /tmp/punct_build_next.json <<EOF
{"cmd":"build_next","sess":"$SESSION_ID","debug_on_fail":true}
EOF

    build_result=$($MCP_SERVER < /tmp/punct_build_next.json)
    echo "$build_result" | tee "$DEBUG_DIR/build_step_$target_position.log"

    # Check if build succeeded
    if echo "$build_result" | grep -q '"success":true'; then
        return 0  # Success
    else
        # Log the failure for debugging
        echo "FAILED at position $target_position: $(date)" >> "$INTERRUPT_LOG"
        echo "$build_result" >> "$INTERRUPT_LOG"
        return 1  # Failure
    fi
}

# Debug the build failure immediately
debug_build_failure() {
    local position=$1
    echo -e "${RED}[DEBUG-INTERRUPT] Failure at position $position - Starting immediate debug${NC}"

    # Extract failure details from last build
    local last_log="$DEBUG_DIR/build_step_$position.log"
    local failed_target=$(grep -o '"target":"[^"]*"' "$last_log" | cut -d'"' -f4)
    local error_output=$(grep -o '"output":"[^"]*"' "$last_log" | cut -d'"' -f4)

    echo -e "${PURPLE}  Failed Target: $failed_target${NC}"
    echo -e "${PURPLE}  Error: $error_output${NC}"

    # Determine debug strategy based on error type
    if echo "$error_output" | grep -q "missing and no known rule"; then
        debug_missing_source "$failed_target" "$position"
    elif echo "$error_output" | grep -q "compilation failed"; then
        debug_compilation_error "$failed_target" "$position"
    elif echo "$error_output" | grep -q "linking failed"; then
        debug_linking_error "$failed_target" "$position"
    else
        debug_unknown_error "$failed_target" "$position"
    fi
}

# Debug missing source files
debug_missing_source() {
    local target=$1
    local position=$2

    echo -e "${YELLOW}  [DEBUG] Missing source analysis for $target${NC}"

    # Try to identify what source file is missing
    local source_file=$(echo "$target" | sed 's/build\///;s/\.cpp$/.cpp2/')

    echo -e "${BLUE}    Expected source: $source_file${NC}"

    if [ -f "$source_file" ]; then
        echo -e "${GREEN}    ✓ Source file exists${NC}"
        echo -e "${YELLOW}    → Issue: Build rule problem${NC}"
    else
        echo -e "${RED}    ✗ Source file missing${NC}"
        echo -e "${YELLOW}    → Issue: Missing implementation${NC}"

        # Look for similar files
        echo -e "${BLUE}    Searching for related files...${NC}"
        find src -name "*$(basename "$source_file" .cpp2)*" -type f | head -5
    fi
}

# Debug compilation errors
debug_compilation_error() {
    local target=$1
    local position=$2

    echo -e "${YELLOW}  [DEBUG] Compilation error analysis for $target${NC}"

    # Start actual debugging session with MCP
    cat > /tmp/debug_compile.json <<EOF
{"cmd":"load","sess":"$SESSION_ID","source":"$target","entry":"main","mode":"compile_debug"}
{"cmd":"break","sess":"$SESSION_ID","location":"parse_error"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"error_message","name":"compile_error"}
{"cmd":"continue","sess":"$SESSION_ID","until":"error_or_complete"}
EOF

    echo -e "${BLUE}    Starting compilation debug session...${NC}"
    debug_result=$($MCP_SERVER < /tmp/debug_compile.json)
    echo "$debug_result" | tee "$DEBUG_DIR/compile_debug_$position.log"
}

# Debug linking errors
debug_linking_error() {
    local target=$1
    local position=$2

    echo -e "${YELLOW}  [DEBUG] Linking error analysis for $target${NC}"
    echo -e "${BLUE}    Analyzing missing symbols and dependencies...${NC}"

    # Log linking analysis
    echo "LINKING_ERROR: $target at position $position" >> "$DEBUG_DIR/linking_issues.log"
}

# Debug unknown errors
debug_unknown_error() {
    local target=$1
    local position=$2

    echo -e "${YELLOW}  [DEBUG] Unknown error analysis for $target${NC}"
    echo -e "${BLUE}    Capturing full debug context...${NC}"

    # Full debug session for unknown issues
    cat > /tmp/debug_unknown.json <<EOF
{"cmd":"status","sess":"$SESSION_ID"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"last_error","name":"unknown_error"}
EOF

    debug_result=$($MCP_SERVER < /tmp/debug_unknown.json)
    echo "$debug_result" | tee "$DEBUG_DIR/unknown_debug_$position.log"
}

# Prompt user for continuation decision
prompt_continue_decision() {
    local position=$1

    echo -e "\n${PURPLE}[DECISION] Build failed at position $position${NC}"
    echo -e "${BLUE}Options:${NC}"
    echo -e "  ${GREEN}c${NC} - Continue to next target (skip this failure)"
    echo -e "  ${YELLOW}r${NC} - Retry this target (after manual fix)"
    echo -e "  ${RED}s${NC} - Stop build iteration"
    echo -e "  ${BLUE}d${NC} - Deep debug this target"

    read -p "Choice [c/r/s/d]: " choice

    case "$choice" in
        "c"|"C")
            echo -e "${GREEN}[CONTINUE] Proceeding to next target${NC}"
            continue_building=true
            ;;
        "r"|"R")
            echo -e "${YELLOW}[RETRY] Will retry current target${NC}"
            continue_building=true
            target_position=$((target_position - 1))  # Retry same position
            ;;
        "s"|"S")
            echo -e "${RED}[STOP] Stopping build iteration${NC}"
            continue_building=false
            ;;
        "d"|"D")
            echo -e "${BLUE}[DEEP-DEBUG] Starting deep debug session${NC}"
            deep_debug_target "$position"
            prompt_continue_decision "$position"  # Ask again after deep debug
            ;;
        *)
            echo -e "${YELLOW}Invalid choice, continuing...${NC}"
            continue_building=true
            ;;
    esac
}

# Deep debug session for complex failures
deep_debug_target() {
    local position=$1

    echo -e "${BLUE}[DEEP-DEBUG] Starting comprehensive debug for position $position${NC}"

    cat > /tmp/deep_debug.json <<EOF
{"cmd":"load","sess":"$SESSION_ID","source":"current_target","entry":"main","mode":"deep_debug"}
{"cmd":"break","sess":"$SESSION_ID","location":"entry"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"tokens","name":"token_stream"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"ast_nodes","name":"ast_state"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"errors","name":"error_list"}
{"cmd":"step","sess":"$SESSION_ID","count":10}
{"cmd":"continue","sess":"$SESSION_ID","until":"completion"}
EOF

    echo -e "${PURPLE}  Running deep debug analysis...${NC}"
    deep_result=$($MCP_SERVER < /tmp/deep_debug.json)
    echo "$deep_result" | tee "$DEBUG_DIR/deep_debug_$position.log"

    echo -e "${GREEN}  Deep debug complete. Results in: $DEBUG_DIR/deep_debug_$position.log${NC}"
}

# Check if build is complete
check_build_complete() {
    cat > /tmp/check_status.json <<EOF
{"cmd":"status","sess":"$SESSION_ID"}
EOF

    status_result=$($MCP_SERVER < /tmp/check_status.json)

    if echo "$status_result" | grep -q '"build_complete":true'; then
        return 0  # Complete
    else
        return 1  # More targets remain
    fi
}

# Teardown session and generate report
teardown_punctuated_session() {
    echo -e "${BLUE}[TEARDOWN] Ending punctuated build session...${NC}"

    cat > /tmp/punct_teardown.json <<EOF
{"cmd":"teardown","sess":"$SESSION_ID"}
EOF

    $MCP_SERVER < /tmp/punct_teardown.json

    # Generate build interruption report
    generate_interruption_report
}

# Generate detailed report of all interruptions
generate_interruption_report() {
    local report_file="$DEBUG_DIR/punctuated_build_report.md"

    cat > "$report_file" <<EOF
# Punctuated Build Iteration Report

## Session: $SESSION_ID
## Timestamp: $(date)

## Build Interruptions
EOF

    if [ -f "$INTERRUPT_LOG" ]; then
        echo "### Failure Points" >> "$report_file"
        cat "$INTERRUPT_LOG" >> "$report_file"
        echo "" >> "$report_file"
    fi

    echo "### Debug Sessions" >> "$report_file"
    ls -la "$DEBUG_DIR"/*.log >> "$report_file"

    echo "### Traces Generated" >> "$report_file"
    if [ -d "build/debug_traces" ]; then
        ls -la build/debug_traces/ >> "$report_file"
    fi

    echo -e "${GREEN}[REPORT] Generated: $report_file${NC}"
}

# Main execution
main() {
    echo -e "${BLUE}=== BMAD Punctuated Build Iterator ===${NC}"
    echo -e "${YELLOW}Build targets sequentially with debug-on-fail interrupts${NC}"

    init_punctuated_session
    load_build_agenda
    punctuated_build_loop
    teardown_punctuated_session

    echo -e "${GREEN}=== Punctuated Build Complete ===${NC}"
    echo -e "Report: $DEBUG_DIR/punctuated_build_report.md"
    echo -e "Interrupts: $INTERRUPT_LOG"
}

# Command line interface
case "${1:-main}" in
    "main")
        main
        ;;
    "init")
        init_punctuated_session
        ;;
    "build")
        punctuated_build_loop
        ;;
    "teardown")
        teardown_punctuated_session
        ;;
    *)
        echo "Usage: $0 {main|init|build|teardown}"
        exit 1
        ;;
esac