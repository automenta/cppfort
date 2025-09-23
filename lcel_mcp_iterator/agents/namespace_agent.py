"""NamespaceAgent for namespace isolation and inner parsing analysis in Cpp2 debugging."""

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

class NamespaceIssue(BaseModel):
    """Structured output for namespace issues."""
    issue_type: str = Field(description="Type of namespace issue (e.g., 'brace_mismatch', 'inner_parsing_failure')")
    description: str = Field(description="Detailed description of the namespace problem")
    namespace_name: str = Field(description="Name of affected namespace")
    affected_scope: str = Field(description="Scope level affected (e.g., 'global', 'nested')")
    expected_structure: str = Field(description="Expected namespace structure")
    actual_structure: str = Field(description="Actual namespace structure found")
    suggested_fix: str = Field(description="Suggested fix for namespace issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class NamespaceIssueList(BaseModel):
    """Wrapper for list of namespace issues."""
    issues: List[NamespaceIssue]

class NamespaceAgent:
    """LCEL agent for analyzing namespace isolation and inner parsing."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=NamespaceIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Namespace Expert. Analyze namespace declarations and inner parsing.

Context: Namespaces enable recursive parsing with proper brace matching and scope isolation. Common issues: brace counting, inner declaration parsing, scope resolution.

Trace Data:
- AST Nodes: {ast_nodes}
- Tokens: {tokens}
- Content: {content}
- Metadata: {metadata}

Analyze namespace handling for:
- Brace matching and counting
- Inner declaration parsing
- Scope isolation
- Recursive namespace handling
- Forward declaration placement
- Namespace merging issues

Output a list of NamespaceIssue objects with issue_type, description, namespace_name, affected_scope, expected_structure, actual_structure, suggested_fix, and confidence.

Issues: {format_instructions}""",
            input_variables=["ast_nodes", "tokens", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        self.chain = (
            {"ast_nodes": RunnablePassthrough(), "tokens": RunnablePassthrough(), "content": RunnablePassthrough(), "metadata": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def analyze_namespace(self, trace: TraceUnit) -> List[NamespaceIssue]:
        """Analyze namespace issues from trace."""
        if not trace.ast_nodes:
            return []

        inputs = {
            "ast_nodes": trace.ast_nodes,
            "tokens": trace.tokens or [],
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