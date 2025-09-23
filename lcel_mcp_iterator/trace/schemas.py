from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import uuid
from enum import Enum
import json

class TraceType(str, Enum):
    """Enum for trace types."""
    ERROR = "error"
    ANALYSIS = "analysis"
    DECISION = "decision"
    OBSERVATION = "observation"
    VALIDATION = "validation"

class ValidationStatus(str, Enum):
    """Enum for validation status."""
    PENDING = "pending"
    VALIDATED = "validated"
    FAILED = "failed"
    SKIPPED = "skipped"

class TraceUnit(BaseModel):
    """Enhanced TraceUnit schema with Cpp2-specific fields."""
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    agent_id: str
    trace_type: TraceType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    duration: float = 0.0
    content: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    correlation_keys: List[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0, default=1.0)
    validation_status: ValidationStatus = ValidationStatus.PENDING
    
    # Cpp2-specific fields
    tokens: Optional[List[Dict[str, Any]]] = None  # List of token dicts {'type': str, 'value': str, 'line': int, etc.}
    ast_nodes: Optional[Dict[str, Any]] = None  # JSON-serialized AST nodes
    emissions: Optional[List[str]] = None  # List of emitted code snippets per stage
    merkle_hashes: Optional[Dict[str, str]] = None  # Dict of stage to Merkle hash

    class Config:
        arbitrary_types_allowed = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    def to_json(self) -> str:
        """Serialize to JSON string."""
        return self.model_dump_json()

    @classmethod
    def from_json(cls, json_str: str) -> 'TraceUnit':
        """Deserialize from JSON string."""
        data = json.loads(json_str)
        return cls(**data)

    def update_duration(self, end_time: datetime):
        """Update duration based on end time."""
        self.duration = (end_time - self.timestamp).total_seconds()
        return self

    def set_validation_status(self, status: ValidationStatus):
        """Set validation status."""
        self.validation_status = status
        return self

    def add_correlation_key(self, key: str):
        """Add a correlation key."""
        if key not in self.correlation_keys:
            self.correlation_keys.append(key)
        return self

    def add_metadata(self, key: str, value: Any):
        """Add metadata."""
        self.metadata[key] = value
        return self

    # Cpp2 specific methods
    def set_tokens(self, tokens: List[Dict[str, Any]]):
        """Set Cpp2 tokens."""
        self.tokens = tokens
        return self

    def set_ast_nodes(self, ast: Dict[str, Any]):
        """Set serialized AST nodes."""
        self.ast_nodes = ast
        return self

    def add_emission(self, stage: str, code: str):
        """Add emission for a stage."""
        if self.emissions is None:
            self.emissions = []
        self.emissions.append(f"{stage}: {code}")
        return self

    def set_merkle_hashes(self, hashes: Dict[str, str]):
        """Set Merkle hashes for stages."""
        self.merkle_hashes = hashes
        return self

# Additional models for completeness
class CorrelationResult(BaseModel):
    """Result of trace correlation."""
    correlated_traces: List[TraceUnit]
    correlation_score: float
    matched_keys: List[str]

class AnalysisResult(BaseModel):
    """Result of trace analysis."""
    insights: List[str]
    recommendations: List[str]
    confidence: float

class LearningResult(BaseModel):
    """Result of learning from traces."""
    learned_patterns: Dict[str, Any]
    improvement_suggestions: List[str]
    applied_changes: bool