"""
Monitoring-related Pydantic schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.content import Platform
from app.models.monitoring import ConnectionStatus


class MonitoringTopicCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
    phrases: Optional[List[str]] = None
    hashtags: Optional[List[str]] = None
    priority: int = Field(5, ge=1, le=10)
    is_active: bool = True


class MonitoringTopicUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
    phrases: Optional[List[str]] = None
    hashtags: Optional[List[str]] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    is_active: Optional[bool] = None


class MonitoringTopicResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
    phrases: Optional[List[str]] = None
    hashtags: Optional[List[str]] = None
    is_active: bool
    priority: int
    total_content_collected: int
    average_v_score: float
    last_spike_detected: Optional[datetime] = None
    created_by: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PlatformConnectionCreate(BaseModel):
    platform: Platform
    name: str
    api_endpoint: Optional[str] = None
    credentials: Optional[str] = None  # JSON string (would be encrypted in production)
    is_enabled: bool = False


class PlatformConnectionUpdate(BaseModel):
    name: Optional[str] = None
    api_endpoint: Optional[str] = None
    credentials: Optional[str] = None
    is_enabled: Optional[bool] = None


class PlatformConnectionResponse(BaseModel):
    id: int
    platform: Platform
    name: str
    status: ConnectionStatus
    is_enabled: bool
    latency_ms: float
    error_rate: float
    last_successful_fetch: Optional[datetime] = None
    last_error_message: Optional[str] = None
    rate_limit_remaining: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PlatformHealthResponse(BaseModel):
    platform: Platform
    status: ConnectionStatus
    latency_ms: float
    error_rate: float
    last_successful_fetch: Optional[datetime] = None
    requests_last_hour: int = 0
    errors_last_hour: int = 0
