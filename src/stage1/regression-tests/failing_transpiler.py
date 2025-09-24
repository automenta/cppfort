#!/usr/bin/env python3
"""
Fake failing transpiler for testing MCP trap.
"""
import sys

if __name__ == "__main__":
    print("Template parsing failed at line 5", file=sys.stderr)
    print("Error: Expected 'class' or 'concept' after template declaration", file=sys.stderr)
    print("mixed-inspect-templates.cpp2:5:12: syntax error", file=sys.stderr)
    sys.exit(1)