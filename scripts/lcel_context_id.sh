#!/bin/bash
# LCEL Context-ID Generator for Turn-Taking Cooperative Dialog
# Uses MCP globs to create unique context identifiers

MCP_GLOB="${MCP_GLOB:-*.cpp2}"
TIMESTAMP=$(date +%s%N)
SESSION_FILES=$(ls $MCP_GLOB 2>/dev/null | wc -l)
CONTEXT_ID="lcel-$(echo $TIMESTAMP | md5sum | cut -d' ' -f1 | head -c8)-s$SESSION_FILES"
echo "{\"context_id\":\"$CONTEXT_ID\",\"turn\":0,\"cooperative\":true,\"mcp_glob\":\"$MCP_GLOB\"}"