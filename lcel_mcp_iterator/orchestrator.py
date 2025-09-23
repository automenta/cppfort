"""MCPIteratorOrchestrator - central coordination and orchestration."""
import asyncio
import time
import uuid
from typing import Dict, Any, Optional, List
from contextlib import asynccontextmanager
from dataclasses import dataclass
from enum import Enum

from .config.logging import get_logger, LogContext, setup_logging
from .config.settings import get_settings
from .mcp.client import AsyncMCPClient, MCPClientError
from .mcp.session import SessionStore, Session, SessionStatus, ConversationTurn
from .lcel.engine import LCELConversationEngine, EvidenceBasedRecommendation
from .lcel.quota import QuotaManager
from .build.strategy import BuildStrategyManager, BuildStrategy, BuildContext, ErrorType
from .build.iterator import BuildIterator


class OrchestratorState(str, Enum):
    """Orchestrator operational states."""
    STARTING = "starting"
    READY = "ready"
    BUILDING = "building"
    ANALYZING = "analyzing"
    CONVERSING = "conversing"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class IterationResult:
    """Result of a build iteration."""
    success: bool
    strategy: BuildStrategy
    duration: float
    error_message: Optional[str] = None
    analysis_confidence: float = 0.0
    recommendations: List[str] = None


class MCPIteratorOrchestrator:
    """Central orchestrator for LCEL MCP debug turn-taking iterations."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.logger = setup_logging(self.settings)

        # Component initialization
        self.quota_manager = QuotaManager(self.settings)
        self.lcel_engine = LCELConversationEngine(self.quota_manager, self.settings)
        self.strategy_manager = BuildStrategyManager(self.lcel_engine, self.settings)
        self.session_store = SessionStore(self.settings)
        self.build_iterator = BuildIterator()

        # MCP client (initialized on demand)
        self.mcp_client: Optional[AsyncMCPClient] = None

        # State management
        self.state = OrchestratorState.STOPPED
        self.running = False
        self._shutdown_event = asyncio.Event()

        # Current operation tracking
        self.current_session: Optional[Session] = None
        self.current_target: Optional[str] = None
        self.iteration_count = 0

        # Performance metrics
        self.total_iterations = 0
        self.successful_iterations = 0
        self.start_time = None

        self.logger.info("MCPIteratorOrchestrator initialized")

    async def start(self) -> None:
        """Start the orchestrator."""
        if self.running:
            self.logger.warning("Orchestrator already running")
            return

        self.state = OrchestratorState.STARTING
        self.running = True
        self.start_time = time.time()
        self._shutdown_event.clear()

        self.logger.info("Starting MCPIteratorOrchestrator")

        try:
            # Initialize MCP client
            self.mcp_client = AsyncMCPClient(self.settings)
            await self.mcp_client.connect()

            # Health checks
            await self._perform_health_checks()

            self.state = OrchestratorState.READY
            self.logger.info("MCPIteratorOrchestrator ready")

            # Start main loop
            await self.run_loop()

        except Exception as e:
            self.state = OrchestratorState.ERROR
            self.logger.error("Failed to start orchestrator", error=str(e))
            raise
        finally:
            await self.stop()

    async def stop(self) -> None:
        """Stop the orchestrator gracefully."""
        if not self.running:
            return

        self.state = OrchestratorState.STOPPING
        self.logger.info("Stopping MCPIteratorOrchestrator")

        self.running = False
        self._shutdown_event.set()

        # Cleanup components
        if self.mcp_client:
            await self.mcp_client.disconnect()

        await self.session_store.close()

        self.state = OrchestratorState.STOPPED
        self.logger.info("MCPIteratorOrchestrator stopped")

    async def run_loop(self) -> None:
        """Main orchestrator loop - waits for shutdown."""
        try:
            while self.running and not self._shutdown_event.is_set():
                # Heartbeat
                self.logger.debug("Orchestrator heartbeat", state=self.state.value)

                # Periodic health checks
                if time.time() % 60 < 1:  # Every minute
                    await self._perform_health_checks()

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            self.logger.info("Main loop cancelled")
        except Exception as e:
            self.logger.error("Error in main loop", error=str(e))
            self.state = OrchestratorState.ERROR

    async def run_build_iteration(
        self,
        target: str,
        max_iterations: int = 10,
        session_id: Optional[str] = None
    ) -> IterationResult:
        """Run a complete build iteration with LCEL MCP analysis."""
        if self.state != OrchestratorState.READY:
            raise RuntimeError(f"Orchestrator not ready (state: {self.state})")

        self.state = OrchestratorState.BUILDING
        iteration_start = time.time()

        with LogContext(
            operation="build_iteration",
            target=target,
            session_id=session_id
        ):
            try:
                # Get or create session
                if session_id:
                    session = await self.session_store.get_session(session_id)
                    if not session:
                        raise ValueError(f"Session {session_id} not found")
                else:
                    session = await self.session_store.create_session(target=target)

                self.current_session = session
                self.current_target = target

                # Record session start
                session.add_conversation_turn(
                    ConversationTurn.SYSTEM,
                    {"action": "iteration_start", "target": target, "max_iterations": max_iterations}
                )

                result = await self._execute_iteration_loop(target, max_iterations, session)

                # Record final result
                session.add_conversation_turn(
                    ConversationTurn.SYSTEM,
                    {"action": "iteration_complete", "result": result.__dict__}
                )

                session.status = SessionStatus.COMPLETED if result.success else SessionStatus.FAILED
                await self.session_store.update_session(session)

                # Update metrics
                self.total_iterations += 1
                if result.success:
                    self.successful_iterations += 1

                duration = time.time() - iteration_start
                self.logger.info(
                    "Build iteration completed",
                    target=target,
                    success=result.success,
                    duration=duration,
                    iterations=self.iteration_count
                )

                return result

            except Exception as e:
                self.logger.error("Build iteration failed", target=target, error=str(e))

                if self.current_session:
                    self.current_session.add_conversation_turn(
                        ConversationTurn.ERROR,
                        {"error": str(e), "target": target}
                    )
                    self.current_session.status = SessionStatus.FAILED
                    await self.session_store.update_session(self.current_session)

                return IterationResult(
                    success=False,
                    strategy=BuildStrategy.RETRY,
                    duration=time.time() - iteration_start,
                    error_message=str(e)
                )

            finally:
                self.state = OrchestratorState.READY
                self.current_session = None
                self.current_target = None
                self.iteration_count = 0

    async def _execute_iteration_loop(
        self,
        target: str,
        max_iterations: int,
        session: Session
    ) -> IterationResult:
        """Execute the core iteration loop."""
        self.iteration_count = 0
        last_strategy = None

        while self.iteration_count < max_iterations:
            self.iteration_count += 1

            with LogContext(
                iteration=self.iteration_count,
                target=target,
                session_id=session.id
            ):
                self.logger.info(
                    "Starting build iteration",
                    iteration=self.iteration_count,
                    target=target
                )

                # Execute build
                build_result = await self.build_iterator.run({
                    "target": target,
                    "mode": "adaptive",
                    "session_id": session.id
                })

                # Analyze build output
                self.state = OrchestratorState.ANALYZING
                analysis_result = await self._analyze_build_result(build_result, session)

                # Record conversation turn
                session.add_conversation_turn(
                    ConversationTurn.REQUEST,
                    {
                        "iteration": self.iteration_count,
                        "build_result": build_result,
                        "analysis": analysis_result.__dict__ if hasattr(analysis_result, '__dict__') else str(analysis_result)
                    }
                )

                # Store recommendations if available
                if hasattr(analysis_result, 'recommendations') and analysis_result.recommendations:
                    session.recommendations.extend(analysis_result.recommendations)

                # Check if build succeeded
                if build_result["code"] == 0:
                    self.logger.info("Build succeeded", iteration=self.iteration_count)
                    return IterationResult(
                        success=True,
                        strategy=last_strategy or BuildStrategy.FORWARD,
                        duration=time.time(),
                        analysis_confidence=getattr(analysis_result, 'confidence', 1.0)
                    )

                # Build failed - determine strategy
                error_type = self.strategy_manager.classify_error_type(
                    build_result["code"],
                    build_result["stdout"],
                    build_result["stderr"]
                )

                build_context = BuildContext(
                    target=target,
                    command=f"ninja {target}",
                    exit_code=build_result["code"],
                    stdout=build_result["stdout"],
                    stderr=build_result["stderr"],
                    error_type=error_type,
                    iteration_count=self.iteration_count,
                    max_iterations=max_iterations,
                    elapsed_time=time.time()
                )

                # Choose next strategy
                strategy, reason, confidence = await self.strategy_manager.choose_strategy(
                    build_context, session
                )

                self.logger.info(
                    "Strategy chosen",
                    strategy=strategy.value,
                    reason=reason,
                    confidence=confidence
                )

                # Start MCP conversation if needed
                if strategy in [BuildStrategy.LCEL_FIX, BuildStrategy.MCP_ADJUST]:
                    await self._start_mcp_conversation(target, error_type, build_result, session)

                # Record strategy execution
                strategy_start = time.time()
                strategy_success = await self._execute_strategy(strategy, build_context)
                strategy_duration = time.time() - strategy_start

                self.strategy_manager.record_strategy_execution(
                    strategy, strategy_success, strategy_duration, error_type
                )

                last_strategy = strategy

                # If we're at max iterations, break
                if self.iteration_count >= max_iterations:
                    break

        # Max iterations reached without success
        self.logger.warning("Max iterations reached without success", target=target)
        return IterationResult(
            success=False,
            strategy=last_strategy or BuildStrategy.RETRY,
            duration=time.time(),
            error_message="Maximum iterations reached"
        )

    async def _analyze_build_result(self, build_result: Dict[str, Any], session: Session) -> Any:
        """Analyze build result using LCEL engine."""
        try:
            analysis = await self.lcel_engine.analyze_build_output(
                command=f"ninja {self.current_target}",
                exit_code=build_result["code"],
                stdout=build_result["stdout"],
                stderr=build_result["stderr"]
            )

            session.add_conversation_turn(
                ConversationTurn.RESPONSE,
                {"analysis": analysis.__dict__ if hasattr(analysis, '__dict__') else str(analysis)}
            )

            return analysis

        except Exception as e:
            self.logger.error("Build analysis failed", error=str(e))
            return None

    async def _start_mcp_conversation(
        self,
        target: str,
        error_type: ErrorType,
        build_result: Dict[str, Any],
        session: Session
    ) -> None:
        """Start MCP conversation for complex debugging."""
        if not self.mcp_client:
            self.logger.warning("MCP client not available for conversation")
            return

        self.state = OrchestratorState.CONVERSING

        try:
            # Start MCP conversation
            async with self.mcp_client.session() as mcp_session_id:
                session.mcp_session_id = mcp_session_id

                # Start conversation
                await self.mcp_client.start_conversation(
                    mcp_session_id,
                    target,
                    error_type.value,
                    {"build_result": build_result}
                )

                # Add context
                await self.mcp_client.add_context(
                    mcp_session_id,
                    "build_output",
                    f"STDOUT:\n{build_result['stdout']}\n\nSTDERR:\n{build_result['stderr']}"
                )

                # Request analysis
                await self.mcp_client.request_analysis(mcp_session_id, "build_failure", "high")

                # Get response
                mcp_response = await self.mcp_client.get_analysis_response(mcp_session_id)

                # Analyze MCP response with LCEL
                conversation_analysis = await self.lcel_engine.analyze_mcp_conversation(
                    session.id,
                    target,
                    "build_failure",
                    mcp_response.__dict__ if hasattr(mcp_response, '__dict__') else {"response": str(mcp_response)},
                    f"Error type: {error_type.value}",
                    build_context.__dict__ if hasattr(build_context, '__dict__') else {"error_type": error_type.value}
                )

                # Generate evidence-based recommendations
                recommendations = await self.lcel_engine.generate_evidence_based_recommendations(
                    build_context.__dict__ if hasattr(build_context, '__dict__') else {"error_type": error_type.value},
                    analysis_result,  # build_analysis
                    conversation_analysis,
                    session.strategy_history  # strategy_history
                )

                session.add_conversation_turn(
                    ConversationTurn.RESPONSE,
                    {
                        "mcp_analysis": conversation_analysis.__dict__ if hasattr(conversation_analysis, '__dict__') else str(conversation_analysis),
                        "recommendations": [rec.__dict__ if hasattr(rec, '__dict__') else str(rec) for rec in recommendations]
                    }
                )

        except Exception as e:
            self.logger.error("MCP conversation failed", error=str(e))
        finally:
            self.state = OrchestratorState.BUILDING

    async def _execute_strategy(self, strategy: BuildStrategy, context: BuildContext) -> bool:
        """Execute the chosen build strategy."""
        self.logger.info("Executing strategy", strategy=strategy.value)

        try:
            if strategy == BuildStrategy.FORWARD:
                return True  # Continue with current approach

            elif strategy == BuildStrategy.RETRY:
                # Clean and retry
                await self._clean_build_artifacts()
                return True

            elif strategy == BuildStrategy.BACKWARD:
                # Build dependencies first
                return await self._build_dependencies(context.target)

            elif strategy == BuildStrategy.NINJA_REBUILD:
                # Rebuild ninja configuration
                return await self._rebuild_ninja_config()

            elif strategy == BuildStrategy.CLEAN_ALL:
                # Nuclear option
                await self._clean_all()
                return True

            elif strategy == BuildStrategy.PARALLEL:
                # Try parallel build
                return await self._try_parallel_build(context.target)

            elif strategy == BuildStrategy.INCREMENTAL:
                # Incremental approach
                return await self._try_incremental_build(context.target)

            else:
                self.logger.warning("Unknown strategy", strategy=strategy.value)
                return False

        except Exception as e:
            self.logger.error("Strategy execution failed", strategy=strategy.value, error=str(e))
            return False

    async def _clean_build_artifacts(self) -> None:
        """Clean build artifacts."""
        # Implementation depends on build system
        pass

    async def _build_dependencies(self, target: str) -> bool:
        """Build dependencies first."""
        # Implementation would analyze dependency graph
        return True

    async def _rebuild_ninja_config(self) -> bool:
        """Rebuild ninja configuration."""
        # Implementation would regenerate build files
        return True

    async def _clean_all(self) -> None:
        """Clean everything."""
        # Nuclear option - clean all build artifacts
        pass

    async def _try_parallel_build(self, target: str) -> bool:
        """Try parallel build approach."""
        return True

    async def _try_incremental_build(self, target: str) -> bool:
        """Try incremental build approach."""
        return True

    async def _perform_health_checks(self) -> None:
        """Perform health checks on all components."""
        try:
            # Check LCEL engine
            lcel_health = await self.lcel_engine.health_check()
            if lcel_health["status"] != "healthy":
                self.logger.warning("LCEL engine health check failed", health=lcel_health)

            # Check quota manager
            quota_stats = self.quota_manager.get_provider_stats()
            available_providers = sum(1 for stats in quota_stats.values() if stats["status"] == "available")
            if available_providers == 0:
                self.logger.warning("No LLM providers available")

            # Check session store
            session_stats = self.session_store.get_stats()
            self.logger.debug("Health check completed",
                            lcel_status=lcel_health.get("status", "unknown"),
                            available_providers=available_providers,
                            active_sessions=session_stats["active_sessions"])

        except Exception as e:
            self.logger.error("Health check failed", error=str(e))

    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status."""
        uptime = time.time() - self.start_time if self.start_time else 0

        return {
            "state": self.state.value,
            "running": self.running,
            "uptime": uptime,
            "current_session": self.current_session.id if self.current_session else None,
            "current_target": self.current_target,
            "iteration_count": self.iteration_count,
            "total_iterations": self.total_iterations,
            "successful_iterations": self.successful_iterations,
            "success_rate": self.successful_iterations / max(1, self.total_iterations),
            "component_status": {
                "mcp_client": "connected" if self.mcp_client else "disconnected",
                "session_store": self.session_store.get_stats(),
                "strategy_manager": self.strategy_manager.get_performance_stats(),
                "lcel_engine": "initialized" if self.lcel_engine else "not_initialized"
            }
        }

    def get_recommendations(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get evidence-based recommendations for a session."""
        if session_id:
            session = self.session_store.get_session_sync(session_id)
            if session:
                return [rec.__dict__ if hasattr(rec, '__dict__') else str(rec) for rec in session.recommendations]
        
        # Return recommendations from current session if no session_id specified
        if self.current_session:
            return [rec.__dict__ if hasattr(rec, '__dict__') else str(rec) for rec in self.current_session.recommendations]
        
        return []

    @asynccontextmanager
    async def iteration_context(self, target: str, max_iterations: int = 10):
        """Context manager for build iterations."""
        try:
            result = await self.run_build_iteration(target, max_iterations)
            yield result
        finally:
            # Cleanup if needed
            pass
