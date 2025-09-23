#!/bin/bash
# BMAD Local Automation Engine
# Continuous agent workflow with rule-based triggers and LLM shell heartbeats
# No formal standups/retros - pure domino effect automation

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
PROJECT_ROOT="$(pwd)"
BMAD_DIR="$PROJECT_ROOT/bmad-agents"
AUTOMATION_STATE="$PROJECT_ROOT/.bmad_automation"
VERIFICATION_ENGINE="$PROJECT_ROOT/bmad_verification_engine.sh"
LLM_HEARTBEAT_INTERVAL=300  # 5 minutes
AGENT_CHECK_INTERVAL=60     # 1 minute
BUILD_DIR="$PROJECT_ROOT/build"

mkdir -p "$AUTOMATION_STATE" "$BUILD_DIR/bmad_automation_logs"

# Logging
log() {
    local level=$1
    shift
    echo -e "[$(date '+%H:%M:%S')] [$level] $*" | tee -a "$BUILD_DIR/bmad_automation_logs/engine.log"
}

# Agent state management
get_current_state() {
    [ -f "$AUTOMATION_STATE/current_state" ] && cat "$AUTOMATION_STATE/current_state" || echo "idle"
}

set_state() {
    local new_state=$1
    echo "$new_state" > "$AUTOMATION_STATE/current_state"
    log "STATE" "Transitioned to: $new_state"
}

get_active_agents() {
    [ -f "$AUTOMATION_STATE/active_agents" ] && cat "$AUTOMATION_STATE/active_agents" || echo ""
}

add_active_agent() {
    local agent=$1

    # VERIFICATION: Check agent actually exists before claiming it's active
    if [ -f "$VERIFICATION_ENGINE" ]; then
        if ! "$VERIFICATION_ENGINE" agent "$agent" >/dev/null 2>&1; then
            log "VERIFY_FAIL" "Agent $agent does not exist - refusing to activate"
            return 1
        fi
        log "VERIFY_PASS" "Agent $agent verified before activation"
    fi

    echo "$agent" >> "$AUTOMATION_STATE/active_agents"
    log "AGENT" "Activated: $agent"
}

clear_active_agents() {
    > "$AUTOMATION_STATE/active_agents"
    log "AGENT" "Cleared all active agents"
}

# Rule-based triggers
check_merge_request_trigger() {
    # Check for recent merge commits
    if git log --oneline --since="5 minutes ago" | grep -q "Merge\|merge"; then
        log "TRIGGER" "Merge request detected - triggering delivery phase"
        return 0
    fi
    return 1
}

check_task_completion_trigger() {
    # Check if current story is complete
    if [ -f "$BUILD_DIR/bmad_stories/current_story.status" ]; then
        if grep -q "COMPLETED" "$BUILD_DIR/bmad_stories/current_story.status"; then
            log "TRIGGER" "Task completion detected - advancing to next story"
            return 0
        fi
    fi
    return 1
}

check_regression_failure_trigger() {
    # Check recent regression results
    if [ -f "$BUILD_DIR/regression_results.json" ]; then
        local fails=$(grep -o '"status": "fail"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l)
        # Ensure we have a valid number and remove whitespace
        fails=$(echo "$fails" | tr -d ' \n\r')
        if [ "$fails" -gt 5 ]; then
            log "TRIGGER" "High regression failures ($fails) - triggering debug phase"
            return 0
        fi
    fi
    return 1
}

check_self_hosting_progress() {
    if [ -f "$BUILD_DIR/regression_results.json" ]; then
        local passes=$(grep -o '"status": "pass"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l)
        # Ensure we have a valid number and remove whitespace
        passes=$(echo "$passes" | tr -d ' \n\r')
        if [ "$passes" -ge 50 ]; then
            log "TRIGGER" "Self-hosting milestone reached ($passes passes) - triggering evolution phase"
            return 0
        fi
    fi
    return 1
}

# LLM Shell heartbeat system
llm_heartbeat() {
    local agent=$1
    log "HEARTBEAT" "Pinging $agent"

    case $agent in
        "transpiler-dev")
            # Send light refresh to dev agent
            echo '{"cmd":"ping","agent":"transpiler-dev","context":"heartbeat"}' > /tmp/bmad_heartbeat_dev.json
            ;;
        "regression-qa")
            # Light regression check
            echo '{"cmd":"ping","agent":"regression-qa","context":"status_check"}' > /tmp/bmad_heartbeat_qa.json
            ;;
        "debug-engineer")
            # MCP server health check
            if [ -f "src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server" ]; then
                echo '{"cmd":"health_check"}' | timeout 5 src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server || true
            fi
            ;;
    esac
}

start_llm_heartbeat_daemon() {
    log "DAEMON" "Starting LLM heartbeat daemon"

    while true; do
        local active_agents=$(get_active_agents)

        if [ -n "$active_agents" ]; then
            while IFS= read -r agent; do
                [ -n "$agent" ] && llm_heartbeat "$agent"
            done <<< "$active_agents"
        fi

        sleep $LLM_HEARTBEAT_INTERVAL
    done &

    echo $! > "$AUTOMATION_STATE/heartbeat_daemon.pid"
    log "DAEMON" "Heartbeat daemon started (PID: $!)"
}

