#!/bin/bash
# BMAD Background Daemon
# Keeps LLM shells active with periodic heartbeats and automatic restarts
# Monitors for triggers and maintains continuous agent activity

set -e

# Configuration
DAEMON_PID_FILE="/tmp/bmad_daemon.pid"
DAEMON_LOG_FILE="build/bmad_automation_logs/daemon.log"
HEARTBEAT_INTERVAL=300  # 5 minutes
MONITOR_INTERVAL=60     # 1 minute
RESTART_INTERVAL=3600   # 1 hour - restart shells to prevent memory bloat

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BMAD_ENGINE="$PROJECT_ROOT/bmad_automation_engine.sh"

# Logging
daemon_log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [DAEMON] $*" >> "$DAEMON_LOG_FILE"
}

# Check if daemon is already running
is_daemon_running() {
    if [ -f "$DAEMON_PID_FILE" ]; then
        local pid=$(cat "$DAEMON_PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        else
            rm -f "$DAEMON_PID_FILE"
            return 1
        fi
    fi
    return 1
}

# LLM shell management
active_llm_shells=()

start_llm_shell() {
    local agent_type="$1"
    local shell_id="bmad_${agent_type}_$$"

    daemon_log "Starting LLM shell for $agent_type (ID: $shell_id)"

    # This would start your actual LLM shell/agent
    # For now, we'll simulate with a background process
    case "$agent_type" in
        "developer")
            # Start developer agent shell
            (
                while true; do
                    daemon_log "Developer agent heartbeat"
                    sleep $HEARTBEAT_INTERVAL
                done
            ) &
            ;;
        "qa")
            # Start QA agent shell
            (
                while true; do
                    daemon_log "QA agent heartbeat"
                    # Run light regression check periodically
                    if [ -f "scripts/ci_test_harness.sh" ]; then
                        timeout 30 bash scripts/ci_test_harness.sh --quick || true
                    fi
                    sleep $HEARTBEAT_INTERVAL
                done
            ) &
            ;;
        "debug")
            # Start debug agent with MCP server monitoring
            (
                while true; do
                    daemon_log "Debug agent heartbeat"
                    if [ -f "src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server" ]; then
                        echo '{"cmd":"health_check"}' | timeout 5 src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server >/dev/null 2>&1 || true
                    fi
                    sleep $HEARTBEAT_INTERVAL
                done
            ) &
            ;;
    esac

    local pid=$!
    active_llm_shells+=("$agent_type:$pid")
    daemon_log "Started LLM shell: $agent_type (PID: $pid)"
}

stop_llm_shell() {
    local agent_type="$1"

    for i in "${!active_llm_shells[@]}"; do
        if [[ "${active_llm_shells[i]}" == "$agent_type:"* ]]; then
            local pid=$(echo "${active_llm_shells[i]}" | cut -d: -f2)
            if kill "$pid" 2>/dev/null; then
                daemon_log "Stopped LLM shell: $agent_type (PID: $pid)"
            fi
            unset active_llm_shells[i]
            break
        fi
    done
}

restart_llm_shells() {
    daemon_log "Restarting all LLM shells to prevent memory bloat"

    local current_agents=()
    for shell in "${active_llm_shells[@]}"; do
        local agent_type=$(echo "$shell" | cut -d: -f1)
        current_agents+=("$agent_type")
        stop_llm_shell "$agent_type"
    done

    sleep 5

    for agent_type in "${current_agents[@]}"; do
        start_llm_shell "$agent_type"
    done
}

# Trigger monitoring
monitor_git_triggers() {
    local last_commit_hash=$(git rev-parse HEAD 2>/dev/null || echo "")

    while true; do
        sleep $MONITOR_INTERVAL

        # Check for new commits
        local current_commit=$(git rev-parse HEAD 2>/dev/null || echo "")
        if [ "$current_commit" != "$last_commit_hash" ] && [ -n "$current_commit" ]; then
            local commit_msg=$(git log -1 --pretty=format:"%s" 2>/dev/null || echo "")

            daemon_log "New commit detected: $commit_msg"

            # Check for merge commits
            if echo "$commit_msg" | grep -qi "merge\|Merge"; then
                daemon_log "Merge commit detected - triggering automation"
                "$BMAD_ENGINE" trigger delivery &
            fi

            last_commit_hash="$current_commit"
        fi

        # Check regression results
        if [ -f "build/regression_results.json" ]; then
            local fails=$(grep -c '"status": "fail"' "build/regression_results.json" 2>/dev/null || echo "0")
            local passes=$(grep -c '"status": "pass"' "build/regression_results.json" 2>/dev/null || echo "0")

            # High failure rate trigger
            if [ "$fails" -gt 10 ]; then
                daemon_log "High failure rate detected ($fails fails) - triggering debug"
                "$BMAD_ENGINE" trigger debug &
            fi

            # Self-hosting milestone trigger
            if [ "$passes" -ge 50 ]; then
                daemon_log "Self-hosting milestone reached ($passes passes) - triggering evolution"
                "$BMAD_ENGINE" trigger evolution &
            fi
        fi

        # Check if automation engine is still running
        if ! pgrep -f "bmad_automation_engine.sh" >/dev/null; then
            daemon_log "Automation engine not running - restarting"
            "$BMAD_ENGINE" start &
        fi
    done
}

