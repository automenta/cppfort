"""EmitterAgent for emission mismatch analysis in Cpp2 debugging."""

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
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

class EmissionFix(BaseModel):
    """Structured output for emission fixes."""
    mismatch_type: str = Field(description="Type of emission mismatch (e.g., 'forward_decl_missing', 'template_instantiation_error')")
    description: str = Field(description="Detailed description of the mismatch")
    expected_code: str = Field(description="Expected C++ code")
    actual_emission: str = Field(description="Actual emitted code")
    suggested_diff: str = Field(description="Suggested diff or replacement code")
    affected_stage: str = Field(description="Stage where mismatch occurred (e.g., 'emitter_function')")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in fix")

class EmissionFixList(BaseModel):
    """Wrapper for list of emission fixes."""
    fixes: List[EmissionFix]

class EmitterAgent:
    """LCEL agent for analyzing emission mismatches using Cpp2 traces."""
    def __init__(self, llm_model: str = "grok-4-fast"):
        self.llm = ChatOpenAI(model=llm_model, temperature=0.1)
        self.parser = JsonOutputParser(pydantic_object=EmissionFixList)
        
        prompt = PromptTemplate(
            template="""You are a Cpp2 Emitter Expert. Analyze emission mismatches in Stage1 transpiler output.

Context: Cpp2 emission must match C++ standards with runtime shims, forward declarations, and template lowering. Common issues: missing includes, incorrect struct emission, function signature mismatches.

Trace Data:
- Emissions: {emissions}
- Merkle Hashes: {merkle_hashes}
- AST Nodes: {ast_nodes}
- Content: {content}
- Metadata: {metadata}

Identify mismatches between expected C++ and actual emissions, focusing on:
- Forward declarations and header injection
- Struct/function/namespace emission
- Template heads and macro translation (@struct, @union)
- Runtime shim polyfills

For each mismatch, provide expected_code, actual_emission, suggested_diff, affected_stage.

Output a list of EmissionFix objects.

Issues: {format_instructions}""",
            input_variables=["emissions", "merkle_hashes", "ast_nodes", "content", "metadata"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )
        
        self.chain = (
            {
                "emissions": RunnablePassthrough(),
                "merkle_hashes": RunnablePassthrough(),
                "ast_nodes": RunnablePassthrough(),
                "content": RunnablePassthrough(),
                "metadata": RunnablePassthrough()
            }
            | prompt
            | self.llm
            | self.parser
        )

    async def analyze_emissions(self, trace: TraceUnit) -> List[EmissionFix]:
        """Analyze emission issues from trace."""
        if not trace.emissions:
            return []

        inputs = {
            "emissions": trace.emissions,
            "merkle_hashes": trace.merkle_hashes or [],
            "ast_nodes": trace.ast_nodes or [],
            "content": trace.content or "",
            "metadata": trace.metadata
        }

        try:
            result = await self.chain.ainvoke(inputs)
            return result.fixes if hasattr(result, 'fixes') else result
        except Exception as e:
            return []

    def get_analysis_prompt(self) -> str:
        """Get the analysis prompt template."""
        return self.chain.prompt.template