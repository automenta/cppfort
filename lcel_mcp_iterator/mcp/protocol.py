"""MCP protocol helpers and schemas."""
from enum import Enum
from typing import Dict, Any, Optional, List, Union
from pydantic import BaseModel, Field
import uuid
from datetime import datetime


class MCPCommandType(str, Enum):
    """MCP command types."""
    INIT = "init"
    LOAD = "load"
    BREAK = "break"
    WATCH = "watch"
    CONTINUE = "continue"
    STEP = "step"
    TEARDOWN = "teardown"
    BUILD_AGENDA = "build_agenda"
    BUILD_NEXT = "build_next"

    # Conversation protocol commands
    START_CONVERSATION = "start_conversation"
    ADD_CONTEXT = "add_context"
    REQUEST_ANALYSIS = "request_analysis"
    GET_RESPONSE = "get_response"
    END_CONVERSATION = "end_conversation"


class MCPStatus(str, Enum):
    """MCP response status."""
    OK = "ok"
    ERROR = "error"


class MCPRequest(BaseModel):
    """Base MCP request."""
    cmd: MCPCommandType
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MCPInitRequest(MCPRequest):
    """Initialize MCP session."""
    cmd: MCPCommandType = MCPCommandType.INIT
    client: str = Field(default="lcel_mcp_iterator")
    features: List[str] = Field(default=["stepping", "watches", "agenda", "conversation"])


class MCPLoadRequest(MCPRequest):
    """Load source for debugging."""
    cmd: MCPCommandType = MCPCommandType.LOAD
    sess: str
    source: str
    entry: str


class MCPBreakRequest(MCPRequest):
    """Set breakpoint."""
    cmd: MCPCommandType = MCPCommandType.BREAK
    sess: str
    where: str


class MCPWatchRequest(MCPRequest):
    """Add watch expression."""
    cmd: MCPCommandType = MCPCommandType.WATCH
    sess: str
    expr: str


class MCPContinueRequest(MCPRequest):
    """Continue execution."""
    cmd: MCPCommandType = MCPCommandType.CONTINUE
    sess: str


class MCPStepRequest(MCPRequest):
    """Step execution."""
    cmd: MCPCommandType = MCPCommandType.STEP
    sess: str


class MCPTeardownRequest(MCPRequest):
    """Teardown session."""
    cmd: MCPCommandType = MCPCommandType.TEARDOWN
    sess: str


class MCPBuildAgendaRequest(MCPRequest):
    """Request build agenda."""
    cmd: MCPCommandType = MCPCommandType.BUILD_AGENDA
    sess: str


class MCPBuildNextRequest(MCPRequest):
    """Get next build target."""
    cmd: MCPCommandType = MCPCommandType.BUILD_NEXT
    sess: str


class MCPStartConversationRequest(MCPRequest):
    """Start conversation for failure analysis."""
    cmd: MCPCommandType = MCPCommandType.START_CONVERSATION
    sess: str
    target: str
    error_type: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class MCPAddContextRequest(MCPRequest):
    """Add context to conversation."""
    cmd: MCPCommandType = MCPCommandType.ADD_CONTEXT
    sess: str
    type: str
    content: str


class MCPRequestAnalysisRequest(MCPRequest):
    """Request analysis from MCP server."""
    cmd: MCPCommandType = MCPCommandType.REQUEST_ANALYSIS
    sess: str
    analysis_type: str = "general"
    priority: str = "medium"


class MCPGetResponseRequest(MCPRequest):
    """Get analysis response."""
    cmd: MCPCommandType = MCPCommandType.GET_RESPONSE
    sess: str


class MCPEndConversationRequest(MCPRequest):
    """End conversation."""
    cmd: MCPCommandType = MCPCommandType.END_CONVERSATION
    sess: str


class MCPResponse(BaseModel):
    """Base MCP response."""
    status: MCPStatus
    cmd: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = None


class MCPSuccessResponse(MCPResponse):
    """Successful MCP response."""
    status: MCPStatus = MCPStatus.OK
    sess: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class MCPErrorResponse(MCPResponse):
    """Error MCP response."""
    status: MCPStatus = MCPStatus.ERROR
    message: str
    error_code: Optional[str] = None


class MCPAnalysisResponse(MCPResponse):
    """Analysis response from conversation protocol."""
    status: MCPStatus = MCPStatus.OK
    cmd: str = "analysis_response"
    analysis: Dict[str, Any]


# Type unions for request/response handling
MCPRequestType = Union[
    MCPInitRequest,
    MCPLoadRequest,
    MCPBreakRequest,
    MCPWatchRequest,
    MCPContinueRequest,
    MCPStepRequest,
    MCPTeardownRequest,
    MCPBuildAgendaRequest,
    MCPBuildNextRequest,
    MCPStartConversationRequest,
    MCPAddContextRequest,
    MCPRequestAnalysisRequest,
    MCPGetResponseRequest,
    MCPEndConversationRequest,
]

MCPResponseType = Union[
    MCPSuccessResponse,
    MCPErrorResponse,
    MCPAnalysisResponse,
]


def create_mcp_request(cmd: MCPCommandType, **kwargs) -> MCPRequestType:
    """Factory function to create MCP requests."""
    request_classes = {
        MCPCommandType.INIT: MCPInitRequest,
        MCPCommandType.LOAD: MCPLoadRequest,
        MCPCommandType.BREAK: MCPBreakRequest,
        MCPCommandType.WATCH: MCPWatchRequest,
        MCPCommandType.CONTINUE: MCPContinueRequest,
        MCPCommandType.STEP: MCPStepRequest,
        MCPCommandType.TEARDOWN: MCPTeardownRequest,
        MCPCommandType.BUILD_AGENDA: MCPBuildAgendaRequest,
        MCPCommandType.BUILD_NEXT: MCPBuildNextRequest,
        MCPCommandType.START_CONVERSATION: MCPStartConversationRequest,
        MCPCommandType.ADD_CONTEXT: MCPAddContextRequest,
        MCPCommandType.REQUEST_ANALYSIS: MCPRequestAnalysisRequest,
        MCPCommandType.GET_RESPONSE: MCPGetResponseRequest,
        MCPCommandType.END_CONVERSATION: MCPEndConversationRequest,
    }

    request_class = request_classes.get(cmd)
    if not request_class:
        raise ValueError(f"Unknown command type: {cmd}")

    return request_class(**kwargs)
