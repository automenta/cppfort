# LCEL MCP Build Harness with Diverse Quotas

This enhanced Python script uses LangChain Expression Language (LCEL) to orchestrate the MCP build iterator process with support for multiple LLM providers and CLI tools, implementing a diverse quota system as requested.

## Features

1. **Diverse LLM Providers**: Supports multiple LLM providers with automatic failover
2. **CLI Tool Integration**: Integrates with various CLI tools (Gemini, Qwen, Codex, GitHub Copilot)
3. **Quota Rotation**: Automatically rotates between available providers to manage quotas
4. **Fallback Mechanisms**: Falls back to CLI tools when LLM providers fail
5. **LCEL Orchestration**: Uses LangChain's parallel processing for efficient coordination

## Supported Providers

1. **OpenRouter**: General LLM provider
2. **NVIDIA NIM**: NVIDIA's AI platform
3. **Gemini**: Google's AI model with CLI support
4. **Qwen**: Alibaba's AI model with CLI support
5. **Codex**: OpenAI's code model with CLI support
6. **Claude**: Anthropic's AI model

## CLI Tools Supported

1. **Gemini CLI**: `gemini` command line tool
2. **Qwen CLI**: `qwen` command line tool
3. **Codex CLI**: `codex` command line tool
4. **GitHub Copilot CLI**: `gh copilot` command line tool

## Prerequisites

- Python 3.7+
- LangChain library
- Various API keys for LLM providers
- CLI tools installed and accessible

## Environment Variables

Set these environment variables with your API keys:

```bash
# OpenAI/Codex
export OPENAI_API_KEY="your-openai-key"

# Anthropic/Claude
export ANTHROPIC_API_KEY="your-anthropic-key"

# NVIDIA
export NVIDIA_API_KEY="your-nvidia-key"

# Google Gemini
export GEMINI_API_KEY="your-gemini-key"

# Alibaba DashScope/Qwen
export DASHSCOPE_API_KEY="your-dashscope-key"

# OpenRouter
export OPENROUTER_API_KEY="your-openrouter-key"
```

## Installation

1. Install required Python packages:
```bash
pip install langchain openai requests
```

2. Install CLI tools (if needed):
```bash
# Install specific CLI tools as needed for your system
```

3. Set environment variables with your API keys

## Usage

Run the harness directly:
```bash
python3 lcel_mcp_build_harness_diverse.py
```

The harness will:
1. Execute the MCP build iterator
2. Analyze the build output using diverse LLM providers
3. Generate fix recommendations with quota rotation
4. Save results to `build/lcel_mcp_build_results_diverse.json`

## How It Works

The harness uses a sophisticated quota management system:

1. **Provider Initialization**: Initializes all available LLM providers
2. **Quota Rotation**: Rotates between providers to distribute usage
3. **Failover Mechanism**: Automatically switches to backup providers when one fails
4. **CLI Fallback**: Uses CLI tools when all LLM providers are exhausted
5. **LCEL Orchestration**: Coordinates build execution, analysis, and recommendations

## Configuration

The harness can be customized by modifying:
- Provider initialization in `DiverseQuotaManager`
- CLI tool mappings
- LLM models and parameters
- Analysis prompts
- Output formats

## Output

Results are saved to `build/lcel_mcp_build_results_diverse.json` with:
- Build execution results
- Analysis from multiple providers
- Fix recommendations
- Provider usage information
- Error information (if any)

## Extending the Harness

You can extend the harness by:
1. Adding new LLM providers
2. Integrating additional CLI tools
3. Implementing custom analysis modules
4. Adding monitoring and alerting
5. Integrating with CI/CD systems