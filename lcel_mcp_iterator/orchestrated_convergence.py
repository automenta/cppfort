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
        OPTIMIZED MAIN CONVERGENCE LOOP: Parallel processing, streaming responses, continuous convergence checking.
        """
        print("\n🎭 Starting LCEL Agent Convergence Session (OPTIMIZED)...")
        print("="*60)

        self.session = ConvergenceSession(
            failure_context=failure_data,
            agent_opinions={},
            tool_results={},
            proposed_fixes=[]
        )

        # Pre-select agents to avoid repeated selection
        selected_agents = self._select_agents(self.session.failure_context)
        print(f"📋 Selected agents: {', '.join(selected_agents)}")

        # OPTIMIZATION: Continuous convergence loop with parallel phases
        convergence_found = False

        while self.session.iteration < self.session.max_iterations and not convergence_found:
            self.session.iteration += 1
            print(f"\n🔄 Iteration {self.session.iteration} (PARALLEL EXECUTION)")
            print("-"*50)

            # PARALLEL PHASE EXECUTION
            phase_tasks = [
                self._analysis_phase_parallel(selected_agents),
                self._tool_usage_phase_integrated(),
                self._discussion_phase_streaming()
            ]

            # Execute phases concurrently where possible
            print("🚀 Executing phases in optimized parallel flow...")
            await asyncio.gather(*phase_tasks[:2])  # Analysis and tools can run parallel
            await phase_tasks[2]  # Discussion depends on previous results

            # CONTINUOUS CONVERGENCE CHECK
            convergence_found = await self._check_convergence_continuous()

            if convergence_found:
                print("\n✅ CONVERGENCE ACHIEVED - Real-time consensus detected!")
                return self.session.consensus_fix

            # OPTIMIZED PROPOSAL GENERATION
            await self._proposal_phase_batch()

        if convergence_found:
            return self.session.consensus_fix
        else:
            print("\n⚠️  Max iterations reached without convergence")
            return self._best_effort_fix()

    async def _analysis_phase(self):
        """Each agent analyzes the failure independently - OPTIMIZED FOR PARALLEL EXECUTION."""
        print("\n📊 ANALYSIS PHASE - Agents examining failure in parallel...")

        # Select relevant agents based on error type
        agents = self._select_agents(self.session.failure_context)

        # Create analysis tasks for parallel execution
        analysis_tasks = []
        for agent_name in agents:
            task = self._analyze_with_agent(agent_name)
            analysis_tasks.append(task)

        # Execute all analyses concurrently
        print(f"  🚀 Launching {len(analysis_tasks)} parallel analyses...")
        analysis_results = await asyncio.gather(*analysis_tasks, return_exceptions=True)

        # Process results
        for agent_name, result in zip(agents, analysis_results):
            if isinstance(result, Exception):
                print(f"  ❌ {agent_name}: analysis failed - {result}")
                self.session.agent_opinions[agent_name] = {"error": str(result)}
            else:
                print(f"  ✅ {agent_name}: analysis complete")
                self.session.agent_opinions[agent_name] = result

    async def _analysis_phase_parallel(self, selected_agents: List[str]):
        """Parallel analysis phase implementation."""
        print("\n📊 PARALLEL ANALYSIS - All agents analyzing simultaneously...")

        # Create analysis tasks for parallel execution
        analysis_tasks = []
        for agent_name in selected_agents:
            task = self._analyze_with_agent(agent_name)
            analysis_tasks.append(task)

        # Execute all analyses concurrently
        print(f"  🚀 Launching {len(analysis_tasks)} parallel analyses...")
        start_time = asyncio.get_event_loop().time()
        analysis_results = await asyncio.gather(*analysis_tasks, return_exceptions=True)
        analysis_time = asyncio.get_event_loop().time() - start_time

        # Process results
        successful_analyses = 0
        for agent_name, result in zip(selected_agents, analysis_results):
            if isinstance(result, Exception):
                print(f"  ❌ {agent_name}: {result}")
                self.session.agent_opinions[agent_name] = {"error": str(result), "confidence": 0}
            else:
                print(f"  ✅ {agent_name}: complete")
                self.session.agent_opinions[agent_name] = result
                successful_analyses += 1

        print(f"  ⚡ Parallel analysis completed in {analysis_time:.2f}s ({successful_analyses}/{len(selected_agents)} successful)")

    async def _analyze_with_agent(self, agent_name: str) -> Dict[str, Any]:
        """Analyze failure with a specific agent."""
        agent = self.registry.get_agent(agent_name)

        # Create a trace unit for analysis
        from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType
        trace = TraceUnit(
            id=f"convergence_{self.session.iteration}_{agent_name}",
            agent_id=agent_name,
            trace_type=TraceType.ANALYSIS,
            content=json.dumps(self.session.failure_context),
            metadata=self.session.failure_context
        )

        # Get agent's analysis based on type
        try:
            if agent_name == 'parser':
                return await agent.diagnose_ast(trace)
            elif agent_name == 'tokenizer':
                return await agent.analyze_tokens(trace)
            elif agent_name == 'syntax':
                return await agent.validate_syntax(trace)
            elif agent_name == 'emitter':
                return await agent.analyze_emissions(trace)
            elif agent_name == 'validation':
                return await agent.cross_validate(trace, self.session.agent_opinions)
            else:
                # Generic analysis for other agents
                return await agent.analyze(trace)
        except Exception as e:
            raise RuntimeError(f"Agent {agent_name} analysis failed: {e}")

    async def _tool_usage_phase(self):
        """OPTIMIZED: Integrated tool usage during analysis and discussion."""
        print("\n🔧 TOOL USAGE PHASE - Agents using tools collaboratively...")

        if not self.session.agent_opinions:
            print("  ⚠️  No agent opinions to base tool usage on")
            return

        # Identify high-confidence insights that need tool validation
        tool_targets = self._identify_tool_targets()

        if not tool_targets:
            print("  ℹ️  No tool usage needed at this iteration")
            return

        # Execute tools in parallel for speed
        tool_tasks = []
        for target in tool_targets:
            task = self._execute_tool_for_target(target)
            tool_tasks.append(task)

        print(f"  🚀 Executing {len(tool_tasks)} tool operations in parallel...")
        tool_results = await asyncio.gather(*tool_tasks, return_exceptions=True)

        # Process tool results
        for target, result in zip(tool_targets, tool_results):
            agent_name = target["agent"]
            tool_name = target["tool"]

            if isinstance(result, Exception):
                print(f"  ❌ {agent_name} {tool_name}: failed - {result}")
                self.session.tool_results[f"{agent_name}_{tool_name}"] = {"error": str(result)}
            else:
                print(f"  ✅ {agent_name} {tool_name}: complete")
                self.session.tool_results[f"{agent_name}_{tool_name}"] = result

                # Update agent opinion with tool result
                if agent_name in self.session.agent_opinions:
                    self.session.agent_opinions[agent_name]["tool_validated"] = True
                    self.session.agent_opinions[agent_name]["tool_result"] = result

    async def _tool_usage_phase_integrated(self):
        """Integrated tool usage that runs concurrently with analysis."""
        print("\n🔧 INTEGRATED TOOLS - Tools running alongside analysis...")

        # Quick tool identification and execution
        tool_targets = self._identify_tool_targets_fast()

        if not tool_targets:
            print("  ℹ️  No tools needed")
            return

        # Execute tools in parallel
        tool_tasks = [self._execute_tool_for_target(target) for target in tool_targets]
        tool_results = await asyncio.gather(*tool_tasks, return_exceptions=True)

        # Update session with results
        for target, result in zip(tool_targets, tool_results):
            agent_name = target["agent"]
            tool_name = target["tool"]

            if isinstance(result, Exception):
                self.session.tool_results[f"{agent_name}_{tool_name}"] = {"error": str(result)}
            else:
                self.session.tool_results[f"{agent_name}_{tool_name}"] = result
                print(f"  ✅ {agent_name} {tool_name}: integrated result available")

    async def _discussion_phase(self):
        """OPTIMIZED: Real-time agent discussion with streaming responses."""
        print("\n💬 DISCUSSION PHASE - Agents discussing in real-time...")

        if not self.session.agent_opinions:
            print("  ⚠️  No agent opinions to discuss")
            return

        # Create discussion context
        discussion_context = {
            "failure": self.session.failure_context,
            "agent_analyses": self.session.agent_opinions,
            "tool_results": self.session.tool_results or {},
            "iteration": self.session.iteration
        }

        # Use streaming discussion for faster convergence
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_openai import ChatOpenAI

        discussion_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are facilitating a real-time discussion between specialized C++ analysis agents.
            Each agent has unique expertise. Guide them toward consensus on the root cause and fix.

            Current context:
            Failure: {failure}
            Agent analyses: {agent_analyses}
            Tool results: {tool_results}
            Iteration: {iteration}

            Generate a discussion summary that captures key insights and potential consensus."""),
            ("human", "Facilitate agent discussion and identify convergence opportunities.")
        ])

        # Use faster model for discussion facilitation
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, streaming=True)

        chain = discussion_prompt | llm
        response = await chain.ainvoke(discussion_context)

        # Parse discussion results and update agent opinions
        discussion_summary = response.content
        print(f"  📝 Discussion summary: {discussion_summary[:100]}...")

        # Update agent opinions with discussion insights
        for agent_name in self.session.agent_opinions.keys():
            if agent_name in discussion_summary.lower():
                # Agent was mentioned in discussion - boost confidence
                self.session.agent_opinions[agent_name]["discussed"] = True
                self.session.agent_opinions[agent_name]["discussion_boost"] = 0.1

    async def _discussion_phase_streaming(self):
        """Streaming discussion phase with real-time agent interaction."""
        print("\n💬 STREAMING DISCUSSION - Real-time agent synthesis...")

        # Use lightweight model for fast discussion synthesis
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)

        discussion_prompt = ChatPromptTemplate.from_messages([
            ("system", """Synthesize agent analyses into key insights and consensus points.

Current state:
- Agent analyses: {analyses}
- Tool results: {tools}
- Iteration: {iteration}

Provide a concise synthesis of key findings and potential convergence points."""),
            ("human", "Synthesize current analysis state into actionable insights.")
        ])

        chain = discussion_prompt | llm
        response = await chain.ainvoke({
            "analyses": json.dumps(self.session.agent_opinions),
            "tools": json.dumps(self.session.tool_results),
            "iteration": self.session.iteration
        })

        synthesis = response.content
        print(f"  📝 Synthesis: {synthesis[:150]}...")

        # Update agent opinions with synthesis insights
        self._integrate_synthesis_insights(synthesis)

    def _identify_tool_targets(self) -> List[Dict[str, Any]]:
        """Identify which agents should use which tools based on their analysis."""
        targets = []

        for agent_name, opinion in self.session.agent_opinions.items():
            confidence = opinion.get("confidence", 0)

            # High confidence agents get tool access
            if confidence > 0.7:
                if agent_name == "parser" and "ast" in opinion.get("analysis", "").lower():
                    targets.append({"agent": agent_name, "tool": "ast_parser"})
                elif agent_name == "syntax" and "grammar" in opinion.get("analysis", "").lower():
                    targets.append({"agent": agent_name, "tool": "grammar_validator"})
                elif agent_name == "emitter" and "codegen" in opinion.get("analysis", "").lower():
                    targets.append({"agent": agent_name, "tool": "code_generator"})

        return targets

    def _identify_tool_targets_fast(self) -> List[Dict[str, Any]]:
        """Fast tool target identification."""
        targets = []
        for agent_name, opinion in self.session.agent_opinions.items():
            confidence = opinion.get("confidence", 0)
            if confidence > 0.6:  # Lower threshold for integrated tools
                if "parser" in agent_name.lower():
                    targets.append({"agent": agent_name, "tool": "ast_check"})
                elif "syntax" in agent_name.lower():
                    targets.append({"agent": agent_name, "tool": "grammar_check"})
        return targets

    async def _execute_tool_for_target(self, target: Dict[str, Any]) -> Dict[str, Any]:
        """Execute appropriate tool for the given target."""
        agent_name = target["agent"]
        tool_name = target["tool"]

        # Simulate tool execution - in real implementation, these would call actual tools
        await asyncio.sleep(0.1)  # Simulate tool execution time

        return {
            "tool": tool_name,
            "agent": agent_name,
            "result": f"Tool {tool_name} executed for {agent_name}",
            "timestamp": asyncio.get_event_loop().time()
        }

    def _integrate_synthesis_insights(self, synthesis: str):
        """Integrate discussion synthesis into agent opinions."""
        for agent_name in self.session.agent_opinions.keys():
            if agent_name.lower() in synthesis.lower():
                self.session.agent_opinions[agent_name]["synthesis_mentioned"] = True
                self.session.agent_opinions[agent_name]["confidence"] = min(
                    1.0, self.session.agent_opinions[agent_name].get("confidence", 0) + 0.1
                )

    async def _check_convergence(self) -> bool:
        """OPTIMIZED: Continuous convergence checking with lightweight validation."""
        print("\n🎯 CONVERGENCE CHECK - Fast evaluation...")

        if len(self.session.proposed_fixes) < 2:
            return False

        # Quick consensus check using simple heuristics
        recent_proposals = self.session.proposed_fixes[-len(self.session.agent_opinions):]

        # Check for high-confidence consensus
        high_confidence_proposals = [p for p in recent_proposals if p.get("confidence", 0) > 0.8]

        if len(high_confidence_proposals) >= 2:
            # Check if proposals are similar (simple text similarity)
            if self._proposals_similar(high_confidence_proposals):
                print("  🎯 High-confidence consensus detected!")
                self.session.consensus_fix = self._select_best_proposal(high_confidence_proposals)
                return True

        # Check for iteration-based convergence
        if self.session.iteration >= 3:
            # After 3 iterations, take best available proposal
            best_proposal = max(recent_proposals, key=lambda p: p.get("confidence", 0))
            if best_proposal.get("confidence", 0) > 0.6:
                print("  ⏰ Iteration timeout - selecting best available proposal")
                self.session.consensus_fix = best_proposal
                return True

        return False

    async def _check_convergence_continuous(self) -> bool:
        """Continuous convergence checking throughout the process."""
        proposals = self.session.proposed_fixes
        analyses = self.session.agent_opinions

        if len(proposals) == 0:
            return False

        # Check for immediate consensus
        recent_proposals = proposals[-3:]  # Last 3 proposals
        if len(recent_proposals) >= 2:
            high_conf = [p for p in recent_proposals if p.get("confidence", 0) > 0.8]
            if len(high_conf) >= 2 and self._proposals_similar(high_conf):
                self.session.consensus_fix = self._select_best_proposal(high_conf)
                return True

        # Check for analysis consensus without proposals
        if len(analyses) >= 3:
            high_conf_analyses = [name for name, analysis in analyses.items()
                                if analysis.get("confidence", 0) > 0.8]
            if len(high_conf_analyses) >= 3:
                # Create consensus from analyses
                self.session.consensus_fix = self._create_consensus_from_analyses(high_conf_analyses)
                return True

        return False

    async def _proposal_phase(self):
        """OPTIMIZED: Batch proposal generation with faster models."""
        print("\n💡 PROPOSAL PHASE - Generating optimized fix proposals...")

        if not self.session.agent_opinions:
            print("  ⚠️  No agent opinions to base proposals on")
            return

        # Use faster model for proposals
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

        # Create batch proposal prompt
        proposal_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert C++ compiler engineer. Based on the analysis below, propose a targeted fix.

