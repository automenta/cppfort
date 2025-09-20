#!/bin/bash
# BMAD-METHOD™ Integration Script for Cppfort Transpiler
# Connects BMAD agents with existing build system and workflows

set -e

BMAD_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$BMAD_DIR")"
BUILD_DIR="$PROJECT_ROOT/build"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Agent activation functions
activate_agent() {
    local agent_name=$1
    echo -e "${BLUE}[BMAD] Activating agent: $agent_name${NC}"

    case $agent_name in
        "transpiler-analyst")
            analyze_requirements
            ;;
        "parser-architect")
            design_architecture
            ;;
        "transpiler-dev")
            implement_features
            ;;
        "regression-qa")
            run_regression_tests
            ;;
        "debug-engineer")
            debug_transpiler
            ;;
        *)
            echo -e "${RED}Unknown agent: $agent_name${NC}"
            return 1
            ;;
    esac
}

# Transpiler Analyst: Analyze cpp2 requirements
analyze_requirements() {
    echo -e "${YELLOW}[ANALYST] Analyzing cpp2 feature requirements...${NC}"

    # Check current parser coverage
    find src/main/cpp2 -name "*.cpp2" -type f | while read file; do
        echo "  Analyzing: $file"
    done

    # Generate requirements document
    cat > "$BUILD_DIR/bmad_requirements.md" <<EOF
# Cppfort Transpiler Requirements

## Critical Issues
1. **Silent Code Deletion Bug**
   - Location: src/main/cpp2/stage1/transpiler.cpp2:186-192
   - Impact: Deletes unrecognized C++ code
   - Priority: CRITICAL

## Required Features for Self-Hosting
1. Mixed-mode parsing (C++/cpp2)
2. Template parsing
3. Control flow statements
4. Class/struct member functions
5. Include directive handling

## Current Coverage
- Functions: Basic parsing works
- Variables: Declaration parsing works
- Namespaces: Partial support
- Templates: Not implemented
- Classes: Not implemented
EOF

    echo -e "${GREEN}[ANALYST] Requirements analysis complete${NC}"
}