stop_llm_heartbeat_daemon() {
    if [ -f "$AUTOMATION_STATE/heartbeat_daemon.pid" ]; then
        local pid=$(cat "$AUTOMATION_STATE/heartbeat_daemon.pid")
        if kill "$pid" 2>/dev/null; then
            log "DAEMON" "Heartbeat daemon stopped"
        fi
        rm -f "$AUTOMATION_STATE/heartbeat_daemon.pid"
    fi
}

# Agent automation functions
trigger_planning_phase() {
    log "PHASE" "Triggering planning phase"
    set_state "planning"
    clear_active_agents

    # Activate analyst and architect
    add_active_agent "transpiler-analyst"
    add_active_agent "parser-architect"

    # Run planning agents
    "$BMAD_DIR/integration.sh" plan

    # Auto-advance to development after planning
    sleep 10
    trigger_development_phase
}

trigger_development_phase() {
    log "PHASE" "Triggering development phase"
    set_state "development"
    clear_active_agents

    # Activate dev agents
    add_active_agent "transpiler-dev"
    add_active_agent "parser-scrum-master"

    # Run development cycle
    "$BMAD_DIR/integration.sh" dev

    # Auto-trigger testing after development
    sleep 5
    trigger_testing_phase
}

trigger_testing_phase() {
    log "PHASE" "Triggering testing phase"
    set_state "testing"
    clear_active_agents

    # Activate QA agents
    add_active_agent "regression-qa"

    # Run testing
    "$BMAD_DIR/integration.sh" test

    # Check if we need debug phase
    if check_regression_failure_trigger; then
        trigger_debug_phase
    else
        # Auto-evolve to next iteration
        sleep 5
        auto_evolve_next_iteration
    fi
}

trigger_debug_phase() {
    log "PHASE" "Triggering debug phase"
    set_state "debugging"
    clear_active_agents

    # Activate debug agents
    add_active_agent "debug-engineer"
    add_active_agent "mcp-build-iterator"

    # Run debug session
    "$BMAD_DIR/integration.sh" debug

    # Run rapid regression iterator for systematic fixes
    "$BMAD_DIR/rapid_regression_iterator.sh" main

    # After debug, return to development
    sleep 10
    trigger_development_phase
}

trigger_delivery_phase() {
    log "PHASE" "Triggering delivery phase"
    set_state "delivery"
    clear_active_agents

    # Run final validation
    add_active_agent "regression-qa"
    "$BMAD_DIR/integration.sh" test

    # Check self-hosting progress
    if check_self_hosting_progress; then
        trigger_evolution_phase
    else
        # Continue development
        sleep 5
        trigger_development_phase
    fi
}

trigger_evolution_phase() {
    log "PHASE" "Triggering evolution phase - self-hosting milestone reached!"
    set_state "evolution"
    clear_active_agents

    # Celebrate and prepare for next stage
    log "SUCCESS" "🎉 Self-hosting capability achieved! Preparing Stage2 architecture..."

    # Activate MLIR specialist for next evolution
    add_active_agent "mlir-specialist"

    # After evolution planning, restart the cycle
    sleep 30
    auto_evolve_next_iteration
}

auto_evolve_next_iteration() {
    log "EVOLVE" "Auto-evolving to next iteration"

    # Create new stories if needed
    create_next_iteration_stories

    # Restart cycle
    trigger_planning_phase
}

