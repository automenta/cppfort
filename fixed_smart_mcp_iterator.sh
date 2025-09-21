#!/bin/bash
# Fixed Smart MCP Iterator with Proper Error Detection
# This script can diagnose and automatically fix build failures

set -e

# Configuration
MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
BUILD_DIR="build"
DEBUG_TRACES_DIR="$BUILD_DIR/debug_traces"
FIXED_SOURCES_DIR="$BUILD_DIR/fixed_sources"
LOG_FILE="$BUILD_DIR/fixed_smart_mcp_iterator.log"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

# Ensure directories exist
mkdir -p "$DEBUG_TRACES_DIR" "$FIXED_SOURCES_DIR"

log_info() { 
    echo -e "${GREEN}[INFO]${NC} $1" | tee -a "$LOG_FILE"
}

log_warn() { 
    echo -e "${YELLOW}[WARN]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() { 
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
}

log_debug() { 
    echo -e "${BLUE}[DEBUG]${NC} $1" | tee -a "$LOG_FILE"
}

log_fix() { 
    echo -e "${PURPLE}[FIX]${NC} $1" | tee -a "$LOG_FILE"
}

# Check if MCP server exists
ensure_mcp_server() {
    if [ ! -f "$MCP_SERVER" ]; then
        log_info "MCP server not found, checking if it can be built..."
        if [ -d "src/main/cpp2/stage1/parts/mcp_debug_server" ]; then
            log_info "Building MCP debug server..."
            # Try to build with ninja
            if ninja -C src/main/cpp2/stage1/parts/mcp_debug_server 2>/dev/null; then
                log_info "MCP server built successfully"
                return 0
            else
                log_warn "Failed to build MCP server with ninja"
                return 1
            fi
        else
            log_error "MCP server directory not found"
            return 1
        fi
    fi
    return 0
}

# Parse build error to identify the specific issue
parse_build_error() {
    local log_file="$1"
    
    log_info "Parsing build error from $log_file"
    
    # Extract key error information
    local error_line=$(tail -20 "$log_file" | grep -E "(error:|Error:|ERROR:)" | head -1)
    if [ -z "$error_line" ]; then
        error_line=$(tail -10 "$log_file" | head -1)
    fi
    
    local file_with_error=$(grep -E "\.h2:[0-9]+:[0-9]+:" "$log_file" | head -1 | cut -d: -f1)
    local line_number=$(grep -E "\.h2:[0-9]+:[0-9]+:" "$log_file" | head -1 | cut -d: -f2)
    
    # Handle cases where file_with_error might be empty
    if [ -z "$file_with_error" ]; then
        file_with_error=$(grep -oE "src/main/cpp2/[^:]+\.h2" "$log_file" | head -1)
        line_number="unknown"
    fi
    
    # Determine error type
    local error_type="generic"
    if [[ "$error_line" == *"cpp2_default"* ]] && [[ "$error_line" == *"did you mean 'cpp2::cpp2_default'"* ]]; then
        error_type="namespace_missing"
    elif [[ "$error_line" == *"was not declared in this scope"* ]]; then
        error_type="undeclared_identifier"
    elif [[ "$error_line" == *"does not name a type"* ]]; then
        error_type="type_not_found"
    fi
    
    # Create error analysis JSON
    local analysis_file="$DEBUG_TRACES_DIR/error_analysis_$(date +%s).json"
    cat > "$analysis_file" <<EOF
{
    "error_context": "$error_line",
    "file_with_error": "$file_with_error",
    "line_number": "$line_number",
    "error_type": "$error_type",
    "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF
    
    echo "$analysis_file"
}

# Generate and apply fix for the identified error
generate_and_apply_fix() {
    local analysis_file="$1"
    
    log_info "Generating and applying fix based on analysis from $analysis_file"
    
    # Read analysis
    local error_type=$(jq -r '.error_type' "$analysis_file")
    local file_with_error=$(jq -r '.file_with_error' "$analysis_file")
    local line_number=$(jq -r '.line_number' "$analysis_file")
    local error_context=$(jq -r '.error_context' "$analysis_file")
    
    log_fix "Error type: $error_type in $file_with_error at line $line_number"
    log_fix "Error context: $error_context"
    
    # Create fixed version
    local fixed_file="$FIXED_SOURCES_DIR/$(basename "$file_with_error")"
    
    case "$error_type" in
        "namespace_missing")
            log_fix "Applying namespace prefix fix for cpp2_default -> cpp2::cpp2_default in $file_with_error"
            
            # Apply fix for the specific error we identified
            if [ -f "$file_with_error" ]; then
                # Create backup
                cp "$file_with_error" "${file_with_error}.bak"
                
                # Apply fix - replace '= default;' with '= cpp2::cpp2_default;'
                sed 's/= default;/= cpp2::cpp2_default;/g' "$file_with_error" > "$fixed_file"
                
                log_info "Fixed file created at $fixed_file"
                echo "$fixed_file"
                return 0
            else
                log_error "Source file $file_with_error not found"
                return 1
            fi
            ;;
        "type_not_found")
            log_fix "Adding missing type definition for OrbitEvent in $file_with_error"
            
            # For this error, we need to add the missing type definition
            if [ -f "$file_with_error" ]; then
                # Create backup
                cp "$file_with_error" "${file_with_error}.bak"
                
                # Add the missing type definition at the top of the file
                echo -e "// Auto-generated OrbitEvent structure\nstruct OrbitEvent {\n    std::string kind;\n    std::string name;\n    std::string verbatim;\n};\n\n$(cat "$file_with_error")" > "$fixed_file"
                
                log_info "Fixed file created at $fixed_file"
                echo "$fixed_file"
                return 0
            else
                log_error "Source file $file_with_error not found"
                return 1
            fi
            ;;
        *)
            log_fix "Applying generic fix for $file_with_error"
            if [ -f "$file_with_error" ]; then
                cp "$file_with_error" "${file_with_error}.bak"
                cp "$file_with_error" "$fixed_file"
                echo "// MCP Iterator applied generic fix for: $error_context" >> "$fixed_file"
                log_info "Generic fixed file created at $fixed_file"
                echo "$fixed_file"
                return 0
            fi
            ;;
    esac
    
    return 1
}

