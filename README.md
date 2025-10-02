# Project Harmony: An AI-Driven Evolutionary Transpiler

Welcome to Project Harmony. This project documents a novel system for developing a high-performance language transpiler through a process of AI-driven evolution. Instead of traditional, manual compiler construction, this system uses a reactive loop to "grow" a transpiler from a minimal bootstrap stub into a fully self-hosting compiler.

## Philosophy

The core philosophy is one of **evolutionary design**. We embrace failure as a catalyst for growth. The system is designed to:

1.  **Start Small:** Begin with a minimal, functional core (a "Stage0" transpiler).
2.  **Fail Fast:** Attempt complex tasks that are guaranteed to fail initially.
3.  **Learn and Adapt:** Use Large Language Models (LLMs) to analyze failures and generate intelligent, targeted solutions.
4.  **Evolve:** Iteratively apply successful solutions, progressively enhancing the system's capabilities until it becomes self-sufficient.

This approach trades the upfront complexity of perfect, deliberate design for the power of rapid, AI-guided iteration.

## System Overview

The system consists of three main components:

1.  **The Transpiler:** A transpiler for `cpp2`, a new language designed to be a safer, simpler, and more expressive version of C++. The transpiler itself is written in `cpp2` and evolves from a minimal C++ bootstrap stub.
2.  **The Reactive Engine:** An AI-powered engine built with LangChain Expression Language (LCEL). It monitors transpilation attempts, analyzes failures, and generates potential fixes.
3.  **The Model Context Protocol (MCP):** A simple, JSON-based protocol that acts as the nervous system, allowing the transpiler and the reactive engine to communicate.

The goal of the system is to evolve the transpiler to the point where it can compile its own source code ("self-hosting"), at which point it has achieved a stable, mature state.

## Documentation Structure

This repository provides a complete blueprint for reimplementing Project Harmony. The documentation is structured as follows:

*   **`docs/architecture.md`**: A detailed explanation of the core evolutionary architecture and the three-stage bootstrap process.
*   **`docs/mcp-spec.md`**: The official specification for the Model Context Protocol (MCP).
*   **`docs/cpp2/`**: A comprehensive specification for the `cpp2` language.
    *   `00-introduction.md`: The philosophy and goals of `cpp2`.
    *   `01-syntax-and-declarations.md`: The fundamental syntax of the language.
    *   `02-types-and-objects.md`: The `cpp2` type system and object model.
    *   `03-functions.md`: How functions are defined and used.
    *   `04-expressions.md`: The expressions and operators that form executable statements.
    *   `05-safety-and-contracts.md`: The language's built-in safety features.
*   **`docs/implementation-guide.md`**: A guide with high-level, actionable prompts for implementing the key components of the system.

We recommend reading the documents in the order listed above to build a complete understanding of the project.