# BMAD Punctuated Build Iterator Design

## Concept: Debug-on-Fail Interrupts

The Punctuated Build Iterator implements a **sequential build process with automatic debug interrupts** whenever a target fails. This creates a "punctuated" workflow where build failures immediately trigger debugging sessions.

## Core Workflow

```
BUILD TARGET 1 → SUCCESS → BUILD TARGET 2 → FAIL ⚠️
                                              ↓
                                         🚨 INTERRUPT
                                              ↓
                                         🔍 DEBUG SESSION
                                              ↓
                                         📝 USER DECISION
                                              ↓
                                    [Continue|Retry|Stop|Deep Debug]
```

## FSM State Machine

### States
1. **building** - Executing ninja build for current target
2. **interrupted** - Build failed, interrupting for analysis
3. **debugging** - Analyzing failure with MCP debug session
4. **decision_prompt** - Waiting for user continuation choice

### Transitions
```
building → interrupted (on build failure)
interrupted → debugging (automatic)
debugging → decision_prompt (after analysis complete)
decision_prompt → building (continue/retry choice)
decision_prompt → terminated (stop choice)
decision_prompt → debugging (deep debug choice)
```

## Implementation Architecture

### MCP Server Integration

Based on AGENTS.md MCP Debug Server design:

```bash
# Initialize with debug-on-fail capability
{"cmd":"init","features":["build_iteration","debug_on_fail","interrupt_mode"]}

# Load build agenda for sequential execution
{"cmd":"build_agenda","sess":"$SESSION_ID"}

# Execute next target with failure monitoring
{"cmd":"build_next","sess":"$SESSION_ID","debug_on_fail":true}
```

### Failure Analysis Pipeline

When a build fails, the iterator automatically:

1. **Captures Failure Context**
   ```bash
   target=$(extract_failed_target)
   error=$(extract_error_output)
   ```

2. **Classifies Error Pattern**
   - `MISSING_SOURCE` - Source file doesn't exist
   - `COMPILATION_ERROR` - C++ compilation failed
   - `LINKING_ERROR` - Linker issues
   - `BUILD_RULE_ERROR` - Ninja rule problems

3. **Triggers Appropriate Debug Strategy**
   ```bash
   case "$error_pattern" in
     "MISSING_SOURCE") debug_missing_source ;;
     "COMPILATION_ERROR") debug_compilation_error ;;
     "LINKING_ERROR") debug_linking_error ;;
   esac
   ```

### Interactive Decision Points

After each failure analysis, user chooses:

- **[c] Continue** - Skip failed target, proceed to next
- **[r] Retry** - Attempt same target again (after manual fix)
- **[s] Stop** - Terminate build iteration
- **[d] Deep Debug** - Start comprehensive debugging session

## Debug Session Types

### 1. Missing Source Analysis
```bash
# Analyze missing source files
source_file=$(echo "$target" | sed 's/build\///;s/\.cpp$/.cpp2/')
if [ -f "$source_file" ]; then
  echo "Source exists → Build rule problem"
else
  echo "Source missing → Implementation needed"
  find src -name "*$(basename "$source_file" .cpp2)*"
fi
```

### 2. Compilation Error Debug
```bash
# Start MCP debug session for compilation issues
{"cmd":"load","source":"$target","mode":"compile_debug"}
{"cmd":"break","location":"parse_error"}
{"cmd":"watch","expr":"error_message","name":"compile_error"}
{"cmd":"continue","until":"error_or_complete"}
```

### 3. Deep Debug Session
```bash
# Comprehensive debugging with full instrumentation
{"cmd":"load","source":"current_target","mode":"deep_debug"}
{"cmd":"break","location":"entry"}
{"cmd":"watch","expr":"tokens","name":"token_stream"}
{"cmd":"watch","expr":"ast_nodes","name":"ast_state"}
{"cmd":"watch","expr":"errors","name":"error_list"}
{"cmd":"step","count":10}
```

## Benefits Over Traditional Build

### Traditional Linear Build
```
ninja build → [many failures at once] → fix all → rebuild all
```
**Problems**:
- Overwhelming error output
- Context loss between failures
- No immediate debugging
- Inefficient fix cycles

### Punctuated Build Iterator
```
build target 1 → success → build target 2 → fail → immediate debug → fix → continue
```
**Advantages**:
- ✅ Immediate failure analysis
- ✅ Preserved failure context
- ✅ Interactive debugging
- ✅ Focused problem solving
- ✅ Efficient iteration cycles

## Integration with BMAD Agents

### Agent Coordination
```bash
./bmad-agents/integration.sh punctuated
```

**Agents Involved**:
- **Punctuated Build Debugger** - Main orchestrator
- **Debug Engineer** - MCP session management
- **Transpiler Dev** - Apply fixes based on analysis
- **QA Agent** - Validate fixes before continuing

### BMAD Story Generation

Each interruption creates a story file:
```markdown
# Story: Build Failure at Target Position X

## Context
- Failed Target: build/bootstrap_transpiler
- Error Pattern: MISSING_SOURCE
- Debug Session: build/debug_traces/position_X.json

## Analysis
Source file src/main/cpp2/bootstrap_transpiler.cpp2 is missing.

## Solution
Create bootstrap transpiler implementation or update build rules.

## Acceptance Criteria
- [ ] Source file exists or build rule updated
- [ ] Target builds successfully
- [ ] Subsequent targets can proceed
```

## Usage Examples

### Basic Punctuated Build
```bash
# Start punctuated build iteration
./bmad-agents/integration.sh punctuated

# Expected flow:
# Build → Fail → Debug → Decision → Continue → Build → ...
```

### Demo Mode
```bash
# See the concept in action
./bmad-agents/demo_punctuated_build.sh
```

### Manual Control
```bash
# Individual components
./bmad-agents/punctuated_build_iterator.sh init
./bmad-agents/punctuated_build_iterator.sh build
./bmad-agents/punctuated_build_iterator.sh teardown
```

## Generated Artifacts

### Debug Traces
- `build/debug_traces/sess-{id}.json` - Complete MCP session
- `build/punctuated_debug/build_step_{N}.log` - Individual build attempts
- `build/punctuated_debug/interrupts.log` - All failure points

### Reports
- `build/punctuated_debug/punctuated_build_report.md` - Complete session summary
- `build/bmad_stories/build_failure_{N}.story.md` - Story files for each failure

## Future Enhancements

### Intelligent Pattern Recognition
- Learn from previous failures
- Suggest fixes based on error patterns
- Auto-apply simple fixes (with confirmation)

### Parallel Debug Sessions
- Debug multiple failures simultaneously
- Compare failure patterns across targets
- Identify systemic issues

### IDE Integration
- Visual debugging interface
- Breakpoint management
- Watch expression GUI

## Comparison with Traditional Tools

| Feature | Traditional Build | Punctuated Iterator |
|---------|------------------|-------------------|
| Failure Handling | Batch all errors | Immediate interrupt |
| Debug Context | Lost after build | Preserved per failure |
| User Interaction | Manual restart | Interactive decisions |
| Fix Iteration | Full rebuild | Targeted continuation |
| Learning | No memory | Pattern recognition |

The Punctuated Build Iterator transforms the build process from a "batch and fix" model to an "interrupt and debug" model, providing immediate context and interactive problem solving for each failure point.