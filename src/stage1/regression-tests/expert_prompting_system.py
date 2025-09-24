#!/usr/bin/env python3
"""
Expert Prompting System for LCEL Agent Teams.
Implements domain-specific expert routing, adaptive prompting, and code shaping.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re
from datetime import datetime

# Import LCEL infrastructure if available
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "lcel_mcp_iterator"))

try:
    from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
    from langchain_openai import ChatOpenAI
    from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
    from pydantic import BaseModel, Field
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

class ExpertDomain(str, Enum):
    """Expert domains for specialized prompting"""
    CPP2_PARSER = "cpp2_parser"
    TEMPLATE_SYSTEM = "template_system"
    NAMESPACE_ISOLATION = "namespace_isolation"
    INITIALIZATION_SAFETY = "initialization_safety"
    CODE_GENERATION = "code_generation"
    TYPE_SYSTEM = "type_system"
    REGRESSION_ANALYSIS = "regression_analysis"
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    SECURITY_ANALYSIS = "security_analysis"

@dataclass
class ExpertPromptContext:
    """Context for expert prompting"""
    domain: ExpertDomain
    problem_description: str
    code_context: str
    error_messages: List[str]
    trace_data: Dict[str, Any]
    historical_patterns: List[str]
    confidence_threshold: float = 0.7

@dataclass
class ExpertResponse:
    """Structured response from expert prompting"""
    domain: ExpertDomain
    analysis: str
    confidence: float
    suggested_actions: List[str]
    code_transformations: List[Dict[str, str]]  # [{operation, target, replacement}]
    reasoning: str
    follow_up_domains: List[ExpertDomain]

class ExpertPromptTemplate(BaseModel):
    """Template for domain-specific expert prompts"""
    domain: ExpertDomain
    template: str
    input_variables: List[str]
    output_schema: Dict[str, Any]
    confidence_calibration: str

class AdvancedExpertPromptingSystem:
    """
    Advanced expert prompting system with domain specialization,
    adaptive templates, and code shaping capabilities.
    """

    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm_model = llm_model
        self.llm = None

        if LANGCHAIN_AVAILABLE:
            self.llm = ChatOpenAI(model=llm_model, temperature=0.1)

        # Initialize expert prompt templates
        self.expert_templates = self._initialize_expert_templates()

        # Code transformation patterns
        self.transformation_patterns = self._initialize_transformation_patterns()

        # Domain expertise routing
        self.domain_routing = self._initialize_domain_routing()

    def _initialize_expert_templates(self) -> Dict[ExpertDomain, ExpertPromptTemplate]:
        """Initialize domain-specific expert prompt templates"""

        templates = {}

        # Cpp2 Parser Expert
        templates[ExpertDomain.CPP2_PARSER] = ExpertPromptTemplate(
            domain=ExpertDomain.CPP2_PARSER,
            template="""You are a Cpp2 Parser Architecture Expert with deep knowledge of Stage1 transpiler internals.

Problem Context:
- Error: {error_messages}
- Code: {code_context}
- Tokens: {token_data}
- AST: {ast_data}

Your expertise covers:
- Tokenizer parity with stage0
- Grammar rule implementation
- AST node construction
- Error recovery strategies
- Cpp2 syntax extensions

Analysis Requirements:
1. Identify the specific parsing phase where failure occurs
2. Determine if it's a tokenizer, grammar, or AST construction issue
3. Provide targeted code transformations for parser components
4. Suggest validation strategies

Focus on practical fixes that can be applied to Stage1 parser code.

Response format: {{
    "analysis": "detailed technical analysis",
    "confidence": 0.0-1.0,
    "suggested_actions": ["specific action items"],
    "code_transformations": [{{"operation": "insert/replace/delete", "target": "file:line", "replacement": "code"}}],
    "reasoning": "step-by-step reasoning",
    "follow_up_domains": ["related expert domains to consult"]
}}""",
            input_variables=["error_messages", "code_context", "token_data", "ast_data"],
            output_schema={"type": "object", "properties": {"analysis": {"type": "string"}}},
            confidence_calibration="High confidence for syntax errors, medium for semantic issues"
        )

        # Template System Expert
        templates[ExpertDomain.TEMPLATE_SYSTEM] = ExpertPromptTemplate(
            domain=ExpertDomain.TEMPLATE_SYSTEM,
            template="""You are a Cpp2 Template System Expert specializing in metaprogramming and generic code.

