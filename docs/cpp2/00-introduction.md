# Introduction to `cpp2`: A Safer, Simpler C++

## 1. Philosophy

`cpp2` is a new programming language designed to be a direct evolution of C++, maintaining full compatibility with the existing C++ ecosystem while fundamentally improving on its safety, simplicity, and consistency. It is not a replacement for C++, but rather a new "syntax front-end" for it. `cpp2` source code transpiles into modern, high-quality C++20/23.

The core design goals of `cpp2` are:

*   **Safety by Default:** Eliminate entire classes of common C++ errors by making safe practices the default. This includes guaranteed initialization, no silent discarding of return values, and protection against unsafe casts.
*   **Simplicity and Consistency:** Provide a single, unified syntax for common operations. Declarations, type definitions, function calls, and object lifecycle management are all designed to be predictable and consistent, reducing the cognitive load on the developer.
*   **Readability and Expressiveness:** Favor a clear, left-to-right syntax that makes code easier to read and understand. Features like Unified Function Call Syntax (UFCS) and postfix operators contribute to a more fluid and natural coding style.
*   **Full Interoperability:** Retain 100% seamless access to the existing C++ standard library and the vast ecosystem of third-party libraries. `cpp2` code can call C++ code, and C++ code can call `cpp2` code.

`cpp2` aims to be the language C++ developers can use to write faster, safer, and more maintainable code without sacrificing the performance and power of C++.

## 2. Key Language Features

This specification details the following key features of the `cpp2` language:

*   **Unified Declaration Syntax:** A consistent `name: kind = value` syntax for declaring variables, types, functions, and aliases.
*   **Simplified Object Lifecycle:** A unified `operator=` for construction, assignment, and destruction, which dramatically simplifies C++'s complex special member function rules.
*   **Clear Function Parameters:** Explicit parameter kinds (`in`, `out`, `inout`, `copy`, `move`, `forward`) that make function signatures unambiguous about data flow.
*   **Safe-by-Default:** Features like "no silent discard" and "definite last use" move semantics prevent common bugs and improve performance.
*   **Modern Control Flow:** Powerful pattern matching (`inspect`), safe type querying (`is`), and safe casting (`as`).
*   **Expressive Syntax:** Unified Function Call Syntax (UFCS) and postfix operators for more readable and consistent code.

## 3. How to Read This Specification

This specification is organized into several documents, each covering a core aspect of the language. It is recommended to read them in the following order:

1.  **`01-syntax-and-declarations.md`**: The foundational syntax for all declarations.
2.  **`02-types-and-objects.md`**: How to define and use types and objects.
3.  **`03-functions.md`**: The complete guide to defining and calling functions.
4.  **`04-expressions.md`**: The operators and expressions used to build executable statements.
5.  **`05-safety-and-contracts.md`**: A summary of the language's built-in safety features.