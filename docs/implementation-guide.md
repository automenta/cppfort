# Project Harmony: Implementation Guide

## 1. Introduction

This guide provides a series of high-level, actionable prompts for implementing the core components of the Project Harmony system. These prompts are designed to be used by a skilled engineering team to translate the architectural and language specifications into a functional system.

The recommended implementation order is:
1.  Implement the Stage 0 Bootstrap Stub.
2.  Implement the LCEL Reactive Engine.
3.  Implement the main Evolutionary Loop that integrates all components.

## 2. Prompt for Stage 0: The Bootstrap Stub

**Goal:** Create a minimal C++ program capable of parsing and building a subset of the `cpp2` language. This stub does not need to be a full-featured transpiler; its only purpose is to be "just good enough" to compile the initial version of the Stage 1 transpiler.

---

### **Engineering Prompt: Implement the Stage 0 Bootstrap Stub**

"You are tasked with creating the Stage 0 bootstrap stub for the `cpp2` language. Your goal is to build a minimal C++ application that can parse a simplified subset of the `cpp2` language and output valid C++ code.

**Key Requirements:**

1.  **Focus on the Minimum Viable Subset:** Implement only the features necessary to parse the initial version of the Stage 1 transpiler. This includes:
    *   Basic function declarations (`name: (params) -> returns = { body }`).
    *   Simple type declarations (`name: type = { members }`).
    *   Variable declarations (`name: type = value`).
    *   Basic control flow (`if`, `for`).
    *   Postfix operators (`*`, `&`).

2.  **Transpile to C++:** Your application should read a `.cpp2` source file and generate a corresponding `.cpp` file. The generated C++ code must be modern (C++20/23) and high-quality.

3.  **No Error Correction:** This stub does **not** need to handle errors gracefully or communicate via MCP. If it encounters syntax it doesn't understand, it is acceptable for it to fail with a clear error message. The primary goal is to successfully compile a specific, known-good subset of `cpp2`.

4.  **Reference the Specification:** You must strictly adhere to the syntax and semantics defined in the `docs/cpp2/` language specification for the features you implement."

---

## 3. Prompt for the LCEL Reactive Engine

**Goal:** Design an LCEL chain (or LangGraph agent) that can receive a compilation failure via the Model Context Protocol (MCP), submit it to a powerful LLM for analysis, and parse a structured "fix variation" from the response.

---

### **Engineering Prompt: Implement the LCEL Reactive Engine**

"You are tasked with building the AI-powered reactive engine for Project Harmony. This engine will be the 'brain' of the evolutionary loop, responsible for analyzing compilation failures and generating potential fixes.

**Key Requirements:**

1.  **MCP Integration:** The engine must be able to receive a JSON message formatted according to the `capture` command in the `docs/mcp-spec.md`. It should parse this message to extract the error, source file, and any other relevant context.

2.  **LLM-Powered Analysis:** Create an LCEL chain that takes the parsed failure context and formats it into a detailed prompt for a state-of-the-art Large Language Model (e.g., Claude 3.5 Sonnet, GPT-4o). The prompt should include:
    *   The raw error message.
    *   The relevant `cpp2` language specification sections.
    *   The source code surrounding the error.
    *   A clear instruction to the LLM to provide a potential fix for the *transpiler's source code*, not the code that failed to compile.

3.  **Structured Output Parsing:** The LCEL chain must instruct the LLM to return its proposed fix in a structured format (e.g., JSON). Your engine must be able to parse this response to extract the specific code changes (e.g., a search-and-replace pattern).

4.  **Mutation Command Generation:** Upon successfully parsing a fix, the engine must generate a new JSON message formatted according to the `mutate` command in the `docs/mcp-spec.md`. This message will contain the proposed fix and a unique `variant_id`."

---

## 4. Prompt for the Evolutionary Loop

**Goal:** Implement the main orchestrator that runs the evolutionary loop. This component will integrate the Stage 1 transpiler, the testing harness, and the LCEL reactive engine.

---

### **Engineering Prompt: Implement the Evolutionary Loop Orchestrator**

"You are tasked with building the main orchestrator for the Project Harmony system. This component will manage the end-to-end evolutionary loop, integrating all other parts of the system.

**Key Requirements:**

1.  **Orchestration Logic:** Implement the main loop as described in `docs/architecture.md`. This involves:
    *   Invoking the Stage 1 transpiler on a target `.cpp2` file.
    *   If compilation succeeds, record the success and move to the next test case.
    *   If compilation fails, trigger the failure capture process.

2.  **MCP Communication:**
    *   On failure, send a `capture` command to the LCEL Reactive Engine.
    *   Receive one or more `mutate` commands from the engine.

3.  **Parallel Testing Harness:** For each `mutate` command received:
    *   Create a temporary, modified version of the Stage 1 transpiler's source code by applying the mutation.
    *   Attempt to build the modified transpiler.
    *   If the build is successful, use the new temporary transpiler to re-run the original failing test case.
    *   Send a `test` command back to the LCEL engine with the result (`success` or `failure`).

4.  **Applying Successful Fixes:**
    *   Listen for an `apply` command from the LCEL engine.
    *   When an `apply` command is received, permanently modify the Stage 1 transpiler's source code with the successful variation.
    *   Commit the change to version control with the provided commit message."

---