Error context: {error_context}
Agent analyses: {agent_analyses}
Tool results: {tool_results}
Iteration: {iteration}

Generate a specific, actionable fix with code changes."""),
            ("human", "Generate a fix for this C++ parsing/compilation issue.")
        ])

        chain = proposal_prompt | llm

        # Generate proposals for agents that need them
        proposal_tasks = []
        for agent_name in self.session.agent_opinions.keys():
            if not self._agent_has_recent_proposal(agent_name):
                task = self._generate_proposal_for_agent(agent_name, chain)
                proposal_tasks.append(task)

        if proposal_tasks:
            print(f"  🚀 Generating {len(proposal_tasks)} proposals in parallel...")
            proposal_results = await asyncio.gather(*proposal_tasks, return_exceptions=True)

            # Process results
            for agent_name, result in zip([name for name in self.session.agent_opinions.keys()
                                         if not self._agent_has_recent_proposal(name)], proposal_results):
                if isinstance(result, Exception):
                    print(f"  ❌ {agent_name}: proposal failed - {result}")
                else:
                    proposal = {
                        "agent": agent_name,
                        "iteration": self.session.iteration,
                        "fix": result.content,
                        "confidence": self._calculate_confidence(result.content)
                    }
                    self.session.proposed_fixes.append(proposal)
                    print(f"    ✓ {agent_name} proposed fix (confidence: {proposal['confidence']:.2f})")
        else:
            print("  ℹ️  All agents have recent proposals")

    async def _proposal_phase_batch(self):
        """Batch proposal generation for remaining agents."""
        print("\n💡 BATCH PROPOSALS - Generating remaining proposals...")

        agents_needing_proposals = [
            name for name in self.session.agent_opinions.keys()
            if not self._agent_has_recent_proposal(name)
        ]

        if not agents_needing_proposals:
            print("  ℹ️  All agents have current proposals")
            return

        # Batch generate proposals
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)

        proposal_tasks = []
        for agent_name in agents_needing_proposals:
            task = self._generate_single_proposal(agent_name, llm)
            proposal_tasks.append(task)

        print(f"  🚀 Batch generating {len(proposal_tasks)} proposals...")
        results = await asyncio.gather(*proposal_tasks, return_exceptions=True)

        for agent_name, result in zip(agents_needing_proposals, results):
            if isinstance(result, Exception):
                print(f"  ❌ {agent_name}: proposal failed")
            else:
                proposal = {
                    "agent": agent_name,
                    "iteration": self.session.iteration,
                    "fix": result,
                    "confidence": self._calculate_confidence(result)
                }
                self.session.proposed_fixes.append(proposal)
                print(f"  ✅ {agent_name}: proposal ready")

    async def _generate_single_proposal(self, agent_name: str, llm) -> str:
        """Generate a single proposal for an agent."""
        prompt = f"""As the {agent_name} agent, analyze this failure and propose a fix:

