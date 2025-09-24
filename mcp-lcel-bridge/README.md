# MCP-LCEL Bridge Server

Node.js MCP server that exposes LCEL (LangChain Expression Language) capabilities through the Model Context Protocol.

## Features

- **Build Analysis**: Run MCP build iterator with LCEL-powered analysis
- **Grammar Improvement**: Analyze build failures and generate grammar fixes
- **Diverse Quota Management**: Use multiple LLM providers with automatic failover
- **Parser Analysis**: Analyze parser behavior and grammar patterns

## Installation

```bash
npm install
```

## Usage

```bash
npm start
```

## MCP Tools Available

1. `lcel_build_analysis` - Run build analysis with LCEL
2. `lcel_grammar_improvement` - Generate grammar improvement recommendations
3. `lcel_diverse_quota_analysis` - Multi-provider analysis with quota management
4. `lcel_parser_analysis` - Parser behavior analysis

## Requirements

- Node.js 16+
- Python 3.7+ with LangChain and LCEL scripts in parent directory
- MCP client (Claude Desktop, VS Code extension, etc.)
