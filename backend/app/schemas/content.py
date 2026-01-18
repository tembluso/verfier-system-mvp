"""
Content-related Pydantic schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.content import ContentCategory, ContentStatus, Platform


class ContentCreate(BaseModel):
    original_url: str
    platform: Platform
    platform_id: Optional[str] = None
    author_id: Optional[str] = None
    author_username: Optional[str] = None
    text_content: Optional[str] = None
    media_urls: Optional[List[str]] = None
    timestamp: datetime
    likes: int = 0
    shares: int = 0
    comments: int = 0
    views: int = 0
    geographic_origin: Optional[str] = None
    country_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ContentUpdate(BaseModel):
    """For analyst manual overrides."""
    manual_v_score: Optional[float] = Field(None, ge=0, le=10)
    manual_category: Optional[ContentCategory] = None
    manual_bot_flag: Optional[bool] = None
    status: Optional[ContentStatus] = None
    is_high_priority: Optional[bool] = None


class ContentResponse(BaseModel):
    id: int
    original_url: str
    platform: Platform
    platform_id: Optional[str] = None
    author_id: Optional[str] = None
    author_username: Optional[str] = None
    text_content: Optional[str] = None
    media_urls: Optional[List[str]] = None
    timestamp: datetime

    # Engagement
    likes: int
    shares: int
    comments: int
    views: int

    # Analysis
    v_score: float
    category: ContentCategory
    bot_flag_status: bool
    bot_score: float
    effective_v_score: float
    effective_category: ContentCategory
    effective_bot_flag: bool

    # Geospatial
    geographic_origin: Optional[str] = None
    country_code: Optional[str] = None
    regional_v_score: float

    # Fact-check
    fact_check_status: Optional[str] = None
    fact_check_source: Optional[str] = None

    # Status
    status: ContentStatus
    is_high_priority: bool
    is_archived: bool

    # Manual overrides
    manual_v_score: Optional[float] = None
    manual_category: Optional[ContentCategory] = None
    manual_bot_flag: Optional[bool] = None

    # Timestamps
    collected_at: datetime
    analyzed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ContentFilter(BaseModel):
    platform: Optional[Platform] = None
    category: Optional[ContentCategory] = None
    min_v_score: Optional[float] = Field(None, ge=0, le=10)
    max_v_score: Optional[float] = Field(None, ge=0, le=10)
    bot_flagged: Optional[bool] = None
    status: Optional[ContentStatus] = None
    is_high_priority: Optional[bool] = None
    country_code: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    search_text: Optional[str] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class NoteCreate(BaseModel):
    content_id: int
    note_text: str = Field(..., min_length=1)


class NoteResponse(BaseModel):
    id: int
    content_id: int
    author_id: int
    author_name: Optional[str] = None
    note_text: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PropagationLinkResponse(BaseModel):
    id: int
    content_id: int
    parent_content_id: Optional[int] = None
    spread_chain_info: Optional[str] = None
    shared_url: Optional[str] = None
    platform_source: Optional[Platform] = None
    detected_at: datetime

    class Config:
        from_attributes = True


class TrendSnapshotResponse(BaseModel):
    id: int
    content_id: int
    v_score_snapshot: float
    growth_rate: float
    likes_snapshot: int
    shares_snapshot: int
    comments_snapshot: int
    timestamp: datetime

    class Config:
        from_attributes = True
