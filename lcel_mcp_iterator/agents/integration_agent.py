"""IntegrationAgent for mixed Cpp1/Cpp2 mode handling in Cpp2 debugging."""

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

class IntegrationIssue(BaseModel):
    """Structured output for integration issues."""
    issue_type: str = Field(description="Type of integration issue (e.g., 'mode_boundary', 'passthrough_failure')")
    description: str = Field(description="Detailed description of the integration problem")
    boundary_type: str = Field(description="Type of boundary affected (e.g., 'cpp1_cpp2', 'include_directive')")
    affected_code: str = Field(description="Code affected by the issue")
    expected_behavior: str = Field(description="Expected integration behavior")
    actual_behavior: str = Field(description="Actual behavior observed")
    suggested_fix: str = Field(description="Suggested fix for integration issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class IntegrationIssueList(BaseModel):
    """Wrapper for list of integration issues."""
    issues: List[IntegrationIssue]

class IntegrationAgent:
    """LCEL agent for analyzing mixed Cpp1/Cpp2 mode integration."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=IntegrationIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Integration Expert. Analyze mixed Cpp1/Cpp2 mode handling.

Context: Cpp2 supports side-by-side Cpp1/Cpp2 without nesting. Common issues: mode boundaries, passthrough failures, include handling.

Trace Data:
- AST Nodes: {ast_nodes}
- Emissions: {emissions}
- Content: {content}
- Metadata: {metadata}

Analyze integration for:
- Cpp1/Cpp2 mode boundaries
- PassthroughNode usage for unparsed Cpp1
- Include directive handling
- Mixed-mode compilation
- Runtime shim integration
- Linkage compatibility

Output a list of IntegrationIssue objects with issue_type, description, boundary_type, affected_code, expected_behavior, actual_behavior, suggested_fix, and confidence.

Issues: {format_instructions}""",
            input_variables=["ast_nodes", "emissions", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        self.chain = (
            {"ast_nodes": RunnablePassthrough(), "emissions": RunnablePassthrough(), "content": RunnablePassthrough(), "metadata": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def analyze_integration(self, trace: TraceUnit) -> List[IntegrationIssue]:
        """Analyze integration issues from trace."""
        if not trace.ast_nodes:
            return []

        inputs = {
            "ast_nodes": trace.ast_nodes,
            "emissions": trace.emissions or [],
            "content": trace.content or "",
            "metadata": trace.metadata
        }

        try:
            result = await self.chain.ainvoke(inputs)
            return result.issues if hasattr(result, 'issues') else result
        except Exception as e:
            return []

    def get_analysis_prompt(self) -> str:
        """Get the analysis prompt template."""
        return self.chain.prompt.template