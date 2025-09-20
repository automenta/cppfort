# MCP Debug Server

## Overview

`mcp_debug_server` is a standalone C++20 binary that exposes Model Context Protocol (MCP) commands for LLM-driven debugging sessions. It maintains interactive LLDB processes when `build/stage1_transpiler` and a compiled binary are available, and transparently falls back to a deterministic mock backend when the toolchain cannot be launched. Each request/response pair is JSON encoded, enabling orchestration from scripts or higher-level agents.

Key features:

- Session lifecycle via `init` → `load` → `step/continue` → `teardown`
- Real LLDB backend with breakpoint management, expression evaluation, and watch tracking
- Mock backend covering the `minimal.cpp2` program when compilation/debug attach is unavailable
- Per-turn trace capture in `build/debug_traces/<session>.json` including locals, watch deltas, and raw LLDB output

## Build

```bash
cd src/main/cpp2/stage1/parts/mcp_debug_server
ninja
```

This produces `build/mcp_debug_server`. The build assumes `g++-13` is installed and uses only standard library dependencies.

## Usage

Send newline-delimited JSON commands on stdin; responses are emitted on stdout. Example session (mock fallback shown because `build/stage1_transpiler` is missing):

```bash
./build/mcp_debug_server <<'JSON_CMDS'
{"cmd":"init"}
{"cmd":"load","sess":"sess-1","source":"src/test/simple-tests/minimal.cpp2","entry":"test_ns::main"}
{"cmd":"watch","sess":"sess-1","expr":"p.x"}
{"cmd":"step","sess":"sess-1"}
{"cmd":"teardown","sess":"sess-1"}
JSON_CMDS
```

Sample response sequence:

```
{"status":"ok","session_id":"sess-1"}
{"status":"ok","mode":"mock","reason":"stage1_transpiler missing"}
{"status":"ok","watch_id":"w1"}
{"status":"halted","pc":1,"timeout":false,"exit":false,
 "backtrace":"mock",
 "locals":{"p.x":"0","p.y":"0"},
 "watch_delta":{"w1":"0"},
 "watch_state":{"w1":"0"}}
{"status":"ok","trace_file":"…/build/debug_traces/sess-1.json"}
```

When LLDB is available the `mode` field is `lldb`, and step/continue results include parsed backtraces and evaluated watch expressions from the live process.

## Protocol Summary

| Command    | Description |
|------------|-------------|
| `init`     | Creates a new session and returns `session_id` |
| `load`     | Transpiles, compiles, and attaches LLDB (or mock) for the provided source + entry point |
| `watch`    | Registers a watch expression (`w1`, `w2`, …) |
| `step`     | Single-step execution and return locals/watch state |
| `continue` | Continue execution until the next stop or program exit |
| `interrupt`| Sends `process interrupt` to LLDB |
| `status`   | Returns current program counter and exit flag |
| `teardown` | Shuts down the backend and writes the session trace |

All responses contain `status`; non-`ok` responses include an error `message`.

## Trace Files

Each session produces `build/debug_traces/<session_id>.json` with:

- Event list (`cmd`, `pc`, `locals`, `watch_delta`, `watch_state`, `raw` LLDB output)
- Final watch state
- Collected LLDB log lines

These traces feed into higher-level regression analysis (`scripts/mcp_regress`) so failing tests can be replayed turn-by-turn without recomputing compiles.
