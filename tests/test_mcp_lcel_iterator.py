import json
import os
import tempfile
from mcp_lcel_iterator import LCELIterator, LCELAnalyzer, MCPClient, MCPResponse


def test_analyzer_http_fallback(monkeypatch):
    # Simulate requests.post returning a predictable JSON
    class DummyResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    def fake_post(url, headers=None, json=None, timeout=30):
        return DummyResp({
            "choices": [{"message": {"content": '{"grammar_fixes": ["fixA"], "priority": "high"}'}}]
        })

    monkeypatch.setattr('mcp_lcel_iterator.requests.post', fake_post)

    analyzer = LCELAnalyzer(api_key="testkey", endpoint="https://example.invalid")
    result = analyzer.analyze_failure("tgt", "some error log", {})
    assert isinstance(result, dict)
    # Should return parsed JSON
    assert 'grammar_fixes' in result or 'raw' in result


def test_mcp_client_runs(tmp_path, monkeypatch):
    # Create a fake MCP server script that echoes JSON lines
    server = tmp_path / "fake_mcp.sh"
    server.write_text("""#!/bin/bash
while read line; do
  echo '{"cmd":"ok","echo":'\"$line\"'}'
done
""")
    server.chmod(0o755)

    client = MCPClient(str(server), timeout=5)
    resp = client.run_commands(['{"cmd":"init"}', '{"cmd":"ping"}'])
    assert isinstance(resp, MCPResponse)
    assert len(resp.raw_lines) >= 2


def test_iterator_log_analysis(tmp_path, monkeypatch):
    # Create small log file
    lf = tmp_path / "test.log"
    lf.write_text("error: something failed\nmore details")

    # Monkeypatch analyzer to avoid network
    class DummyAnalyzer:
        def analyze_failure(self, target, error_log, context=None):
            return {"grammar_fixes": ["fix1"], "priority": "medium"}

    it = LCELIterator(mcp_server_path=str(tmp_path / "nonexistent"), analyzer=DummyAnalyzer())
    res = it.run_analysis_for_logfile(str(lf))
    assert res["target"] == "test"
    assert "analysis" in res
