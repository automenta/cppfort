#!/bin/bash
# Simple Punctuated Build - Real Implementation
# Uses actual ninja targets with debug-on-fail interrupts

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

DEBUG_DIR="build/punctuated_debug"
mkdir -p "$DEBUG_DIR"

echo -e "${BLUE}🔨 BMAD Punctuated Build Iterator - REAL EXECUTION${NC}"
echo -e "${YELLOW}═══════════════════════════════════════════════════${NC}"

# Get actual ninja targets
echo -e "${PURPLE}📋 Loading actual build targets...${NC}"
available_targets=$(ninja -t targets | grep -E "(transpiler|test|bootstrap)" | head -8)

position=1

echo "$available_targets" | while read target; do
    target_name=$(echo "$target" | cut -d: -f1)

    if [ -z "$target_name" ]; then
        continue
    fi

    echo -e "\n${BLUE}🏗️  BUILD STEP $position: $target_name${NC}"
    echo -e "   ├─ Executing ninja build..."

    # Attempt to build the target
    if ninja "$target_name" > "$DEBUG_DIR/build_step_${position}.log" 2>&1; then
        echo -e "   ├─ ${GREEN}✅ BUILD SUCCESS${NC}"
        echo -e "   └─ Continuing to next target..."
    else
        echo -e "   ├─ ${RED}❌ BUILD FAILED${NC}"
        echo -e "   └─ ${RED}🚨 INTERRUPTING FOR DEBUG-ON-FAIL${NC}"

        # Capture failure details
        error_log="$DEBUG_DIR/build_step_${position}.log"

        echo -e "\n   ${PURPLE}🔍 DEBUG ANALYSIS:${NC}"
        echo -e "      ├─ Target: $target_name"

        # Analyze the error
        if grep -q "missing and no known rule" "$error_log"; then
            echo -e "      ├─ Error: Missing source file"
            echo -e "      ├─ Pattern: MISSING_SOURCE"
            echo -e "      └─ 🛠️  Fix: Create missing source or update build rules"

            # Show what's missing
            missing_file=$(grep "missing and no known rule" "$error_log" | sed "s/.*'\([^']*\)'.*/\1/")
            echo -e "      📁 Missing: $missing_file"

        elif grep -q "compilation failed" "$error_log"; then
            echo -e "      ├─ Error: Compilation error"
            echo -e "      ├─ Pattern: COMPILATION_ERROR"
            echo -e "      └─ 🛠️  Fix: Check C++ syntax and includes"

            # Show compilation errors
            echo -e "      📝 Compiler output:"
            tail -5 "$error_log" | sed 's/^/         /'

        else
            echo -e "      ├─ Error: Unknown build failure"
            echo -e "      ├─ Pattern: UNKNOWN_ERROR"
            echo -e "      └─ 🛠️  Fix: Check build log"
        fi

        echo -e "\n   ${YELLOW}⏸️  INTERRUPT - Debug Options:${NC}"
        echo -e "      ${GREEN}[Enter]${NC} - Continue to next target"
        echo -e "      ${YELLOW}[v]${NC} - View full error log"
        echo -e "      ${RED}[s]${NC} - Stop build iteration"
        echo -e "      ${BLUE}[d]${NC} - Deep debug with MCP"
        echo ""
        read -p "   📝 Choice [Enter/v/s/d]: " choice

        case "$choice" in
            "v"|"V")
                echo -e "\n   ${BLUE}📋 Full Error Log:${NC}"
                cat "$error_log" | sed 's/^/      /'
                echo ""
                read -p "   Press Enter to continue..."
                ;;
            "s"|"S")
                echo -e "   ${RED}🛑 Stopping build iteration${NC}"
                exit 0
                ;;
            "d"|"D")
                echo -e "   ${BLUE}🔬 Starting MCP debug session...${NC}"
                if [ -f "./test_mcp_iterator.sh" ]; then
                    ./test_mcp_iterator.sh
                else
                    echo -e "      MCP debug server not available"
                fi
                ;;
            *)
                echo -e "   ${GREEN}➡️  Continuing to next target...${NC}"
                ;;
        esac
    fi

    position=$((position + 1))
done

echo -e "\n${GREEN}🎯 Punctuated Build Complete!${NC}"
echo -e "${BLUE}📊 Results:${NC}"
echo -e "   ├─ Debug logs: $DEBUG_DIR/"
echo -e "   ├─ Build attempts: $(ls $DEBUG_DIR/build_step_*.log 2>/dev/null | wc -l)"
echo -e "   └─ Pattern analysis available for each failure"