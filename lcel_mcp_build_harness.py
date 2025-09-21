#!/usr/bin/env python3
"""
LCEL MCP Build Harness
Orchestrates the MCP build iterator using LangChain Expression Language (LCEL)
"""

import asyncio
import json
import subprocess
import sys
from typing import Dict, Any, List
from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.prompts import PromptTemplate
from langchain.chat_models import ChatOpenAI
from langchain.llms import OpenAI


class MCPBuildOrchestrator:
    """Orchestrates MCP build processes using LCEL"""
    
    def __init__(self):
        # Initialize LLMs for different tasks
        self.planning_llm = ChatOpenAI(temperature=0.3, model="gpt-4")
        self.analysis_llm = ChatOpenAI(temperature=0.1, model="gpt-3.5-turbo")
        self.fix_llm = ChatOpenAI(temperature=0.2, model="gpt-4")
        
        # Build configuration
        self.build_script = "./advanced_build_mcp_iterator.sh"
        self.build_log = "build/mcp_build_harness.log"
        
    def execute_build_process(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the MCP build iterator process"""
        print(f"[MCP BUILD] Starting build process with config: {config}")
        
        # Prepare command
        cmd = [self.build_script]
        if config.get("mode") == "all":
            cmd.append("--all")
        elif config.get("target"):
            cmd.extend(["--target", config["target"]])
        
        try:
            # Execute build process
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            build_result = {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode
            }
            
            print(f"[MCP BUILD] Build process completed with success: {build_result['success']}")
            return build_result
            
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Build process timed out",
                "stdout": "",
                "stderr": "Timeout after 1 hour"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Build process failed with exception: {str(e)}",
                "stdout": "",
                "stderr": str(e)
            }
    
    def analyze_build_output(self, build_result: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze build output to identify issues and successes"""
        print("[MCP ANALYSIS] Analyzing build output")
        
        analysis_prompt = PromptTemplate.from_template("""
        Analyze the following build output and provide a structured analysis:
        
        STDOUT:
        {stdout}
        
        STDERR:
        {stderr}
        
        Return a JSON object with:
        1. overall_status: "success", "partial_success", or "failure"
        2. key_metrics: Build statistics if available
        3. critical_errors: List of critical errors that need attention
        4. warnings: List of warnings to note
        5. recommendations: Suggestions for improvement
        
        Keep the response concise and structured.
        """)
        
        # Use LLM to analyze build output
        analysis_chain = analysis_prompt | self.analysis_llm
        
        try:
            analysis = analysis_chain.invoke({
                "stdout": build_result.get("stdout", ""),
                "stderr": build_result.get("stderr", "")
            })
            
            # Try to parse as JSON, fallback to text if needed
            try:
                parsed_analysis = json.loads(analysis)
            except json.JSONDecodeError:
                parsed_analysis = {
                    "analysis_text": analysis,
                    "overall_status": "success" if build_result.get("success") else "failure"
                }
            
            print(f"[MCP ANALYSIS] Analysis complete: {parsed_analysis.get('overall_status', 'unknown')}")
            return parsed_analysis
            
        except Exception as e:
            return {
                "error": f"Analysis failed: {str(e)}",
                "overall_status": "unknown"
            }
    
    def generate_fix_recommendations(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fix recommendations based on build analysis"""
        print("[MCP FIX] Generating fix recommendations")
        
        if "error" in analysis:
            return {"recommendations": ["Fix analysis pipeline first"]}
        
        fix_prompt = PromptTemplate.from_template("""
        Based on the following build analysis, generate specific fix recommendations:
        
        Analysis:
        {analysis}
        
        Consider:
        1. Build target issues
        2. Dependency problems
        3. Configuration errors
        4. Resource limitations
        5. Code quality issues
        
        Return a JSON object with:
        1. priority_fixes: List of high-priority fixes (1-3 items)
        2. general_improvements: List of general improvements
        3. preventive_measures: List of measures to prevent similar issues
        4. next_steps: Clear next steps for the development team
        
        Keep recommendations specific and actionable.
        """)
        
        fix_chain = fix_prompt | self.fix_llm
        
        try:
            recommendations = fix_chain.invoke({
                "analysis": json.dumps(analysis, indent=2)
            })
            
            try:
                parsed_recommendations = json.loads(recommendations)
            except json.JSONDecodeError:
                parsed_recommendations = {
                    "fix_text": recommendations,
                    "priority_fixes": ["Review build output manually"]
                }
            
            print("[MCP FIX] Fix recommendations generated")
            return parsed_recommendations
            
        except Exception as e:
            return {
                "error": f"Fix generation failed: {str(e)}",
                "priority_fixes": ["Manual review required"]
            }
    
    def create_build_plan(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Create a build execution plan"""
        print("[MCP PLAN] Creating build execution plan")
        
        planning_prompt = PromptTemplate.from_template("""
        Create a build execution plan for a C++ project using MCP build iterator:
        
        Requirements:
        {requirements}
        
        Available modes:
        - all: Build all targets
        - target: Build specific target
        - list: List available targets
        - resume: Resume from last failure
        
        Return a JSON object with:
        1. build_mode: Recommended build mode
        2. target_name: Specific target if applicable
        3. monitoring_plan: How to monitor the build
        4. success_criteria: What defines success
        5. rollback_plan: How to handle failures
        
        Keep the plan practical and executable.
        """)
        
        planning_chain = planning_prompt | self.planning_llm
        
        try:
            plan = planning_chain.invoke({
                "requirements": json.dumps(inputs, indent=2)
            })
            
            try:
                parsed_plan = json.loads(plan)
            except json.JSONDecodeError:
                parsed_plan = {
                    "build_mode": "all",
                    "monitoring_plan": "Basic output monitoring",
                    "success_criteria": "Return code 0"
                }
            
            print("[MCP PLAN] Build plan created")
            return parsed_plan
            
        except Exception as e:
            return {
                "error": f"Planning failed: {str(e)}",
                "build_mode": "all"
            }
    
    def orchestrate_build_process(self) -> Dict[str, Any]:
        """Main orchestration method using LCEL"""
        print("[MCP ORCHESTRATOR] Starting build orchestration")
        
        # Create the LCEL chain
        build_chain = RunnableParallel({
            "plan": RunnableLambda(self.create_build_plan),
            "execute": RunnableLambda(self.execute_build_process),
            "analyze": RunnableLambda(self.execute_build_process) | RunnableLambda(self.analyze_build_output)
        }) | RunnableParallel({
            "results": RunnablePassthrough(),
            "recommendations": RunnableLambda(self.analyze_build_output) | RunnableLambda(self.generate_fix_recommendations)
        })
        
        # Run the orchestration
        inputs = {
            "mode": "all",
            "requirements": {
                "project_type": "CppFort compiler",
                "build_system": "Ninja with MCP iterator",
                "goal": "Automated build with self-healing"
            }
        }
        
        try:
            result = build_chain.invoke(inputs)
            print("[MCP ORCHESTRATOR] Build orchestration completed")
            return result
        except Exception as e:
            print(f"[MCP ORCHESTRATOR] Orchestration failed: {e}")
            return {
                "error": str(e),
                "status": "failed"
            }


async def main():
    """Main execution function"""
    print("🚀 LCEL MCP Build Harness")
    print("=" * 50)
    
    orchestrator = MCPBuildOrchestrator()
    
    # Execute the orchestrated build process
    result = orchestrator.orchestrate_build_process()
    
    # Print results
    print("\n📊 BUILD RESULTS:")
    print(json.dumps(result, indent=2))
    
    # Save results to file
    with open("build/lcel_mcp_build_results.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print("\n✅ LCEL MCP Build Harness execution completed")
    print("📄 Results saved to build/lcel_mcp_build_results.json")


if __name__ == "__main__":
    asyncio.run(main())