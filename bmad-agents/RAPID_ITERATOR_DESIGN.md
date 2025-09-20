# BMAD Rapid Turn-Taking Debugger Iterator

## Design Based on AGENTS.md Architecture

The rapid regression iterator leverages the comprehensive MCP debug server design documented in `AGENTS.md` to create a systematic, turn-based approach to fixing regression tests.

## Core Architecture from AGENTS.md

### MCP Debug Server Foundation
```
AGENTS.md Lines 69-136: MCP Debug Server for Clang/G++ REPL
```

**Key Components Used**:
- **Session Management**: String-based session IDs (`sess-001`) with persistent state
- **Turn-Taking Protocol**: JSON commands on stdin, responses on stdout
- **Build Delegation**: `build_agenda` and `build_next` for target iteration
- **Watch Registry**: Expression evaluation with delta tracking
- **Trace Format**: Per-turn entries with command, watch delta, locals snapshot

### Build Iterator Integration
```
AGENTS.md Lines 131-136: Build Delegation & Target Management
```

**Leveraged Features**:
- **Agenda Loading**: Build agendas from ninja target manifests
- **Delegated Handoff**: Ninja execution with captured stdout/stderr
- **Session Persistence**: Build queues persist within MCP sessions
- **Target Touching**: Files touched during ninja execution flow

## Rapid Iterator Workflow

### 1. Session Initialization
```bash
{"cmd":"init","client":"bmad-rapid","features":["stepping","watches","build_iteration","regression_mode"]}
```

**From AGENTS.md Design**:
- Sessions identified by string IDs stored in `std::map<std::string, Session>`
- Features advertised: `stepping`, `watches` plus new `build_iteration`
- Session state includes active watches, locals/backtrace snapshots

### 2. Build Agenda Loading
```bash
{"cmd":"build_agenda","sess":"$SESSION_ID","manifest":"regression_tests"}
```

**Implementation Details**:
- Loads ninja target manifests via `build_agenda` command
- Supports both default target sets and custom manifest files
- Returns agenda size and target list for iteration planning

### 3. Rapid Debug Cycle

Each failing test goes through a turn-based debugging cycle:

#### Turn 1: Build and Capture
```bash
{"cmd":"build_next","sess":"$SESSION_ID","target":"$test_file","watch_mode":true}
```

#### Turn 2: Debug with Watches
```bash
{"cmd":"load","sess":"$SESSION_ID","source":"$test_file","entry":"main"}
{"cmd":"break","sess":"$SESSION_ID","location":"parse_decl"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"tokens.size()","name":"token_count"}
{"cmd":"watch","sess":"$SESSION_ID","expr":"passthrough","name":"passthrough_content"}
{"cmd":"continue","sess":"$SESSION_ID","until":"parse_complete"}
```

#### Turn 3: Pattern Analysis
Analyzes debug output for known failure patterns:
- `SILENT_DELETION` - Code deletion issues
- `TEMPLATE_MISSING` - Template parsing gaps
- `NAMESPACE_INCOMPLETE` - Namespace handling issues
- `INCLUDE_MISSING` - Include directive problems

#### Turn 4: Fix Application
Applies targeted fixes based on identified patterns using the transpiler architecture.

### 4. Session Teardown
```bash
{"cmd":"teardown","sess":"$SESSION_ID"}
```

**Cleanup Process**:
- Issues `quit` command to debugger backend
- Flushes trace files to `build/debug_traces/`
- Cleans up binaries and temporary files
- Erases session from memory

## Integration with BMAD Agents

### Agent Coordination
```bash
./bmad-agents/integration.sh rapid
```

**Agent Roles**:
- **Debug Engineer**: Manages MCP server integration
- **MCP Build Iterator**: New specialist for build agenda management
- **Transpiler Dev**: Applies fixes based on pattern analysis
- **Regression QA**: Validates fixes through re-testing

### Context Preservation
Following BMAD methodology:
- **Story Files**: Each fix generates a story with full context
- **Trace Files**: Complete debugging sessions preserved
- **Pattern Library**: Known fix patterns documented and reusable

## Technical Implementation

### Session State Management
```cpp2
// From AGENTS.md design
Session: type = {
    id: std::string;
    lldb_controller: std::unique_ptr<LLDBController>;
    watch_registry: WatchRegistry;
    build_queue: std::queue<std::string>;
    trace_recorder: TranscriptRecorder;
}
```

### Turn-Based Protocol
```cpp2
// Command handling from AGENTS.md
handle_command: (cmd: std::string, session: *Session) -> json_response = {
    if (cmd == "build_next") {
        return execute_ninja_target(session);
    } else if (cmd == "watch") {
        return evaluate_watch_expression(session);
    }
    // ... other commands
}
```

### Watch Delta Tracking
```cpp2
// Watch evaluation from AGENTS.md design
WatchRegistry: type = {
    watches: std::map<std::string, WatchExpression>;

    evaluate_delta: (session: *Session) -> json = {
        // Record changes in watch values per turn
        // Essential for pattern recognition
    }
}
```

## Advantages of This Design

### 1. **Systematic Approach**
- Every regression test goes through the same diagnostic process
- Pattern recognition allows for consistent fix application
- Session traces provide complete debugging history

### 2. **Rapid Iteration**
- Turn-based approach allows for quick cycles
- MCP server provides precise control over debugging steps
- Pattern library enables automated fix suggestions

### 3. **BMAD Integration**
- Leverages existing agent framework
- Maintains story-driven development approach
- Preserves context across debugging sessions

### 4. **Scalability**
- Can handle multiple regression tests in sequence
- Session persistence allows for complex debugging scenarios
- Build iteration integrates with existing ninja workflows

## Future Enhancements

Based on AGENTS.md roadmap:
- **Strace Integration**: Add syscall tracing for I/O diagnostics
- **GDB Backend**: Support for GDB in addition to LLDB
- **VSCode Integration**: IDE integration for interactive debugging
- **Performance Profiling**: Timing/memory metrics for debug cycles

## Usage Summary

```bash
# Initialize and run complete rapid iteration
./bmad-agents/integration.sh rapid

# Individual components
./bmad-agents/rapid_regression_iterator.sh init
./bmad-agents/rapid_regression_iterator.sh debug <test_file>
./bmad-agents/rapid_regression_iterator.sh teardown
```

The rapid iterator transforms the comprehensive MCP debug server architecture from AGENTS.md into a practical tool for systematic regression test fixing, maintaining the BMAD methodology of agent coordination and context preservation.