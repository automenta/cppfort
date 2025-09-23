"""Smoke tests for lcel_mcp_iterator package."""
import asyncio
from lcel_mcp_iterator.orchestrator import MCPIteratorOrchestrator


async def _run_and_stop():
    orchestrator = MCPIteratorOrchestrator()
    # start in background and stop shortly
    task = asyncio.create_task(orchestrator.start())
    await asyncio.sleep(0.2)
    await orchestrator.stop()
    # allow loop to settle
    await asyncio.sleep(0.05)
    task.cancel()


def test_smoke_event_loop():
    asyncio.run(_run_and_stop())
