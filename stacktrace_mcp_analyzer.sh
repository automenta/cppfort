#!/bin/bash
# stacktrace_mcp_analyzer.sh - Capture crash stacktraces and analyze with MCP + LCEL

BINARY="$1"
MCP_SERVER="./src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
DEBUG_DIR="build/stacktrace_debug"
NVIDIA_API_KEY="${NVIDIA_API_KEY:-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}"

mkdir -p "$DEBUG_DIR"

if [[ -z "$BINARY" ]]; then
    echo "Usage: $0 <binary_to_run>"
    exit 1
fi

echo "🔍 Running $BINARY with crash analysis..."

# Run binary and capture crash output
CRASH_LOG="$DEBUG_DIR/crash_$(date +%s).log"
echo "Running: $BINARY" > "$CRASH_LOG"
echo "Timestamp: $(date)" >> "$CRASH_LOG"
echo "--- CRASH OUTPUT ---" >> "$CRASH_LOG"

# Use lldb to capture stacktrace on crash
lldb -o "run" -o "bt" -o "quit" -- "$BINARY" >> "$CRASH_LOG" 2>&1

echo "📊 Crash captured to: $CRASH_LOG"

# Extract stacktrace
STACKTRACE=$(grep -A 20 "thread #1" "$CRASH_LOG" | head -20)

if [[ -n "$STACKTRACE" ]]; then
    echo "🔬 Stacktrace found - analyzing with MCP + LCEL"

    # Create MCP session for stacktrace analysis
    SESSION_ID="crash-$(date +%s)"
    MCP_LOG="$DEBUG_DIR/mcp_$SESSION_ID.json"

    echo "📱 Starting MCP analysis turn..."

    # Send stacktrace analysis to MCP
    {
        echo '{"cmd":"init"}'
        echo '{"cmd":"load","sess":"'$SESSION_ID'","source":"'$BINARY'","entry":"crash_analysis"}'
        echo '{"cmd":"step","sess":"'$SESSION_ID'"}'
        echo '{"cmd":"teardown","sess":"'$SESSION_ID'"}'
    } | $MCP_SERVER > "$MCP_LOG" 2>&1

    echo "✅ MCP turn complete: $MCP_LOG"

    # Analyze stacktrace with NVIDIA/Kimi
    echo "🤖 Analyzing stacktrace with LCEL..."

    PROMPT="Analyze this crash stacktrace and provide fix recommendations:

BINARY: $BINARY
STACKTRACE:
$STACKTRACE

CRASH LOG EXCERPT:
$(tail -20 "$CRASH_LOG")

Provide:
1. Root cause of crash
2. Specific line/function causing issue
3. Fix recommendation
4. Prevention strategy

Keep response practical and actionable."

    ANALYSIS=$(curl -s -X POST "https://integrate.api.nvidia.com/v1/chat/completions" \
        -H "Authorization: Bearer $NVIDIA_API_KEY" \
        -H "Content-Type: application/json" \
        -d "{
            \"model\": \"moonshotai/kimi-k2-instruct-0905\",
            \"messages\": [{\"role\": \"user\", \"content\": \"$PROMPT\"}],
            \"temperature\": 0.2,
            \"max_tokens\": 1024
        }" 2>/dev/null)

    if echo "$ANALYSIS" | jq -e '.choices[0].message.content' >/dev/null 2>&1; then
        LCEL_RESULT=$(echo "$ANALYSIS" | jq -r '.choices[0].message.content')
        echo "🎯 LCEL Analysis Complete:"
        echo "$LCEL_RESULT"

        # Save analysis
        cat > "$DEBUG_DIR/analysis_$SESSION_ID.txt" << EOF
CRASH ANALYSIS FOR: $BINARY
Generated: $(date)
Session ID: $SESSION_ID

STACKTRACE:
$STACKTRACE

LCEL ANALYSIS:
$LCEL_RESULT
EOF

        echo "💾 Analysis saved to: $DEBUG_DIR/analysis_$SESSION_ID.txt"
    else
        echo "⚠️ LCEL analysis failed - check API key"
    fi
else
    echo "❌ No stacktrace found in crash log"
fi

echo "🔍 Stacktrace analysis complete"