"""
Dashboard and analytics routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from app.core.database import get_db
from app.services.analysis_manager import AnalysisManager
from app.services.workflow_manager import WorkflowManager
from app.models.user import User
from app.models.content import Content, ContentCategory, Platform
from app.models.monitoring import MonitoringTopic
from app.core.config import settings
from app.schemas.dashboard import (
    DashboardMetrics, TrendData, TrendDataPoint,
    GeospatialData, GeospatialDataPoint, TopicMetric,
    GeoContentResponse
)
from app.api.deps import get_current_user, get_analyst_user, get_supervisor_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/metrics", response_model=DashboardMetrics)
async def get_dashboard_metrics(
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard summary metrics."""
    # Total content
    total_result = await db.execute(
        select(func.count(Content.id))
    )
    total_content = total_result.scalar()

    # High V-Score content
    high_v_result = await db.execute(
        select(func.count(Content.id))
        .where(Content.v_score >= settings.VIRALITY_THRESHOLD_HIGH)
    )
    total_high_v_score = high_v_result.scalar()

    # Bot flagged content
    bot_result = await db.execute(
        select(func.count(Content.id))
        .where(Content.bot_flag_status == True)
    )
    total_bot_flagged = bot_result.scalar()

    # Content collected today
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_result = await db.execute(
        select(func.count(Content.id))
        .where(Content.collected_at >= today_start)
    )
    content_today = today_result.scalar()

    # Average V-Score
    avg_result = await db.execute(
        select(func.avg(Content.v_score))
    )
    average_v_score = avg_result.scalar() or 0

    # Content by platform
    platform_result = await db.execute(
        select(Content.platform, func.count(Content.id))
        .group_by(Content.platform)
    )
    content_by_platform = {row[0].value: row[1] for row in platform_result}

    # Content by category
    category_result = await db.execute(
        select(Content.category, func.count(Content.id))
        .group_by(Content.category)
    )
    content_by_category = {row[0].value: row[1] for row in category_result}

    # Top trending topics
    topics_result = await db.execute(
        select(MonitoringTopic)
        .where(MonitoringTopic.is_active == True)
        .order_by(MonitoringTopic.average_v_score.desc())
        .limit(5)
    )
    topics = topics_result.scalars().all()

    top_topics = [
        TopicMetric(
            topic_id=t.id,
            topic_name=t.name,
            content_count=t.total_content_collected,
            average_v_score=round(t.average_v_score, 2),
            trend="up" if t.average_v_score > 5 else "stable"
        )
        for t in topics
    ]

    # Alerts count
    workflow_manager = WorkflowManager(db)
    alerts_count = await workflow_manager.get_unread_alerts_count()

    # Pending assignments
    pending_assignments = await workflow_manager.get_pending_assignments_count()

    return DashboardMetrics(
        total_content_collected=total_content,
        total_high_v_score_content=total_high_v_score,
        total_bot_flagged_content=total_bot_flagged,
        content_collected_today=content_today,
        average_v_score=round(average_v_score, 2),
        top_trending_topics=top_topics,
        content_by_platform=content_by_platform,
        content_by_category=content_by_category,
        alerts_count=alerts_count,
        pending_assignments=pending_assignments,
    )


