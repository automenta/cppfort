#!/bin/bash

# Batch Log Analyzer - Process multiple marathon regression logs through MCP LCEL
echo "🔥 Starting batch log analysis..."

LOG_DIR="build/marathon_regression"
OUTPUT_DIR="build/mcp_analysis_results"
mkdir -p "$OUTPUT_DIR"

# Counter for progress tracking
total_logs=0
processed=0
failed=0

# Count total logs first
for log_file in "$LOG_DIR"/*.log; do
    if [ -f "$log_file" ]; then
        ((total_logs++))
    fi
done

echo "📊 Found $total_logs log files to analyze"

# Process each log file
for log_file in "$LOG_DIR"/*.log; do
    if [ -f "$log_file" ]; then
        ((processed++))
        log_name=$(basename "$log_file" .log)
        output_file="$OUTPUT_DIR/${log_name}_analysis.json"

        echo "🔄 [$processed/$total_logs] Analyzing: $log_name"

        # Run MCP LCEL analysis on the log file
        if python3 ./mcp_lcel_integration.py "$log_file" > "$output_file" 2>/dev/null; then
            echo "   ✅ Analysis complete -> $output_file"
        else
            echo "   ❌ Analysis failed"
            ((failed++))
        fi
    fi
done

echo ""
echo "📈 Batch Analysis Summary:"
echo "   Total logs: $total_logs"
echo "   Processed: $processed"
echo "   Failed: $failed"
echo "   Success rate: $(( (processed - failed) * 100 / total_logs ))%"
echo "   Results directory: $OUTPUT_DIR"

# Show sample results
echo ""
echo "🔍 Sample analysis results:"
for result_file in "$OUTPUT_DIR"/*.json; do
    if [ -f "$result_file" ]; then
        echo "   📄 $(basename "$result_file")"
        # Show the analysis method and conversation turns
        jq -r '.analysis_method + " - " + (.conversation_turns | tostring) + " turns"' "$result_file" 2>/dev/null || echo "   (parsing error)"
        break
    fi
done

echo "✅ Batch log analysis complete"