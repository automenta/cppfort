"""SecurityAgent for security-related issues in generated C++ code."""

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

class SecurityIssue(BaseModel):
    """Structured output for security issues."""
    issue_type: str = Field(description="Type of security issue (e.g., 'unsafe_passthrough', 'bounds_violation')")
    description: str = Field(description="Detailed description of the security problem")
    affected_construct: str = Field(description="Cpp2 construct affected")
    security_impact: str = Field(description="Security impact level (e.g., 'high', 'medium', 'low')")
    vulnerable_code: str = Field(description="Code that introduces vulnerability")
    mitigation_strategy: str = Field(description="Suggested security mitigation")
    compliance_standard: str = Field(description="Relevant security standard")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class SecurityIssueList(BaseModel):
    """Wrapper for list of security issues."""
    issues: List[SecurityIssue]

class SecurityAgent:
    """LCEL agent for analyzing security issues in generated code."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=SecurityIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Security Expert. Analyze security implications of transpiled code.

Context: Cpp2 transpilation must maintain security guarantees. Common issues: unsafe passthrough, bounds violations, type confusion.

Trace Data:
- AST Nodes: {ast_nodes}
- Emissions: {emissions}
- Content: {content}
- Metadata: {metadata}

Analyze security for:
- UnsafeBlock passthrough safety
- Bounds checking preservation
- Type safety guarantees
- Memory safety violations
- Input validation
- Privilege escalation risks

Output a list of SecurityIssue objects with issue_type, description, affected_construct, security_impact, vulnerable_code, mitigation_strategy, compliance_standard, and confidence.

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

    async def analyze_security(self, trace: TraceUnit) -> List[SecurityIssue]:
        """Analyze security issues from trace."""
        inputs = {
            "ast_nodes": trace.ast_nodes or [],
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