@router.get("/trends")
async def get_trend_data(
    topic_id: Optional[int] = None,
    hours: int = Query(168, ge=1, le=720),  # Default 7 days, max 30 days
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get trend data for charts."""
    since = datetime.utcnow() - timedelta(hours=hours)

    # Build query
    query = select(
        func.strftime('%Y-%m-%d %H:00', Content.collected_at).label('hour'),
        func.avg(Content.v_score).label('avg_v_score'),
        func.count(Content.id).label('count')
    ).where(Content.collected_at >= since)

    query = query.group_by('hour').order_by('hour')

    result = await db.execute(query)

    data_points = [
        {
            "timestamp": row.hour,
            "v_score": round(row.avg_v_score, 2),
            "count": row.count
        }
        for row in result
    ]

    # If topic_id provided, get topic-specific data
    topic_data = None
    if topic_id:
        analysis_manager = AnalysisManager(db)
        topic_data = await analysis_manager.get_topic_trends(topic_id, hours)

    return {
        "aggregate_data_points": data_points,
        "topic_data": topic_data,
    }


@router.get("/geospatial", response_model=GeospatialData)
async def get_geospatial_data(
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get geospatial data for heat map."""
    analysis_manager = AnalysisManager(db)
    data_points = await analysis_manager.get_geospatial_data()

    geo_points = [
        GeospatialDataPoint(
            country_code=dp["country_code"],
            country_name=dp["country_name"],
            latitude=dp["latitude"],
            longitude=dp["longitude"],
            v_score=dp["v_score"],
            content_count=dp["content_count"],
        )
        for dp in data_points
    ]

    # Find highest V-Score and most content countries
    highest_v_score_country = None
    most_content_country = None

    if geo_points:
        highest_v_score_country = max(geo_points, key=lambda x: x.v_score).country_name
        most_content_country = max(geo_points, key=lambda x: x.content_count).country_name

    return GeospatialData(
        data_points=geo_points,
        total_countries=len(geo_points),
        highest_v_score_country=highest_v_score_country,
        most_content_country=most_content_country,
    )


@router.get("/geospatial/{country_code}/content")
async def get_country_content(
    country_code: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get content for a specific country."""
    result = await db.execute(
        select(Content)
        .where(Content.country_code == country_code.upper())
        .order_by(Content.v_score.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    contents = result.scalars().all()

    return [
        {
            "id": c.id,
            "text_content": c.text_content[:200] if c.text_content else None,
            "v_score": c.v_score,
            "platform": c.platform.value,
            "category": c.category.value,
            "timestamp": c.timestamp.isoformat(),
        }
        for c in contents
    ]


@router.get("/geo", response_model=List[GeoContentResponse])
async def get_dashboard_geo(
    min_vscore: int = Query(0, ge=0, le=100),
    platform: str = Query("all"),
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get geospatial data for the map component."""
    
    query = select(Content).where(
        Content.latitude.isnot(None),
        Content.longitude.isnot(None)
    )

    if min_vscore > 0:
        query = query.where(Content.v_score >= min_vscore)
    
    if platform != "all":
        # Case insensitive platform match or match enum value
        try:
            platform_enum = Platform(platform.lower())
            query = query.where(Content.platform == platform_enum)
        except ValueError:
            pass # Ignore invalid platform filter

    # Limit to avoid overloading map
    query = query.limit(500)
    
    result = await db.execute(query)
    contents = result.scalars().all()
    
    return [
        GeoContentResponse(
            id=c.id,
            title=c.text_content[:50] + "..." if c.text_content else "No Title",
            latitude=c.latitude,
            longitude=c.longitude,
            vscore=c.v_score,
            platform=c.platform.value,
            classification=[c.category.value] if c.category else ["uncategorized"],
            location_name=c.geographic_origin
        )
        for c in contents
    ]


@router.get("/geospatial/export")
async def export_geospatial_data(
    format: str = Query("csv", regex="^(csv|geojson)$"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Export geospatial data in CSV or GeoJSON format."""
    query = select(
        Content.country_code,
        Content.geographic_origin,
        func.avg(Content.latitude).label("lat"),
        func.avg(Content.longitude).label("lng"),
        func.avg(Content.v_score).label("avg_v_score"),
        func.count(Content.id).label("count")
    ).where(Content.country_code.isnot(None))

    if start_date:
        query = query.where(Content.collected_at >= start_date)
    if end_date:
        query = query.where(Content.collected_at <= end_date)

    query = query.group_by(Content.country_code, Content.geographic_origin)

    result = await db.execute(query)
    data = result.fetchall()

    if format == "geojson":
        features = []
        for row in data:
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [row.lng, row.lat]
                },
                "properties": {
                    "country_code": row.country_code,
                    "country_name": row.geographic_origin,
                    "v_score": round(row.avg_v_score, 2),
                    "content_count": row.count,
                }
            })

        return {
            "type": "FeatureCollection",
            "features": features,
        }

    else:  # CSV format
        csv_data = "country_code,country_name,latitude,longitude,v_score,content_count\n"
        for row in data:
            csv_data += f"{row.country_code},{row.geographic_origin},{row.lat},{row.lng},{round(row.avg_v_score, 2)},{row.count}\n"

        return {
            "format": "csv",
            "data": csv_data,
        }


@router.get("/activity-summary")
async def get_activity_summary(
    days: int = Query(7, ge=1, le=30),
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Get activity summary for supervisors."""
    from app.services.notification_service import NotificationService
    from app.services.user_manager import UserManager

    notification_service = NotificationService(db)
    user_manager = UserManager(db)

    # Get all analysts
    analysts = await user_manager.get_analysts()

    summaries = []
    for analyst in analysts:
        summary = await notification_service.get_user_activity_summary(
            user_id=analyst.id,
            days=days
        )
        summary["analyst_name"] = analyst.full_name
        summaries.append(summary)

    return {
        "period_days": days,
        "analyst_summaries": summaries,
    }
