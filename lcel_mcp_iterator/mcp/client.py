"""Async MCP client for communicating with MCP servers."""
import asyncio
import json
import subprocess
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List, AsyncIterator
import orjson
from contextlib import asynccontextmanager

from ..config.logging import get_logger
from ..config.settings import get_settings
# optional lightweight mock server when C++ MCP binary is not available
from . import mock_server
from .protocol import (
    MCPCommandType,
    MCPRequestType,
    MCPResponseType,
    MCPSuccessResponse,
    MCPErrorResponse,
    MCPAnalysisResponse,
    create_mcp_request,
)


class MCPClientError(Exception):
    """Base exception for MCP client errors."""
    pass


class MCPServerNotFoundError(MCPClientError):
    """MCP server executable not found."""
    pass


class MCPCommunicationError(MCPClientError):
    """Communication error with MCP server."""
    pass


class MCPTimeoutError(MCPClientError):
    """MCP operation timed out."""
    pass


class AsyncMCPClient:
    """Async client for communicating with MCP debug servers."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.logger = get_logger("lcel_mcp_iterator.mcp.client")

        # Process management
        self._process: Optional[subprocess.Popen] = None
        self._connected = False
        self._lock = asyncio.Lock()

        # Request/response tracking
        self._pending_requests: Dict[str, asyncio.Future] = {}
        self._response_queue = asyncio.Queue()

        # Background tasks
        self._reader_task: Optional[asyncio.Task] = None
        self._response_processor_task: Optional[asyncio.Task] = None

    async def connect(self) -> None:
        """Connect to the MCP server."""
        async with self._lock:
            if self._connected:
                return
            server_path = Path(self.settings.mcp.server_path)
            # Prefer external binary, but fallback to the lightweight mock when absent
            if server_path.exists():
                self.logger.info("Starting MCP server", server_path=str(server_path))

                try:
                    self._process = subprocess.Popen(
                        [str(server_path)],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        bufsize=0,
                    )

                    # Start background tasks
                    self._reader_task = asyncio.create_task(self._read_responses())
                    self._response_processor_task = asyncio.create_task(self._process_responses())

                    self._connected = True
                    self.logger.info("MCP server connected", pid=self._process.pid)

                except Exception as e:
                    self.logger.error("Failed to start MCP server", error=str(e))
                    await self._cleanup()
                    raise MCPCommunicationError(f"Failed to start MCP server: {e}")
            else:
                # Fallback to in-process mock server for testing and destubbing
                self.logger.info("MCP server binary not found; using mock MCP server for testing", path=str(server_path))
                try:
                    proc = mock_server.ensure_mock_server()
                    self._process = proc
                    # Start background tasks
                    self._reader_task = asyncio.create_task(self._read_responses())
                    self._response_processor_task = asyncio.create_task(self._process_responses())
                    self._connected = True
                    self.logger.info("Mock MCP server connected", pid=getattr(self._process, 'pid', 0))
                except Exception as e:
                    self.logger.error("Failed to start mock MCP server", error=str(e))
                    await self._cleanup()
                    raise MCPCommunicationError(f"Failed to start mock MCP server: {e}")

    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        async with self._lock:
            if not self._connected:
                return

            self.logger.info("Disconnecting from MCP server")
            await self._cleanup()

    async def _cleanup(self) -> None:
        """Clean up resources."""
        self._connected = False

        # Cancel background tasks
        if self._reader_task:
            self._reader_task.cancel()
            try:
                await self._reader_task
            except asyncio.CancelledError:
                pass

        if self._response_processor_task:
            self._response_processor_task.cancel()
            try:
                await self._response_processor_task
            except asyncio.CancelledError:
                pass

        # Terminate process
        if self._process:
            try:
                self._process.terminate()
                await asyncio.wait_for(
                    asyncio.create_task(self._wait_for_process()),
                    timeout=5.0
                )
            except asyncio.TimeoutError:
                self.logger.warning("MCP server did not terminate gracefully, killing")
                self._process.kill()
            except Exception as e:
                self.logger.error("Error terminating MCP server", error=str(e))
            finally:
                self._process = None

        # Cancel pending requests
        for future in self._pending_requests.values():
            if not future.done():
                future.cancel()
        self._pending_requests.clear()

    async def _wait_for_process(self) -> None:
        """Wait for process to terminate."""
        if self._process:
            while self._process.poll() is None:
                await asyncio.sleep(0.1)

    async def _read_responses(self) -> None:
        """Background task to read responses from MCP server."""
        if not self._process or not self._process.stdout:
            return

        try:
            while self._connected and self._process.poll() is None:
                line = await asyncio.get_event_loop().run_in_executor(
                    None, self._process.stdout.readline
                )

                if not line:
                    break

                line = line.strip()
                if line:
                    await self._response_queue.put(line)

        except Exception as e:
            self.logger.error("Error reading MCP responses", error=str(e))
        finally:
            await self._response_queue.put(None)  # Signal end

    async def _process_responses(self) -> None:
        """Background task to process responses from MCP server."""
        try:
            while self._connected:
                line = await self._response_queue.get()
                if line is None:  # End signal
                    break

                try:
                    response_data = orjson.loads(line)
                    await self._handle_response(response_data)
                except json.JSONDecodeError as e:
                    self.logger.warning("Invalid JSON response", line=line, error=str(e))
                except Exception as e:
                    self.logger.error("Error processing response", line=line, error=str(e))

        except Exception as e:
            self.logger.error("Error in response processor", error=str(e))

    async def _handle_response(self, response_data: Dict[str, Any]) -> None:
        """Handle a response from the MCP server."""
        request_id = response_data.get("request_id")

        if request_id and request_id in self._pending_requests:
            future = self._pending_requests.pop(request_id)
            if not future.done():
                try:
                    # Parse response based on type
                    if response_data.get("status") == "error":
                        response = MCPErrorResponse(**response_data)
                    elif response_data.get("cmd") == "analysis_response":
                        response = MCPAnalysisResponse(**response_data)
                    else:
                        response = MCPSuccessResponse(**response_data)

                    future.set_result(response)
                except Exception as e:
                    future.set_exception(MCPCommunicationError(f"Invalid response format: {e}"))
        else:
            # Unsolicited response or broadcast
            self.logger.debug("Received unsolicited response", response=response_data)

    async def send_request(
        self,
        request: MCPRequestType,
        timeout: Optional[float] = None
    ) -> MCPResponseType:
        """Send a request to the MCP server."""
        if not self._connected:
            raise MCPCommunicationError("Not connected to MCP server")

        if timeout is None:
            timeout = self.settings.mcp.timeout

        # Create future for response
        future = asyncio.Future()
        self._pending_requests[request.request_id] = future

        try:
            # Send request
            request_json = request.model_dump_json(exclude_unset=True)
            self.logger.debug("Sending MCP request", cmd=request.cmd, session=getattr(request, 'sess', None))

            if not self._process or not self._process.stdin:
                raise MCPCommunicationError("MCP process not available")

            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: (
                    self._process.stdin.write(request_json + "\n"),
                    self._process.stdin.flush()
                )
            )

            # Wait for response
            response = await asyncio.wait_for(future, timeout=timeout)

            if isinstance(response, MCPErrorResponse):
                raise MCPCommunicationError(f"MCP error: {response.message}")

            self.logger.debug("Received MCP response", cmd=response.cmd, status=response.status)
            return response

        except asyncio.TimeoutError:
            self._pending_requests.pop(request.request_id, None)
            raise MCPTimeoutError(f"MCP request timed out after {timeout}s")
        except Exception as e:
            self._pending_requests.pop(request.request_id, None)
            raise MCPCommunicationError(f"Failed to send MCP request: {e}")

    async def init_session(self, client_name: str = "lcel_mcp_iterator") -> MCPResponseType:
        """Initialize a new MCP session."""
        request = create_mcp_request(MCPCommandType.INIT, client=client_name)
        return await self.send_request(request)

    async def load_source(self, session_id: str, source_path: str, entry_point: str = "main") -> MCPResponseType:
        """Load source file for debugging."""
        request = create_mcp_request(
            MCPCommandType.LOAD,
            sess=session_id,
            source=source_path,
            entry=entry_point
        )
        return await self.send_request(request)

    async def set_breakpoint(self, session_id: str, location: str) -> MCPResponseType:
        """Set a breakpoint."""
        request = create_mcp_request(
            MCPCommandType.BREAK,
            sess=session_id,
            where=location
        )
        return await self.send_request(request)

    async def add_watch(self, session_id: str, expression: str) -> MCPResponseType:
        """Add a watch expression."""
        request = create_mcp_request(
            MCPCommandType.WATCH,
            sess=session_id,
            expr=expression
        )
        return await self.send_request(request)

    async def continue_execution(self, session_id: str) -> MCPResponseType:
        """Continue execution."""
        request = create_mcp_request(MCPCommandType.CONTINUE, sess=session_id)
        return await self.send_request(request)

    async def step_execution(self, session_id: str) -> MCPResponseType:
        """Step execution."""
        request = create_mcp_request(MCPCommandType.STEP, sess=session_id)
        return await self.send_request(request)

    async def teardown_session(self, session_id: str) -> MCPResponseType:
        """Teardown a session."""
        request = create_mcp_request(MCPCommandType.TEARDOWN, sess=session_id)
        return await self.send_request(request)

    async def get_build_agenda(self, session_id: str) -> MCPResponseType:
        """Get build agenda."""
        request = create_mcp_request(MCPCommandType.BUILD_AGENDA, sess=session_id)
        return await self.send_request(request)

    async def get_next_build_target(self, session_id: str) -> MCPResponseType:
        """Get next build target."""
        request = create_mcp_request(MCPCommandType.BUILD_NEXT, sess=session_id)
        return await self.send_request(request)

    # Conversation protocol methods
    async def start_conversation(
        self,
        session_id: str,
        target: str,
        error_type: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> MCPResponseType:
        """Start a conversation for failure analysis."""
        request = create_mcp_request(
            MCPCommandType.START_CONVERSATION,
            sess=session_id,
            target=target,
            error_type=error_type,
            context=context
        )
        return await self.send_request(request)

    async def add_context(self, session_id: str, context_type: str, content: str) -> MCPResponseType:
        """Add context to conversation."""
        request = create_mcp_request(
            MCPCommandType.ADD_CONTEXT,
            sess=session_id,
            type=context_type,
            content=content
        )
        return await self.send_request(request)

    async def request_analysis(
        self,
        session_id: str,
        analysis_type: str = "general",
        priority: str = "medium"
    ) -> MCPResponseType:
        """Request analysis from MCP server."""
        request = create_mcp_request(
            MCPCommandType.REQUEST_ANALYSIS,
            sess=session_id,
            analysis_type=analysis_type,
            priority=priority
        )
        return await self.send_request(request)

    async def get_analysis_response(self, session_id: str) -> MCPResponseType:
        """Get analysis response."""
        request = create_mcp_request(MCPCommandType.GET_RESPONSE, sess=session_id)
        return await self.send_request(request)

    async def end_conversation(self, session_id: str) -> MCPResponseType:
        """End conversation."""
        request = create_mcp_request(MCPCommandType.END_CONVERSATION, sess=session_id)
        return await self.send_request(request)

    @asynccontextmanager
    async def session(self, session_id: Optional[str] = None) -> AsyncIterator[str]:
        """Context manager for MCP session lifecycle."""
        if session_id is None:
            session_id = f"session-{uuid.uuid4()}"

        try:
            await self.init_session()
            self.logger.info("MCP session started", session_id=session_id)
            yield session_id
        finally:
            try:
                await self.teardown_session(session_id)
                self.logger.info("MCP session ended", session_id=session_id)
            except Exception as e:
                self.logger.warning("Error ending MCP session", session_id=session_id, error=str(e))

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()
