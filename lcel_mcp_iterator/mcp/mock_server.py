"""Lightweight in-process MCP mock server used for tests and when C++ server is absent.

This mock implements a minimal line-oriented JSON request/response protocol compatible
with the AsyncMCPClient expectations (it exposes a Popen-like interface with stdin/stdout
read/write semantics via asyncio subprocess pipes). It supports a small set of commands
used by the iterator: init, request_analysis, get_response, teardown and conversation helpers.
"""
import asyncio
import json
import uuid
from typing import Dict, Any, Optional


class MockMCPProcess:
    """A simple in-process mock that mimics a subprocess with stdin/stdout file-like APIs.

    We provide synchronous .stdin.write/.flush and a .stdout.readline used via run_in_executor
    in the client. For simplicity the implementation uses asyncio queues and blocking wrappers.
    """
    def __init__(self):
        self._in_q: asyncio.Queue = asyncio.Queue()
        self._out_q: asyncio.Queue = asyncio.Queue()
        self.pid = 12345
        self._running = True

    # Methods the client expects
    @property
    def stdin(self):
        return self

    @property
    def stdout(self):
        return self

    def write(self, data: str):
        # called from thread pool executor; push into queue
        # strip trailing newline handling done by client
        asyncio.get_event_loop().call_soon_threadsafe(self._in_q.put_nowait, data)

    def flush(self):
        return None

    def poll(self):
        return None if self._running else 0

    def kill(self):
        self._running = False

    def terminate(self):
        self._running = False

    # synchronous readline wrapper used by client via run_in_executor
    def readline(self) -> str:
        # block until a line is available from the output queue
        loop = asyncio.get_event_loop()
        try:
            line = loop.run_until_complete(self._out_q.get())
        except Exception:
            return ""
        return line + "\n"

    # Methods for the mock driver to enqueue responses
    async def _put_out(self, obj: Dict[str, Any]):
        await self._out_q.put(json.dumps(obj))


class MockMCPServer:
    def __init__(self):
        self._proc = MockMCPProcess()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def process(self) -> MockMCPProcess:
        return self._proc

    # Simple handler to respond to requests placed into proc._in_q
    async def run(self):
        proc = self._proc
        while proc._running:
            try:
                raw = await proc._in_q.get()
            except asyncio.CancelledError:
                break

            data = raw.strip()
            if not data:
                continue

            try:
                obj = json.loads(data)
            except Exception:
                # ignore malformed
                continue

            # Minimal command handling
            cmd = obj.get("cmd")
            req_id = obj.get("request_id") or str(uuid.uuid4())

            if cmd == "init":
                sid = obj.get("client", "mock-client") + "-" + str(uuid.uuid4())
                self._sessions[sid] = {"id": sid, "conversations": []}
                await proc._put_out({"request_id": req_id, "cmd": "init", "status": "ok", "sess": sid})

            elif cmd == "request_analysis":
                # produce a canned analysis response available via get_response
                sess = obj.get("sess")
                analysis = {"summary": "mock analysis", "details": "No real analysis performed."}
                # store as pending analysis on session
                if sess in self._sessions:
                    self._sessions[sess]["pending"] = analysis
                await proc._put_out({"request_id": req_id, "cmd": "request_analysis", "status": "ok"})

            elif cmd == "get_response":
                sess = obj.get("sess")
                analysis = self._sessions.get(sess, {}).pop("pending", None)
                if analysis is None:
                    # return empty waiting response
                    await proc._put_out({"request_id": req_id, "cmd": "analysis_response", "status": "ok", "response": {"success": True, "note": "no-analysis"}})
                else:
                    await proc._put_out({"request_id": req_id, "cmd": "analysis_response", "status": "ok", "response": analysis})

            elif cmd == "teardown":
                sess = obj.get("sess")
                if sess in self._sessions:
                    del self._sessions[sess]
                await proc._put_out({"request_id": req_id, "cmd": "teardown", "status": "ok"})

            else:
                # generic success
                await proc._put_out({"request_id": req_id, "cmd": cmd or "unknown", "status": "ok"})

        # end loop


_GLOBAL_MOCK_SERVER: Optional[MockMCPServer] = None

def ensure_mock_server() -> MockMCPProcess:
    global _GLOBAL_MOCK_SERVER
    if _GLOBAL_MOCK_SERVER is None:
        _GLOBAL_MOCK_SERVER = MockMCPServer()
        # schedule the server runner
        asyncio.get_event_loop().create_task(_GLOBAL_MOCK_SERVER.run())
    return _GLOBAL_MOCK_SERVER.process()
