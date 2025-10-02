# System Architecture: The Evolutionary Bootstrap

This document describes the core architecture of Project Harmony, a system designed to evolve a language transpiler from a minimal seed into a fully self-hosting compiler. The architecture is not based on a traditional, monolithic design process but on a reactive, evolutionary loop that uses AI to guide its growth.

## Core Concept: The Evolutionary Loop

The central idea is to "grow" a compiler rather than build it. We start with a transpiler that is intentionally incomplete and guaranteed to fail. We then use a powerful AI-driven reactive engine to analyze those failures and generate intelligent fixes. By repeatedly failing, learning, and adapting, the transpiler evolves its capabilities until it is powerful enough to compile itself.

This process is called the **"MCP Iterator"**—not because it is a simple loop, but because it iteratively drives the evolution of the system via the **Model Context Protocol (MCP)**.

## The Three-Stage Bootstrap Process

The evolution happens across three distinct stages:

### Stage 0: The Seed
-   **What it is:** A minimal, hand-written C++ program.
-   **Its Purpose:** Its one and only job is to be *just capable enough* to parse and build a very basic version of the Stage 1 transpiler from its `cpp2` source code. It does not need to be a complete or robust `cpp2` transpiler itself.

### Stage 1: The Organism
-   **What it is:** The "real" `cpp2` transpiler, written entirely in the `cpp2` language.
-   **Its Purpose:** This is the component that evolves. Initially, it is built by the Stage 0 stub. It will then attempt to transpile more complex `cpp2` code, including its own source code. These attempts will frequently fail, which is the intended behavior that fuels the evolutionary loop.

### Stage 2: Self-Hosting (The Goal)
-   **What it is:** The successful end-state.
-   **Its Definition:** Self-hosting is achieved when the Stage 1 transpiler, written in `cpp2`, becomes powerful enough to successfully compile its own source code into valid, working C++. At this point, the Stage 0 stub is no longer needed, and the transpiler has become self-sufficient.

## The Architecture of the Loop

The evolutionary process is a continuous cycle. Here is a step-by-step breakdown:

```
                                      +---------------------------------+
                                      | 4. Analyze Failure &            |
                                      |    Generate Intelligent Variants|
                                      |    (LCEL Reactive Engine)       |
                                      +-----------------+---------------+
                                                        |
                                                        | (MCP: mutate)
                                                        v
+-----------------------------+       +-----------------+---------------+
| 2. Transpilation Fails      +-----> | 3. Capture Failure Context      |
|    (Expected Behavior)      |       |    (Error, AST, Tokens)         |
+-----------------------------+       +---------------------------------+
          ^                                           |
          |                                           | (MCP: capture)
          |                                           v
+-----------------------------+       +-----------------+---------------+
| 1. Stage1 Transpiler        |       | 5. Test Variants in Parallel    |
|    attempts to compile      <-------+    (Keep the first success)     |
|    a .cpp2 source file      |       +---------------------------------+
+-----------------------------+
          ^
          | (Apply successful fix)
          |
+-----------------------------+
| 6. Evolve Transpiler        |
|    (Stage1 source is updated) |
+-----------------------------+

```

1.  **Attempt:** The current version of the Stage 1 transpiler tries to compile a `cpp2` source file.
2.  **Failure:** The compilation fails, producing an error.
3.  **Capture (MCP):** The system captures the complete context of the failure—the error message, the partial Abstract Syntax Tree (AST), the token stream, etc.—and packages it into a JSON message using the Model Context Protocol (MCP).
4.  **Analyze & Vary (LCEL Reactor):** The MCP failure message is sent to the reactive engine. This engine, built with LCEL, uses a state-of-the-art LLM to analyze the failure. Based on its deep understanding of C++, parsing theory, and the `cpp2` language specification, it generates a set of *intelligent variations*—potential fixes for the Stage 1 transpiler's source code. These are not random mutations.
5.  **Test & Succeed:** The system tests these variations in parallel. The first variation that resolves the compilation error is considered a success.
6.  **Evolve:** The successful variation is permanently applied to the Stage 1 transpiler's `cpp2` source code. The loop then begins again from Step 1 with a slightly more capable transpiler.

Over thousands of these cycles, the transpiler's ability to handle the `cpp2` language grows until it can fully compile itself. The reactive engine also learns from successful and failed patterns, optimizing its own fix-generation strategies over time.