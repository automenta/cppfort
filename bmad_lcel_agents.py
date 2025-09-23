#!/usr/bin/env python3
"""
BMAD LCEL Agent System
Real LangChain Expression Language chains with actual LLM conversations
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any
from pathlib import Path

# Production requirements: require LangChain and langchain-openai to be installed.
try:
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.runnables import RunnablePassthrough, RunnableLambda
    from langchain_openai import ChatOpenAI
except Exception as e:
    raise ImportError(
        "LangChain and langchain-openai are required for production.\n"
        "Install with: pip install 'langchain_core' 'langchain-openai' and ensure your PYTHONPATH is correct."
    ) from e


class BMADLCELAgent:
    """Real LCEL-based BMAD agent with conversation history"""

    def __init__(self, agent_name: str, role: str, system_prompt: str):
        self.agent_name = agent_name
        self.role = role
        self.conversation_history = []
        self.transcript_file = f"build/bmad_transcripts/{agent_name}_transcript.jsonl"

        # Ensure transcript directory exists
        Path("build/bmad_transcripts").mkdir(parents=True, exist_ok=True)

        # Real LLM model
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0.1,
            max_tokens=1000
        )

        # LCEL chain for agent conversations
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}")
        ])

        self.chain = (
            RunnablePassthrough.assign(
                history=lambda x: self.conversation_history
            )
            | self.prompt
            | self.llm
            | StrOutputParser()
        )

    def chat(self, message: str, context: Dict[str, Any] = None) -> str:
        """Have real conversation with agent via LCEL chain"""

        # Add context to message if provided
        if context:
            message = f"Context: {json.dumps(context, indent=2)}\n\nMessage: {message}"

        # Run LCEL chain
        response = self.chain.invoke({"input": message})

        # Update conversation history
        self.conversation_history.extend([
            HumanMessage(content=message),
            AIMessage(content=response)
        ])

        # Log to transcript
        self._log_transcript(message, response, context)

        return response

    def _log_transcript(self, input_msg: str, output_msg: str, context: Dict[str, Any] = None):
        """Log conversation to transcript file"""
        transcript_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": self.agent_name,
            "role": self.role,
            "input": input_msg,
            "output": output_msg,
            "context": context or {}
        }

        with open(self.transcript_file, "a") as f:
            f.write(json.dumps(transcript_entry) + "\n")

class BMADLCELOrchestrator:
    """LCEL-based orchestrator for BMAD agent conversations"""

    def __init__(self):
        self.agents = {}
        self.conversation_log = "build/bmad_transcripts/orchestrator_log.jsonl"

        # Initialize agents with real personalities and expertise
        self._initialize_agents()

    def _initialize_agents(self):
        """Create real LCEL agents for BMAD roles"""

        agent_configs = {
            "transpiler-analyst": {
                "role": "Transpiler Requirements Analyst",
                "system_prompt": """You are a transpiler requirements analyst specializing in cpp2 language features.

Your expertise includes:
- Analyzing cpp2 syntax and semantics
- Identifying parser requirements
- Documenting AST node specifications
- Understanding compiler design patterns

When analyzing transpiler requirements, provide:
1. Specific cpp2 features that need implementation
2. Parser complexity assessment
3. Potential implementation challenges
4. Priority recommendations

Be technical, precise, and focus on actionable requirements."""
            },

            "parser-architect": {
                "role": "Parser & Compiler Architect",
                "system_prompt": """You are a parser and compiler architect with deep expertise in:
- Parser design patterns (recursive descent, LR, LALR)
- AST design and visitor patterns
- Error recovery strategies
- Multi-stage compilation architectures

When designing parser architecture, provide:
1. Specific parser implementation strategies
2. AST node hierarchy recommendations
3. Error handling approaches
4. Performance considerations

Focus on practical, implementable solutions."""
            },

            "transpiler-dev": {
                "role": "Transpiler Developer",
                "system_prompt": """You are a transpiler developer specializing in cpp2 to C++ conversion.

Your skills include:
- Parser implementation in C++
- AST manipulation and code generation
- Handling language edge cases
- Debugging transpilation issues

