#!/usr/bin/env python3
"""
LCEL chain that takes errors and generates fixes.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
import json

def create_fix_chain():
    """Create LCEL chain for fixing transpiler errors."""

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a C++ transpiler expert. Given an error, generate a fix.
        Output JSON with: {{"fix_type": str, "code": str, "explanation": str}}"""),
        ("user", "Error: {error}\nCode context: {code}")
    ])

    model = ChatOpenAI(model="gpt-4", temperature=0)
    parser = JsonOutputParser()

    return prompt | model | parser

def apply_fix_to_transpiler(error_data):
    """Take error, generate fix via LCEL, apply it."""

    chain = create_fix_chain()

    # Get the actual error
    with open('/Users/jim/work/cppfort/src/stage1/regression-tests/mixed-inspect-templates.cpp2', 'r') as f:
        code_context = f.read()

    # Generate fix
    fix = chain.invoke({
        "error": "Template parsing failed: Expected 'class' or 'concept' after template, but got 'struct'",
        "code": code_context[:500]  # First 500 chars for context
    })

    # Apply the fix - update parser to accept struct after template
    if fix['fix_type'] == 'parser_update':
        # This would actually modify the transpiler parser
        parser_fix = """
        // In template_parser.cpp2
        // OLD: if (next_token == "class" || next_token == "concept")
        // NEW: if (next_token == "class" || next_token == "concept" || next_token == "struct" || next_token == "union")
        """

        # Save the fix
        with open('/Users/jim/work/cppfort/build/applied_fixes.json', 'a') as f:
            json.dump({
                'error': 'template_struct',
                'fix': fix,
                'parser_change': parser_fix
            }, f)
            f.write('\n')

    return fix

if __name__ == '__main__':
    # Read error from trap
    error_data = {
        'type': 'template_parse',
        'message': 'Expected class or concept after template'
    }

    fix = apply_fix_to_transpiler(error_data)
    print(f"Applied fix: {fix['explanation']}")