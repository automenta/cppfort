"""LCEL Conversation Engine - orchestrates LCEL evaluations."""
import asyncio
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
import traceback

from ..config.logging import get_logger, LogContext
from ..config.settings import get_settings
from .quota import QuotaManager, LLMProvider
from .chains import (
    LCELChains,
    BuildAnalysisResult,
    StrategyDecision,
    ConversationAnalysis,
    EvidenceBasedRecommendation
)


class LCELEngineError(Exception):
    """Base exception for LCEL engine errors."""
    pass


class LLMProviderError(LCELEngineError):
    """Error with LLM provider."""
    pass


class AnalysisError(LCELEngineError):
    """Error during analysis."""
    pass


class LCELConversationEngine:
    """Orchestrates LCEL evaluations with robust error handling and provider management."""

    def __init__(self, quota_manager: Optional[QuotaManager] = None, settings=None):
        self.settings = settings or get_settings()
        self.logger = get_logger("lcel_mcp_iterator.lcel.engine")
        self.quota_manager = quota_manager or QuotaManager(settings)

        # Chain instances
        self._chains = {}
        self._initialize_chains()

        # Performance tracking
        self._analysis_count = 0
        self._total_latency = 0.0
        self._last_analysis_time = None

    def _initialize_chains(self) -> None:
        """Initialize LCEL chains."""
        try:
            self._chains = {
                "build_analysis": LCELChains.create_build_analysis_chain(),
                "strategy_decision": LCELChains.create_strategy_decision_chain(),
                "conversation_analysis": LCELChains.create_conversation_analysis_chain(),
                "parallel_analysis": LCELChains.create_parallel_analysis_chain(),
                "comprehensive": LCELChains.create_comprehensive_chain(),
                "error_recovery": LCELChains.create_error_recovery_chain(),
                "evidence_based_recommendation": LCELChains.create_evidence_based_recommendation_chain(),
            }
            self.logger.info("LCEL chains initialized", chain_count=len(self._chains))
        except Exception as e:
            self.logger.error("Failed to initialize LCEL chains", error=str(e))
            raise LCELEngineError(f"Chain initialization failed: {e}")

    async def analyze_build_output(
        self,
        command: str,
        exit_code: int,
        stdout: str,
        stderr: str,
        prefer_provider: Optional[str] = None,
        timeout: float = 60.0
    ) -> BuildAnalysisResult:
        """Analyze build output using LCEL chain."""
        with LogContext(
            operation="build_analysis",
            command=command,
            exit_code=exit_code,
            stdout_length=len(stdout),
            stderr_length=len(stderr)
        ):
            start_time = datetime.utcnow()

            try:
                # Get available LLM provider
                provider = await self.quota_manager.get_available_provider(prefer_provider)
                if not provider:
                    raise LLMProviderError("No LLM providers available")

                self.logger.info(
                    "Starting build analysis",
                    provider=provider.name,
                    model=provider.model
                )

                # Create LLM instance
                llm = await self.quota_manager.create_llm(provider, timeout=timeout)

                # Prepare input data
                input_data = {
                    "command": command,
                    "exit_code": exit_code,
                    "stdout": stdout[:4000],  # Limit input size
                    "stderr": stderr[:4000],
                }

                # Run analysis chain
                chain = self._chains["build_analysis"]
                chain_with_llm = chain.with_config({"llm": llm})

                result = await asyncio.wait_for(
                    self._run_chain_safely(chain_with_llm, input_data, provider),
                    timeout=timeout
                )

                # Record successful request
                await self.quota_manager.record_request(provider.name, True)

                # Update performance metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                self._update_performance_metrics(duration)

                self.logger.info(
                    "Build analysis completed",
                    provider=provider.name,
                    status=result.overall_status,
                    confidence=result.confidence,
                    duration=duration
                )

                return result

            except asyncio.TimeoutError:
                await self.quota_manager.record_request(provider.name, False, "timeout")
                raise AnalysisError(f"Build analysis timed out after {timeout}s")
            except Exception as e:
                error_msg = str(e)
                await self.quota_manager.record_request(provider.name, False, error_msg)
                self.logger.error("Build analysis failed", error=error_msg, traceback=traceback.format_exc())
                raise AnalysisError(f"Build analysis failed: {error_msg}")

    async def decide_build_strategy(
        self,
        issue_type: str,
        build_output: str,
        strategy_history: List[str],
        iteration_count: int,
        max_iterations: int,
        prefer_provider: Optional[str] = None,
        timeout: float = 30.0
    ) -> StrategyDecision:
        """Decide build iteration strategy using LCEL chain."""
        with LogContext(
            operation="strategy_decision",
            issue_type=issue_type,
            iteration_count=iteration_count,
            strategy_history_length=len(strategy_history)
        ):
            start_time = datetime.utcnow()

            try:
                # Get available provider
                provider = await self.quota_manager.get_available_provider(prefer_provider)
                if not provider:
                    raise LLMProviderError("No LLM providers available")

                self.logger.info(
                    "Starting strategy decision",
                    provider=provider.name,
                    issue_type=issue_type,
                    iteration=iteration_count
                )

                # Create LLM instance
                llm = await self.quota_manager.create_llm(provider, timeout=timeout)

                # Prepare input data
                input_data = {
                    "issue_type": issue_type,
                    "build_output": build_output[:2000],  # Limit size
                    "strategy_history": ", ".join(strategy_history),
                    "iteration_count": iteration_count,
                    "max_iterations": max_iterations,
                }

                # Run strategy chain
                chain = self._chains["strategy_decision"]
                chain_with_llm = chain.with_config({"llm": llm})

                result = await asyncio.wait_for(
                    self._run_chain_safely(chain_with_llm, input_data, provider),
                    timeout=timeout
                )

                # Record successful request
                await self.quota_manager.record_request(provider.name, True)

                # Update performance metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                self._update_performance_metrics(duration)

                self.logger.info(
                    "Strategy decision completed",
                    provider=provider.name,
                    strategy=result.strategy,
                    confidence=result.confidence,
                    duration=duration
                )

                return result

            except asyncio.TimeoutError:
                await self.quota_manager.record_request(provider.name, False, "timeout")
                raise AnalysisError(f"Strategy decision timed out after {timeout}s")
            except Exception as e:
                error_msg = str(e)
                await self.quota_manager.record_request(provider.name, False, error_msg)
                self.logger.error("Strategy decision failed", error=error_msg)
                raise AnalysisError(f"Strategy decision failed: {error_msg}")

    async def analyze_mcp_conversation(
        self,
        session_id: str,
        target: str,
        analysis_type: str,
        mcp_response: Dict[str, Any],
        error_context: str,
        build_context: Optional[Dict[str, Any]] = None,
        prefer_provider: Optional[str] = None,
        timeout: float = 45.0
    ) -> ConversationAnalysis:
        """Analyze MCP conversation results using LCEL chain."""
        with LogContext(
            operation="conversation_analysis",
            session_id=session_id,
            target=target,
            analysis_type=analysis_type
        ):
            start_time = datetime.utcnow()

            try:
                # Get available provider
                provider = await self.quota_manager.get_available_provider(prefer_provider)
                if not provider:
                    raise LLMProviderError("No LLM providers available")

                self.logger.info(
                    "Starting conversation analysis",
                    provider=provider.name,
                    session_id=session_id,
                    analysis_type=analysis_type
                )

                # Create LLM instance
                llm = await self.quota_manager.create_llm(provider, timeout=timeout)

                # Prepare input data
                input_data = {
                    "session_id": session_id,
                    "target": target,
                    "analysis_type": analysis_type,
                    "mcp_response": str(mcp_response)[:3000],  # Limit size
                    "error_context": error_context[:1000],
                    "build_context": str(build_context)[:2000] if build_context else "No additional build context provided"
                }

                # Run conversation analysis chain
                chain = self._chains["conversation_analysis"]
                chain_with_llm = chain.with_config({"llm": llm})

                result = await asyncio.wait_for(
                    self._run_chain_safely(chain_with_llm, input_data, provider),
                    timeout=timeout
                )

                # Record successful request
                await self.quota_manager.record_request(provider.name, True)

                # Update performance metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                self._update_performance_metrics(duration)

                self.logger.info(
                    "Conversation analysis completed",
                    provider=provider.name,
                    confidence=result.confidence,
                    requires_human_review=result.requires_human_review,
                    duration=duration
                )

                return result

            except asyncio.TimeoutError:
                await self.quota_manager.record_request(provider.name, False, "timeout")
                raise AnalysisError(f"Conversation analysis timed out after {timeout}s")
            except Exception as e:
                error_msg = str(e)
                await self.quota_manager.record_request(provider.name, False, error_msg)
                self.logger.error("Conversation analysis failed", error=error_msg)
                raise AnalysisError(f"Conversation analysis failed: {error_msg}")

    async def generate_evidence_based_recommendations(
        self,
        build_context: Dict[str, Any],
        build_analysis: BuildAnalysisResult,
        conversation_analysis: ConversationAnalysis,
        strategy_history: List[str],
        prefer_provider: Optional[str] = None,
        timeout: float = 60.0
    ) -> List[EvidenceBasedRecommendation]:
        """Generate evidence-based recommendations using LCEL chain."""
        with LogContext(operation="evidence_based_recommendations"):
            start_time = datetime.utcnow()

            try:
                # Get available provider
                provider = await self.quota_manager.get_available_provider(prefer_provider)
                if not provider:
                    raise LLMProviderError("No LLM providers available")

                self.logger.info(
                    "Starting evidence-based recommendation generation",
                    provider=provider.name
                )

                # Create LLM instance
                llm = await self.quota_manager.create_llm(provider, timeout=timeout)

                # Prepare input data
                input_data = {
                    "build_context": str(build_context)[:2000],  # Limit size
                    "build_analysis": str(build_analysis)[:2000],
                    "conversation_analysis": str(conversation_analysis)[:2000],
                    "strategy_history": ", ".join(strategy_history),
                }

                # Run recommendation chain
                chain = self._chains["evidence_based_recommendation"]
                chain_with_llm = chain.with_config({"llm": llm})

                result = await asyncio.wait_for(
                    self._run_chain_safely(chain_with_llm, input_data, provider),
                    timeout=timeout
                )

                # Record successful request
                await self.quota_manager.record_request(provider.name, True)

                # Update performance metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                self._update_performance_metrics(duration)

                self.logger.info(
                    "Evidence-based recommendations generated",
                    provider=provider.name,
                    recommendation_count=len(result) if isinstance(result, list) else 0,
                    duration=duration
                )

                return result

            except asyncio.TimeoutError:
                await self.quota_manager.record_request(provider.name, False, "timeout")
                raise AnalysisError(f"Evidence-based recommendation generation timed out after {timeout}s")
            except Exception as e:
                error_msg = str(e)
                await self.quota_manager.record_request(provider.name, False, error_msg)
                self.logger.error("Evidence-based recommendation generation failed", error=error_msg)
                raise AnalysisError(f"Evidence-based recommendation generation failed: {error_msg}")

    async def run_comprehensive_analysis(
        self,
        build_context: Dict[str, Any],
        prefer_provider: Optional[str] = None,
        timeout: float = 90.0
    ) -> Dict[str, Any]:
        """Run comprehensive parallel analysis of build context."""
        with LogContext(operation="comprehensive_analysis"):
            start_time = datetime.utcnow()

            try:
                # Get available provider
                provider = await self.quota_manager.get_available_provider(prefer_provider)
                if not provider:
                    raise LLMProviderError("No LLM providers available")

                self.logger.info(
                    "Starting comprehensive analysis",
                    provider=provider.name
                )

                # Create LLM instance
                llm = await self.quota_manager.create_llm(provider, timeout=timeout)

                # Run comprehensive chain
                chain = self._chains["comprehensive"]
                chain_with_llm = chain.with_config({"llm": llm})

                result = await asyncio.wait_for(
                    self._run_chain_safely(chain_with_llm, build_context, provider),
                    timeout=timeout
                )

                # Record successful request
                await self.quota_manager.record_request(provider.name, True)

                # Update performance metrics
                duration = (datetime.utcnow() - start_time).total_seconds()
                self._update_performance_metrics(duration)

                self.logger.info(
                    "Comprehensive analysis completed",
                    provider=provider.name,
                    duration=duration
                )

                return result

            except asyncio.TimeoutError:
                await self.quota_manager.record_request(provider.name, False, "timeout")
                raise AnalysisError(f"Comprehensive analysis timed out after {timeout}s")
            except Exception as e:
                error_msg = str(e)
                await self.quota_manager.record_request(provider.name, False, error_msg)
                self.logger.error("Comprehensive analysis failed", error=error_msg)
                raise AnalysisError(f"Comprehensive analysis failed: {error_msg}")

    async def _run_chain_safely(
        self,
        chain,
        input_data: Dict[str, Any],
        provider: LLMProvider
    ) -> Any:
        """Run LCEL chain with error handling."""
        try:
            # Invoke the chain
            result = await chain.ainvoke(input_data)
            return result
        except Exception as e:
            self.logger.warning(
                "Chain execution failed",
                provider=provider.name,
                error=str(e)
            )
            raise

    def _update_performance_metrics(self, duration: float) -> None:
        """Update performance tracking metrics."""
        self._analysis_count += 1
        self._total_latency += duration
        self._last_analysis_time = datetime.utcnow()

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        avg_latency = self._total_latency / max(1, self._analysis_count)

        return {
            "total_analyses": self._analysis_count,
            "average_latency": avg_latency,
            "total_latency": self._total_latency,
            "last_analysis_time": self._last_analysis_time.isoformat() if self._last_analysis_time else None,
            "provider_stats": self.quota_manager.get_provider_stats(),
        }

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the LCEL engine."""
        try:
            # Check provider availability
            provider = await self.quota_manager.get_available_provider()
            provider_available = provider is not None

            # Check chain initialization
            chains_initialized = len(self._chains) > 0

            health_status = "healthy" if provider_available and chains_initialized else "degraded"

            return {
                "status": health_status,
                "provider_available": provider_available,
                "chains_initialized": chains_initialized,
                "available_chains": list(self._chains.keys()),
                "performance_stats": self.get_performance_stats(),
            }

        except Exception as e:
            self.logger.error("Health check failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
                "provider_available": False,
                "chains_initialized": False,
            }
