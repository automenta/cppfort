# Autonomous Agents

Agent specialization emerging from usage patterns - a thin slice implementation that discovers how autonomous agents can naturally specialize when analyzing real-world test suites.

## Overview

This package analyzes the 40+ regression tests in the cppfort project to discover patterns of agent specialization, demonstrating how autonomous agents can emerge specialized roles without predetermined configurations.

## New Features: Claude Code Sub-Agent Integration

Inspired by Claude Code sub-agent concepts, this framework now supports primary-sub agent orchestration for multi-agent workflows.

### Key Components Added

- **MetaAgent** (`meta_agent.py`): Generates new sub-agent configurations from user descriptions.
  - System prompt includes purpose and report format for primary agent communication.
  - Outputs JSON configs with name, description (triggers), tools, color, and prompt structure.
  - Example: `meta.generate_sub_agent_config("text to speech summary")` creates `agents/tts-summary-agent.json`.

- **SummaryAgent** (`summary_agent.py`): Example sub-agent for work completion reporting.
  - Generates concise summaries of task results.
  - Structured report format: "Claude, provide this summary to the user: [output]".
  - Placeholder for TTS integration (e.g., 11labs).

- **HooksFlowControl** (`specialization/hooks_flow_control.py`): Orchestrates sub-agent chaining.
  - Primary agent delegates to sub-agents based on chain steps.
  - Logs chain flow for debugging (context preservation, no sub-sub agents).
  - Example: Chain meta-agent to create config, then summary-agent to report.

### Sub-Agent Best Practices (from Transcript)

- **Information Flow**: Sub-agents respond to primary agent, not user. Use descriptions for triggers (e.g., "TTS summary").
- **Prompt Structure**: System prompt with Purpose (role) and Report (structured output to primary).
- **Common Mistakes Avoided**:
  - Treat as system prompt, not user prompt.
  - No context history; primary provides all input.
  - Use keywords like "IMPORTANT:", "PROACTIVELY" for adherence.
- **Chaining**: Primary -> sub1 -> primary -> sub2 -> user report. Debug via logs.

### Pros and Cons

**Pros**:

- Context isolation prevents pollution.
- Specialized expertise per agent.
- Reusability across workflows.
- Flexible tool permissions.

**Cons**:

- No history; explicit input needed.
- Harder debugging (use chain_log).
- Decision overload with many agents (clear descriptions mitigate).
- Dependency coupling in chains (keep isolated).

## Features

- **Pattern Analysis**: AST-based analysis of test files without execution
- **Specialization Detection**: Identifies natural clustering of agent capabilities
- **Clean Build**: All outputs go to `.target/` - no source tree pollution
- **Ninja Integration**: Single `build.ninja` controls everything
- **Multi-Agent Orchestration**: Sub-agent chaining via HooksFlowControl

## Usage

```bash
# Build wheel (via ninja)
ninja autonomous_agents

# Install to .target
ninja install_target

# Run specialization analysis
ninja test_specialization

# Test new sub-agent features
cd autonomous_agents
python -m pytest specialization/test_runner.py -v

# Example: Generate and chain agents
python meta_agent.py  # Creates sample config
python hooks_flow_control.py  # Runs chain (see example in file)
```

## Architecture

- `pattern_analyzer.py` - AST analysis of test patterns (~200 lines)
- `specialization_detector.py` - Detects emerging specializations (~300 lines)
- `test_runner.py` - Orchestrates execution with .target/ outputs (~400 lines, now with sub-agent tests)
- `meta_agent.py` - Generates sub-agent configs (~85 lines)
- `summary_agent.py` - Example reporting sub-agent (~62 lines)
- `specialization/hooks_flow_control.py` - Chain orchestration (~78 lines)

All state stored in `.target/share/autonomous_agents/data/` - source tree stays clean.

## Integration with Claude Code

- Agents use JSON configs compatible with Claude Code MCP.
- Descriptions include triggers for primary agent delegation.
- Report format ensures proper flow: sub-agent -> primary -> user.
- Extend with tools like 11labs for TTS (see summary_agent placeholder).

For full multi-agent scaling, combine with custom /commands and lifecycle hooks.