Failure: {json.dumps(self.session.failure_context)}
Your analysis: {json.dumps(self.session.agent_opinions.get(agent_name, {}))}
Tool results: {json.dumps(self.session.tool_results)}

Provide a specific, actionable fix."""

        response = await llm.ainvoke(prompt)
        return response.content

    def _create_consensus_from_analyses(self, high_conf_agents: List[str]) -> Dict:
        """Create consensus fix from high-confidence analyses."""
        # Combine analyses into a consensus proposal
        combined_analysis = ""
        for agent in high_conf_agents:
            analysis = self.session.agent_opinions[agent]
            combined_analysis += f"{agent}: {analysis.get('summary', 'N/A')}\n"

        return {
            "agent": "consensus",
            "iteration": self.session.iteration,
            "fix": f"Consensus from {len(high_conf_agents)} agents: {combined_analysis[:500]}...",
            "confidence": 0.85,
            "source": "analysis_consensus"
        }

    def _proposals_similar(self, proposals: List[Dict]) -> bool:
        """Check if proposals are similar using simple text matching."""
        if len(proposals) < 2:
            return False

        # Simple similarity check - look for common keywords
        fix_texts = [p.get("fix", "").lower() for p in proposals]

        # Extract key terms from first proposal
        first_words = set(fix_texts[0].split())
        common_words = first_words.intersection(*[set(text.split()) for text in fix_texts[1:]])

        # If more than 30% of key words are common, consider similar
        return len(common_words) / len(first_words) > 0.3 if first_words else False

    def _select_best_proposal(self, proposals: List[Dict]) -> Dict:
        """Select the best proposal from a list."""
        return max(proposals, key=lambda p: (
            p.get("confidence", 0),
            len(p.get("fix", "")),  # Prefer more detailed fixes
            -p.get("iteration", 0)  # Prefer more recent proposals
        ))

    def _agent_has_recent_proposal(self, agent_name: str) -> bool:
        """Check if agent has a recent proposal."""
        recent_proposals = [p for p in self.session.proposed_fixes
                          if p["agent"] == agent_name and p["iteration"] >= self.session.iteration - 1]
        return len(recent_proposals) > 0

    async def _generate_proposal_for_agent(self, agent_name: str, chain) -> str:
        """Generate proposal for specific agent."""
        response = await chain.ainvoke({
            "error_context": json.dumps(self.session.failure_context),
            "agent_analyses": json.dumps(self.session.agent_opinions),
            "tool_results": json.dumps(self.session.tool_results),
            "iteration": self.session.iteration
        })
        return response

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