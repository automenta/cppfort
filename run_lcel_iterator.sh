#!/usr/bin/env bash
# Activate virtual environment and run LCEL MCP Iterator
python3 -m venv .venv
source .venv/bin/activate
pip install -r lcel_mcp_iterator/requirements.txt
python -m lcel_mcp_iterator.main agent-demo