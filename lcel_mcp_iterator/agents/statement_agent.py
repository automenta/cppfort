"""StatementAgent for statement AST analysis (VarDecl, ForLoop, etc.) in Cpp2 debugging."""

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

class StatementIssue(BaseModel):
    """Structured output for statement issues."""
    issue_type: str = Field(description="Type of statement issue (e.g., 'for_loop_parsing', 'var_decl_init')")
    description: str = Field(description="Detailed description of the statement problem")
    statement_type: str = Field(description="Statement type affected (e.g., 'VarDecl', 'ForLoop')")
    affected_code: str = Field(description="Code affected by the issue")
    expected_ast: str = Field(description="Expected AST structure")
    actual_ast: str = Field(description="Actual AST structure found")
    suggested_fix: str = Field(description="Suggested fix for statement issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class StatementIssueList(BaseModel):
    """Wrapper for list of statement issues."""
    issues: List[StatementIssue]

class StatementAgent:
    """LCEL agent for analyzing statement AST (VarDecl, ForLoop, etc.)."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=StatementIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Statement Expert. Analyze statement AST construction.

Context: Cpp2 statements include VarDecl, ForLoop, RangeFor, ReturnStmt, UnsafeBlock, UFCS. Common issues: initialization parsing, loop condition handling, statement sequencing.

Trace Data:
- AST Nodes: {ast_nodes}
- Tokens: {tokens}
- Content: {content}
- Metadata: {metadata}

Analyze statement parsing for:
- Variable declarations (VarDecl with initialization)
- For loops (ForLoop, RangeFor)
- Return statements (ReturnStmt)
- Unsafe blocks
- UFCS method calls
- Statement sequencing and blocks

Output a list of StatementIssue objects with issue_type, description, statement_type, affected_code, expected_ast, actual_ast, suggested_fix, and confidence.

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

    async def analyze_statements(self, trace: TraceUnit) -> List[StatementIssue]:
        """Analyze statement issues from trace."""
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