"""Tests for Cpp2-specific trace fields."""

import pytest
from datetime import datetime
from lcel_mcp_iterator.trace.schemas import TraceUnit, TraceType, ValidationStatus
from lcel_mcp_iterator.trace.collector import TraceCollector

@pytest.fixture
def collector():
    """Fixture for collector."""
    return TraceCollector(session_id="test_session")

def test_cpp2_fields_serialization(collector):
    """Test serialization with Cpp2 fields."""
    # Create trace with Cpp2 fields
    tokens = [{"type": "IDENT", "value": "namespace", "line": 1}]
    ast = {"node_type": "NamespaceDecl", "name": "test_ns"}
    emissions = ["namespace test_ns { }"]
    hashes = {"lexer": "abc123", "parser": "def456"}

    trace = await collector.create_trace_unit(
        agent_id="cpp2_agent",
        trace_type=TraceType.OBSERVATION,
        content="Cpp2 trace",
        cpp2_tokens=tokens,
        cpp2_ast=ast,
        cpp2_emissions=emissions,
        cpp2_hashes=hashes
    )

    # Serialize
    json_str = trace.to_json()
    assert '"tokens"' in json_str
    assert '"ast_nodes"' in json_str
    assert '"emissions"' in json_str
    assert '"merkle_hashes"' in json_str

    # Deserialize
    deserialized = TraceUnit.from_json(json_str)
    assert deserialized.tokens == tokens
    assert deserialized.ast_nodes == ast
    assert deserialized.emissions == emissions
    assert deserialized.merkle_hashes == hashes

def test_cpp2_collector_integration(collector):
    """Test collector with Cpp2 trace."""
    # Use cpp2 collect method
    tokens = [{"type": "KEYWORD", "value": "struct", "line": 5}]
    ast = {"node_type": "StructDecl", "fields": []}
    emission = "struct Test { };"
    hash_val = "789ghi"

    trace = await collector.collect_cpp2_trace(
        agent_id="emitter_agent",
        stage="emitter",
        tokens=tokens,
        ast=ast,
        emission=emission,
        merkle_hash=hash_val
    )

    assert trace.tokens == tokens
    assert trace.ast_nodes == ast
    assert trace.emissions == [f"emitter: {emission}"]
    assert trace.merkle_hashes == {"emitter": hash_val}
    assert trace.trace_type == TraceType.OBSERVATION
    assert trace.validation_status == ValidationStatus.VALIDATED

def test_cpp2_methods(collector):
    """Test Cpp2 specific methods."""
    trace = await collector.create_trace_unit(
        agent_id="test_agent",
        trace_type=TraceType.ANALYSIS
    )

    # Test methods
    tokens = [{"type": "PUNCT", "value": "{", "line": 10}]
    trace.set_tokens(tokens)
    assert trace.tokens == tokens

    ast = {"node_type": "Block", "statements": []}
    trace.set_ast_nodes(ast)
    assert trace.ast_nodes == ast

    trace.add_emission("parser", "int x = 5;")
    assert trace.emissions == ["parser: int x = 5;"]

    hashes = {"stage0": "123abc"}
    trace.set_merkle_hashes(hashes)
    assert trace.merkle_hashes == hashes

def test_no_regression_general_trace(collector):
    """Test general trace still works without Cpp2 fields."""
    trace = await collector.create_trace_unit(
        agent_id="general_agent",
        trace_type=TraceType.DECISION,
        content="General decision"
    )

    json_str = trace.to_json()
    assert '"tokens"' not in json_str  # Optional, not present
    assert '"content"' in json_str

    deserialized = TraceUnit.from_json(json_str)
    assert deserialized.content == "General decision"
    assert deserialized.tokens is None

@pytest.mark.asyncio
async def test_performance_with_cpp2(collector):
    """Test performance with Cpp2 fields (basic benchmark)."""
    import time

    # Baseline without Cpp2
    start = time.time()
    for _ in range(100):
        trace = await collector.create_trace_unit("perf_agent", TraceType.OBSERVATION)
        await collector.collect_trace(trace)
    baseline = time.time() - start

    # With Cpp2
    start = time.time()
    tokens = [{"type": "TEST", "value": "perf"}]
    ast = {"node": "test"}
    for _ in range(100):
        trace = await collector.create_trace_unit(
            "perf_cpp2", TraceType.OBSERVATION,
            cpp2_tokens=tokens,
            cpp2_ast=ast
        )
        await collector.collect_trace(trace)
    cpp2_time = time.time() - start

    # Check <5% degradation
    degradation = (cpp2_time - baseline) / baseline
    assert degradation < 0.05, f"Degradation {degradation:.2%} exceeds 5%"