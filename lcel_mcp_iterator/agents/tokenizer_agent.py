"""TokenizerAgent for token stream analysis and parity issues in Cpp2 debugging."""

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

class TokenIssue(BaseModel):
    """Structured output for token stream issues."""
    issue_type: str = Field(description="Type of token issue (e.g., 'parity_mismatch', 'token_corruption')")
    description: str = Field(description="Detailed description of the token problem")
    affected_tokens: List[str] = Field(description="Tokens affected by the issue")
    expected_tokens: List[str] = Field(description="Expected token sequence")
    actual_tokens: List[str] = Field(description="Actual token sequence found")
    position: Optional[int] = Field(default=None, description="Position in token stream")
    suggested_fix: str = Field(description="Suggested fix for token stream")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class TokenIssueList(BaseModel):
    """Wrapper for list of token issues."""
    issues: List[TokenIssue]

class TokenizerAgent:
    """LCEL agent for analyzing token streams and parity issues."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=TokenIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Tokenizer Expert. Analyze token streams for parity and corruption issues.

Context: Stage1 must maintain identical token streams to stage0. Common issues: encoding problems, whitespace handling, comment preservation, keyword recognition.

Trace Data:
- Tokens: {tokens}
- Content: {content}
- Metadata: {metadata}

Analyze token stream for:
- Parity with stage0 tokenizer
- Token corruption or loss
- Encoding issues
- Comment and whitespace preservation
- Keyword recognition accuracy
- Special character handling

Output a list of TokenIssue objects with issue_type, description, affected_tokens, expected_tokens, actual_tokens, position, suggested_fix, and confidence.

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

    async def analyze_tokens(self, trace: TraceUnit) -> List[TokenIssue]:
        """Analyze token stream for issues."""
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

    def get_analysis_prompt(self) -> str:
        """Get the analysis prompt template."""
        return self.chain.prompt.template