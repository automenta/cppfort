"""Trace schemas using Pydantic for validation and serialization."""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, validator
import uuid


class TraceUnit(BaseModel):
    """Atomic debugging unit with comprehensive context capture."""
    
    trace_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    agent_id: str
    trace_type: str = Field(..., description="Type of trace: 'error', 'decision', 'analysis', 'recommendation'")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    duration: float = Field(0.0, ge=0.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    correlation_keys: List[str] = Field(default_factory=list)
    confidence_score: float = Field(0.0, ge=0.0, le=1.0)
    validation_status: str = Field("pending", description="Status: 'pending', 'validated', 'rejected'")
    
    @validator('trace_type')
    def validate_trace_type(cls, v):
        allowed_types = ['error', 'decision', 'analysis', 'recommendation']
        if v not in allowed_types:
            raise ValueError(f'trace_type must be one of {allowed_types}')
        return v
    
    @validator('validation_status')
    def validate_validation_status(cls, v):
        allowed_statuses = ['pending', 'validated', 'rejected']
        if v not in allowed_statuses:
            raise ValueError(f'validation_status must be one of {allowed_statuses}')
        return v
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return self.model_dump_json()
    
    @classmethod
    def from_json(cls, json_str: str):
        """Deserialize from JSON string."""
        return cls.model_validate_json(json_str)


class CorrelationResult(BaseModel):
    """Result of trace correlation analysis."""
    
    correlations: List[Dict[str, Any]]
    confidence: float = Field(..., ge=0.0, le=1.0)
    correlation_type: str
    agents_involved: List[str]


class AnalysisResult(BaseModel):
    """Result of trace analysis."""
    
    patterns: List[Dict[str, Any]]
    error_classification: Optional[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    confidence: float = Field(..., ge=0.0, le=1.0)


class LearningResult(BaseModel):
    """Result of pattern learning from traces."""
    
    model: Dict[str, Any]
    validation: Dict[str, Any]
    patterns: List[Dict[str, Any]]
    confidence: float = Field(..., ge=0.0, le=1.0)