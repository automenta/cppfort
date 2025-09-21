#!/usr/bin/env python3
"""
LCEL MCP Build Harness with Diverse Quotas
Orchestrates the MCP build iterator using LangChain Expression Language (LCEL) with multiple LLM providers
"""

import asyncio
import json
import subprocess
import sys
import os
from typing import Dict, Any, List, Optional
from langchain.schema.runnable import RunnableParallel, RunnablePassthrough, RunnableLambda
from langchain.prompts import PromptTemplate
from langchain_community.chat_models import ChatOpenAI
from langchain_community.llms import OpenAI
import requests
import time


class DiverseQuotaManager:
    """Manages diverse LLM quotas and CLI tools"""
    
    def __init__(self):
        # Initialize various LLM providers
        self.providers = {
            "openrouter": self._init_openrouter(),
            "nvidia": self._init_nvidia(),
            "gemini": self._init_gemini(),
            "qwen": self._init_qwen(),
            "codex": self._init_codex(),
            "claude": self._init_claude()
        }
        
        # CLI tools
        self.cli_tools = {
            "gemini_cli": "gemini",
            "qwen_cli": "qwen",
            "codex_cli": "codex",
            "gh_copilot_cli": "gh copilot"
        }
        
        # Current provider index for rotation
        self.current_provider = 0
        self.provider_names = list(self.providers.keys())
    
    def _init_openrouter(self) -> Optional[Any]:
        """Initialize OpenRouter provider"""
        try:
            api_key = os.getenv("OPENROUTER_API_KEY")
            if not api_key:
                print("[QUOTA] OpenRouter API key not found")
                return None
            
            # Using OpenAI compatible endpoint
            return OpenAI(
                openai_api_key=api_key,
                openai_api_base="https://openrouter.ai/api/v1",
                model="openrouter/auto"
            )
        except Exception as e:
            print(f"[QUOTA] Failed to initialize OpenRouter: {e}")
            return None
    
    def _init_nvidia(self) -> Optional[Any]:
        """Initialize NVIDIA NIM provider"""
        try:
            api_key = os.getenv("NVIDIA_API_KEY")
            if not api_key:
                print("[QUOTA] NVIDIA API key not found")
                return None
            
            return OpenAI(
                openai_api_key=api_key,
                openai_api_base="https://integrate.api.nvidia.com/v1",
                model="nvidia/llama3-70b-instruct"
            )
        except Exception as e:
            print(f"[QUOTA] Failed to initialize NVIDIA: {e}")
            return None
    
    def _init_gemini(self) -> Optional[Any]:
        """Initialize Gemini provider"""
        try:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print("[QUOTA] Gemini API key not found")
                return None
            
            return OpenAI(
                openai_api_key=api_key,
                openai_api_base="https://generativelanguage.googleapis.com/v1beta",
                model="gemini-pro"
            )
        except Exception as e:
            print(f"[QUOTA] Failed to initialize Gemini: {e}")
            return None
    
    def _init_qwen(self) -> Optional[Any]:
        """Initialize Qwen provider"""
        try:
            # Qwen might be local or through DashScope
            api_key = os.getenv("DASHSCOPE_API_KEY")
            if api_key:
                return OpenAI(
                    openai_api_key=api_key,
                    openai_api_base="https://dashscope.aliyuncs.com/api/v1",
                    model="qwen-plus"
                )
            else:
                print("[QUOTA] DashScope API key not found for Qwen")
                return None
        except Exception as e:
            print(f"[QUOTA] Failed to initialize Qwen: {e}")
            return None
    
    def _init_codex(self) -> Optional[Any]:
        """Initialize Codex provider"""
        try:
            api_key = os.getenv("OPENAI_API_KEY")  # Codex uses OpenAI key
            if not api_key:
                print("[QUOTA] OpenAI API key not found for Codex")
                return None
            
            return OpenAI(
                openai_api_key=api_key,
                model="code-davinci-002"
            )
        except Exception as e:
            print(f"[QUOTA] Failed to initialize Codex: {e}")
            return None
    
    def _init_claude(self) -> Optional[Any]:
        """Initialize Claude provider"""
        try:
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                print("[QUOTA] Anthropic API key not found")
                return None
            
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                anthropic_api_key=api_key,
                model="claude-3-opus-20240229"
            )
        except Exception as e:
            print(f"[QUOTA] Failed to initialize Claude: {e}")
            return None
    
    def get_next_provider(self) -> tuple[str, Any]:
        """Get the next available provider in rotation"""
        for i in range(len(self.provider_names)):
            provider_name = self.provider_names[self.current_provider]
            provider = self.providers.get(provider_name)
            
            if provider is not None:
                self.current_provider = (self.current_provider + 1) % len(self.provider_names)
                return provider_name, provider
            
            self.current_provider = (self.current_provider + 1) % len(self.provider_names)
        
        # Fallback to first available
        for name, provider in self.providers.items():
            if provider is not None:
                return name, provider
        
        raise Exception("No LLM providers available")
    
    def execute_cli_command(self, tool_name: str, prompt: str) -> str:
        """Execute CLI command with specified tool"""
        cli_command = self.cli_tools.get(tool_name)
        if not cli_command:
            return f"CLI tool {tool_name} not found"
        
        try:
            # Create temporary prompt file
            with open("/tmp/cli_prompt.txt", "w") as f:
                f.write(prompt)
            
            # Execute CLI command
            result = subprocess.run(
                f"{cli_command} < /tmp/cli_prompt.txt",
                shell=True,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            # Clean up
            os.remove("/tmp/cli_prompt.txt")
            
            return result.stdout if result.returncode == 0 else result.stderr
            
        except subprocess.TimeoutExpired:
            return f"CLI command timed out: {cli_command}"
        except Exception as e:
            return f"CLI command failed: {str(e)}"


class MCPBuildOrchestrator:
    """Orchestrates MCP build processes using LCEL with diverse quotas"""
    
    def __init__(self):
        self.quota_manager = DiverseQuotaManager()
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
        elif config.get("list"):
            cmd.append("--list")
        
        try:
            # Execute build process
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=7200  # 2 hour timeout for builds
            )
            
            build_result = {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode,
                "command": " ".join(cmd)
            }
            
            print(f"[MCP BUILD] Build process completed with success: {build_result['success']}")
            return build_result
            
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Build process timed out",
                "stdout": "",
                "stderr": "Timeout after 2 hours"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Build process failed with exception: {str(e)}",
                "stdout": "",
                "stderr": str(e)
            }
    
    def analyze_with_diverse_llms(self, build_result: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze build output using diverse LLM quotas"""
        print("[MCP ANALYSIS] Analyzing build output with diverse LLMs")
        
        analysis_prompt = """
        Analyze the following build output from a C++ compiler project:
        
        STDOUT:
        {stdout}
        
        STDERR:
        {stderr}
        
        Return a JSON object with exactly this structure:
        {{
            "overall_status": "success|partial_success|failure",
            "key_metrics": {{
                "total_targets": number,
                "successful_targets": number,
                "failed_targets": number
            }},
            "critical_errors": ["list of critical errors"],
            "warnings": ["list of warnings"],
            "recommendations": ["list of recommendations"]
        }}
        
        Be concise and focus on actionable insights.
        """
        
        # Try multiple providers
        providers_tried = []
        for attempt in range(3):
            try:
                provider_name, provider = self.quota_manager.get_next_provider()
                providers_tried.append(provider_name)
                
                print(f"[MCP ANALYSIS] Trying provider: {provider_name}")
                
                # Format prompt for this provider
                formatted_prompt = analysis_prompt.format(
                    stdout=build_result.get("stdout", "")[:2000],  # Limit size
                    stderr=build_result.get("stderr", "")[:2000]
                )
                
                # Get response
                response = provider.invoke(formatted_prompt)
                
                # Try to parse JSON
                try:
                    if isinstance(response, str):
                        # Look for JSON in response
                        import re
                        json_match = re.search(r'\{.*\}', response, re.DOTALL)
                        if json_match:
                            parsed_response = json.loads(json_match.group())
                        else:
                            parsed_response = {"analysis_text": response}
                    else:
                        parsed_response = response
                    
                    return {
                        "provider_used": provider_name,
                        "providers_tried": providers_tried,
                        "analysis": parsed_response
                    }
                    
                except json.JSONDecodeError:
                    print(f"[MCP ANALYSIS] Failed to parse JSON from {provider_name}")
                    continue
                    
            except Exception as e:
                print(f"[MCP ANALYSIS] Provider {provider_name} failed: {e}")
                continue
        
        # Fallback to CLI tools if LLMs fail
        print("[MCP ANALYSIS] Falling back to CLI tools")
        return self._analyze_with_cli_tools(build_result, providers_tried)
    
    def _analyze_with_cli_tools(self, build_result: Dict[str, Any], providers_tried: List[str]) -> Dict[str, Any]:
        """Fallback analysis using CLI tools"""
        cli_prompt = f"""
        Analyze this build output and provide a concise summary:
        
        STDOUT:
        {build_result.get('stdout', '')[:1000]}
        
        STDERR:
        {build_result.get('stderr', '')[:1000]}
        
        Respond with 3 sections:
        1. STATUS: success/failure/partial
        2. ERRORS: key errors (max 3)
        3. RECOMMENDATIONS: how to fix (max 3)
        """
        
        # Try different CLI tools
        cli_tools = ["gemini_cli", "qwen_cli", "codex_cli"]
        for tool in cli_tools:
            try:
                result = self.quota_manager.execute_cli_command(tool, cli_prompt)
                if result and "error" not in result.lower():
                    return {
                        "provider_used": f"cli_{tool}",
                        "providers_tried": providers_tried,
                        "analysis": {"cli_response": result}
                    }
            except Exception as e:
                print(f"[MCP ANALYSIS] CLI tool {tool} failed: {e}")
                continue
        
        # Final fallback
        return {
            "provider_used": "none",
            "providers_tried": providers_tried,
            "analysis": {
                "overall_status": "unknown",
                "error": "All analysis methods failed",
                "raw_output": build_result.get("stdout", "") + build_result.get("stderr", "")
            }
        }
    
    def generate_fix_recommendations(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fix recommendations using diverse quotas"""
        print("[MCP FIX] Generating fix recommendations")
        
        fix_prompt = """
        Based on this build analysis, generate specific fix recommendations:
        
        Analysis:
        {analysis}
        
        Provide exactly this JSON structure:
        {{
            "priority_fixes": ["3 most critical fixes"],
            "general_improvements": ["3 general improvements"],
            "preventive_measures": ["3 preventive measures"],
            "next_steps": ["3 clear next steps"]
        }}
        
        Keep recommendations specific, actionable, and prioritized.
        """
        
        # Extract analysis content
        analysis_content = analysis_result.get("analysis", {})
        if isinstance(analysis_content, dict):
            analysis_text = json.dumps(analysis_content, indent=2)
        else:
            analysis_text = str(analysis_content)
        
        # Try multiple providers
        providers_tried = []
        for attempt in range(3):
            try:
                provider_name, provider = self.quota_manager.get_next_provider()
                providers_tried.append(provider_name)
                
                print(f"[MCP FIX] Trying provider: {provider_name}")
                
                # Format prompt
                formatted_prompt = fix_prompt.format(analysis=analysis_text[:2000])
                
                # Get response
                response = provider.invoke(formatted_prompt)
                
                # Try to parse JSON
                try:
                    if isinstance(response, str):
                        # Look for JSON in response
                        import re
                        json_match = re.search(r'\{.*\}', response, re.DOTALL)
                        if json_match:
                            parsed_response = json.loads(json_match.group())
                        else:
                            parsed_response = {"fix_text": response}
                    else:
                        parsed_response = response
                    
                    return {
                        "provider_used": provider_name,
                        "providers_tried": providers_tried,
                        "recommendations": parsed_response
                    }
                    
                except json.JSONDecodeError:
                    print(f"[MCP FIX] Failed to parse JSON from {provider_name}")
                    continue
                    
            except Exception as e:
                print(f"[MCP FIX] Provider {provider_name} failed: {e}")
                continue
        
        # Fallback to CLI tools
        return self._fix_with_cli_tools(analysis_content, providers_tried)
    
    def _fix_with_cli_tools(self, analysis_content: Any, providers_tried: List[str]) -> Dict[str, Any]:
        """Fallback fix generation using CLI tools"""
        cli_prompt = f"""
        Based on this build analysis, provide fix recommendations:
        
        {str(analysis_content)[:1000]}
        
        List 3 priority fixes, 3 improvements, and 3 preventive measures.
        Be specific and actionable.
        """
        
        # Try different CLI tools
        cli_tools = ["gemini_cli", "qwen_cli", "codex_cli"]
        for tool in cli_tools:
            try:
                result = self.quota_manager.execute_cli_command(tool, cli_prompt)
                if result and "error" not in result.lower():
                    return {
                        "provider_used": f"cli_{tool}",
                        "providers_tried": providers_tried,
                        "recommendations": {"cli_response": result}
                    }
            except Exception as e:
                print(f"[MCP FIX] CLI tool {tool} failed: {e}")
                continue
        
        # Final fallback
        return {
            "provider_used": "none",
            "providers_tried": providers_tried,
            "recommendations": {
                "priority_fixes": ["Manual review required"],
                "error": "All recommendation methods failed"
            }
        }
    
    def create_build_plan(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Create a build execution plan using diverse quotas"""
        print("[MCP PLAN] Creating build execution plan")
        
        planning_prompt = """
        Create a build execution plan for a C++ project using MCP build iterator:
        
        Requirements:
        {requirements}
        
        Available modes:
        - all: Build all targets
        - target: Build specific target
        - list: List available targets
        - resume: Resume from last failure
        
        Provide exactly this JSON structure:
        {{
            "build_mode": "all|target|list|resume",
            "target_name": "specific target if applicable",
            "parallel_execution": boolean,
            "monitoring_plan": "how to monitor",
            "success_criteria": "what defines success",
            "rollback_plan": "how to handle failures"
        }}
        
        Keep the plan practical and executable.
        """
        
        # Try multiple providers
        providers_tried = []
        for attempt in range(2):
            try:
                provider_name, provider = self.quota_manager.get_next_provider()
                providers_tried.append(provider_name)
                
                print(f"[MCP PLAN] Trying provider: {provider_name}")
                
                # Format prompt
                formatted_prompt = planning_prompt.format(
                    requirements=json.dumps(inputs, indent=2)
                )
                
                # Get response
                response = provider.invoke(formatted_prompt)
                
                # Try to parse JSON
                try:
                    if isinstance(response, str):
                        # Look for JSON in response
                        import re
                        json_match = re.search(r'\{.*\}', response, re.DOTALL)
                        if json_match:
                            parsed_response = json.loads(json_match.group())
                        else:
                            parsed_response = {"plan_text": response}
                    else:
                        parsed_response = response
                    
                    return {
                        "provider_used": provider_name,
                        "providers_tried": providers_tried,
                        "plan": parsed_response
                    }
                    
                except json.JSONDecodeError:
                    print(f"[MCP PLAN] Failed to parse JSON from {provider_name}")
                    continue
                    
            except Exception as e:
                print(f"[MCP PLAN] Provider {provider_name} failed: {e}")
                continue
        
        # Fallback
        return {
            "provider_used": "fallback",
            "providers_tried": providers_tried,
            "plan": {
                "build_mode": "all",
                "monitoring_plan": "Basic output monitoring",
                "success_criteria": "Return code 0"
            }
        }
    
    def orchestrate_build_process(self) -> Dict[str, Any]:
        """Main orchestration method using LCEL with diverse quotas"""
        print("[MCP ORCHESTRATOR] Starting build orchestration with diverse quotas")
        
        # Simple sequential execution instead of complex LCEL chain
        try:
            # 1. Create build plan
            inputs = {
                "mode": "all",
                "requirements": {
                    "project_type": "CppFort compiler",
                    "build_system": "Ninja with MCP iterator",
                    "goal": "Automated build with self-healing"
                }
            }
            
            plan_result = self.create_build_plan(inputs)
            print(f"[MCP ORCHESTRATOR] Build plan created: {plan_result.get('provider_used', 'unknown')}")
            
            # 2. Execute build process
            build_result = self.execute_build_process(inputs)
            print(f"[MCP ORCHESTRATOR] Build executed: {'Success' if build_result.get('success') else 'Failed'}")
            
            # 3. Analyze build output
            analysis_result = self.analyze_with_diverse_llms(build_result)
            print(f"[MCP ORCHESTRATOR] Analysis completed: {analysis_result.get('provider_used', 'unknown')}")
            
            # 4. Generate fix recommendations
            recommendations_result = self.generate_fix_recommendations(analysis_result)
            print(f"[MCP ORCHESTRATOR] Recommendations generated: {recommendations_result.get('provider_used', 'unknown')}")
            
            # Combine all results
            final_result = {
                "plan": plan_result,
                "build": build_result,
                "analysis": analysis_result,
                "recommendations": recommendations_result,
                "status": "completed"
            }
            
            print("[MCP ORCHESTRATOR] Build orchestration completed successfully")
            return final_result
            
        except Exception as e:
            print(f"[MCP ORCHESTRATOR] Orchestration failed: {e}")
            return {
                "error": str(e),
                "status": "failed"
            }


async def main():
    """Main execution function"""
    print("🚀 LCEL MCP Build Harness with Diverse Quotas")
    print("=" * 60)
    
    # Check for required environment variables
    required_vars = ["OPENAI_API_KEY", "ANTHROPIC_API_KEY"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"⚠️  Warning: Missing environment variables: {missing_vars}")
        print("   Some providers may not be available.")
    
    orchestrator = MCPBuildOrchestrator()
    
    # Execute the orchestrated build process
    result = orchestrator.orchestrate_build_process()
    
    # Print results
    print("\n📊 BUILD RESULTS:")
    print(json.dumps(result, indent=2))
    
    # Save results to file
    os.makedirs("build", exist_ok=True)
    with open("build/lcel_mcp_build_results_diverse.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print("\n✅ LCEL MCP Build Harness execution completed")
    print("📄 Results saved to build/lcel_mcp_build_results_diverse.json")


if __name__ == "__main__":
    asyncio.run(main())