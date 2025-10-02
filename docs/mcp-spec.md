# Model Context Protocol (MCP) Specification

## 1. Overview

The Model Context Protocol (MCP) is the lightweight, JSON-based communication backbone for the Project Harmony evolutionary system. It enables the key components—the Transpiler, the LCEL Reactive Engine, and the Testing Harness—to coordinate their actions in the evolutionary loop.

The protocol is command-oriented. Each message is a simple JSON object with a `cmd` field that defines the action to be taken.

## 2. General Message Format

All messages exchanged via MCP are JSON objects. Every message **must** contain a `cmd` field, which is a string that identifies the command.

```json
{
  "cmd": "command_name",
  ...
}
```

## 3. Command Reference

### `capture`

-   **Direction:** Transpiler -> LCEL Reactor
-   **Purpose:** To report a compilation failure and provide the complete context needed for the reactive engine to analyze the error and generate fixes.

**Schema:**

```json
{
  "cmd": "capture",
  "stage": "transpile",
  "file": "path/to/source.cpp2",
  "error": "Error: Unexpected token ';' at line 42",
  "context": {
    "tokens": ["...token_stream..."],
    "partial_ast": "{...json_ast...}"
  }
}
```

-   **`cmd`** (string, required): Always `"capture"`.
-   **`stage`** (string, required): The name of the process that failed (e.g., `"transpile"`).
-   **`file`** (string, required): The path to the source file that failed to compile.
-   **`error`** (string, required): The raw error message from the compiler.
-   **`context`** (object, required): An object containing detailed failure information.
    -   **`tokens`** (array of strings, optional): The token stream from the lexer leading up to the failure.
    -   **`partial_ast`** (string or JSON, optional): The partial Abstract Syntax Tree that was successfully built before the error occurred.

---

### `mutate`

-   **Direction:** LCEL Reactor -> Testing Harness
-   **Purpose:** To propose a specific, intelligent variation to the transpiler's source code to be tested as a potential fix.

**Schema:**

```json
{
  "cmd": "mutate",
  "variant_id": 12345,
  "target_component": "src/parser/template_parser.cpp2",
  "mutation": {
    "type": "search_and_replace",
    "search_pattern": "...",
    "replace_with": "..."
  }
}
```

-   **`cmd`** (string, required): Always `"mutate"`.
-   **`variant_id`** (integer, required): A unique identifier for this specific variation, used to track its test results.
-   **`target_component`** (string, required): The source file to be modified for the test.
-   **`mutation`** (object, required): An object describing the exact change to be made.
    -   **`type`** (string, required): The type of mutation (e.g., `"search_and_replace"`, `"replace_block"`).
    -   **`search_pattern`** (string, required): The block of code to find.
    -   **`replace_with`** (string, required): The new block of code to substitute.

---

### `test`

-   **Direction:** Testing Harness -> LCEL Reactor
-   **Purpose:** To report the outcome of testing a specific variation.

**Schema:**

```json
{
  "cmd": "test",
  "variant_id": 12345,
  "result": "success",
  "details": {
    "cpp_compiles": true,
    "output_matches_expected": true
  }
}
```

-   **`cmd`** (string, required): Always `"test"`.
-   **`variant_id`** (integer, required): The identifier of the variation that was tested.
-   **`result`** (string, required): The overall result of the test, either `"success"` or `"failure"`.
-   **`details`** (object, required): An object containing specific test outcomes.
    -   **`cpp_compiles`** (boolean, required): `true` if the transpiler's C++ output successfully compiled.
    -   **`output_matches_expected`** (boolean, optional): `true` if the final executable produced the correct output.
    -   **`error_message`** (string, optional): The error message if any stage of the test failed.

---

### `apply`

-   **Direction:** LCEL Reactor -> Filesystem / Version Control System
-   **Purpose:** To instruct the system to permanently apply a successful variation to the transpiler's main source code.

**Schema:**

```json
{
  "cmd": "apply",
  "variant_id": 12345,
  "target_component": "src/parser/template_parser.cpp2",
  "commit_message": "feat(parser): Correctly handle nested template declarations"
}
```

-   **`cmd`** (string, required): Always `"apply"`.
-   **`variant_id`** (integer, required): The identifier of the successful variation to apply.
-   **`target_component`** (string, required): The source file that was modified.
-   **`commit_message`** (string, required): A descriptive message to be used for version control, explaining the nature of the successful evolution.