# MCP-LCEL Bridge Server

Python-first MCP-LCEL bridge that exposes LCEL (LangChain Expression Language) capabilities through the Model Context Protocol. A minimal Python bridge is provided and preferred — the older Node.js bridge is deprecated and kept only for historical reference.

## Features

- **LCEL Build Analysis**: Run build analysis with LCEL-powered analysis
- **Grammar Improvement**: Generate grammar improvement recommendations
- **Parser Analysis**: Analyze parser behavior and grammar patterns
- **Diverse Quota Management**: Use multiple LLM providers with automatic failover
- **Build Iterator Execution**: Run MCP build iterators for regression testing
- **Shell Command Execution**: Run arbitrary shell commands with timeout support
- **Build System Integration**: Execute ninja build targets directly
- **Test Script Runner**: Execute regression and CI test scripts
- **File Operations**: Read, write, list, and search files
- **Git Operations**: Version control commands and repository management

## Installation

This repository ships a minimal Python bridge that avoids a Node.js runtime dependency. Use Python 3.8+.

Install Python dependencies (if you plan to run LCEL locally):

```bash
python3 -m pip install -r ../requirements.txt
```

## Usage

### Start the Python MCP Bridge (recommended)

```bash
# from repository root
python3 mcp-lcel-bridge/mcp_lcel_bridge.py --help

# example: run a build analysis
python3 mcp-lcel-bridge/mcp_lcel_bridge.py lcel_build_analysis --build_output build/output.log
```

### Node.js bridge (deprecated)

If you have an existing setup that relies on the Node.js bridge (`index.js`), it remains in-tree for compatibility but is no longer recommended. Prefer the Python CLI above.

### MCP Client Configuration

Create an MCP client configuration file (e.g., for Claude Desktop) that points to the Python bridge:

```json
{
  "mcpServers": {
    "mcp-lcel-bridge": {
      "command": "python3",
      "args": ["/path/to/mcp-lcel-bridge/mcp_lcel_bridge.py"],
      "env": {}
    }
  }
}
```

## MCP Tools Available

### 1. `lcel_build_analysis`

Run build analysis with LCEL-powered analysis using Python scripts.

**Parameters:**

- `build_output` (string): Build output or error messages to analyze
- `analysis_type` (string, optional): Type of analysis - "summary", "debug", or "improvement"

### 2. `lcel_grammar_improvement`

Generate grammar improvement recommendations using LCEL analysis.

**Parameters:**

- `grammar_errors` (string): Grammar parsing errors or issues
- `context` (string, optional): Additional context about the grammar or parsing

### 3. `lcel_parser_analysis`

Analyze parser behavior and grammar patterns using LCEL.

**Parameters:**

- `parser_output` (string): Parser output, logs, or behavior to analyze
- `focus_area` (string, optional): What aspect to focus on - "performance", "correctness", or "patterns"

### 4. `lcel_diverse_quota_analysis`

Multi-provider analysis with quota management using diverse LLM providers.

**Parameters:**

- `content` (string): Content to analyze across multiple providers
- `analysis_type` (string): Type of analysis - "summary", "critique", "improvement", or "debug"
- `providers` (array, optional): List of providers to use

### 5. `run_build_iterator`

Execute the MCP build iterator for regression testing.

**Parameters:**

- `iterator_type` (string): Type of iterator - "basic", "enhanced", "marathon", or "smart"
- `test_filter` (string, optional): Filter for specific tests

### 6. `shell_run_command`

Execute arbitrary shell commands in the project directory.

**Parameters:**

- `command` (string): Shell command to execute
- `cwd` (string, optional): Working directory (defaults to project root)
- `timeout` (number, optional): Command timeout in seconds (default 30)

### 7. `shell_run_build`

Execute ninja build targets for the C++ project.

**Parameters:**

- `target` (string): Ninja build target (e.g., "full_build", "sandbox")
- `clean_first` (boolean, optional): Whether to run `ninja -t clean` first

### 8. `shell_run_tests`

Execute test scripts and validation commands.

**Parameters:**

- `test_type` (string): Type of test - "regression", "ci", "quick", or "custom"
- `script_name` (string): Custom script name (required for "custom" test_type)
- `args` (array, optional): Additional arguments for the test script

### 9. `shell_file_operations`

Perform basic file operations (read, write, list, check).

**Parameters:**

- `operation` (string): Operation type - "read", "write", "list", "exists", or "grep"
- `path` (string): File or directory path
- `content` (string): Content to write (required for "write" operation)
- `pattern` (string): Search pattern (required for "grep" operation)

### 10. `shell_git_operations`

Execute git commands for version control.

**Parameters:**

- `operation` (string): Git operation - "status", "diff", "log", "commit", "push", or "pull"
- `message` (string): Commit message (required for "commit" operation)
- `files` (array): Files to commit (optional for "commit" operation)

### 11. `guided_regression_debug`

MCP-guided regression test debugging with turn-taking between regression and LLVM phases.

**Parameters:**

- `test_filter` (string, optional): Filter for specific regression tests to debug
- `max_iterations` (number, optional): Maximum debugging iterations (default 10)
- `debug_mode` (string, optional): Debug mode - "full", "llvm_only", or "regression_only" (default "full")
- `analysis_depth` (string, optional): Depth of analysis - "basic", "detailed", or "comprehensive" (default "detailed")

### 12. `lcel_regression_loop`

Tight LCEL locked loop for automated regression test debugging.

**Parameters:**

- `test_filter` (string, optional): Filter for specific tests (e.g., "pure2-*")
- `max_iterations` (number, optional): Maximum loop iterations (default 10)
- `analysis_depth` (string, optional): LCEL analysis depth - "basic", "detailed", "comprehensive" (default "detailed")

## Requirements

- Node.js 16+
- Python 3.7+ with LangChain and LCEL scripts in parent directory
- MCP client (Claude Desktop, VS Code extension, etc.)

## Architecture

The MCP server acts as a bridge between:

- **MCP Clients**: IDEs and applications that speak the Model Context Protocol
- **Python LCEL Scripts**: Existing LangChain-based analysis tools in the parent directory
- **Build System**: Ninja-based C++ build system with regression testing
- **Shell Environment**: Direct execution of commands, builds, and file operations

## Development

### Testing the Bridge

```bash
npm run test-bridge
```

### Adding New Tools

1. Add the tool definition to the `ListToolsRequestSchema` handler
2. Implement the tool handler method (e.g., `handleNewTool`)
3. Add the method call to the main `CallToolRequestSchema` handler
4. Update the Python script integration if needed

### Python Script Integration

The server automatically discovers and runs Python scripts from the parent directory:

- `lcel_mcp_build_harness.py` - Build analysis
- `quick_grammar_fix.py` - Grammar improvements
- `lcel_mcp_parser_analyzer.py` - Parser analysis
- `lcel_mcp_build_harness_diverse.py` - Multi-provider analysis
- Various build iterator scripts

## Files

- `index.js` - Main MCP server implementation
- `test-bridge.js` - Simple client for testing the server
- `package.json` - Node.js dependencies and scripts
- `.gitignore` - Git ignore rules for Node.js and MCP development
