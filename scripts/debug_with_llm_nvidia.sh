#!/bin/bash
# debug_with_llm_nvidia.sh - Nvidia LLM-powered turn-taking debugging for Stage1 regressions
# Uses MCP server with real Nvidia API calls for cooperative debugging

set -e

# Configuration
WORKSPACE_ROOT="/Users/jim/work/cppfort"
BUILD_DIR="$WORKSPACE_ROOT/build"
STAGE1_BIN="$BUILD_DIR/stage1_transpiler"
TEST_FILE="$BUILD_DIR/debug_test.cpp2"
ERROR_JSON="$BUILD_DIR/debug_error.json"

# Nvidia API Configuration
LLM_ENDPOINT="${LLM_ENDPOINT:-https://integrate.api.nvidia.com/v1/chat/completions}"
LLM_MODEL="${LLM_MODEL:-meta/llama-3.1-405b-instruct}"
NVIDIA_API_KEY="${NVIDIA_API_KEY:-your-nvidia-api-key-here}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Generate LCEL Context ID for turn-taking cooperative dialog
generate_lcel_context() {
    MCP_GLOB="${MCP_GLOB:-*.cpp2}"
    TIMESTAMP=$(date +%s%N)
    SESSION_FILES=$(ls $MCP_GLOB 2>/dev/null | wc -l)
    CONTEXT_ID="lcel-$(echo $TIMESTAMP | md5sum | cut -d' ' -f1 | head -c8)-s$SESSION_FILES"
    echo "{\"context_id\":\"$CONTEXT_ID\",\"turn\":0,\"cooperative\":true,\"mcp_glob\":\"$MCP_GLOB\"}"
}

# Create a broken cpp2 file to trigger C++ compilation error
create_broken_test() {
    log_info "Creating broken cpp2 test file..."
    cat > "$TEST_FILE" << 'BROKEN_EOF'
func: () = {
    a : int = 5;
    int b = 4;
    c: int = 3;
}
BROKEN_EOF
}

