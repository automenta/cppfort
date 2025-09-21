#!/bin/bash
# Enhanced MCP Iterator with CouchDB integration and grammar analysis
set -e

# Configuration
MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"
COUCHDB_URL="http://localhost:5984"
SESSION_DB="mcp_sessions"
GRAMMAR_DB="grammar_analysis"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Ensure CouchDB is running
ensure_couchdb() {
    echo -e "${BLUE}[MCP] Ensuring CouchDB Stage3 is running...${NC}"

    if ! curl -s "$COUCHDB_URL/" >/dev/null 2>&1; then
        echo -e "${YELLOW}[MCP] Starting CouchDB...${NC}"
        # Start CouchDB in background if available
        if command -v couchdb >/dev/null 2>&1; then
            couchdb -b
            sleep 3
        else
            echo -e "${RED}[MCP] CouchDB not found. Install with: brew install couchdb${NC}"
            exit 1
        fi
    fi

    # Create databases if they don't exist
    curl -s -X PUT "$COUCHDB_URL/$SESSION_DB" >/dev/null 2>&1 || true
    curl -s -X PUT "$COUCHDB_URL/$GRAMMAR_DB" >/dev/null 2>&1 || true

    echo -e "${GREEN}[MCP] CouchDB Stage3 ready at $COUCHDB_URL${NC}"
}

# Store MCP session in CouchDB
store_mcp_session() {
    local session_id=$1
    local commands=$2
    local timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

    local session_doc=$(cat <<EOF
{
    "_id": "$session_id",
    "timestamp": "$timestamp",
    "commands": $commands,
    "type": "mcp_debug_session",
    "status": "active"
}
EOF
    )

    curl -s -X POST "$COUCHDB_URL/$SESSION_DB" \
         -H "Content-Type: application/json" \
         -d "$session_doc" >/dev/null

    echo -e "${GREEN}[MCP] Session $session_id stored in CouchDB${NC}"
}

# Analyze grammar weaknesses
analyze_grammar() {
    local session_id="grammar-$(date +%s)"
    echo -e "${YELLOW}[MCP] Starting grammar analysis session: $session_id${NC}"

    # Create enhanced MCP commands for grammar analysis
    local mcp_commands='[
        {"cmd":"init","client":"enhanced-mcp","features":["grammar_analysis","ast_debugging"]},
        {"cmd":"build_agenda","sess":"'$session_id'"},
        {"cmd":"analyze_grammar","sess":"'$session_id'","mode":"reversible_detection"},
        {"cmd":"parse_test_files","sess":"'$session_id'","pattern":"mixed-*.cpp2"},
        {"cmd":"report_ambiguities","sess":"'$session_id'"},
        {"cmd":"suggest_fixes","sess":"'$session_id'"},
        {"cmd":"teardown","sess":"'$session_id'"}
    ]'

    # Store session in CouchDB
    store_mcp_session "$session_id" "$mcp_commands"

    # Execute MCP commands
    echo "$mcp_commands" | jq -r '.[] | tostring' | while read cmd; do
        echo -e "${BLUE}[MCP] Executing: $(echo $cmd | jq -r .cmd)${NC}"
        echo "$cmd" | $MCP_SERVER
    done

    # Store results
    if [ -f "build/debug_traces/$session_id.json" ]; then
        echo -e "${GREEN}[MCP] Grammar analysis complete. Results in CouchDB.${NC}"

        # Update CouchDB with results
        local results=$(cat "build/debug_traces/$session_id.json")
        curl -s -X POST "$COUCHDB_URL/$GRAMMAR_DB" \
             -H "Content-Type: application/json" \
             -d "{
                 \"session_id\": \"$session_id\",
                 \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\",
                 \"analysis_results\": $results,
                 \"type\": \"grammar_analysis\"
             }" >/dev/null
    fi
}

# Test shell script robustness
test_shell_scripts() {
    echo -e "${YELLOW}[MCP] Testing shell script robustness...${NC}"

    local scripts=(
        "bmad-agents/integration.sh"
        "bmad-agents/rapid_regression_iterator.sh"
        "bmad-agents/punctuated_build_iterator.sh"
        "test_mcp_iterator.sh"
    )

    for script in "${scripts[@]}"; do
        if [ -f "$script" ]; then
            echo -e "${BLUE}[MCP] Testing: $script${NC}"

            # Test script syntax
            if bash -n "$script"; then
                echo -e "${GREEN}[MCP] ✓ $script syntax OK${NC}"
            else
                echo -e "${RED}[MCP] ✗ $script syntax ERROR${NC}"
            fi

            # Store script analysis in CouchDB
            curl -s -X POST "$COUCHDB_URL/$GRAMMAR_DB" \
                 -H "Content-Type: application/json" \
                 -d "{
                     \"script_path\": \"$script\",
                     \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\",
                     \"syntax_check\": \"$(bash -n "$script" 2>&1 || echo 'FAILED')\",
                     \"type\": \"shell_script_analysis\"
                 }" >/dev/null
        fi
    done
}

