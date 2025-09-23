"""SyntaxAgent for general syntax validation and cpp2 extensions in Cpp2 debugging."""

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

class SyntaxIssue(BaseModel):
    """Structured output for syntax issues."""
    issue_type: str = Field(description="Type of syntax issue (e.g., 'extension_misuse', 'grammar_violation')")
    description: str = Field(description="Detailed description of the syntax problem")
    cpp2_construct: str = Field(description="Cpp2 construct affected")
    affected_code: str = Field(description="Code affected by the issue")
    expected_syntax: str = Field(description="Expected Cpp2 syntax")
    actual_syntax: str = Field(description="Actual syntax found")
    suggested_fix: str = Field(description="Suggested fix for syntax issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class SyntaxIssueList(BaseModel):
    """Wrapper for list of syntax issues."""
    issues: List[SyntaxIssue]

class SyntaxAgent:
    """LCEL agent for validating general syntax and cpp2 extensions."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=SyntaxIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Syntax Expert. Validate syntax and Cpp2 extensions.

Context: Cpp2 extends C++ with UFCS, inspect, contracts, interpolation. Common issues: extension misuse, grammar conflicts, syntax validation.

Trace Data:
- Tokens: {tokens}
- Content: {content}
- Metadata: {metadata}

Validate syntax for:
- UFCS method chaining (obj.method(args))
- Inspect pattern matching
- Contract specifications (requires, ensures)
- String interpolation ("Hello {name}$!")
- Mixed Cpp1/Cpp2 mode
- Safety guarantees

Output a list of SyntaxIssue objects with issue_type, description, cpp2_construct, affected_code, expected_syntax, actual_syntax, suggested_fix, and confidence.

Issues: {format_instructions}""",
            input_variables=["tokens", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        self.chain = (
            {"tokens": RunnablePassthrough(), "content": RunnablePassthrough(), "metadata": RunnablePassthrough()}
            | prompt
            | self.llm
            | self.parser
        )

    async def validate_syntax(self, trace: TraceUnit) -> List[SyntaxIssue]:
        """Validate syntax issues from trace."""
        if not trace.tokens:
            return []

        inputs = {
            "tokens": trace.tokens,
            "content": trace.content or "",
            "metadata": trace.metadata
        }

        try:
            result = await self.chain.ainvoke(inputs)
            return result.issues if hasattr(result, 'issues') else result
        except Exception as e:
            return []

    def get_validation_prompt(self) -> str:
        """Get the validation prompt template."""
        return self.chain.prompt.template