# BMAD-METHOD™ Agents for Cppfort Transpiler

This directory contains the BMAD-METHOD™ agent framework integrated with the cppfort transpiler project. The agents use FSM (Finite State Machine) workflows to coordinate development phases from planning through implementation and testing.

## Architecture Overview

```
bmad-agents/
├── core/                    # Agent definitions
│   └── bmad_agents.json    # All agent roles and capabilities
├── fsm/                     # State machine workflows
│   └── agent_workflows.yaml # FSM transitions and rules
├── orchestration/           # Agent coordination
│   └── bmad_orchestrator.cpp2 # Main orchestration engine
└── integration.sh          # Integration with existing workflow
```

## Agent Roles

### Planning Phase Agents
- **transpiler-analyst**: Analyzes cpp2 requirements and features
- **parser-architect**: Designs AST architecture and parsing strategy
- **transpiler-pm**: Creates PRDs and manages milestones

### Development Phase Agents
- **parser-scrum-master**: Creates detailed story files with full context
- **transpiler-dev**: Implements parser features and fixes bugs
- **regression-qa**: Runs test harness and tracks metrics
- **debug-engineer**: Debugs parser issues using MCP debug server

### Specialized Agents
- **mlir-specialist**: Handles MLIR dialect design and lowering
- **bmad-orchestrator**: Coordinates all agents and manages workflows

## Quick Start

### 1. Run Full Orchestration
```bash
./bmad-agents/integration.sh orchestrate
```
This runs the complete workflow: planning → development → testing → debugging

### 2. Run Individual Phases
```bash
# Planning phase only
./bmad-agents/integration.sh plan

# Development phase
./bmad-agents/integration.sh dev

# Testing phase
./bmad-agents/integration.sh test

# Debug phase
./bmad-agents/integration.sh debug
```

## FSM Workflow States

### Planning Phase Flow
```
start → requirements_gathering → architecture_design → prd_creation → development_phase
```

### Development Phase Flow
```
sprint_planning → story_implementation ↔ debug_session
                             ↓
                      local_testing → regression_testing → story_complete
```

## Critical Bug: Silent Code Deletion

The BMAD agents are configured to prioritize fixing the silent code deletion bug:

1. **Problem**: Stage1 parser deletes unrecognized C++ code
2. **Location**: `src/main/cpp2/stage1/transpiler.cpp2:186-192`
3. **Solution**: Implement PassthroughNode to preserve unparsed tokens

The agents automatically:
- Detect this bug during analysis
- Create story files with implementation details
- Coordinate debugging and testing
- Verify the fix through regression testing

## Story Files

Story files are the key to context preservation. Each story contains:
- Full PRD context
- Architecture decisions
- Implementation details
- Test criteria
- Bug patterns to avoid

Example story location: `build/bmad_stories/fix-silent-deletion.story.md`

## Integration with Existing Workflow

The BMAD agents integrate with:
- **build.ninja**: Uses existing build targets
- **ci_test_harness.sh**: Runs regression suite
- **mcp_debug_server**: Provides debugging capabilities
- **stage0/stage1**: Works with staged compilation

## Monitoring Progress

### Check Agent Status
```bash
# View current requirements
cat build/bmad_requirements.md

# View architecture decisions
cat build/bmad_architecture.md

# Check regression results
cat build/regression_results.json

# View debug traces
ls build/debug_traces/
```

### Success Criteria
- ✅ >50 regression tests passing
- ✅ No silent code deletion
- ✅ Stage1 can parse its own source
- ✅ Mixed C++/cpp2 files preserved correctly

## Extending the System

### Add New Agent
1. Edit `core/bmad_agents.json` to add agent definition
2. Update `fsm/agent_workflows.yaml` with state transitions
3. Add handler in `orchestration/bmad_orchestrator.cpp2`
4. Update `integration.sh` with activation function

### Add New Workflow
1. Define states in `fsm/agent_workflows.yaml`
2. Add transition rules and triggers
3. Update orchestrator to handle new workflow
4. Test with individual phase runs

## Troubleshooting

### Agent Not Activating
- Check agent name in `bmad_agents.json`
- Verify FSM state transitions in workflows
- Check integration.sh activation function

### Context Not Preserved
- Ensure story files are being created
- Check `build/bmad_context/` for phase contexts
- Verify PRD and architecture documents exist

### Regression Failures
- Run debug phase: `./bmad-agents/integration.sh debug`
- Check traces in `build/debug_traces/`
- Review story files for missing context

## BMAD Philosophy

The BMAD-METHOD™ emphasizes:
1. **Context Preservation**: Story files contain everything needed
2. **Agent Specialization**: Each agent has focused expertise
3. **FSM Workflows**: Predictable state transitions
4. **Human-in-the-Loop**: Agents collaborate with developers
5. **Continuous Validation**: Regression testing at each step

## Next Steps

1. Run orchestration to see current transpiler status
2. Review generated requirements and architecture docs
3. Check story files for implementation details
4. Monitor regression metrics for progress
5. Use debug agent when issues arise

Remember: The agents are designed to work WITH you, not replace you. They provide structure, context, and coordination while you make the key decisions.