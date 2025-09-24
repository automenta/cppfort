"""LCEL chain for fixing C++ template declaration parsing issues.

This chain specifically addresses the error: "Expected 'class' or 'concept' after template declaration"
when encountering 'struct' or 'union' after template declarations.
"""

from langchain_core.runnables import RunnablePassthrough, RunnableLambda, RunnableBranch
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Union
import re


class TemplateDeclarationFix(BaseModel):
    """Structured output for template declaration fixes."""
    detected_pattern: str = Field(description="The template pattern detected (e.g., 'template <typename A, typename B> struct')")
    issue_description: str = Field(description="Description of the parsing issue")
    original_code: str = Field(description="Original code that failed parsing")
    fixed_code: str = Field(description="Fixed code that should parse correctly")
    parser_rule_update: str = Field(description="Required parser rule update to accept this pattern")
    test_case: str = Field(description="Test case to verify the fix")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in the fix")


class TemplateFixResult(BaseModel):
    """Complete result of template fixing analysis."""
    fixes: List[TemplateDeclarationFix]
    requires_parser_update: bool = Field(description="Whether parser grammar needs updating")
    grammar_patch: Optional[str] = Field(description="Suggested grammar patch if needed")


def detect_template_patterns(code: str) -> Dict[str, Any]:
    """Detect template declaration patterns in C++ code."""

    # Regex patterns for template declarations
    template_patterns = [
        r'template\s*<[^>]*>\s*(struct|union|class)\s+\w+',
        r'template\s*<[^>]*>\s*(concept)\s+\w+',
        r'template\s*<[^>]*>\s*(using)\s+\w+',
        r'template\s*<[^>]*>\s*(auto|constexpr|inline)?\s*(struct|union|class)\s+\w+'
    ]

    findings = []
    for i, line in enumerate(code.split('\n'), 1):
        for pattern in template_patterns:
            matches = re.finditer(pattern, line, re.IGNORECASE)
            for match in matches:
                construct_type = match.group(1)
                findings.append({
                    'line': i,
                    'pattern': match.group(0),
                    'construct_type': construct_type.lower(),
                    'full_line': line.strip()
                })

    return {
        'patterns_found': findings,
        'has_struct_after_template': any(f['construct_type'] == 'struct' for f in findings),
        'has_union_after_template': any(f['construct_type'] == 'union' for f in findings),
        'has_class_after_template': any(f['construct_type'] == 'class' for f in findings)
    }


def analyze_parsing_error(error_message: str, code: str) -> Dict[str, Any]:
    """Analyze parsing error to determine if it's a template declaration issue."""

    template_error_indicators = [
        "Expected 'class' or 'concept' after template declaration",
        "Template parsing failed",
        "syntax error",
        "unexpected token after template"
    ]

    is_template_error = any(indicator.lower() in error_message.lower()
                           for indicator in template_error_indicators)

    patterns = detect_template_patterns(code)

    return {
        'is_template_declaration_error': is_template_error,
        'error_message': error_message,
        'detected_patterns': patterns,
        'likely_cause': 'struct_after_template' if patterns['has_struct_after_template'] else 'unknown'
    }


def create_template_fix_chain(llm_model: str = "gpt-4") -> Any:
    """Create LCEL chain for fixing template declaration parsing issues."""

    # Pattern detection step
    pattern_detector = RunnableLambda(
        lambda x: {
            **x,
            'pattern_analysis': detect_template_patterns(x.get('code', '')),
            'error_analysis': analyze_parsing_error(x.get('error_message', ''), x.get('code', ''))
        }
    )

    # Template fix generation prompt
    fix_prompt = ChatPromptTemplate.from_template("""
You are a C++ template parsing expert. Fix the template declaration parsing issue.

Error: {error_message}
Code: {code}
Pattern Analysis: {pattern_analysis}
Error Analysis: {error_analysis}

The parser currently expects only 'class' or 'concept' after template declarations,
but C++ allows 'struct', 'union', and 'class' after template declarations.

Generate a fix that:
1. Updates the parser to accept struct/union/class after template declarations
2. Provides the corrected grammar rule
3. Creates a test case to verify the fix

Output as JSON with the structure:
{{
    "fixes": [
        {{
            "detected_pattern": "template <typename A, typename B> struct my_type",
            "issue_description": "Parser rejects 'struct' after template declaration",
            "original_code": "template <typename A, typename B>\\nstruct my_type {{}};",
            "fixed_code": "template <typename A, typename B>\\nstruct my_type {{}};",
            "parser_rule_update": "template_declaration: 'template' '<' template_params '>' (class_decl | struct_decl | union_decl | concept_decl)",
            "test_case": "template <typename T> struct test {{}};",
            "confidence": 0.95
        }}
    ],
    "requires_parser_update": true,
    "grammar_patch": "Update template_declaration rule to accept struct/union/class constructs"
}}
""")

    # Branch logic for different error types
    template_fix_branch = RunnableBranch(
        # If it's a template declaration error, generate fix
        (
            lambda x: x['error_analysis'].get('is_template_declaration_error', False),
            fix_prompt | ChatOpenAI(model=llm_model, temperature=0.1) | JsonOutputParser(pydantic_object=TemplateFixResult)
        ),
        # Otherwise, return no fixes needed
        RunnableLambda(lambda x: TemplateFixResult(fixes=[], requires_parser_update=False))
    )

    # Complete chain
    chain = (
        pattern_detector
        | template_fix_branch
    )

    return chain


