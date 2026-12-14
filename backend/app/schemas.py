"""Pydantic schemas and domain enums for SupportDesk AI."""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class Role(str, Enum):
    EMPLOYEE = "employee"
    AGENT = "agent"


class TicketCategory(str, Enum):
    HARDWARE = "hardware"
    SOFTWARE = "software"
    NETWORK = "network"
    ACCESS = "access"
    FACILITIES = "facilities"
    OTHER = "other"


class TicketPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: Role = Role.EMPLOYEE

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email address")
        return cleaned


class UserLogin(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    id: int
    name: str
    email: str
    role: Role
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=160)
    description: str = Field(..., min_length=8, max_length=3000)
    category: TicketCategory = TicketCategory.OTHER
    priority: TicketPriority = TicketPriority.MEDIUM
    ai_suggested_category: Optional[TicketCategory] = None
    ai_suggested_priority: Optional[TicketPriority] = None
    ai_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    ai_overridden: bool = False


class TicketUpdate(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    category: Optional[TicketCategory] = None


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=2, max_length=1500)


class CommentOut(BaseModel):
    id: int
    ticket_id: int
    author_id: int
    author_name: str
    author_role: Role
    body: str
    created_at: str


class TicketOut(BaseModel):
    id: int
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    sla_due_at: str
    is_overdue: bool
    ai_suggested_category: Optional[TicketCategory] = None
    ai_suggested_priority: Optional[TicketPriority] = None
    ai_confidence: Optional[float] = None
    ai_overridden: bool = False
    created_by: int
    created_by_name: str
    created_at: str
    updated_at: str
    comments: list[CommentOut] = Field(default_factory=list)


class TicketListResponse(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: dict[str, int]


class AITriageRequest(BaseModel):
    title: str = Field(..., min_length=4, max_length=160)
    description: str = Field(..., min_length=8, max_length=3000)


class AITriageResult(BaseModel):
    category: TicketCategory
    priority: TicketPriority
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: str
    suggested_reply: str
    masked_pii_count: int
    masked_preview: str
    model_used: str
    fallback_used: bool
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float


class KBSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(default=3, ge=1, le=5)


class KBHit(BaseModel):
    id: str
    title: str
    category: str
    solution: str
    score: float
    source_type: str


class KBSearchResult(BaseModel):
    query: str
    found: bool
    message: str
    hits: list[KBHit]
    latency_ms: float
    cache_hit: bool = False
    index_source: str = "rebuilt"


class AITelemetryItem(BaseModel):
    id: int
    endpoint: str
    model_used: str
    fallback_used: bool
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    masked_pii_count: int
    created_at: str


class MetricsSummary(BaseModel):
    total_requests: int
    error_requests: int
    api_p50_ms: float
    api_p95_ms: float
    total_ai_calls: int
    fallback_calls: int
    fallback_rate_pct: float
    total_input_tokens: int
    total_output_tokens: int
    total_estimated_cost_usd: float
    ai_p95_ms: float
    recent_ai_logs: list[AITelemetryItem]


class ProblemDetail(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: Optional[str] = None
