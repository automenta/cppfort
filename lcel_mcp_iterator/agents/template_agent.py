"""TemplateAgent for template head parsing and macro translation in Cpp2 debugging."""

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

class TemplateIssue(BaseModel):
    """Structured output for template issues."""
    issue_type: str = Field(description="Type of template issue (e.g., 'head_parsing', 'macro_translation')")
    description: str = Field(description="Detailed description of the template problem")
    template_construct: str = Field(description="Template construct affected (e.g., 'template<class T>', '@struct')")
    affected_code: str = Field(description="Code affected by the issue")
    expected_translation: str = Field(description="Expected C++ translation")
    actual_translation: str = Field(description="Actual translation produced")
    suggested_fix: str = Field(description="Suggested fix for template issue")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in analysis")

class TemplateIssueList(BaseModel):
    """Wrapper for list of template issues."""
    issues: List[TemplateIssue]

class TemplateAgent:
    """LCEL agent for analyzing template heads and macro translations."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=TemplateIssueList)

        prompt = PromptTemplate(
            template="""You are a Cpp2 Template Expert. Analyze template heads and macro translations.

Context: Cpp2 supports template syntax and macros (@struct, @union, i32 aliases). Common issues: template parameter parsing, macro translation, header injection.

Trace Data:
- AST Nodes: {ast_nodes}
- Emissions: {emissions}
- Content: {content}
- Metadata: {metadata}

Analyze template/macro handling for:
- Template head parsing (template<class T>)
- Macro translation (@struct -> struct, @union -> union)
- Type aliases (i32 -> std::int32_t)
- Header injection for std types
- Template instantiation
- Macro expansion

Output a list of TemplateIssue objects with issue_type, description, template_construct, affected_code, expected_translation, actual_translation, suggested_fix, and confidence.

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

    async def analyze_templates(self, trace: TraceUnit) -> List[TemplateIssue]:
        """Analyze template issues from trace."""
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