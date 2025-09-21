# LCEL MCP Build Harness

This Python script uses LangChain Expression Language (LCEL) to orchestrate the MCP build iterator process. It provides an AI-powered harness for managing complex build processes with automated analysis and fix recommendations.

## Features

1. **LCEL Orchestration**: Uses LangChain's LCEL to coordinate build execution, analysis, and recommendations
2. **Automated Build Execution**: Runs the advanced MCP build iterator script
3. **Intelligent Analysis**: Uses LLMs to analyze build output and identify issues
4. **Fix Recommendations**: Generates actionable fix recommendations based on build analysis
5. **Build Planning**: Creates execution plans for different build scenarios

## Prerequisites

- Python 3.7+
- LangChain library
- OpenAI API key (for LLM functionality)
- The MCP build iterator scripts (`advanced_build_mcp_iterator.sh`)

## Installation

1. Install required Python packages:
```bash
pip install langchain openai
```

2. Set your OpenAI API key:
```bash
export OPENAI_API_KEY="your-api-key-here"
```

## Usage

Run the harness directly:
```bash
python3 lcel_mcp_build_harness.py
```

The harness will:
1. Execute the MCP build iterator
2. Analyze the build output
3. Generate fix recommendations
4. Save results to `build/lcel_mcp_build_results.json`

## How It Works

The harness uses a parallel processing chain:

1. **Build Planning**: Creates an execution plan using GPT-4
2. **Build Execution**: Runs the MCP build iterator script
3. **Output Analysis**: Analyzes build output with GPT-3.5-turbo
4. **Recommendation Generation**: Creates fix recommendations with GPT-4

## Configuration

The harness can be customized by modifying:
- Build script path in `__init__`
- LLM models and parameters
- Analysis prompts
- Output formats

## Output

Results are saved to `build/lcel_mcp_build_results.json` with:
- Build execution results
- Analysis of build output
- Fix recommendations
- Error information (if any)

## Extending the Harness

You can extend the harness by:
1. Adding new analysis modules
2. Implementing custom fix strategies
3. Adding monitoring and alerting
4. Integrating with CI/CD systems