"""LCEL chains for MCP iterator, with agent registry for specialized Cpp2 agents."""

from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from typing import Dict, Any, List
from lcel_mcp_iterator.agents.parser_agent import ParserAgent
from lcel_mcp_iterator.agents.emitter_agent import EmitterAgent
from lcel_mcp_iterator.agents.regression_agent import RegressionAgent
from lcel_mcp_iterator.trace.schemas import TraceUnit

class AgentRegistry:
    """Registry for specialized agents."""
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.llm = ChatOpenAI(model="grok-4-fast", temperature=0.1)
        self._register_agents()

    def _register_agents(self):
        """Register all specialized agents."""
        self.agents['parser'] = ParserAgent()
        self.agents['emitter'] = EmitterAgent()
        self.agents['regression'] = RegressionAgent()

    def get_agent(self, agent_name: str) -> Any:
        """Get agent by name."""
        return self.agents.get(agent_name)

    def sequence_agents(self, agent_sequence: List[str], trace: TraceUnit) -> Dict[str, Any]:
        """Sequence agents for a trace, collecting outputs."""
        outputs = {}
        for agent_name in agent_sequence:
            agent = self.get_agent(agent_name)
            if agent:
                if agent_name == 'parser':
                    outputs[agent_name] = agent.diagnose_ast(trace)
                elif agent_name == 'emitter':
                    outputs[agent_name] = agent.analyze_emissions(trace)
                elif agent_name == 'regression':
                    # Assume regression_id from metadata
                    reg_id = trace.metadata.get('regression_id', 'default')
                    outputs[agent_name] = agent.generate_hypotheses(reg_id, trace)
        return outputs

# Basic LCEL chains for general use
def create_build_analysis_chain(llm_model: str = "grok-4-fast"):
    """Create chain for build analysis."""
    prompt = ChatPromptTemplate.from_template(
        "Analyze build output: {build_log}\nProvide strategy: {strategy_prompt}"
    )
    chain = (
        prompt
        | ChatOpenAI(model=llm_model)
        | StrOutputParser()
    )
    return chain

def create_conversation_chain(llm_model: str = "grok-4-fast"):
    """Create conversation chain for LLM turns."""
    prompt = PromptTemplate(
        template="""Previous conversation: {history}
Current trace: {trace_summary}
Respond as {agent_role}: {user_input}""",
        input_variables=["history", "trace_summary", "agent_role", "user_input"]
    )
    chain = (
        {"history": RunnablePassthrough(), "trace_summary": RunnablePassthrough(), "agent_role": RunnablePassthrough(), "user_input": RunnablePassthrough()}
        | prompt
        | ChatOpenAI(model=llm_model)
        | StrOutputParser()
    )
    return chain

# Integration with registry
registry = AgentRegistry()

def cpp2_debug_chain(trace: TraceUnit, sequence: List[str] = ['parser', 'regression', 'emitter']) -> Dict[str, Any]:
    """Chain for Cpp2 debugging using agent sequence."""
    return registry.sequence_agents(sequence, trace)

# Example usage
if __name__ == "__main__":
    # Mock trace for testing
    from lcel_mcp_iterator.trace.collector import TraceCollector
    import asyncio
    
    async def test_integration():
        collector = TraceCollector("test")
        trace = await collector.create_trace_unit(
            "test_agent",
            TraceType.ANALYSIS,
            content="Test cpp2 debug",
            cpp2_tokens=[{"type": "ERROR", "value": "mismatch"}],
            cpp2_ast={"error": "namespace"}
        )
        outputs = cpp2_debug_chain(trace)
        print(outputs)
    
    asyncio.run(test_integration())