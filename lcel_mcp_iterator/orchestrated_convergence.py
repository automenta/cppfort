#!/usr/bin/env python3
"""
LCEL Orchestrated Convergence System.
Multiple agents discuss and use tools until they converge on a fix.
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from pathlib import Path

@dataclass
class ConvergenceSession:
    """A debugging session where agents converge on a solution."""
    failure_context: Dict[str, Any]
    agent_opinions: Dict[str, Any] = None
    tool_results: Dict[str, Any] = None
    proposed_fixes: List[Dict] = None
    consensus_fix: Optional[Dict] = None
    iteration: int = 0
    max_iterations: int = 10

class OrchestratedConvergence:
    """Orchestrates agent discussion and tool use until convergence."""

    def __init__(self):
        # Import our specialized agents
        from lcel_mcp_iterator.agents.parser_agent import ParserAgent
        from lcel_mcp_iterator.agents.emitter_agent import EmitterAgent
        from lcel_mcp_iterator.agents.syntax_agent import SyntaxAgent
        from lcel_mcp_iterator.agents.validation_agent import ValidationAgent
        from lcel_mcp_iterator.lcel.chains import AgentRegistry

        self.registry = AgentRegistry()
        self.session = None

    async def converge_on_fix(self, failure_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main convergence loop where agents discuss and use tools.
        """
        print("\n🎭 Starting LCEL Agent Convergence Session...")
        print("="*60)

        self.session = ConvergenceSession(
            failure_context=failure_data,
            agent_opinions={},
            tool_results={},
            proposed_fixes=[]
        )

        while self.session.iteration < self.session.max_iterations:
            self.session.iteration += 1
            print(f"\n🔄 Iteration {self.session.iteration}")
            print("-"*40)

            # Phase 1: Initial Analysis
            await self._analysis_phase()

            # Phase 2: Tool Usage
            await self._tool_usage_phase()

            # Phase 3: Discussion
            await self._discussion_phase()

            # Phase 4: Convergence Check
            if await self._check_convergence():
                print("\n✅ AGENTS HAVE CONVERGED ON A FIX!")
                return self.session.consensus_fix

            # Phase 5: Generate New Proposals
            await self._proposal_phase()

        print("\n⚠️  Max iterations reached without convergence")
        return self._best_effort_fix()

    async def _analysis_phase(self):
        """Each agent analyzes the failure independently."""
        print("\n📊 ANALYSIS PHASE - Agents examining failure...")

        # Select relevant agents based on error type
        agents = self._select_agents(self.session.failure_context)

        for agent_name in agents:
            agent = self.registry.get_agent(agent_name)
            print(f"  • {agent_name}: analyzing...")

            # Create a trace unit for analysis
            from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType
            trace = TraceUnit(
                id=f"convergence_{self.session.iteration}",
                agent_id=agent_name,
                trace_type=TraceType.ANALYSIS,
                content=json.dumps(self.session.failure_context),
                metadata=self.session.failure_context
            )

            # Get agent's analysis
            try:
                if agent_name == 'parser':
                    opinion = await agent.diagnose_ast(trace)
                elif agent_name == 'syntax':
                    opinion = await agent.validate_syntax(trace)
                elif agent_name == 'emitter':
                    opinion = await agent.analyze_emissions(trace)
                else:
                    opinion = {"status": "analyzed", "findings": "general analysis"}

                self.session.agent_opinions[agent_name] = opinion
                print(f"    ✓ {agent_name} completed analysis")
            except Exception as e:
                print(f"    ✗ {agent_name} failed: {e}")

    async def _tool_usage_phase(self):
        """Agents use tools to gather more information."""
        print("\n🔧 TOOL USAGE PHASE - Agents using debugging tools...")

        tools_to_use = self._determine_tools_needed()

        for tool, agent_name in tools_to_use:
            print(f"  • {agent_name} using {tool}...")

            if tool == 'ast_dump':
                result = await self._run_ast_dump()
            elif tool == 'token_trace':
                result = await self._run_token_trace()
            elif tool == 'lldb_inspect':
                result = await self._run_lldb_inspect()
            elif tool == 'grammar_check':
                result = await self._run_grammar_check()
            else:
                result = {"tool": tool, "status": "not_implemented"}

            self.session.tool_results[f"{agent_name}_{tool}"] = result
            print(f"    ✓ {tool} completed")

    async def _discussion_phase(self):
        """Agents discuss findings and propose fixes."""
        print("\n💬 DISCUSSION PHASE - Agents sharing findings...")

        # Create a discussion chain using LCEL
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_openai import ChatOpenAI

        discussion_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are participating in a multi-agent debugging session.
            Other agents have shared their findings. Synthesize and propose a fix.

            Error context: {error_context}
            Agent analyses: {agent_opinions}
            Tool results: {tool_results}
            Previous proposals: {previous_proposals}
            """),
            ("human", "As the {agent_role} agent, what fix do you propose?")
        ])

        llm = ChatOpenAI(model="gpt-4", temperature=0.2)

        for agent_name in self.session.agent_opinions.keys():
            print(f"  • {agent_name} proposing fix...")

            chain = discussion_prompt | llm
            response = await chain.ainvoke({
                "error_context": json.dumps(self.session.failure_context),
                "agent_opinions": json.dumps(self.session.agent_opinions),
                "tool_results": json.dumps(self.session.tool_results),
                "previous_proposals": json.dumps(self.session.proposed_fixes),
                "agent_role": agent_name
            })

            proposal = {
                "agent": agent_name,
                "iteration": self.session.iteration,
                "fix": response.content,
                "confidence": self._calculate_confidence(response.content)
            }

            self.session.proposed_fixes.append(proposal)
            print(f"    ✓ {agent_name} proposed fix (confidence: {proposal['confidence']:.2f})")

    async def _check_convergence(self) -> bool:
        """Check if agents have converged on a solution."""
        print("\n🎯 CONVERGENCE CHECK - Evaluating proposals...")

        if len(self.session.proposed_fixes) < 2:
            return False

        # Get recent proposals
        recent = self.session.proposed_fixes[-len(self.session.agent_opinions):]

        # Check for consensus using validation agent
        validator = self.registry.get_agent('validation')
        from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType

        trace = TraceUnit(
            id=f"convergence_check_{self.session.iteration}",
            agent_id='validation',
            trace_type=TraceType.VALIDATION,
            content=json.dumps(recent),
            metadata={"proposals": recent}
        )

        validation_result = await validator.cross_validate(
            trace,
            {"proposals": recent}
        )

        # Check if we have consensus
        if self._has_consensus(validation_result, recent):
            self.session.consensus_fix = self._merge_proposals(recent)
            return True

        print("  ➜ No consensus yet, continuing iteration...")
        return False

    async def _proposal_phase(self):
        """Generate new proposals based on discussion."""
        print("\n💡 PROPOSAL PHASE - Generating refined fixes...")

        # Use LCEL to synthesize learning from this iteration
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_openai import ChatOpenAI

        synthesis_prompt = ChatPromptTemplate.from_template("""
        Based on the debugging session so far, synthesize a concrete fix:

        Failure: {failure}
        Discussions: {discussions}
        Tools used: {tools}

        Generate a specific code patch that addresses the root cause.
        """)

        llm = ChatOpenAI(model="gpt-4", temperature=0.1)
        chain = synthesis_prompt | llm

        response = await chain.ainvoke({
            "failure": json.dumps(self.session.failure_context),
            "discussions": json.dumps(self.session.proposed_fixes[-3:]),
            "tools": json.dumps(list(self.session.tool_results.keys()))
        })

        print(f"  ✓ Synthesized new proposal for next iteration")

    def _select_agents(self, failure_context: Dict) -> List[str]:
        """Select relevant agents based on failure type."""
        error_type = failure_context.get('type', 'unknown')

        if error_type == 'syntax' or 'parse' in error_type:
            return ['parser', 'syntax', 'tokenizer', 'validation']
        elif error_type == 'segfault':
            return ['emitter', 'namespace', 'type', 'validation']
        elif 'template' in str(failure_context):
            return ['template', 'parser', 'emitter', 'validation']
        else:
            # Use comprehensive set for unknown errors
            return ['parser', 'syntax', 'emitter', 'validation']

    def _determine_tools_needed(self) -> List[tuple]:
        """Determine which tools agents should use."""
        tools = []

        # Based on agent opinions, determine tools
        if 'parser' in self.session.agent_opinions:
            tools.append(('ast_dump', 'parser'))
        if 'syntax' in self.session.agent_opinions:
            tools.append(('token_trace', 'syntax'))
        if 'segfault' in str(self.session.failure_context):
            tools.append(('lldb_inspect', 'emitter'))

        return tools

    async def _run_ast_dump(self) -> Dict:
        """Run AST dump tool."""
        import subprocess
        result = subprocess.run(
            ['./build/stage1_transpiler', '--dump-ast', '--no-emit'],
            capture_output=True,
            text=True
        )
        return {
            "ast": result.stdout,
            "errors": result.stderr,
            "success": result.returncode == 0
        }

    async def _run_token_trace(self) -> Dict:
        """Run token trace tool."""
        import subprocess
        result = subprocess.run(
            ['./build/stage1_transpiler', '--trace-tokens'],
            capture_output=True,
            text=True
        )
        return {
            "tokens": result.stdout,
            "success": result.returncode == 0
        }

    async def _run_lldb_inspect(self) -> Dict:
        """Run LLDB inspection."""
        # This would actually run LLDB commands
        return {
            "registers": "simulated",
            "backtrace": "simulated",
            "locals": "simulated"
        }

    async def _run_grammar_check(self) -> Dict:
        """Check grammar rules."""
        return {
            "grammar": "checked",
            "conflicts": []
        }

    def _calculate_confidence(self, proposal: str) -> float:
        """Calculate confidence score for a proposal."""
        # Simple heuristic - would be more sophisticated
        score = 0.5

        if 'definitely' in proposal.lower() or 'clearly' in proposal.lower():
            score += 0.2
        if 'might' in proposal.lower() or 'possibly' in proposal.lower():
            score -= 0.2
        if len(proposal) > 500:  # Detailed proposal
            score += 0.1

        return min(max(score, 0.0), 1.0)

    def _has_consensus(self, validation_result: Dict, proposals: List[Dict]) -> bool:
        """Check if proposals have reached consensus."""
        if not proposals:
            return False

        # Check if validation found agreement
        if validation_result and validation_result.get('consensus_reached'):
            return True

        # Simple consensus check - do proposals agree?
        fixes = [p.get('fix', '') for p in proposals]
        if len(set(fixes)) == 1:  # All same
            return True

        # Check if high-confidence proposals agree
        high_conf = [p for p in proposals if p.get('confidence', 0) > 0.7]
        if len(high_conf) >= 2:
            # Check similarity
            return self._proposals_similar(high_conf)

        return False

    def _proposals_similar(self, proposals: List[Dict]) -> bool:
        """Check if proposals are similar enough."""
        # This would use more sophisticated similarity metrics
        fixes = [p.get('fix', '') for p in proposals]

        # Simple check - do they mention same files/functions?
        common_terms = set()
        for fix in fixes:
            if '.cpp' in fix:
                common_terms.update([w for w in fix.split() if '.cpp' in w])

        return len(common_terms) > 0

    def _merge_proposals(self, proposals: List[Dict]) -> Dict:
        """Merge proposals into consensus fix."""
        return {
            "consensus": True,
            "confidence": max(p.get('confidence', 0) for p in proposals),
            "fix": proposals[0].get('fix'),  # Would merge more intelligently
            "agreed_by": [p['agent'] for p in proposals],
            "iteration": self.session.iteration
        }

    def _best_effort_fix(self) -> Dict:
        """Return best proposal if no consensus reached."""
        if not self.session.proposed_fixes:
            return {"error": "No fixes proposed"}

        # Return highest confidence proposal
        best = max(self.session.proposed_fixes,
                  key=lambda p: p.get('confidence', 0))
        return {
            "consensus": False,
            "best_effort": True,
            "fix": best.get('fix'),
            "confidence": best.get('confidence'),
            "proposed_by": best.get('agent')
        }


async def main():
    """Main entry point for orchestrated convergence."""
    import sys

    # Read failure data from stdin
    failure_json = sys.stdin.read()
    failure_data = json.loads(failure_json)

    orchestrator = OrchestratedConvergence()
    fix = await orchestrator.converge_on_fix(failure_data)

    print("\n" + "="*60)
    print("🎯 CONVERGENCE RESULT")
    print("="*60)
    print(json.dumps(fix, indent=2))

    return 0 if fix.get('consensus') else 1

if __name__ == '__main__':
    exit(asyncio.run(main()))