# Main daemon loop
daemon_main() {
    daemon_log "BMAD daemon started (PID: $$)"

    # Start initial LLM shells
    start_llm_shell "developer"
    start_llm_shell "qa"
    start_llm_shell "debug"

    # Start trigger monitoring in background
    monitor_git_triggers &
    local monitor_pid=$!

    # Main daemon loop
    local restart_timer=0
    while true; do
        sleep $MONITOR_INTERVAL

        # Periodic LLM shell health check
        for shell in "${active_llm_shells[@]}"; do
            local agent_type=$(echo "$shell" | cut -d: -f1)
            local pid=$(echo "$shell" | cut -d: -f2)

            if ! kill -0 "$pid" 2>/dev/null; then
                daemon_log "LLM shell $agent_type (PID: $pid) died - restarting"
                stop_llm_shell "$agent_type"
                start_llm_shell "$agent_type"
            fi
        done

        # Periodic restart to prevent memory bloat
        restart_timer=$((restart_timer + MONITOR_INTERVAL))
        if [ $restart_timer -ge $RESTART_INTERVAL ]; then
            restart_llm_shells
            restart_timer=0
        fi

        # Send heartbeat to automation engine
        if [ -f "$BMAD_ENGINE" ]; then
            "$BMAD_ENGINE" status >/dev/null 2>&1 || {
                daemon_log "Automation engine not responding - attempting restart"
                "$BMAD_ENGINE" start &
            }
        fi
    done
}

# Signal handlers
cleanup() {
    daemon_log "Daemon shutting down"

    # Stop all LLM shells
    for shell in "${active_llm_shells[@]}"; do
        local agent_type=$(echo "$shell" | cut -d: -f1)
        stop_llm_shell "$agent_type"
    done

    # Stop automation engine
    "$BMAD_ENGINE" stop 2>/dev/null || true

    # Clean up
    rm -f "$DAEMON_PID_FILE"
    exit 0
}

trap cleanup SIGTERM SIGINT

# Command interface
case "${1:-start}" in
    "start")
        if is_daemon_running; then
            echo "BMAD daemon is already running (PID: $(cat "$DAEMON_PID_FILE"))"
            exit 1
        fi

        echo "Starting BMAD daemon..."
        mkdir -p "$(dirname "$DAEMON_LOG_FILE")"

        # Start daemon in background
        nohup "$0" _daemon_main > "$DAEMON_LOG_FILE" 2>&1 &
        local daemon_pid=$!

        echo "$daemon_pid" > "$DAEMON_PID_FILE"
        echo "BMAD daemon started (PID: $daemon_pid)"
        echo "Log: $DAEMON_LOG_FILE"
        ;;

    "stop")
        if is_daemon_running; then
            local pid=$(cat "$DAEMON_PID_FILE")
            echo "Stopping BMAD daemon (PID: $pid)"
            kill "$pid"

            # Wait for graceful shutdown
            local timeout=10
            while [ $timeout -gt 0 ] && kill -0 "$pid" 2>/dev/null; do
                sleep 1
                timeout=$((timeout - 1))
            done

            if kill -0 "$pid" 2>/dev/null; then
                echo "Force killing daemon"
                kill -9 "$pid"
            fi

            rm -f "$DAEMON_PID_FILE"
            echo "BMAD daemon stopped"
        else
            echo "BMAD daemon is not running"
        fi
        ;;

    "status")
        if is_daemon_running; then
            local pid=$(cat "$DAEMON_PID_FILE")
            echo "BMAD daemon is running (PID: $pid)"
            echo "Log: $DAEMON_LOG_FILE"

            if [ -f "$DAEMON_LOG_FILE" ]; then
                echo "Last 5 log entries:"
                tail -5 "$DAEMON_LOG_FILE"
            fi
        else
            echo "BMAD daemon is not running"
        fi
        ;;

    "restart")
        "$0" stop
        sleep 2
        "$0" start
        ;;

    "logs")
        if [ -f "$DAEMON_LOG_FILE" ]; then
            tail -f "$DAEMON_LOG_FILE"
        else
            echo "No log file found: $DAEMON_LOG_FILE"
        fi
        ;;

    "_daemon_main")
        # Internal command - run daemon main loop
        echo $$ > "$DAEMON_PID_FILE"
        daemon_main
        ;;

    *)
        echo "BMAD Background Daemon"
        echo "Usage: $0 {start|stop|status|restart|logs}"
        echo ""
        echo "The daemon provides:"
        echo "  - Continuous LLM shell heartbeats"
        echo "  - Automatic shell restarts on failure"
        echo "  - Git trigger monitoring"
        echo "  - Regression result monitoring"
        echo "  - Automation engine health checks"
        ;;
esac