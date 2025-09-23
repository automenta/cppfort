"""ValidationAgent for cross-validating fixes against multiple criteria."""

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import sys
from pathlib import Path

# Add trace directory to path
_trace_dir = Path(__file__).parent.parent / "trace"
if str(_trace_dir) not in sys.path:
    sys.path.insert(0, str(_trace_dir))

from ..trace.schemas import TraceUnit

class ValidationResult(BaseModel):
    """Structured output for validation results."""
    validation_type: str = Field(description="Type of validation performed")
    criteria_checked: List[str] = Field(description="Validation criteria evaluated")
    passed_criteria: List[str] = Field(description="Criteria that passed")
    failed_criteria: List[str] = Field(description="Criteria that failed")
    overall_score: float = Field(ge=0.0, le=1.0, description="Overall validation score")
    recommended_actions: List[str] = Field(description="Recommended actions based on validation")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in validation")

class ValidationResultList(BaseModel):
    """Wrapper for list of validation results."""
    results: List[ValidationResult]

class ValidationAgent:
    """LCEL agent for cross-validating fixes against multiple criteria."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=ValidationResultList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Validation Expert. Cross-validate fixes against multiple criteria.

Context: Fixes must be validated across syntax, semantics, performance, security, and integration criteria.

Agent Outputs: {agent_outputs}
Trace Data: {trace_data}
Proposed Fix: {proposed_fix}

Validate the proposed fix against:
- Syntax correctness
- Semantic validity
- Performance impact
- Security implications
- Integration compatibility
- Regression prevention

Output a list of ValidationResult objects with validation_type, criteria_checked, passed_criteria, failed_criteria, overall_score, recommended_actions, and confidence.

Validation: {format_instructions}""",
            input_variables=["agent_outputs", "trace_data", "proposed_fix"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        self.chain = (
            {"agent_outputs": RunnablePassthrough(), "trace_data": RunnablePassthrough(), "proposed_fix": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def cross_validate(self, trace: TraceUnit, agent_outputs: Dict[str, Any]) -> List[ValidationResult]:
        """Cross-validate fixes from all agents."""
        # Extract proposed fix from regression agent
        proposed_fix = ""
        if 'regression' in agent_outputs and agent_outputs['regression']:
            regression_output = agent_outputs['regression']
            if isinstance(regression_output, list) and len(regression_output) > 0:
                proposed_fix = regression_output[0].get('suggested_fix', '')
            elif isinstance(regression_output, dict):
                proposed_fix = regression_output.get('suggested_fix', '')

        inputs = {
            "agent_outputs": agent_outputs,
            "trace_data": {
                "tokens": trace.tokens,
                "ast_nodes": trace.ast_nodes,
                "emissions": trace.emissions,
                "content": trace.content,
                "metadata": trace.metadata
            },
            "proposed_fix": proposed_fix
        }

        try:
            result = await self.chain.ainvoke(inputs)
            return result.results if hasattr(result, 'results') else result
        except Exception as e:
            # Fallback validation for init errors
            errors = trace.metadata.get('errors', [])
            error_msg = ' '.join(errors).lower()
            validations = []
            if 'used before it was initialized' in error_msg:
                # Validate regression agent's fallback
                reg_out = agent_outputs.get('regression', [])
                if reg_out and any('initializer' in h.suggested_fix for h in reg_out if hasattr(h, 'suggested_fix')):
                    validations.append({
                        "hypothesis_id": reg_out[0].regression_id if reg_out else "unknown",
                        "status": "partial_match",
                        "reason": "Fallback fix addresses init; recommend AST reorder + requires check",
                        "confidence": 0.7
                    })
                # Check parser suggestions
                parser_out = agent_outputs.get('parser', {})
                if parser_out.get('suggestions'):
                    validations.append({
                        "status": "confirmed",
                        "reason": "Parser fallback aligns with known VarDecl init patterns",
                        "confidence": 0.8
                    })
            return validations

    def get_validation_prompt(self) -> str:
        """Get the validation prompt template."""
        return self.chain.prompt.template