Problem Context:
- Template Error: {error_messages}
- Template Code: {code_context}
- Instantiation Context: {instantiation_context}
- Metafunction Usage: {metafunction_data}

Your expertise covers:
- Template declaration parsing
- Parameter pack handling
- Concept constraints
- Metafunction implementation
- Template instantiation
- Reflection and introspection

Analysis Requirements:
1. Identify template parsing vs instantiation issues
2. Check for parameter pack syntax correctness
3. Validate concept constraint application
4. Provide template-specific code fixes

Focus on modern Cpp2 template features and their Stage1 implementation.

Response format: {{
    "analysis": "template-specific technical analysis",
    "confidence": 0.0-1.0,
    "suggested_actions": ["template-specific fixes"],
    "code_transformations": [{{"operation": "template_fix", "target": "template_location", "replacement": "corrected_template"}}],
    "reasoning": "template system reasoning",
    "follow_up_domains": ["type_system", "code_generation"]
}}""",
            input_variables=["error_messages", "code_context", "instantiation_context", "metafunction_data"],
            output_schema={"type": "object", "properties": {"analysis": {"type": "string"}}},
            confidence_calibration="High confidence for template syntax, medium for complex metaprogramming"
        )

        # Initialization Safety Expert
        templates[ExpertDomain.INITIALIZATION_SAFETY] = ExpertPromptTemplate(
            domain=ExpertDomain.INITIALIZATION_SAFETY,
            template="""You are a Cpp2 Initialization Safety Expert focusing on definite initialization and safety guarantees.

Problem Context:
- Safety Error: {error_messages}
- Variable Declaration: {variable_context}
- Control Flow: {control_flow_context}
- Safety Analysis: {safety_analysis}

Your expertise covers:
- Definite initialization analysis
- Control flow safety
- Lifetime management
- Memory safety guarantees
- Initialization order dependencies

Analysis Requirements:
1. Identify uninitialized variable usage patterns
2. Analyze control flow for initialization completeness
3. Provide safe initialization strategies
4. Suggest compiler safety check improvements

Focus on Cpp2's safety-by-default philosophy and Stage1 safety verification.

