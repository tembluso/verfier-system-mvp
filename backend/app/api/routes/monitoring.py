"""
Monitoring topics and platform connection routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.workflow_manager import WorkflowManager
from app.services.ingestion_manager import IngestionManager
from app.services.notification_service import NotificationService
from app.models.user import User
from app.models.content import Platform
from app.models.workflow import ActionType
from app.schemas.monitoring import (
    MonitoringTopicCreate, MonitoringTopicUpdate, MonitoringTopicResponse,
    PlatformConnectionResponse, PlatformHealthResponse
)
from app.api.deps import get_current_user, get_supervisor_user, get_admin_user

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


# ===================== Monitoring Topics =====================

@router.get("/topics", response_model=List[MonitoringTopicResponse])
async def get_monitoring_topics(
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all monitoring topics."""
    workflow_manager = WorkflowManager(db)
    topics = await workflow_manager.get_monitoring_topics(is_active=is_active)

    return [
        MonitoringTopicResponse(
            id=t.id,
            name=t.name,
            description=t.description,
            keywords=t.keywords,
            phrases=t.phrases,
            hashtags=t.hashtags,
            is_active=t.is_active,
            priority=t.priority,
            total_content_collected=t.total_content_collected,
            average_v_score=t.average_v_score,
            last_spike_detected=t.last_spike_detected,
            created_by=t.created_by,
            created_at=t.created_at,
            updated_at=t.updated_at,
        )
        for t in topics
    ]


@router.post("/topics", response_model=MonitoringTopicResponse)
async def create_monitoring_topic(
    topic_data: MonitoringTopicCreate,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new monitoring topic (supervisor+ only)."""
    workflow_manager = WorkflowManager(db)

    topic = await workflow_manager.create_monitoring_topic(
        name=topic_data.name,
        keywords=topic_data.keywords or [],
        created_by_id=current_user.id,
        description=topic_data.description,
        phrases=topic_data.phrases,
        hashtags=topic_data.hashtags,
        priority=topic_data.priority,
        is_active=topic_data.is_active,
    )

    # Log action
    notification_service = NotificationService(db)
    await notification_service.log_action(
        action_type=ActionType.CREATE,
        entity_type="monitoring_topic",
        entity_id=topic.id,
        user_id=current_user.id,
    )

    return MonitoringTopicResponse(
        id=topic.id,
        name=topic.name,
        description=topic.description,
        keywords=topic.keywords,
        phrases=topic.phrases,
        hashtags=topic.hashtags,
        is_active=topic.is_active,
        priority=topic.priority,
        total_content_collected=topic.total_content_collected,
        average_v_score=topic.average_v_score,
        last_spike_detected=topic.last_spike_detected,
        created_by=topic.created_by,
        created_at=topic.created_at,
        updated_at=topic.updated_at,
    )


@router.put("/topics/{topic_id}", response_model=MonitoringTopicResponse)
async def update_monitoring_topic(
    topic_id: int,
    topic_data: MonitoringTopicUpdate,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a monitoring topic."""
    workflow_manager = WorkflowManager(db)

    topic = await workflow_manager.update_monitoring_topic(
        topic_id=topic_id,
        name=topic_data.name,
        keywords=topic_data.keywords,
        is_active=topic_data.is_active,
        priority=topic_data.priority,
    )

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring topic not found",
        )

    return MonitoringTopicResponse(
        id=topic.id,
        name=topic.name,
        description=topic.description,
        keywords=topic.keywords,
        phrases=topic.phrases,
        hashtags=topic.hashtags,
        is_active=topic.is_active,
        priority=topic.priority,
        total_content_collected=topic.total_content_collected,
        average_v_score=topic.average_v_score,
        last_spike_detected=topic.last_spike_detected,
        created_by=topic.created_by,
        created_at=topic.created_at,
        updated_at=topic.updated_at,
    )


@router.delete("/topics/{topic_id}")
async def delete_monitoring_topic(
    topic_id: int,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a monitoring topic."""
    workflow_manager = WorkflowManager(db)

    if not await workflow_manager.delete_monitoring_topic(topic_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Monitoring topic not found",
        )

    return {"message": "Monitoring topic deleted"}


@router.post("/topics/{topic_id}/fetch")
async def fetch_topic_content(
    topic_id: int,
    count: int = 50,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Fetch content for a monitoring topic (triggers mock data generation)."""
    ingestion_manager = IngestionManager(db)
    contents = await ingestion_manager.fetch_topic_data(topic_id=topic_id, count=count)

    return {
        "message": f"Fetched {len(contents)} content items for topic",
        "count": len(contents),
    }


# ===================== Platform Connections =====================

@router.get("/platforms", response_model=List[PlatformConnectionResponse])
async def get_platform_connections(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all platform connections (admin only)."""
    ingestion_manager = IngestionManager(db)
    connections = await ingestion_manager.get_platform_connections()

    return [
        PlatformConnectionResponse(
            id=c.id,
            platform=c.platform,
            name=c.name,
            status=c.status,
            is_enabled=c.is_enabled,
            latency_ms=c.latency_ms,
            error_rate=c.error_rate,
            last_successful_fetch=c.last_successful_fetch,
            last_error_message=c.last_error_message,
            rate_limit_remaining=c.rate_limit_remaining,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in connections
    ]


@router.get("/platforms/{platform}/health", response_model=PlatformHealthResponse)
async def get_platform_health(
    platform: Platform,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Get health status for a platform connection."""
    ingestion_manager = IngestionManager(db)
    health = await ingestion_manager.check_platform_health(platform)

    return PlatformHealthResponse(
        platform=platform,
        status=health.get("status", "unknown"),
        latency_ms=health.get("latency_ms", 0),
        error_rate=health.get("error_rate", 0),
        last_successful_fetch=health.get("last_fetch"),
    )


@router.post("/platforms/initialize")
async def initialize_platforms(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Initialize mock platform connections (admin only)."""
    ingestion_manager = IngestionManager(db)
    await ingestion_manager.initialize_mock_platforms(current_user.id)

    return {"message": "Platform connections initialized"}