# Capture Stage1 transpilation + C++ compilation error
capture_error() {
    log_info "Running Stage1 transpiler and C++ compiler to capture error..."

    if [ ! -x "$STAGE1_BIN" ]; then
        log_error "Stage1 transpiler not found: $STAGE1_BIN"
        exit 1
    fi

    local output_file="$BUILD_DIR/debug_output.cpp"
    local binary_file="$BUILD_DIR/debug_binary"
    local error_output=""
    local stage="transpile"

    log_info "Step 1: Transpiling cpp2 to C++..."
    if "$STAGE1_BIN" "$TEST_FILE" -o "$output_file" 2>&1; then
        log_info "Transpilation succeeded, now compiling C++..."
        if error_output=$(g++-13 -std=c++20 -I"$WORKSPACE_ROOT/src/main/cpp" -I"$WORKSPACE_ROOT/src/main/cpp2/stage1" "$output_file" -o "$binary_file" 2>&1); then
            log_error "Expected compilation to fail, but it succeeded"
            exit 1
        else
            stage="compile"
            log_info "C++ compilation failed as expected"
        fi
    else
        error_output=$(echo "$error_output" | tr '\n' ' ')
        log_info "Transpilation failed"
    fi

    log_info "Captured error output: ${#error_output} characters"

    local error_message=$(echo "$error_output" | grep -E "(error|Error)" | head -1)
    local file_line=$(echo "$error_output" | grep -E ":[0-9]+:" | head -1)

    cat > "$ERROR_JSON" << JSON_EOF
{
    "error_type": "$stage",
    "source_file": "$TEST_FILE",
    "cpp_output_file": "$output_file",
    "error_message": "$error_message",
    "file_line": "$file_line",
    "full_error": "$error_output",
    "cpp2_source": "$(cat "$TEST_FILE" | jq -R -s .)",
    "cpp_output": "$(cat "$output_file" 2>/dev/null | jq -R -s .)",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON_EOF

    log_info "Error context saved to $ERROR_JSON"
}

# Send error to Nvidia LLM for turn-taking analysis via MCP server
send_to_llm() {
    log_info "Starting Nvidia LLM turn-taking analysis via MCP server..."

    local mcp_server="$WORKSPACE_ROOT/src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
    if [ ! -x "$mcp_server" ]; then
        log_error "MCP debug server not found: $mcp_server"
        exit 1
    fi

    local mcp_fifo="$BUILD_DIR/mcp_fifo"
    local mcp_response="$BUILD_DIR/mcp_response.txt"
    rm -f "$mcp_fifo" "$mcp_response" 2>/dev/null || true
    mkfifo "$mcp_fifo" 2>/dev/null || { log_error "Failed to create FIFO"; exit 1; }

    log_info "Starting MCP server for Nvidia LLM turn-taking..."
    "$mcp_server" < "$mcp_fifo" > "$mcp_response" 2>&1 &
    local mcp_pid=$!

    sleep 0.2
    if ! kill -0 $mcp_pid 2>/dev/null; then
        log_error "MCP server failed to start"
        exit 1
    fi

    local session_id="nvidia-debug-$(date +%s)"
    echo '{"cmd":"init","client":"nvidia-llm-debug","features":["stepping","watches","turntaking"]}' > "$mcp_fifo"
    sleep 0.1

    local load_cmd="{\"cmd\":\"load\",\"sess\":\"$session_id\",\"source\":\"$TEST_FILE\",\"entry\":\"main\"}"
    echo "$load_cmd" > "$mcp_fifo"
    sleep 0.1

    local watch_cmds=(
        "{\"cmd\":\"watch\",\"sess\":\"$session_id\",\"expr\":\"error_message\"}"
        "{\"cmd\":\"watch\",\"sess\":\"$session_id\",\"expr\":\"source_line\"}"
        "{\"cmd\":\"watch\",\"sess\":\"$session_id\",\"expr\":\"cpp_output\"}"
        "{\"cmd\":\"watch\",\"sess\":\"$session_id\",\"expr\":\"llm_turn\"}"
    )

    for watch_cmd in "${watch_cmds[@]}"; do
        echo "$watch_cmd" > "$mcp_fifo"
        sleep 0.05
    done

    # Nvidia API turn-taking loop
    local turn=0
    local max_turns=5
    local conversation_history=""

    while [ $turn -lt $max_turns ]; do
        log_info "=== TURN $((turn + 1))/$max_turns ==="

        local step_cmd="{\"cmd\":\"step\",\"sess\":\"$session_id\",\"turn\":$turn}"
        echo "$step_cmd" > "$mcp_fifo"
        sleep 0.2

        local error_context=$(cat "$ERROR_JSON" 2>/dev/null || echo "{}")
        local cpp2_source=$(cat "$TEST_FILE" 2>/dev/null || echo "")
        local cpp_output=$(cat "$BUILD_DIR/debug_output.cpp" 2>/dev/null || echo "")

        local prompt="You are debugging a Cpp2 compilation error. This is turn $((turn + 1)) of $max_turns in our cooperative debugging session.

CONTEXT:
- Session ID: $session_id
- LCEL Context: $LCEL_CONTEXT
- Error Type: $(echo "$error_context" | jq -r '.error_type // "unknown"')
- Error Message: $(echo "$error_context" | jq -r '.error_message // "no error"')

CPP2 SOURCE:
$cpp2_source

C++ OUTPUT:
$cpp_output

CONVERSATION HISTORY:
$conversation_history

INSTRUCTIONS:
1. Analyze the Cpp2 syntax error
2. Provide specific fix recommendations
3. Explain your reasoning clearly
4. If this is not the final turn, suggest what to investigate next
5. Use turn-taking: ask specific questions for the next turn if needed

Your response should be actionable and focused on Stage1 regression debugging."

        local nvidia_payload="{
            \"model\": \"$LLM_MODEL\",
            \"messages\": [{\"role\": \"user\", \"content\": \"$prompt\"}],
            \"temperature\": 0.3,
            \"max_tokens\": 1024,
            \"stream\": false
        }"

        log_info "Calling Nvidia API for turn $((turn + 1))..."
        local nvidia_response=$(curl -s -X POST "$LLM_ENDPOINT" \
            -H "Authorization: Bearer $NVIDIA_API_KEY" \
            -H "Content-Type: application/json" \
            -d "$nvidia_payload" 2>/dev/null || echo '{"error": "API call failed"}')

        local analysis=$(echo "$nvidia_response" | jq -r '.choices[0].message.content // "API Error"' 2>/dev/null || echo "Failed to parse API response")

        conversation_history="$conversation_history
TURN $((turn + 1)): $analysis"

        local analysis_cmd="{\"cmd\":\"llm_analysis\",\"sess\":\"$session_id\",\"turn\":$turn,\"analysis\":\"$analysis\"}"
        echo "$analysis_cmd" > "$mcp_fifo"

        log_info "Turn $((turn + 1)) analysis:"
        echo "$analysis"

        if echo "$analysis" | grep -q "FIXED\|COMPLETE\|SOLVED"; then
            log_info "Analysis indicates issue is resolved, ending turn-taking"
            break
        fi

        turn=$((turn + 1))
        sleep 0.3
    done

    cat > "$BUILD_DIR/llm_response.json" << LLM_EOF
{
    "response": "$conversation_history",
    "model": "$LLM_MODEL",
    "session_id": "$session_id",
    "mcp_server_used": true,
    "mcp_pid": $mcp_pid,
    "turns_completed": $turn,
    "lcel_context": $LCEL_CONTEXT,
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
LLM_EOF

    echo "{\"cmd\":\"teardown\",\"sess\":\"$session_id\"}" > "$mcp_fifo"
    sleep 0.2
    kill $mcp_pid 2>/dev/null || true
    rm -f "$mcp_fifo" "$mcp_response"

    log_info "Nvidia LLM turn-taking analysis complete with $turn turns"
}

# Main execution
main() {
    log_info "Starting Nvidia LLM-powered turn-taking debugging for Stage1 regressions"

    LCEL_CONTEXT=$(generate_lcel_context)
    log_info "Generated LCEL Context: $LCEL_CONTEXT"

    create_broken_test
    capture_error
    send_to_llm

    log_info "Turn-taking debugging complete!"
    log_info "Error JSON: $ERROR_JSON"
    log_info "LLM Response: $BUILD_DIR/llm_response.json"
    log_info "LCEL Context used: $LCEL_CONTEXT"
}

main "$@"