# Parser Architect: Design system architecture
design_architecture() {
    echo -e "${YELLOW}[ARCHITECT] Designing parser architecture...${NC}"

    # Create architecture document
    cat > "$BUILD_DIR/bmad_architecture.md" <<EOF
# Parser Architecture Design

## Stage Architecture
- Stage0: C++ bootstrap compiler
- Stage1: Cpp2 self-hosting parser
- Stage2: MLIR integration layer

## Critical Components

### PassthroughNode Implementation
\`\`\`cpp2
PassthroughNode: type = {
    tokens: std::vector<Token>;
    preserve_formatting: bool = true;

    emit: () -> std::string = {
        // Emit original tokens unchanged
    }
}
\`\`\`

### Mixed-Mode Parser Strategy
1. Detect language mode from context
2. Route to appropriate parser
3. Preserve unparsed sections via PassthroughNode

## AST Hierarchy
- TranslationUnit
  - NamespaceDecl
    - FunctionDecl
    - StructDecl
    - PassthroughNode (for C++ code)
EOF

    echo -e "${GREEN}[ARCHITECT] Architecture design complete${NC}"
}

# Transpiler Dev: Implement features
implement_features() {
    echo -e "${YELLOW}[DEV] Implementing transpiler features...${NC}"

    # Check if we need to fix silent deletion bug
    if grep -q "return nullptr" src/main/cpp2/stage1/transpiler.cpp2 2>/dev/null; then
        echo -e "${RED}[DEV] Critical bug detected: Silent code deletion${NC}"
        echo -e "${YELLOW}[DEV] Implementing PassthroughNode fix...${NC}"

        # Create fix story
        create_story_file "fix-silent-deletion"
    fi

    # Build stage0 compiler
    echo "[DEV] Building stage0 compiler..."
    ninja -C . stage0_transpiler

    # Build stage1 with stage0
    echo "[DEV] Building stage1 with stage0..."
    ./build/stage0_transpiler src/main/cpp2/stage1/transpiler.cpp2 build/stage1_transpiler.cpp
    g++-13 -std=c++20 build/stage1_transpiler.cpp -o build/stage1_transpiler

    echo -e "${GREEN}[DEV] Implementation phase complete${NC}"
}

# Regression QA: Run tests
run_regression_tests() {
    echo -e "${YELLOW}[QA] Running regression test suite...${NC}"

    # Run existing harness
    if [ -f "scripts/ci_test_harness.sh" ]; then
        bash scripts/ci_test_harness.sh
    fi

    # Parse results
    if [ -f "build/regression_results.json" ]; then
        passes=$(grep -c '"status": "pass"' build/regression_results.json || true)
        fails=$(grep -c '"status": "fail"' build/regression_results.json || true)
        compiles=$(grep -c '"status": "compile"' build/regression_results.json || true)

        echo -e "${BLUE}[QA] Results: ${GREEN}$passes passes${NC}, ${RED}$fails fails${NC}, ${YELLOW}$compiles compile-only${NC}"

        # Check if we meet self-hosting criteria
        if [ "$passes" -ge 50 ]; then
            echo -e "${GREEN}[QA] ✓ Self-hosting criteria met (>50 passes)${NC}"
        else
            echo -e "${RED}[QA] ✗ Self-hosting criteria not met (<50 passes)${NC}"
        fi
    fi
}

# Debug Engineer: Debug transpiler issues with MCP iterator
debug_transpiler() {
    echo -e "${YELLOW}[DEBUG] Starting debug session with MCP iterator...${NC}"

    # Check if MCP debug server exists
    MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"

    if [ -f "$MCP_SERVER" ]; then
        echo "[DEBUG] Using MCP debug server with build iterator"

        # Test MCP build iterator for transpiler debugging
        echo "[DEBUG] Running MCP build iterator test..."
        ./test_mcp_iterator.sh

        # Create comprehensive debug session
        cat > /tmp/bmad_debug_session.json <<EOF
{"cmd":"init","client":"bmad-debug","features":["stepping","watches","build_iteration"]}
{"cmd":"build_agenda","sess":"bmad-001"}
{"cmd":"build_next","sess":"bmad-001"}
{"cmd":"load","sess":"bmad-001","source":"src/test/simple-tests/mixed_mode.cpp2","entry":"main"}
{"cmd":"break","sess":"bmad-001","location":"parse_decl"}
{"cmd":"watch","sess":"bmad-001","expr":"tokens.size()"}
{"cmd":"watch","sess":"bmad-001","expr":"passthrough"}
{"cmd":"continue","sess":"bmad-001"}
{"cmd":"build_next","sess":"bmad-001"}
{"cmd":"teardown","sess":"bmad-001"}
EOF

        $MCP_SERVER < /tmp/bmad_debug_session.json

        # Check trace output
        if [ -f "build/debug_traces/bmad-001.json" ]; then
            echo -e "${GREEN}[DEBUG] Trace captured at: build/debug_traces/bmad-001.json${NC}"
        fi
    else
        echo -e "${YELLOW}[DEBUG] Building MCP debug server...${NC}"
        ninja -C src/main/cpp2/stage1/parts/mcp_debug_server
    fi
}

# Create story file for BMAD workflow
create_story_file() {
    local story_name=$1
    local story_dir="$BUILD_DIR/bmad_stories"
    mkdir -p "$story_dir"

    cat > "$story_dir/${story_name}.story.md" <<EOF
# Story: $story_name

## Context
- PRD: See build/bmad_requirements.md
- Architecture: See build/bmad_architecture.md
- Priority: CRITICAL

## Implementation Details

### Problem
The Stage1 parser deletes any C++ code it doesn't recognize.

### Solution
Implement PassthroughNode to preserve unparsed tokens.

### Code Changes
\`\`\`cpp2
// In parse_decl() at line 186-192
if (!can_parse_construct()) {
    // Instead of: advance(); return nullptr;
    // Collect tokens until next parseable construct
    passthrough := make_passthrough_node(collect_unparsed_tokens());
    return passthrough;
}
\`\`\`

### Testing
1. Create mixed C++/cpp2 test file
2. Run through transpiler
3. Verify C++ code preserved
4. Run regression suite

### Acceptance Criteria
- [ ] No silent deletion of C++ code
- [ ] Regression tests still pass
- [ ] Self-hosting becomes possible
EOF

    echo -e "${GREEN}[STORY] Created story: $story_dir/${story_name}.story.md${NC}"
}

# Main orchestration flow
orchestrate() {
    echo -e "${BLUE}=== BMAD-METHOD™ Orchestration Started ===${NC}"

    # Phase 1: Planning
    echo -e "\n${BLUE}[PHASE 1] Planning Phase${NC}"
    activate_agent "transpiler-analyst"
    activate_agent "parser-architect"

    # Phase 2: Development
    echo -e "\n${BLUE}[PHASE 2] Development Phase${NC}"
    activate_agent "transpiler-dev"

    # Phase 3: Testing
    echo -e "\n${BLUE}[PHASE 3] Testing Phase${NC}"
    activate_agent "regression-qa"

    # Phase 4: Debug if needed
    if [ -f "$BUILD_DIR/regression_results.json" ]; then
        fails=$(grep -c '"status": "fail"' "$BUILD_DIR/regression_results.json" || true)
        if [ "$fails" -gt 0 ]; then
            echo -e "\n${BLUE}[PHASE 4] Debug Phase${NC}"
            activate_agent "debug-engineer"
        fi
    fi

    echo -e "\n${BLUE}=== BMAD Orchestration Complete ===${NC}"
}

# Command line interface
case "${1:-orchestrate}" in
    "plan")
        activate_agent "transpiler-analyst"
        activate_agent "parser-architect"
        ;;
    "dev")
        activate_agent "transpiler-dev"
        ;;
    "test")
        activate_agent "regression-qa"
        ;;
    "debug")
        activate_agent "debug-engineer"
        ;;
    "orchestrate")
        orchestrate
        ;;
    "rapid")
        echo -e "${BLUE}[BMAD] Activating rapid regression iterator...${NC}"
        ./bmad-agents/rapid_regression_iterator.sh main
        ;;
    "punctuated")
        echo -e "${PURPLE}[BMAD] Activating punctuated build iterator with debug-on-fail...${NC}"
        ./bmad-agents/punctuated_build_iterator.sh main
        ;;
    "marathon")
        echo -e "${CYAN}[BMAD] Activating marathon regression test iterator...${NC}"
        echo -e "${YELLOW}Target: Systematic progression toward 50+ passing tests${NC}"
        ./bmad-agents/marathon_regression_iterator.sh main
        ;;
    *)
        echo "Usage: $0 {plan|dev|test|debug|orchestrate|rapid|punctuated|marathon}"
        exit 1
        ;;
esac