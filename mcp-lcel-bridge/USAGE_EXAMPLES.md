# MCP Tool Usage Examples

## LCEL Tools
- lcel_build_analysis: Analyze build failures with AI
- lcel_grammar_improvement: Get grammar fix suggestions  
- lcel_parser_analysis: Debug parser behavior
- lcel_diverse_quota_analysis: Multi-provider analysis
- run_build_iterator: Execute regression test suites

## Shell Tools  
- shell_run_command: Execute any shell command
- shell_run_build: Run ninja build targets
- shell_run_tests: Execute test scripts
- shell_file_operations: Read/write/search files
- shell_git_operations: Git version control

## Example Usage in MCP Client:
```json
{
  "method": "tools/call",
  "params": {
    "name": "shell_run_build",
    "arguments": {
      "target": "full_build",
      "clean_first": true
    }
  }
}
```

### Guided Regression Debug Example

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "method": "tools/call",
  "params": {
    "name": "guided_regression_debug",
    "arguments": {
      "test_filter": "pure2-*",
      "max_iterations": 5,
      "debug_mode": "full",
      "analysis_depth": "detailed"
    }
  }
}
```

**Response Example:**

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Starting guided regression debugging session...\n\nPhase 1: Initial Regression Analysis\n- Running regression tests with filter: pure2-*\n- Found 3 failing tests\n- Analyzing failure patterns...\n\nPhase 2: Regression Analysis Turn\n- Identified common failure pattern: parser token consumption\n- Generated 2 potential fixes\n\nPhase 3: LLVM Analysis Turn\n- Running LLVM compilation on fixes\n- Fix #1: Compilation successful\n- Fix #2: Compilation failed with syntax error\n\nPhase 4: Fix Generation\n- Recommending Fix #1: Add token boundary check\n- Applying automated fix...\n\nPhase 5: Retest\n- Re-running regression tests\n- All tests now passing\n\nConvergence detected after 4 iterations. Debugging complete."
      }
    ]
  }
}
```

### LCEL Regression Loop Example

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "method": "tools/call",
  "params": {
    "name": "lcel_regression_loop",
    "arguments": {
      "test_filter": "pure2-*",
      "max_iterations": 5,
      "analysis_depth": "comprehensive"
    }
  }
}
```

**Expected Response:**

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "LCEL Regression Locked Loop Results:\nFilter: pure2-* | Max Iterations: 5 | Depth: comprehensive\n\n{\n  \"iterations\": [\n    {\n      \"iteration\": 1,\n      \"remaining_failures\": 2,\n      \"fixes\": [\n        {\n          \"failure\": \"test_pure2_syntax\",\n          \"fix\": \"Add missing token check in parser...\"\n        }\n      ]\n    }\n  ],\n  \"total_fixes\": 3,\n  \"converged\": true,\n  \"final_status\": \"all_passed\"\n}"
      }
    ]
  }
}
```