Response format: {{
    "analysis": "safety-focused analysis",
    "confidence": 0.0-1.0,
    "suggested_actions": ["safety improvement actions"],
    "code_transformations": [{{"operation": "safety_fix", "target": "unsafe_location", "replacement": "safe_code"}}],
    "reasoning": "safety verification reasoning",
    "follow_up_domains": ["security_analysis", "type_system"]
}}""",
            input_variables=["error_messages", "variable_context", "control_flow_context", "safety_analysis"],
            output_schema={"type": "object", "properties": {"analysis": {"type": "string"}}},
            confidence_calibration="High confidence for clear safety violations, medium for complex flow analysis"
        )

        # Add more expert templates for other domains...

        return templates

    def _initialize_transformation_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Initialize code transformation patterns for different operations"""

        return {
            "initialization_fix": {
                "pattern": r"(\w+):\s*(\w+);",
                "replacement": r"\1: \2 = {};",
                "description": "Add default initialization to variable declaration"
            },
            "template_struct_fix": {
                "pattern": r"template\s*<([^>]+)>\s*(\w+)\s*:",
                "replacement": r"template<\1> struct \2:",
                "description": "Fix template declaration to explicitly use struct"
            },
            "namespace_isolation": {
                "pattern": r"namespace\s+(\w+)\s*\{([^}]+)\}",
                "replacement": r"namespace \1 {\n    // Isolated namespace content\n\2\n}",
                "description": "Add namespace isolation markers"
            },
            "safety_check_insertion": {
                "pattern": r"(\w+)\s*=\s*([^;]+);",
                "replacement": r"\1 = \2;\nassert(\1 != nullptr); // Safety check",
                "description": "Insert safety checks for pointer assignments"
            }
        }

    def _initialize_domain_routing(self) -> Dict[str, List[ExpertDomain]]:
        """Initialize routing from error patterns to expert domains"""

        return {
            "template": [ExpertDomain.TEMPLATE_SYSTEM, ExpertDomain.TYPE_SYSTEM],
            "namespace": [ExpertDomain.NAMESPACE_ISOLATION, ExpertDomain.CPP2_PARSER],
            "initialization": [ExpertDomain.INITIALIZATION_SAFETY, ExpertDomain.SECURITY_ANALYSIS],
            "parse": [ExpertDomain.CPP2_PARSER, ExpertDomain.CODE_GENERATION],
            "syntax": [ExpertDomain.CPP2_PARSER, ExpertDomain.TEMPLATE_SYSTEM],
            "type": [ExpertDomain.TYPE_SYSTEM, ExpertDomain.TEMPLATE_SYSTEM],
            "performance": [ExpertDomain.PERFORMANCE_OPTIMIZATION, ExpertDomain.CODE_GENERATION],
            "regression": [ExpertDomain.REGRESSION_ANALYSIS]
        }

    def route_to_expert_domains(self, problem_context: ExpertPromptContext) -> List[ExpertDomain]:
        """Route problem to appropriate expert domains based on error patterns"""

        domains = set()

        # Analyze error messages for domain keywords
        error_text = " ".join(problem_context.error_messages).lower()

        for keyword, expert_domains in self.domain_routing.items():
            if keyword in error_text:
                domains.update(expert_domains)

        # If no specific domain found, use general analysis
        if not domains:
            domains.add(ExpertDomain.CPP2_PARSER)
            domains.add(ExpertDomain.REGRESSION_ANALYSIS)

        return list(domains)

    async def consult_expert(self, context: ExpertPromptContext, domain: ExpertDomain) -> ExpertResponse:
        """Consult a specific domain expert with the given context"""

        if not LANGCHAIN_AVAILABLE or not self.llm:
            return self._fallback_expert_response(context, domain)

        # Get domain-specific template
        template = self.expert_templates.get(domain)
        if not template:
            return self._fallback_expert_response(context, domain)

        try:
            # Prepare input variables
            inputs = self._prepare_expert_inputs(context, template)

            # Create prompt
            prompt = PromptTemplate(
                template=template.template,
                input_variables=template.input_variables
            )

            # Create chain with JSON output parser
            parser = JsonOutputParser()
            chain = prompt | self.llm | parser

            # Invoke expert consultation
            raw_response = await chain.ainvoke(inputs)

            # Parse and validate response
            return self._parse_expert_response(raw_response, domain)

        except Exception as e:
            print(f"Expert consultation failed for {domain}: {e}")
            return self._fallback_expert_response(context, domain)

    def _prepare_expert_inputs(self, context: ExpertPromptContext, template: ExpertPromptTemplate) -> Dict[str, str]:
        """Prepare input variables for expert template"""

        inputs = {}

        # Standard inputs
        inputs["error_messages"] = "\n".join(context.error_messages)
        inputs["code_context"] = context.code_context

        # Domain-specific inputs
        if "token_data" in template.input_variables:
            inputs["token_data"] = json.dumps(context.trace_data.get("tokens", []), indent=2)

        if "ast_data" in template.input_variables:
            inputs["ast_data"] = json.dumps(context.trace_data.get("ast_nodes", {}), indent=2)

        if "instantiation_context" in template.input_variables:
            inputs["instantiation_context"] = context.trace_data.get("template_context", "")

        if "metafunction_data" in template.input_variables:
            inputs["metafunction_data"] = json.dumps(context.trace_data.get("metafunctions", []), indent=2)

        if "variable_context" in template.input_variables:
            inputs["variable_context"] = context.trace_data.get("variables", "")

        if "control_flow_context" in template.input_variables:
            inputs["control_flow_context"] = context.trace_data.get("control_flow", "")

        if "safety_analysis" in template.input_variables:
            inputs["safety_analysis"] = context.trace_data.get("safety_info", "")

        return inputs

    def _parse_expert_response(self, raw_response: Dict[str, Any], domain: ExpertDomain) -> ExpertResponse:
        """Parse and validate expert response"""

        return ExpertResponse(
            domain=domain,
            analysis=raw_response.get("analysis", ""),
            confidence=float(raw_response.get("confidence", 0.5)),
            suggested_actions=raw_response.get("suggested_actions", []),
            code_transformations=raw_response.get("code_transformations", []),
            reasoning=raw_response.get("reasoning", ""),
            follow_up_domains=[
                ExpertDomain(d) for d in raw_response.get("follow_up_domains", [])
                if d in [e.value for e in ExpertDomain]
            ]
        )

    def _fallback_expert_response(self, context: ExpertPromptContext, domain: ExpertDomain) -> ExpertResponse:
        """Generate fallback response when LLM is unavailable"""

        # Pattern-based analysis for common issues
        error_text = " ".join(context.error_messages).lower()

        if domain == ExpertDomain.INITIALIZATION_SAFETY and "initialization" in error_text:
            return ExpertResponse(
                domain=domain,
                analysis="Variable used before initialization detected",
                confidence=0.8,
                suggested_actions=["Add default initialization", "Reorder variable declarations"],
                code_transformations=[{
                    "operation": "replace",
                    "target": "variable_declaration",
                    "replacement": "var x: int = {};"
                }],
                reasoning="Pattern-based analysis of initialization safety error",
                follow_up_domains=[]
            )

        elif domain == ExpertDomain.TEMPLATE_SYSTEM and "template" in error_text:
            return ExpertResponse(
                domain=domain,
                analysis="Template parsing issue detected",
                confidence=0.7,
                suggested_actions=["Check template syntax", "Verify struct/class usage"],
                code_transformations=[{
                    "operation": "replace",
                    "target": "template_declaration",
                    "replacement": "template<typename T> struct"
                }],
                reasoning="Pattern-based analysis of template error",
                follow_up_domains=[ExpertDomain.CPP2_PARSER]
            )

        # Generic fallback
        return ExpertResponse(
            domain=domain,
            analysis=f"Domain expert ({domain}) analysis not available",
            confidence=0.3,
            suggested_actions=["Manual investigation required"],
            code_transformations=[],
            reasoning="Fallback response - expert system unavailable",
            follow_up_domains=[]
        )

    async def multi_expert_consultation(self, context: ExpertPromptContext) -> Dict[ExpertDomain, ExpertResponse]:
        """Consult multiple experts and build comprehensive analysis"""

        # Route to appropriate expert domains
        domains = self.route_to_expert_domains(context)

        print(f"🎯 Consulting {len(domains)} expert domains: {[d.value for d in domains]}")

        # Consult each expert domain
        expert_responses = {}
        for domain in domains:
            response = await self.consult_expert(context, domain)
            expert_responses[domain] = response

            print(f"   {domain.value}: {response.confidence:.2f} confidence")

        return expert_responses

    def apply_code_transformations(self, transformations: List[Dict[str, str]],
                                  source_code: str) -> Tuple[str, List[str]]:
        """Apply code transformations to source code"""

        modified_code = source_code
        applied_changes = []

        for transformation in transformations:
            operation = transformation.get("operation", "")
            target = transformation.get("target", "")
            replacement = transformation.get("replacement", "")

            if operation == "replace" and target in self.transformation_patterns:
                pattern_info = self.transformation_patterns[target]
                pattern = pattern_info["pattern"]
                repl = pattern_info["replacement"]

                if re.search(pattern, modified_code):
                    modified_code = re.sub(pattern, repl, modified_code)
                    applied_changes.append(f"Applied {target}: {pattern_info['description']}")

            elif operation == "insert":
                # Insert code at specific location
                lines = modified_code.split('\n')
                try:
                    line_num = int(target.split(':')[-1]) if ':' in target else len(lines)
                    lines.insert(line_num, replacement)
                    modified_code = '\n'.join(lines)
                    applied_changes.append(f"Inserted code at line {line_num}")
                except (ValueError, IndexError):
                    applied_changes.append(f"Failed to insert at {target}")

        return modified_code, applied_changes