# Story sharding automation
create_next_iteration_stories() {
    log "STORIES" "Creating stories for next iteration"

    local story_dir="$BUILD_DIR/bmad_stories"
    mkdir -p "$story_dir"

    # Check what needs to be done next
    local current_passes=$(grep -o '"status": "pass"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l)
    current_passes=$(echo "$current_passes" | tr -d ' \n\r')

    # VERIFICATION: Verify test results before using them
    if [ -f "$VERIFICATION_ENGINE" ] && [ -f "$BUILD_DIR/regression_results.json" ]; then
        local current_fails=$(grep -o '"status": "fail"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l)
        current_fails=$(echo "$current_fails" | tr -d ' \n\r')

        if ! "$VERIFICATION_ENGINE" tests "$BUILD_DIR/regression_results.json" "$current_passes" "$current_fails" >/dev/null 2>&1; then
            log "VERIFY_FAIL" "Test results verification failed - using 0 passes"
            current_passes=0
        else
            log "VERIFY_PASS" "Test results verified: $current_passes passes, $current_fails fails"
        fi
    fi

    if [ "$current_passes" -lt 20 ]; then
        create_story "basic-parser-features" "Implement basic parsing features to reach 20+ passing tests"
    elif [ "$current_passes" -lt 35 ]; then
        create_story "advanced-cpp-constructs" "Add advanced C++ construct parsing to reach 35+ passing tests"
    elif [ "$current_passes" -lt 50 ]; then
        create_story "template-namespace-support" "Implement template and namespace support for self-hosting"
    else
        create_story "mlir-integration-prep" "Prepare MLIR integration for Stage2 architecture"
    fi
}

create_story() {
    local story_name=$1
    local story_description=$2
    local story_file="$BUILD_DIR/bmad_stories/${story_name}.story.md"

    cat > "$story_file" <<EOF
# Story: $story_name

## Description
$story_description

## Auto-Generated Context
- Current passes: $(grep -c '"status": "pass"' "$BUILD_DIR/regression_results.json" 2>/dev/null || echo "0")
- Current fails: $(grep -c '"status": "fail"' "$BUILD_DIR/regression_results.json" 2>/dev/null || echo "0")
- Generated at: $(date)
- Automation phase: $(get_current_state)

## Implementation Strategy
This story was auto-generated by the BMAD automation engine based on current regression metrics.

## Acceptance Criteria
- [ ] Regression test improvement
- [ ] No silent code deletion
- [ ] Maintains existing functionality
- [ ] Progress toward self-hosting

## Next Actions
The automation engine will assign this to the appropriate agent based on FSM state.
EOF

    echo "PENDING" > "$BUILD_DIR/bmad_stories/current_story.status"
    log "STORY" "Created: $story_name"
}

# Main automation loop
automation_main_loop() {
    log "ENGINE" "Starting BMAD automation main loop"

    local loop_count=0
    local max_loops=10  # Limit for demo purposes

    while [ $loop_count -lt $max_loops ]; do
        local current_state=$(get_current_state)

        # Check triggers and advance state machine
        if check_merge_request_trigger; then
            trigger_delivery_phase
        elif check_task_completion_trigger; then
            auto_evolve_next_iteration
        elif check_regression_failure_trigger && [ "$current_state" != "debugging" ]; then
            trigger_debug_phase
        elif check_self_hosting_progress && [ "$current_state" != "evolution" ]; then
            trigger_evolution_phase
        fi

        # State-based actions
        case "$current_state" in
            "idle")
                log "ENGINE" "Starting automation from idle state"
                trigger_planning_phase
                ;;
            "planning"|"development"|"testing"|"debugging"|"delivery"|"evolution")
                # Normal operation - agents are handling current phase
                log "ENGINE" "Phase: $current_state, Active agents: $(get_active_agents | wc -l)"
                ;;
        esac

        sleep $AGENT_CHECK_INTERVAL
        loop_count=$((loop_count + 1))
    done

    log "ENGINE" "Demo loop completed ($max_loops iterations)"
}

# Command interface
case "${1:-start}" in
    "start")
        log "ENGINE" "🚀 Starting BMAD automation engine"
        start_llm_heartbeat_daemon
        automation_main_loop
        ;;
    "stop")
        log "ENGINE" "🛑 Stopping BMAD automation engine"
        stop_llm_heartbeat_daemon
        set_state "idle"
        clear_active_agents
        ;;
    "status")
        echo -e "${BLUE}BMAD Automation Engine Status${NC}"
        echo "Current state: $(get_current_state)"
        echo "Active agents: $(get_active_agents | tr '\n' ' ')"
        echo "Heartbeat daemon: $([ -f "$AUTOMATION_STATE/heartbeat_daemon.pid" ] && echo "RUNNING" || echo "STOPPED")"
        ;;
    "trigger")
        case "$2" in
            "planning") trigger_planning_phase ;;
            "development") trigger_development_phase ;;
            "testing") trigger_testing_phase ;;
            "debug") trigger_debug_phase ;;
            "delivery") trigger_delivery_phase ;;
            "evolution") trigger_evolution_phase ;;
            "merge") trigger_delivery_phase ;;
            *) echo "Usage: $0 trigger {planning|development|testing|debug|delivery|evolution|merge}" ;;
        esac
        ;;
    "heartbeat")
        # Manual heartbeat for specific agent
        if [ $# -ne 2 ]; then
            echo "Usage: $0 heartbeat <agent_name>"
            exit 1
        fi
        llm_heartbeat "$2"
        ;;
    "create-story")
        if [ $# -ne 3 ]; then
            echo "Usage: $0 create-story <name> <description>"
            exit 1
        fi
        create_story "$2" "$3"
        ;;
    *)
        echo "BMAD Automation Engine"
        echo "Usage: $0 {start|stop|status|trigger <phase>|heartbeat <agent>|create-story <name> <desc>}"
        echo ""
        echo "Automation phases:"
        echo "  planning     - Activate analyst and architect agents"
        echo "  development  - Activate dev and scrum master agents"
        echo "  testing      - Activate QA agents"
        echo "  debug        - Activate debug engineers with MCP iterator"
        echo "  delivery     - Final validation before evolution"
        echo "  evolution    - Self-hosting milestone celebration and next stage prep"
        echo ""
        echo "Triggers:"
        echo "  merge        - Manual merge request trigger"
        echo ""
        echo "The engine automatically advances through phases based on:"
        echo "  - Git merge commits"
        echo "  - Task completion status"
        echo "  - Regression test results"
        echo "  - Self-hosting progress metrics"
        ;;
esac