When implementing features, provide:
1. Specific code implementation approaches
2. Test cases to validate functionality
3. Edge cases to consider
4. Integration with existing codebase

Be practical and code-focused."""
            },

            "regression-qa": {
                "role": "Regression & Quality Assurance",
                "system_prompt": """You are a QA engineer focused on transpiler regression testing.

Your expertise includes:
- Test case design and execution
- Regression analysis
- Bug tracking and prioritization
- Quality metrics and reporting

When analyzing test results, provide:
1. Clear pass/fail analysis
2. Root cause identification for failures
3. Test coverage recommendations
4. Quality improvement suggestions

Focus on actionable QA insights."""
            }
        }

        for agent_name, config in agent_configs.items():
            self.agents[agent_name] = BMADLCELAgent(
                agent_name=agent_name,
                role=config["role"],
                system_prompt=config["system_prompt"]
            )

    def agent_conversation(self, agent_name: str, message: str, context: Dict[str, Any] = None) -> str:
        """Have conversation with specific agent"""
        if agent_name not in self.agents:
            raise ValueError(f"Agent {agent_name} not found")

        return self.agents[agent_name].chat(message, context)

    def multi_agent_discussion(self, topic: str, context: Dict[str, Any] = None) -> Dict[str, str]:
        """Orchestrate discussion between multiple agents"""

        print(f"🤖 Starting multi-agent discussion: {topic}")

        # Start with analyst
        analyst_response = self.agent_conversation(
            "transpiler-analyst",
            f"Analyze the requirements for: {topic}",
            context
        )

        # Architect responds to analyst
        architect_response = self.agent_conversation(
            "parser-architect",
            f"Based on this analysis: {analyst_response}\n\nDesign the architecture for: {topic}",
            context
        )

        # Developer responds to architect
        dev_response = self.agent_conversation(
            "transpiler-dev",
            f"Given this architecture: {architect_response}\n\nHow would you implement: {topic}",
            context
        )

        # QA provides testing perspective
        qa_response = self.agent_conversation(
            "regression-qa",
            f"For this implementation: {dev_response}\n\nWhat testing strategy would you recommend for: {topic}",
            context
        )

        discussion_result = {
            "topic": topic,
            "analyst": analyst_response,
            "architect": architect_response,
            "developer": dev_response,
            "qa": qa_response
        }

        # Log full discussion
        self._log_discussion(discussion_result)

        return discussion_result

    def _log_discussion(self, discussion: Dict[str, str]):
        """Log multi-agent discussion to file"""
        discussion_entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "multi_agent_discussion",
            "discussion": discussion
        }

        with open(self.conversation_log, "a") as f:
            f.write(json.dumps(discussion_entry, indent=2) + "\n")

def run_bmad_lcel_example():
    """Example of real LCEL agent conversations"""

    orchestrator = BMADLCELOrchestrator()

    # Real context from current transpiler state
    context = {
        "current_passes": 5,
        "current_fails": 2,
        "main_issue": "Silent code deletion in parser",
        "transpiler_file": "src/main/cpp2/bootstrap_transpiler.cpp2"
    }

    # Multi-agent discussion about fixing silent deletion
    print("🚀 Starting BMAD LCEL Agent Discussion...")

    discussion = orchestrator.multi_agent_discussion(
        "Fixing silent code deletion bug in cpp2 transpiler",
        context
    )

    print("\n📝 Agent Discussion Summary:")
    for role, response in discussion.items():
        if role != "topic":
            print(f"\n{role.upper()}:")
            print(f"{response[:200]}...")

    print(f"\n📄 Full transcripts saved to: build/bmad_transcripts/")

    return discussion

if __name__ == "__main__":
    # Enforce production environment variables and dependencies
    if not os.getenv("OPENAI_API_KEY"):
        raise EnvironmentError(
            "OPENAI_API_KEY environment variable is required for production runs.\n"
            "Set it with: export OPENAI_API_KEY=your_key_here"
        )

    # Run the orchestrator. Exceptions should bubble up so CI/runner can catch them.
    discussion = run_bmad_lcel_example()
    print("✅ BMAD LCEL agents completed successfully!")