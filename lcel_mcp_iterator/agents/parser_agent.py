"""ParserAgent for AST diagnosis in Cpp2 debugging."""

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from lcel_mcp_iterator.trace.schemas import TraceUnit

class ParserIssue(BaseModel):
    """Structured output for parser issues."""
    issue_type: str = Field(description="Type of parsing issue (e.g., 'namespace_mismatch', 'var_decl_error')")
    description: str = Field(description="Detailed description of the issue")
    affected_node: str = Field(description="Type of AST node affected")
    line_number: Optional[int] = Field(default=None, description="Line number if available")
    suggested_fix: str = Field(description="Suggested code fix or adjustment")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in diagnosis")

class ParserIssueList(BaseModel):
    """Wrapper for list of parser issues."""
    issues: List[ParserIssue]

class ParserAgent:
    """LCEL agent for diagnosing AST issues using Cpp2 traces."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=ParserIssueList)
        
        prompt = PromptTemplate(
            template="""You are a Cpp2 Parser Expert. Analyze the provided AST nodes and tokens for parsing issues in Stage1 transpiler.

Context: Cpp2 syntax includes namespace declarations, template heads, VarDecl, ForLoop, etc. Common issues: brace matching, type aliases, unsafe blocks.

Trace Data:
- Tokens: {tokens}
- AST Nodes: {ast_nodes}
- Content: {content}
- Metadata: {metadata}

Identify parsing issues, focusing on:
- Namespace isolation and inner parsing
- Template/macro declaration parsing
- Statement AST (VarDecl, ForLoop, RangeFor, UnsafeBlock, UFCS)
- Token stream parity with stage0

Output a list of ParserIssue objects with issue_type, description, affected_node, line_number (if available), suggested_fix, and confidence.

Issues: {format_instructions}""",
            input_variables=["tokens", "ast_nodes", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )
        
        self.chain = (
            {"tokens": RunnablePassthrough(), "ast_nodes": RunnablePassthrough(), "content": RunnablePassthrough(), "metadata": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def diagnose_ast(self, trace: TraceUnit) -> List[ParserIssue]:
        """Diagnose AST issues from trace."""
        if not trace.ast_nodes or not trace.tokens:
            return []
        
        inputs = {
            "tokens": trace.tokens,
            "ast_nodes": trace.ast_nodes,
            "content": trace.content or "",
            "metadata": trace.metadata
        }
        
        try:
            result = await self.chain.ainvoke(inputs)
            return result.issues if hasattr(result, 'issues') else result
        except Exception as e:
            # Fallback to empty list on error
            return []

    def get_diagnosis_prompt(self) -> str:
        """Get the diagnosis prompt template."""
        return self.chain.prompt.template