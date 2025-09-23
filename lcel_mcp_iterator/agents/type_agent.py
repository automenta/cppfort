"""TypeAgent for type system and alias handling in Cpp2 debugging."""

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

class TypeIssue(BaseModel):
    """Structured output for type issues."""
    issue_type: str = Field(description="Type of type issue (e.g., 'alias_resolution', 'type_inference')")
    description: str = Field(description="Detailed description of the type problem")
    affected_type: str = Field(description="Type construct affected")
    expected_resolution: str = Field(description="Expected type resolution")
    actual_resolution: str = Field(description="Actual type resolution found")
    header_dependencies: List[str] = Field(description="Required header includes")
    suggested_fix: str = Field(description="Suggested fix for type issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class TypeIssueList(BaseModel):
    """Wrapper for list of type issues."""
    issues: List[TypeIssue]

class TypeAgent:
    """LCEL agent for analyzing type system and alias handling."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=TypeIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Type Expert. Analyze type system and alias handling.

Context: Cpp2 supports type aliases (i32, u32, etc.) and type inference. Common issues: alias resolution, header injection, type compatibility.

Trace Data:
- AST Nodes: {ast_nodes}
- Emissions: {emissions}
- Content: {content}
- Metadata: {metadata}

Analyze type handling for:
- Type alias resolution (i32 -> std::int32_t)
- Header injection for std types
- Type inference in declarations
- Type compatibility checking
- Forward declarations
- Type trait usage

Output a list of TypeIssue objects with issue_type, description, affected_type, expected_resolution, actual_resolution, header_dependencies, suggested_fix, and confidence.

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

    async def analyze_types(self, trace: TraceUnit) -> List[TypeIssue]:
        """Analyze type issues from trace."""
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