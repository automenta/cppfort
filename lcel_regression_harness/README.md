# LCEL Regression Harness

AI-powered regression test harness for Cppfort, implementing the "Python Exception" for AI/ML integration per coding standards.

## Purpose

This harness provides intelligent regression testing with:

- **LCEL Analysis**: Real AI-powered risk assessment using LangChain Expression Language
- **Quota Management**: Automatic provider rotation across OpenRouter, NVIDIA NIM, and Google Gemini
- **Enhanced Debugging**: LLDB integration with breakpoint stacktraces on test failures
- **Build Integration**: Seamless integration with Ninja build system

## Architecture Compliance

- **Python Exception**: Isolated in dedicated directory per coding standards
- **AI/ML Integration**: Uses LCEL for intelligent analysis and recommendations
- **Quota Management**: Respects free tier limits with graceful fallbacks
- **Build System Integration**: Invoked via Ninja rules, not direct execution

## Dependencies

Install with:

```bash
pip install -r requirements.txt
# or
pip install -e .
```

## Usage

Invoked automatically by Ninja build system. Manual execution:

```bash
python run_regressions.py [test_file.cpp2]
```

## LCEL Providers

| Provider | Model | Free Quota | Priority |
|----------|-------|------------|----------|
| OpenRouter | gpt-4o-mini | 100/hour | 1 (Primary) |
| NVIDIA NIM | llama-3.1-8b-instruct | 1000/day | 2 (Secondary) |
| Google Gemini | gemini-1.5-flash | 1500/day | 3 (Fallback) |

## Features

### AI-Powered Analysis

- Pre-execution risk assessment
- Grammar pattern analysis
- Build failure prediction
- Intelligent recommendations

### Enhanced Debugging

- Automatic LLDB breakpoint setup
- Stacktrace capture on failures
- Interactive debugging session launch

### Quota Management

- Automatic provider rotation
- Rate limit respect
- Graceful degradation
- Usage tracking

## Integration

Called from Ninja build system via dedicated rule. See `build.ninja` for integration details.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black .
isort .
```

## Standards Compliance

- **Directory Isolation**: Python code isolated per "Python Exception" rules
- **Dependency Management**: Explicit requirements.txt and pyproject.toml
- **Build Integration**: No direct Python execution, only via Ninja
- **Error Handling**: Graceful fallbacks when AI services unavailable