# Example usage and integration test
async def test_expert_prompting_system():
    """Test the expert prompting system with mock problem context"""

    system = AdvancedExpertPromptingSystem()

    # Mock problem context
    context = ExpertPromptContext(
        domain=ExpertDomain.INITIALIZATION_SAFETY,
        problem_description="Variable used before initialization",
        code_context="var x: int; if (condition) x = 5; return x;",
        error_messages=["Error: variable 'x' used before it was initialized"],
        trace_data={
            "tokens": [{"type": "VAR", "value": "x"}, {"type": "TYPE", "value": "int"}],
            "ast_nodes": {"VarDecl": {"name": "x", "type": "int", "initialized": False}},
            "safety_info": "Uninitialized variable detected"
        },
        historical_patterns=["init_safety_pattern_1", "init_safety_pattern_2"]
    )

    # Multi-expert consultation
    responses = await system.multi_expert_consultation(context)

    # Display results
    for domain, response in responses.items():
        print(f"\n{domain.value}:")
        print(f"  Analysis: {response.analysis}")
        print(f"  Confidence: {response.confidence}")
        print(f"  Actions: {response.suggested_actions}")

        # Test code transformations
        if response.code_transformations:
            modified_code, changes = system.apply_code_transformations(
                response.code_transformations, context.code_context
            )
            print(f"  Transformations: {changes}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_expert_prompting_system())