def create_parser_grammar_fix(current_grammar: str, fix_result: TemplateFixResult) -> str:
    """Generate updated parser grammar that accepts struct/union/class after template."""

    if not fix_result.requires_parser_update:
        return current_grammar

    # Common template declaration grammar patterns that need updating
    grammar_updates = [
        # Update template declaration rule
        {
            'pattern': r'(template_declaration\s*:\s*[^;]+)',
            'replacement': "template_declaration: 'template' '<' template_params '>' (class_declaration | struct_declaration | union_declaration | concept_declaration)"
        },
        # Add struct_declaration if missing
        {
            'pattern': r'(class_declaration\s*:\s*[^;]+)',
            'replacement': lambda m: m.group(1) + "\nstruct_declaration: 'struct' IDENTIFIER template_params? '{' struct_body '}'"
        },
        # Add union_declaration if missing
        {
            'pattern': r'(struct_declaration\s*:\s*[^;]+)',
            'replacement': lambda m: m.group(1) + "\nunion_declaration: 'union' IDENTIFIER template_params? '{' union_body '}'"
        }
    ]

    updated_grammar = current_grammar
    for update in grammar_updates:
        if callable(update['replacement']):
            updated_grammar = re.sub(update['pattern'], update['replacement'], updated_grammar)
        else:
            updated_grammar = re.sub(update['pattern'], update['replacement'], updated_grammar)

    return updated_grammar


# Main chain function for external use
async def fix_template_parsing_error(error_message: str, code: str,
                                   current_grammar: Optional[str] = None) -> Dict[str, Any]:
    """Main function to fix template parsing errors using LCEL chain."""

    chain = create_template_fix_chain()

    # Prepare input
    chain_input = {
        'error_message': error_message,
        'code': code,
        'current_grammar': current_grammar or ""
    }

    # Execute chain
    result = await chain.ainvoke(chain_input)

    # Generate grammar fix if needed
    updated_grammar = None
    if current_grammar and result.requires_parser_update:
        updated_grammar = create_parser_grammar_fix(current_grammar, result)

    return {
        'fixes': [fix.dict() for fix in result.fixes],
        'requires_parser_update': result.requires_parser_update,
        'grammar_patch': result.grammar_patch,
        'updated_grammar': updated_grammar,
        'chain_execution_success': True
    }


# Example usage and testing
if __name__ == "__main__":
    import asyncio

    # Test case from the problem description
    test_error = "Template parsing failed at line 5. Expected 'class' or 'concept' after template declaration"
    test_code = """template <typename A, typename B>
struct my_type {};"""

    async def test_template_fix():
        result = await fix_template_parsing_error(test_error, test_code)
        print("Template Fix Result:")
        print(f"Requires Parser Update: {result['requires_parser_update']}")
        print(f"Number of Fixes: {len(result['fixes'])}")
        for i, fix in enumerate(result['fixes']):
            print(f"\nFix {i+1}:")
            print(f"  Pattern: {fix['detected_pattern']}")
            print(f"  Issue: {fix['issue_description']}")
            print(f"  Parser Rule: {fix['parser_rule_update']}")
            print(f"  Confidence: {fix['confidence']}")

    # Run test
    asyncio.run(test_template_fix())