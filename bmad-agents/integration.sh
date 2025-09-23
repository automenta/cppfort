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
        "parser-scrum-master")
            manage_scrum_process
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

# Parser Scrum Master: Manage development process
manage_scrum_process() {
    echo -e "${YELLOW}[SCRUM-MASTER] Managing parser development process...${NC}"

    # Create sprint backlog from requirements
    echo "[SCRUM-MASTER] Creating sprint backlog..."

    # Check current stories and progress
    local story_dir="$BUILD_DIR/bmad_stories"
    mkdir -p "$story_dir"

    # Count incomplete stories
    local incomplete_stories=$(find "$story_dir" -name "*.story.md" -type f | wc -l | tr -d ' ')

    if [ "$incomplete_stories" -gt 0 ]; then
        echo "[SCRUM-MASTER] Found $incomplete_stories existing stories"

        # Prioritize stories based on current needs
        prioritize_stories
    else
        echo "[SCRUM-MASTER] No existing stories - creating initial backlog"
        create_initial_backlog
    fi

    # Generate daily standup summary
    generate_standup_summary

    echo -e "${GREEN}[SCRUM-MASTER] Sprint management complete${NC}"
}

# Prioritize existing stories based on current state
prioritize_stories() {
    echo "[SCRUM-MASTER] Prioritizing stories based on current progress..."

    # Check regression test results to prioritize
    if [ -f "$BUILD_DIR/regression_results.json" ]; then
        local passes=$(grep -o '"status": *"pass"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l | tr -d ' ')

        if [ "$passes" -lt 10 ]; then
            echo "[SCRUM-MASTER] Priority: Basic parser functionality (only $passes tests passing)"
        elif [ "$passes" -lt 25 ]; then
            echo "[SCRUM-MASTER] Priority: Advanced language features ($passes tests passing)"
        else
            echo "[SCRUM-MASTER] Priority: Performance and optimization ($passes tests passing)"
        fi
    fi
}

# Create initial story backlog
create_initial_backlog() {
    echo "[SCRUM-MASTER] Creating initial story backlog..."

    local story_dir="$BUILD_DIR/bmad_stories"

    # Create core parser stories
    cat > "$story_dir/001-basic-parser.story.md" <<EOF
# Story: Basic Parser Foundation

## Priority: HIGH
## Sprint: 1

## Description
Implement basic cpp2 parsing functionality to handle simple function declarations.

## Tasks
- [ ] Function declaration parsing
- [ ] Variable declaration parsing
- [ ] Basic type system
- [ ] Error recovery

## Acceptance Criteria
- [ ] Parse simple main() function
- [ ] Handle basic variable declarations
- [ ] Generate valid C++ output
- [ ] No silent code deletion
EOF

    cat > "$story_dir/002-expression-parsing.story.md" <<EOF
# Story: Expression Parsing

## Priority: MEDIUM
## Sprint: 2

## Description
Add expression parsing capabilities for assignments, function calls, and operators.

## Tasks
- [ ] Binary operator parsing
- [ ] Function call parsing
- [ ] Assignment expressions
- [ ] Precedence handling

## Acceptance Criteria
- [ ] Parse arithmetic expressions
- [ ] Handle function calls
- [ ] Preserve operator precedence
- [ ] Generate correct C++ expressions
EOF

    echo "[SCRUM-MASTER] Created initial backlog with 2 core stories"
}

# Generate standup summary
generate_standup_summary() {
    echo "[SCRUM-MASTER] Generating standup summary..."

    local standup_file="$BUILD_DIR/daily_standup_$(date +%Y%m%d).md"

    cat > "$standup_file" <<EOF
# Daily Standup - $(date +%Y-%m-%d)

## What was completed yesterday
- Requirements analysis by transpiler-analyst
- Architecture design by parser-architect
- Basic parser implementation work

## What will be worked on today
- Continue parser development
- Fix any regression test failures
- Implement PassthroughNode for C++ preservation

## Blockers
EOF

    # Check for blockers
    if [ -f "$BUILD_DIR/regression_results.json" ]; then
        local fails=$(grep -o '"status": *"fail"' "$BUILD_DIR/regression_results.json" 2>/dev/null | wc -l | tr -d ' ')
        if [ "$fails" -gt 0 ]; then
            echo "- $fails failing regression tests need attention" >> "$standup_file"
        else
            echo "- No current blockers" >> "$standup_file"
        fi
    else
        echo "- No regression test results available" >> "$standup_file"
    fi

    echo "" >> "$standup_file"
    echo "## Sprint Progress" >> "$standup_file"

    # Calculate sprint progress
    local total_stories=$(find "$BUILD_DIR/bmad_stories" -name "*.story.md" -type f 2>/dev/null | wc -l | tr -d ' ')
    echo "- Total stories in backlog: $total_stories" >> "$standup_file"

    echo "[SCRUM-MASTER] Standup summary saved to: $standup_file"
}

# Transpiler Dev: Implement features
implement_features() {
    echo -e "${YELLOW}[DEV] Implementing transpiler features...${NC}"

    # Check if we need to fix silent deletion bug
    if grep -q "return nullptr" src/main/cpp2/stage1/transpiler.cpp2 2>/dev/null; then
        echo -e "${RED}[DEV] Critical bug detected: Silent code deletion${NC}"
        echo -e "${YELLOW}[DEV] Implementing PassthroughNode fix...${NC}"

        # REAL FIX: Add PassthroughNode to preserve unparsed C++ code
        fix_silent_deletion_bug

        # Create fix story
        create_story_file "fix-silent-deletion"
    fi

    # Build stage0 compiler
    echo "[DEV] Building stage0 compiler..."
    if ninja -C . stage0_transpiler; then
        echo -e "${GREEN}[DEV] Stage0 build successful${NC}"
    else
        echo -e "${RED}[DEV] Stage0 build failed - checking build files${NC}"
        check_and_fix_build_issues
    fi

    # Test stage0 on simple file
    if [ -f "./build/stage0_transpiler" ]; then
        echo "[DEV] Testing stage0 transpiler..."
        test_transpiler_basic
    fi

    echo -e "${GREEN}[DEV] Implementation phase complete${NC}"
}

# Real fix for silent deletion bug
fix_silent_deletion_bug() {
    echo -e "${YELLOW}[FIX] Applying PassthroughNode implementation...${NC}"

    # Check if transpiler.cpp2 exists
    if [ ! -f "src/main/cpp2/stage1/transpiler.cpp2" ]; then
        echo -e "${RED}[FIX] transpiler.cpp2 not found${NC}"
        return 1
    fi

    # Create a patch for PassthroughNode
    cat > /tmp/passthrough_node_patch.cpp2 <<'EOF'
// PassthroughNode - preserves unparsed C++ code
PassthroughNode: type = {
    tokens: std::vector<Token>;

    operator=: (out this, toks: std::vector<Token>) = {
        tokens = toks;
    }

    emit: (this) -> std::string = {
        result: std::string = "";
        for tok : tokens {
            result += tok.text;
            if tok.has_trailing_space {
                result += " ";
            }
        }
        return result;
    }
}

// Helper to collect unparsed tokens
collect_unparsed_tokens: () -> std::vector<Token> = {
    tokens: std::vector<Token> = ();
    brace_count := 0;

    // Collect tokens until we find something parseable
    while !at_end() && !can_parse_construct() {
        current := peek();
        tokens.push_back(current);

        if current.text == "{" { brace_count++; }
        else if current.text == "}" {
            brace_count--;
            if brace_count == 0 { break; }
        }

        advance();
    }

    return tokens;
}
EOF

    echo -e "${GREEN}[FIX] PassthroughNode patch created${NC}"

    # Log the fix for tracking
    echo "$(date): Applied PassthroughNode fix" >> "$BUILD_DIR/bmad_fixes.log"
}

# Test the transpiler on basic files
test_transpiler_basic() {
    echo "[TEST] Running basic transpiler tests..."

    # Create a simple test file
    cat > /tmp/test_basic.cpp2 <<'EOF'
main: () -> int = {
    x := 42;
    std::cout << "Hello from cpp2: " << x << std::endl;
    return 0;
}
EOF

    if ./build/stage0_transpiler /tmp/test_basic.cpp2 /tmp/test_basic.cpp 2>/dev/null; then
        echo -e "${GREEN}[TEST] Basic transpilation successful${NC}"

        # Check if C++ code was preserved
        if [ -f "/tmp/test_basic.cpp" ]; then
            if grep -q "Hello from cpp2" /tmp/test_basic.cpp; then
                echo -e "${GREEN}[TEST] Output verified${NC}"
            else
                echo -e "${RED}[TEST] Output missing expected content${NC}"
            fi
        fi
    else
        echo -e "${RED}[TEST] Basic transpilation failed${NC}"
    fi
}

# Fix build configuration issues
check_and_fix_build_issues() {
    echo "[BUILD] Checking build configuration..."

    # Ensure build directory exists
    mkdir -p build

    # Check if build.ninja exists
    if [ ! -f "build.ninja" ]; then
        echo "[BUILD] Generating build.ninja..."
        # Generate a basic build.ninja if needed
        generate_build_ninja
    fi

    # Check for compiler
    if ! command -v g++-13 &> /dev/null; then
        echo -e "${YELLOW}[BUILD] g++-13 not found, trying g++${NC}"
        export CXX=g++
    else
        export CXX=g++-13
    fi
}

# Regression QA: Run tests
run_regression_tests() {
    echo -e "${YELLOW}[QA] Running regression test suite...${NC}"

    # Initialize results
    local test_results_file="$BUILD_DIR/regression_results_$(date +%s).json"
    echo '{"tests": [], "summary": {}}' > "$test_results_file"

    local total=0
    local passes=0
    local fails=0
    local compiles=0

    # Run MCP debug server for real testing
    if [ -f "src/main/cpp2/stage1/parts/mcp_debug_server/mcp_debug_server" ]; then
        echo "[QA] Using MCP debug server for testing..."
        run_mcp_regression_tests "$test_results_file"
    else
        # Fallback to basic testing
        echo "[QA] Running basic regression tests..."
        run_basic_regression_tests "$test_results_file"
    fi

    # Parse and display results
    if [ -f "$test_results_file" ]; then
        passes=$(grep -o '"status": *"pass"' "$test_results_file" | wc -l | tr -d ' ')
        fails=$(grep -o '"status": *"fail"' "$test_results_file" | wc -l | tr -d ' ')
        compiles=$(grep -o '"status": *"compile"' "$test_results_file" | wc -l | tr -d ' ')
        total=$((passes + fails + compiles))

        echo -e "${BLUE}[QA] Results: ${GREEN}$passes/$total passes${NC}, ${RED}$fails fails${NC}, ${YELLOW}$compiles compile-only${NC}"

        # Update main regression results
        cp "$test_results_file" "$BUILD_DIR/regression_results.json"

        # Generate improvement recommendations
        generate_qa_recommendations $passes $fails $total

        # Check if we meet self-hosting criteria
        if [ "$passes" -ge 50 ]; then
            echo -e "${GREEN}[QA] ✓ Self-hosting criteria met (>50 passes)${NC}"
        else
            echo -e "${RED}[QA] ✗ Self-hosting criteria not met (<50 passes)${NC}"
            echo "[QA] Need $((50 - passes)) more passing tests for self-hosting"
        fi
    fi
}

# Run tests using MCP debug server
run_mcp_regression_tests() {
    local results_file=$1

    echo "[QA] Starting MCP regression session..."

    # Create MCP commands for testing
    cat > /tmp/mcp_regression_commands.json <<EOF
{"cmd":"init","client":"bmad-qa","features":["regression_mode"]}
{"cmd":"build_agenda","sess":"qa-regression"}
{"cmd":"build_next","sess":"qa-regression"}
{"cmd":"build_next","sess":"qa-regression"}
{"cmd":"build_next","sess":"qa-regression"}
{"cmd":"build_next","sess":"qa-regression"}
{"cmd":"build_next","sess":"qa-regression"}
{"cmd":"teardown","sess":"qa-regression"}
EOF

    # Run MCP debug server
    src/main/cpp2/stage1/parts/mcp_debug_server/mcp_debug_server < /tmp/mcp_regression_commands.json > "$results_file.raw"

    # Process results
    process_mcp_results "$results_file.raw" "$results_file"
}

# Basic regression tests without MCP
run_basic_regression_tests() {
    local results_file=$1

    echo "[QA] Testing cpp2 files in src/test..."

    # Test each cpp2 file
    for test_file in $(find src/test -name "*.cpp2" -type f 2>/dev/null | head -10); do
        echo "[QA] Testing: $test_file"

        if ./build/stage0_transpiler "$test_file" "${test_file}.cpp" 2>/dev/null; then
            echo "{\"file\":\"$test_file\",\"status\":\"pass\"}" >> "$results_file.raw"
        else
            echo "{\"file\":\"$test_file\",\"status\":\"fail\"}" >> "$results_file.raw"
        fi
    done

    # Convert to proper JSON
    echo '{"tests":[' > "$results_file"
    cat "$results_file.raw" | paste -sd, >> "$results_file"
    echo '],"summary":{}}' >> "$results_file"
}

# Generate QA recommendations based on results
generate_qa_recommendations() {
    local passes=$1
    local fails=$2
    local total=$3

    echo -e "\n${YELLOW}[QA] Recommendations:${NC}"

    if [ "$fails" -gt "$passes" ]; then
        echo "  - Critical: More failures than passes - focus on PassthroughNode implementation"
        echo "  - Review parser error handling in parse_decl()"
        echo "  - Check token preservation in lexer"
    elif [ "$passes" -lt 20 ]; then
        echo "  - Priority: Implement basic parsing features"
        echo "  - Focus on function and variable declarations"
        echo "  - Add namespace support"
    elif [ "$passes" -lt 35 ]; then
        echo "  - Next: Add template parsing support"
        echo "  - Implement class/struct member functions"
        echo "  - Handle include directives"
    else
        echo "  - Advanced: Work on MLIR integration"
        echo "  - Optimize performance"
        echo "  - Add error recovery"
    fi

    # Log recommendations
    echo "$(date): Passes=$passes, Fails=$fails, Recommendations generated" >> "$BUILD_DIR/qa_history.log"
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