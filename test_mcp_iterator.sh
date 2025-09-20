#!/bin/bash
# Test the MCP build iterator with stage1

MCP_SERVER="src/main/cpp2/stage1/parts/mcp_debug_server/build/mcp_debug_server"

# Test build iterator commands - MCP server reads from stdin
echo "Testing MCP build iterator..."
{
    echo '{"cmd":"init"}'
    echo '{"cmd":"build_agenda","sess":"sess-1"}'
    echo '{"cmd":"build_next","sess":"sess-1"}'
    echo '{"cmd":"build_next","sess":"sess-1"}'
    echo '{"cmd":"teardown","sess":"sess-1"}'
} | $MCP_SERVER