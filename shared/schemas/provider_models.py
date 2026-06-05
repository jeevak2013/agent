from pydantic import BaseModel, Field
from enum import Enum
from typing import List, Dict, Any, Optional, Union
from uuid import UUID
from datetime import datetime


class FinishReason(str, Enum):
    """Standardize provider completion behavior."""

    COMPLETED = "completed"
    STOP = "stop"
    MAX_TOKENS = "max_tokens"
    ERROR = "error"
    TOOL_CALL = "tool_call"
    CONTENT_FILTERED = "content_filtered"
    UNKNOWN = "unknown"


class ProviderHealthStatus(str, Enum):
    """Provider health status values."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class Message(BaseModel):
    """Provider-independent message representation."""

    role: str
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProviderUsage(BaseModel):
    """Track token consumption."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0


class ProviderHealth(BaseModel):
    """Runtime health checking."""

    provider: str
    status: ProviderHealthStatus
    latency_ms: int = 0
    checked_at: datetime = Field(default_factory=datetime.utcnow)
    error: Optional[str] = None


class ProviderRequest(BaseModel):
    """Represents a request sent from Runtime to a provider."""

    request_id: Union[UUID, str]
    task_id: Union[UUID, str]
    execution_id: Union[UUID, str]
    # Allow plain dict messages (role/content/timestamp) for flexibility in runtime
    messages: List[Dict[str, Any]]
    system_prompt: Optional[str] = None
    model: str
    temperature: float = 0.7
    max_tokens: int = 2000
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ProviderResponse(BaseModel):
    """Represents a provider response."""

    response_id: Union[UUID, str]
    request_id: Union[UUID, str]
    content: str
    finish_reason: FinishReason
    usage: ProviderUsage = Field(default_factory=ProviderUsage)
    model: str
    provider: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