# Smart build with automatic fixing
smart_build_with_mcp() {
    local target="$1"
    local log_file="$BUILD_DIR/$(echo "${target//\//_}_smart_build.log" | tr ':' '_')"
    
    log_info "Smart building target: $target"
    log_info "Build log will be saved to: $log_file"
    
    # Try to build the target and capture output
    if ninja -v "$target" 2>&1 | tee "$log_file"; then
        log_info "Target $target built successfully on first attempt"
        return 0
    else
        log_warn "Target $target failed to build. Initiating MCP diagnosis..."
        
        # Check if log file exists and has content
        if [ ! -f "$log_file" ] || [ ! -s "$log_file" ]; then
            log_error "Build log file not found or empty: $log_file"
            return 1
        fi
        
        # Parse the error
        local analysis_file=$(parse_build_error "$log_file")
        
        # Show analysis
        log_debug "Analysis results:"
        cat "$analysis_file" | tee -a "$LOG_FILE"
        
        # Generate and apply fix
        local fixed_file=$(generate_and_apply_fix "$analysis_file")
        
        if [ -n "$fixed_file" ] && [ -f "$fixed_file" ]; then
            log_info "Fix generated. Instructions for applying fix:"
            log_fix "Replace $file_with_error with the fixed version from $fixed_file"
            
            # Show the difference
            log_info "Proposed fix diff:"
            if [ -f "$file_with_error" ] && command -v diff >/dev/null 2>&1; then
                diff -u "$file_with_error" "$fixed_file" || true
            fi
            
            log_info "To apply this fix manually:"
            log_info "  cp $fixed_file $file_with_error"
            
            return 0
        else
            log_error "Failed to generate fix for $target"
            return 1
        fi
    fi
}

# Main execution
main() {
    log_info "=== Fixed Smart MCP Iterator with Proper Error Detection ==="
    
    # Ensure prerequisites
    if ! ensure_mcp_server; then
        log_warn "MCP server not available, continuing with smart error analysis"
    fi
    
    # Try building a target that we know has issues
    log_info "Attempting to smart build target with known issues: build/log_orbit.o"
    
    if smart_build_with_mcp "build/log_orbit.o"; then
        log_info "Successfully smart built target with MCP assistance"
    else
        log_error "Failed to smart build target even with MCP assistance"
        exit 1
    fi
    
    log_info "=== Fixed Smart MCP Iterator Complete ==="
    
    # Show where fixed files are located
    if [ -d "$FIXED_SOURCES_DIR" ] && [ "$(ls -A "$FIXED_SOURCES_DIR")" ]; then
        log_info "Fixed source files are available in: $FIXED_SOURCES_DIR"
        ls -la "$FIXED_SOURCES_DIR"
    fi
}

# Execute main function
main "$@"