# Build MCP Iterator for CppFort

## Overview

The Build MCP Iterator is a sophisticated build system that uses Model Context Protocol (MCP) debugging capabilities to automatically diagnose and fix build failures. When a target fails to build, the iterator uses AI-powered analysis to identify the root cause and suggest fixes, then automatically applies those fixes and resumes the build process.

## Features

1. **Automated Build Process**: Builds all targets in the correct dependency order
2. **Failure Detection**: Automatically detects when a build target fails
3. **MCP-Powered Diagnosis**: Uses the MCP debug server to analyze build failures
4. **Self-Healing**: Automatically applies fixes based on MCP analysis
5. **Resume Capability**: Continues building from where it left off after fixing issues
6. **Detailed Logging**: Comprehensive logs of all build activities and fixes

## Scripts

### 1. build_mcp_iterator.sh

A simpler regression testing script that can run tests with or without MCP debugging.

**Usage:**
```bash
# Run regression tests in traditional mode (without MCP)
./build_mcp_iterator.sh --traditional

# Run regression tests with MCP debugging
./build_mcp_iterator.sh --mcp
```

### 2. advanced_build_mcp_iterator.sh

An advanced build iterator with self-healing capabilities.

**Usage:**
```bash
# Build all targets with self-healing (default)
./advanced_build_mcp_iterator.sh --all

# List all build targets
./advanced_build_mcp_iterator.sh --list

# Build a specific target with diagnosis
./advanced_build_mcp_iterator.sh --target <target_name>

# Show help
./advanced_build_mcp_iterator.sh --help
```

## How It Works

1. **Target Discovery**: The iterator discovers all build targets using `ninja -t targets`
2. **Sequential Building**: Builds targets in dependency order
3. **Failure Detection**: Monitors build output for failures
4. **MCP Diagnosis**: When a failure occurs, sends the error context to the MCP debug server
5. **Fix Generation**: Receives fix suggestions from the MCP server
6. **Auto-Fixing**: Automatically applies fixes to source files
7. **Resume Building**: Continues with the next targets after fixing

## MCP Integration

The iterator works with the MCP debug server located at:
```
src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server
```

The server provides several capabilities:
- Error diagnosis
- Fix suggestions
- Code modification recommendations
- Build context analysis

## Log Files

All activities are logged to:
- `build/mcp_iterator.log` - Main log file
- `build/*.log` - Individual target build logs
- `build/*_diagnosis.json` - MCP diagnosis results
- `build/build_iterator_summary.json` - Final build summary

## Self-Healing Process

When a build target fails:

1. The iterator captures the error output
2. Sends error context to the MCP server via JSON commands
3. Receives diagnosis and fix suggestions
4. Automatically applies the suggested fixes
5. Retries the build target
6. Continues with remaining targets

## Customization

The iterator can be customized by modifying:
- Error detection patterns in `run_build_target()`
- Diagnosis commands in `diagnose_with_mcp()`
- Fix application logic in `attempt_fix()`
- Build target filtering in `get_build_targets()`

## Requirements

- Ninja build system
- MCP debug server (automatically built if missing)
- g++-13 compiler
- Bash shell

## Future Enhancements

1. **Machine Learning**: Use historical build data to improve fix suggestions
2. **Parallel Building**: Build independent targets in parallel
3. **Advanced Resume**: Save state to resume from exact failure point
4. **Web Dashboard**: Real-time build status and diagnostics dashboard
5. **Plugin Architecture**: Allow custom diagnosis and fix plugins