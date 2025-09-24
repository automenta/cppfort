# Autonomous Agents

Agent specialization emerging from usage patterns - a thin slice implementation that discovers how agents naturally specialize when analyzing real-world test suites.

## Overview

This package analyzes the 40+ regression tests in the cppfort project to discover patterns of agent specialization, demonstrating how autonomous agents can emerge specialized roles without predetermined configurations.

## Features

- **Pattern Analysis**: AST-based analysis of test files without execution
- **Specialization Detection**: Identifies natural clustering of agent capabilities
- **Clean Build**: All outputs go to `.target/` - no source tree pollution
- **Ninja Integration**: Single `build.ninja` controls everything

## Usage

```bash
# Build wheel (via ninja)
ninja autonomous_agents

# Install to .target
ninja install_target

# Run specialization analysis
ninja test_specialization

# View results
cat .target/reports/specialization_report.json
```

## Architecture

- `pattern_analyzer.py` - AST analysis of test patterns (~200 lines)
- `specialization_detector.py` - Detects emerging specializations (~300 lines)
- `test_runner.py` - Orchestrates execution with .target/ outputs (~400 lines)

All state stored in `.target/share/autonomous_agents/data/` - source tree stays clean.