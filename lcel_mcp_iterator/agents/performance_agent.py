"""PerformanceAgent for analyzing performance regressions in Cpp2 debugging."""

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

class PerformanceIssue(BaseModel):
    """Structured output for performance issues."""
    issue_type: str = Field(description="Type of performance issue (e.g., 'compilation_slowdown', 'memory_regression')")
    description: str = Field(description="Detailed description of the performance problem")
    affected_component: str = Field(description="Component affected by performance issue")
    baseline_metric: str = Field(description="Baseline performance metric")
    current_metric: str = Field(description="Current performance metric")
    degradation_factor: float = Field(description="Factor of performance degradation")
    suggested_optimization: str = Field(description="Suggested performance optimization")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class PerformanceIssueList(BaseModel):
    """Wrapper for list of performance issues."""
    issues: List[PerformanceIssue]

class PerformanceAgent:
    """LCEL agent for analyzing performance regressions."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=PerformanceIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Performance Expert. Analyze performance regressions in transpilation.

Context: Stage1 must maintain performance parity with stage0. Common issues: inefficient AST construction, excessive allocations, slow parsing.

Trace Data:
- AST Nodes: {ast_nodes}
- Tokens: {tokens}
- Emissions: {emissions}
- Content: {content}
- Metadata: {metadata}

Analyze performance for:
- Tokenization speed
- AST construction efficiency
- Memory allocation patterns
- Emission generation time
- Template instantiation overhead
- Recursive parsing depth

Output a list of PerformanceIssue objects with issue_type, description, affected_component, baseline_metric, current_metric, degradation_factor, suggested_optimization, and confidence.

Issues: {format_instructions}""",
            input_variables=["ast_nodes", "tokens", "emissions", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        self.chain = (
            {"ast_nodes": RunnablePassthrough(), "tokens": RunnablePassthrough(), "emissions": RunnablePassthrough(), "content": RunnablePassthrough(), "metadata": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def analyze_performance(self, trace: TraceUnit) -> List[PerformanceIssue]:
        """Analyze performance issues from trace."""
        inputs = {
            "ast_nodes": trace.ast_nodes or [],
            "tokens": trace.tokens or [],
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