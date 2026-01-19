"""
Dashboard-related Pydantic schemas.
"""
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime


class TopicMetric(BaseModel):
    topic_id: int
    topic_name: str
    content_count: int
    average_v_score: float
    trend: str  # "up", "down", "stable"


class DashboardMetrics(BaseModel):
    total_content_collected: int
    total_high_v_score_content: int
    total_bot_flagged_content: int
    content_collected_today: int
    average_v_score: float
    top_trending_topics: List[TopicMetric]
    content_by_platform: Dict[str, int]
    content_by_category: Dict[str, int]
    alerts_count: int
    pending_assignments: int


class TrendDataPoint(BaseModel):
    timestamp: datetime
    v_score: float
    count: int


class TrendData(BaseModel):
    topic_id: Optional[int] = None
    topic_name: Optional[str] = None
    data_points: List[TrendDataPoint]
    aggregate_data_points: List[TrendDataPoint]


class GeospatialDataPoint(BaseModel):
    country_code: str
    country_name: str
    latitude: float
    longitude: float
    v_score: float
    content_count: int


class GeospatialData(BaseModel):
    data_points: List[GeospatialDataPoint]
    total_countries: int
    highest_v_score_country: Optional[str] = None
    most_content_country: Optional[str] = None


class AnalystActivityMetric(BaseModel):
    analyst_id: int
    analyst_name: str
    cases_reviewed: int
    classification_overrides: int
    notes_created: int
    average_review_time_minutes: float


class WeeklySummary(BaseModel):
    week_start: datetime
    week_end: datetime
    total_content_reviewed: int
    total_cases_created: int
    analyst_activities: List[AnalystActivityMetric]


class GeoContentResponse(BaseModel):
    id: int
    title: str
    latitude: float
    longitude: float
    vscore: float
    platform: str
    classification: List[str]
    location_name: Optional[str] = None