# Enhanced build iteration with CouchDB logging
enhanced_build_iteration() {
    local session_id="build-$(date +%s)"
    echo -e "${YELLOW}[MCP] Enhanced build iteration: $session_id${NC}"

    # Test MCP server with comprehensive commands
    local build_session='[
        {"cmd":"init","client":"enhanced-builder"},
        {"cmd":"build_agenda","sess":"'$session_id'"},
        {"cmd":"load_source","sess":"'$session_id'","file":"src/main/cpp2/stage1/transpiler.cpp2"},
        {"cmd":"analyze_ast","sess":"'$session_id'","focus":"reversible_constructs"},
        {"cmd":"build_next","sess":"'$session_id'"},
        {"cmd":"check_grammar_coverage","sess":"'$session_id'"},
        {"cmd":"build_next","sess":"'$session_id'"},
        {"cmd":"export_ast_graph","sess":"'$session_id'"},
        {"cmd":"teardown","sess":"'$session_id'"}
    ]'

    # Store and execute
    store_mcp_session "$session_id" "$build_session"

    echo "$build_session" | jq -r '.[] | tostring' | $MCP_SERVER

    echo -e "${GREEN}[MCP] Build iteration complete${NC}"
}

# Create CouchDB Stage3 OpenAPI endpoints
create_openapi_spec() {
    echo -e "${YELLOW}[MCP] Creating OpenAPI 3.0.3 specification...${NC}"

    cat > "couchdb_stage3_openapi.yaml" <<'EOF'
openapi: 3.0.3
info:
  title: "CppFort Compiler Analytics API"
  version: "3.0-stage3"
  description: "CouchDB-powered MCP build iteration and grammar analysis"

servers:
  - url: "http://localhost:5984"
    description: "CouchDB Stage3 Bootstrap Server"

paths:
  /mcp_sessions:
    get:
      summary: "List MCP debug sessions"
      responses:
        200:
          description: "MCP sessions"
          content:
            application/json:
              schema:
                type: object
                properties:
                  rows:
                    type: array
                    items:
                      $ref: '#/components/schemas/MCPSession'
    post:
      summary: "Create new MCP session"
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/MCPSession'
      responses:
        201:
          description: "Session created"

  /grammar_analysis:
    get:
      summary: "Get grammar analysis results"
      responses:
        200:
          description: "Grammar analysis data"
          content:
            application/json:
              schema:
                type: object
                properties:
                  rows:
                    type: array
                    items:
                      $ref: '#/components/schemas/GrammarAnalysis'

  /grammar_analysis/_view/by_session:
    get:
      summary: "Get grammar analysis by session"
      parameters:
        - name: key
          in: query
          schema:
            type: string
      responses:
        200:
          description: "Grammar analysis for session"

components:
  schemas:
    MCPSession:
      type: object
      properties:
        _id:
          type: string
        timestamp:
          type: string
          format: date-time
        commands:
          type: array
          items:
            type: object
        type:
          type: string
          enum: ["mcp_debug_session"]
        status:
          type: string
          enum: ["active", "completed", "failed"]

    GrammarAnalysis:
      type: object
      properties:
        session_id:
          type: string
        timestamp:
          type: string
          format: date-time
        analysis_results:
          type: object
        type:
          type: string
          enum: ["grammar_analysis", "shell_script_analysis"]
EOF

    echo -e "${GREEN}[MCP] OpenAPI spec created: couchdb_stage3_openapi.yaml${NC}"
}

# Main execution flow
main() {
    echo -e "${BLUE}=== Enhanced MCP Iterator with CouchDB Stage3 ===${NC}"

    # Ensure prerequisites
    ensure_couchdb

    # Check if MCP server exists
    if [ ! -f "$MCP_SERVER" ]; then
        echo -e "${YELLOW}[MCP] Building MCP debug server...${NC}"
        ninja -C src/main/cpp2/stage1/parts/mcp_debug_server || {
            echo -e "${RED}[MCP] Failed to build MCP server${NC}"
            exit 1
        }
    fi

    # Create OpenAPI specification
    create_openapi_spec

    # Execute enhanced workflows
    case "${1:-all}" in
        "grammar")
            analyze_grammar
            ;;
        "scripts")
            test_shell_scripts
            ;;
        "build")
            enhanced_build_iteration
            ;;
        "all")
            analyze_grammar
            test_shell_scripts
            enhanced_build_iteration
            ;;
        *)
            echo "Usage: $0 {grammar|scripts|build|all}"
            exit 1
            ;;
    esac

    echo -e "${GREEN}[MCP] Enhanced iteration complete. Check CouchDB at $COUCHDB_URL/_utils${NC}"
}

# Execute main function
main "$@"