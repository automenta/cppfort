"""LCEL chains for MCP iterator, with comprehensive agent registry for specialized Cpp2 agents."""

from langchain_core.runnables import RunnablePassthrough
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser
from typing import Dict, Any, List
import sys
from pathlib import Path

# Import agents using absolute imports
from lcel_mcp_iterator.agents.parser_agent import ParserAgent
from lcel_mcp_iterator.agents.emitter_agent import EmitterAgent
from lcel_mcp_iterator.agents.regression_agent import RegressionAgent
from lcel_mcp_iterator.agents.tokenizer_agent import TokenizerAgent
from lcel_mcp_iterator.agents.namespace_agent import NamespaceAgent
from lcel_mcp_iterator.agents.template_agent import TemplateAgent
from lcel_mcp_iterator.agents.statement_agent import StatementAgent
from lcel_mcp_iterator.agents.type_agent import TypeAgent
from lcel_mcp_iterator.agents.syntax_agent import SyntaxAgent
from lcel_mcp_iterator.agents.integration_agent import IntegrationAgent
from lcel_mcp_iterator.agents.performance_agent import PerformanceAgent
from lcel_mcp_iterator.agents.security_agent import SecurityAgent
from lcel_mcp_iterator.agents.validation_agent import ValidationAgent

# Import trace schemas
from lcel_mcp_iterator.trace.schemas import TraceUnit

class AgentRegistry:
    """Comprehensive registry for specialized Cpp2 analysis agents."""
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.llm = ChatOpenAI(model="grok-4-fast", temperature=0.1)
        self._register_agents()

    def _register_agents(self):
        """Register all specialized agents for comprehensive Cpp2 analysis."""
        # Core parsing agents
        self.agents['parser'] = ParserAgent()
        self.agents['emitter'] = EmitterAgent()
        self.agents['regression'] = RegressionAgent()
        self.agents['tokenizer'] = TokenizerAgent()
        self.agents['namespace'] = NamespaceAgent()
        self.agents['template'] = TemplateAgent()
        self.agents['statement'] = StatementAgent()
        self.agents['type'] = TypeAgent()
        self.agents['syntax'] = SyntaxAgent()
        self.agents['integration'] = IntegrationAgent()
        self.agents['performance'] = PerformanceAgent()
        self.agents['security'] = SecurityAgent()
        self.agents['validation'] = ValidationAgent()

    def get_agent(self, agent_name: str) -> Any:
        """Get agent by name."""
        return self.agents.get(agent_name)

    def get_all_agents(self) -> List[str]:
        """Get list of all available agent names."""
        return list(self.agents.keys())

    async def sequence_agents(self, agent_sequence: List[str], trace: TraceUnit) -> Dict[str, Any]:
        """Sequence agents for a trace, collecting outputs with comprehensive analysis."""
        outputs = {}
        for agent_name in agent_sequence:
            agent = self.get_agent(agent_name)
            if agent:
                try:
                    if agent_name == 'parser':
                        outputs[agent_name] = await agent.diagnose_ast(trace)
                    elif agent_name == 'tokenizer':
                        outputs[agent_name] = await agent.analyze_tokens(trace)
                    elif agent_name == 'namespace':
                        outputs[agent_name] = await agent.analyze_namespace(trace)
                    elif agent_name == 'template':
                        outputs[agent_name] = await agent.analyze_templates(trace)
                    elif agent_name == 'statement':
                        outputs[agent_name] = await agent.analyze_statements(trace)
                    elif agent_name == 'type':
                        outputs[agent_name] = await agent.analyze_types(trace)
                    elif agent_name == 'syntax':
                        outputs[agent_name] = await agent.validate_syntax(trace)
                    elif agent_name == 'emitter':
                        outputs[agent_name] = await agent.analyze_emissions(trace)
                    elif agent_name == 'integration':
                        outputs[agent_name] = await agent.analyze_integration(trace)
                    elif agent_name == 'regression':
                        # Assume regression_id from metadata
                        reg_id = trace.metadata.get('regression_id', 'default')
                        outputs[agent_name] = await agent.generate_hypotheses(reg_id, trace)
                    elif agent_name == 'performance':
                        outputs[agent_name] = await agent.analyze_performance(trace)
                    elif agent_name == 'security':
                        outputs[agent_name] = await agent.analyze_security(trace)
                    elif agent_name == 'validation':
                        outputs[agent_name] = await agent.cross_validate(trace, outputs)
                except Exception as e:
                    outputs[f"{agent_name}_error"] = f"Agent failed: {str(e)}"
        return outputs

    def get_optimal_sequence(self, problem_type: str = "general") -> List[str]:
        """Get optimal agent sequence based on problem type."""
        sequences = {
            "parsing": ['tokenizer', 'parser', 'syntax', 'validation'],
            "emission": ['parser', 'emitter', 'template', 'integration', 'validation'],
            "regression": ['regression', 'parser', 'emitter', 'validation'],
            "namespace": ['namespace', 'parser', 'statement', 'validation'],
            "template": ['template', 'type', 'emitter', 'validation'],
            "statement": ['statement', 'parser', 'type', 'validation'],
            "performance": ['performance', 'parser', 'emitter', 'validation'],
            "security": ['security', 'parser', 'emitter', 'validation'],
            "comprehensive": ['tokenizer', 'parser', 'namespace', 'template', 'statement', 'type', 'syntax', 'emitter', 'integration', 'regression', 'performance', 'security', 'validation'],
            "general": ['parser', 'tokenizer', 'emitter', 'regression', 'validation']
        }
        return sequences.get(problem_type, sequences["general"])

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

async def cpp2_debug_chain(trace: TraceUnit, sequence: List[str] = None) -> Dict[str, Any]:
    """Chain for Cpp2 debugging using comprehensive agent sequence."""
    if sequence is None:
        sequence = registry.get_optimal_sequence("comprehensive")
    return await registry.sequence_agents(sequence, trace)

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