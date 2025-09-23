# MCP Regression Iterator

This tool integrates LCEL-powered AI analysis with Cpp2 regression testing, following BMAD methodology for agent coordination and turn-taking debugging.

## Overview

The MCP Regression Iterator runs Cpp2 regression tests through the MCP (Model Context Protocol) framework, using specialized LCEL (LangChain Expression Language) agents to analyze failures and generate fixes.

## Features

- **Comprehensive Test Analysis**: Runs transpile → compile → execute cycle for .cpp2 test files
- **LCEL Agent Orchestration**: Uses 13 specialized agents for different aspects of Cpp2 analysis:
  - ParserAgent: AST diagnosis and parsing issues
  - EmitterAgent: Code emission mismatch analysis
  - RegressionAgent: Hypothesis generation from regression deltas
  - TokenizerAgent: Token-level analysis
  - NamespaceAgent: Namespace isolation and inner parsing
  - TemplateAgent: Template instantiation analysis
  - StatementAgent: Statement parsing validation
  - TypeAgent: Type system analysis
  - SyntaxAgent: Syntax validation
  - IntegrationAgent: Cross-component integration analysis
  - PerformanceAgent: Performance bottleneck detection
  - SecurityAgent: Security vulnerability analysis
  - ValidationAgent: Cross-validation of agent outputs

- **Problem-Specific Sequencing**: Automatically selects optimal agent sequences based on problem type