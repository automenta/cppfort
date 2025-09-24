# Epic 2: Implement a Verifiable and AI-Augmented Stage1 Transpiler

## Epic Goal

To enhance the Stage1 transpiler with a deterministic token iterator, a robust regression testing harness, and an AI-powered MCP debug server to ensure correctness, enable advanced debugging, and accelerate development.

## Epic Description

This epic consolidates the work required to make the Stage1 transpiler a verifiable and robust tool. It is composed of three main pillars:

1.  **Core Iterator Implementation**: Creating a deterministic token iterator for the Stage1 transpiler to ensure it behaves identically to the Stage0 tokenizer. This is fundamental for regression testing.
2.  **Verification Harness**: Building the CI/CD infrastructure to actually run tests and compare results, producing a `regression_results.json` file.
3.  **MCP Debug Server & AI Integration**: Implementing a Model Context Protocol (MCP) server to allow for advanced, AI-powered debugging and analysis of the transpiler, including managing quotas for different AI models.

## Stories

1.  [Story 2.1: Define and Document the Token Iterator API](2.1-define-iterator-api.md)
2.  [Story 2.2: Implement the Core Token Iterator and Adapter](2.2-implement-iterator-core.md)
3.  [Story 2.3: Implement the Regression Verification Harness](2.3-implement-regression-harness.md)
4.  [Story 2.4: Implement the MCP Debug Server](2.4-implement-mcp-server.md)
5.  [Story 2.5: Integrate Quota Management for AI Model Analysis](2.5-integrate-quota-management.md)

## Compatibility Requirements

-   Existing Stage1 lexer parts remain unchanged in behavior.
-   Ninja builds integrate seamlessly without new dependencies.
-   Regression harness outputs match prior JSON format.
-   No impact on current Stage0 functionality.

## Risk Mitigation

-   **Primary Risk:** Divergence between Stage1 and Stage0 behavior may lead to incorrect transpilation.
    -   **Mitigation:** Begin with small, verifiable parity tests on simple inputs. Use JSON delta analysis to track and manage any differences.
    -   **Rollback Plan:** The existing `transpiler.cpp2` can be reverted to use direct lexer calls if the iterator introduces blocking issues.

## Definition of Done

-   All stories (2.1 through 2.5) are completed and their acceptance criteria are met.
-   The `verify-stage1` ninja target successfully runs the new regression harness.
-   The MCP debug server is operational and can be used for analysis.
-   The new components are integrated without breaking existing Stage1 builds or tests.
-   The project's core principle of a verifiable, deterministic transpiler is upheld.
