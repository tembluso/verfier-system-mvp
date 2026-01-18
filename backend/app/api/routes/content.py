"""
Content management routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from datetime import datetime

from app.core.database import get_db
from app.services.ingestion_manager import IngestionManager
from app.services.analysis_manager import AnalysisManager
from app.services.notification_service import NotificationService
from app.models.user import User, UserRole
from app.models.content import Content, ContentCategory, ContentStatus, Platform, Note
from app.models.workflow import ActionType
from app.schemas.content import (
    ContentResponse, ContentUpdate, ContentFilter, NoteCreate, NoteResponse
)
from app.api.deps import get_current_user, get_analyst_user
from app.core.config import settings

router = APIRouter(prefix="/content", tags=["Content"])


@router.get("/", response_model=List[ContentResponse])
async def get_content(
    platform: Optional[Platform] = None,
    category: Optional[ContentCategory] = None,
    min_v_score: Optional[float] = Query(None, ge=0, le=10),
    max_v_score: Optional[float] = Query(None, ge=0, le=10),
    bot_flagged: Optional[bool] = None,
    status: Optional[ContentStatus] = None,
    is_high_priority: Optional[bool] = None,
    country_code: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search_text: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get content with filtering options."""
    query = select(Content)

    # Apply filters
    if platform:
        query = query.where(Content.platform == platform)
    if category:
        query = query.where(Content.category == category)
    if min_v_score is not None:
        query = query.where(Content.v_score >= min_v_score)
    if max_v_score is not None:
        query = query.where(Content.v_score <= max_v_score)
    if bot_flagged is not None:
        query = query.where(Content.bot_flag_status == bot_flagged)
    if status:
        query = query.where(Content.status == status)
    if is_high_priority is not None:
        query = query.where(Content.is_high_priority == is_high_priority)
    if country_code:
        query = query.where(Content.country_code == country_code)
    if start_date:
        query = query.where(Content.timestamp >= start_date)
    if end_date:
        query = query.where(Content.timestamp <= end_date)
    if search_text:
        query = query.where(Content.text_content.ilike(f"%{search_text}%"))

    # General users can only see low-risk content
    if current_user.role == UserRole.GENERAL_USER:
        query = query.where(Content.v_score < settings.VIRALITY_THRESHOLD_MEDIUM)

    # Exclude archived content
    query = query.where(Content.is_archived == False)

    # Order by V-Score descending (highest risk first)
    query = query.order_by(Content.v_score.desc(), Content.collected_at.desc())

    # Pagination
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    contents = result.scalars().all()

    return [
        ContentResponse(
            id=c.id,
            original_url=c.original_url,
            platform=c.platform,
            platform_id=c.platform_id,
            author_id=c.author_id,
            author_username=c.author_username,
            text_content=c.text_content,
            media_urls=c.media_urls,
            timestamp=c.timestamp,
            likes=c.likes,
            shares=c.shares,
            comments=c.comments,
            views=c.views,
            v_score=c.v_score,
            category=c.category,
            bot_flag_status=c.bot_flag_status,
            bot_score=c.bot_score,
            effective_v_score=c.effective_v_score,
            effective_category=c.effective_category,
            effective_bot_flag=c.effective_bot_flag,
            geographic_origin=c.geographic_origin,
            country_code=c.country_code,
            regional_v_score=c.regional_v_score,
            fact_check_status=c.fact_check_status,
            fact_check_source=c.fact_check_source,
            status=c.status,
            is_high_priority=c.is_high_priority,
            is_archived=c.is_archived,
            manual_v_score=c.manual_v_score,
            manual_category=c.manual_category,
            manual_bot_flag=c.manual_bot_flag,
            collected_at=c.collected_at,
            analyzed_at=c.analyzed_at,
        )
        for c in contents
    ]


@router.get("/count")
async def get_content_count(
    platform: Optional[Platform] = None,
    category: Optional[ContentCategory] = None,
    bot_flagged: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get total content count with optional filters."""
    query = select(func.count(Content.id))

    if platform:
        query = query.where(Content.platform == platform)
    if category:
        query = query.where(Content.category == category)
    if bot_flagged is not None:
        query = query.where(Content.bot_flag_status == bot_flagged)

    result = await db.execute(query)
    return {"count": result.scalar()}


@router.get("/{content_id}", response_model=ContentResponse)
async def get_content_by_id(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get content by ID."""
    result = await db.execute(
        select(Content).where(Content.id == content_id)
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    # General users can only see low-risk content
    if current_user.role == UserRole.GENERAL_USER and content.v_score >= settings.VIRALITY_THRESHOLD_MEDIUM:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to high-risk content",
        )

    return ContentResponse(
        id=content.id,
        original_url=content.original_url,
        platform=content.platform,
        platform_id=content.platform_id,
        author_id=content.author_id,
        author_username=content.author_username,
        text_content=content.text_content,
        media_urls=content.media_urls,
        timestamp=content.timestamp,
        likes=content.likes,
        shares=content.shares,
        comments=content.comments,
        views=content.views,
        v_score=content.v_score,
        category=content.category,
        bot_flag_status=content.bot_flag_status,
        bot_score=content.bot_score,
        effective_v_score=content.effective_v_score,
        effective_category=content.effective_category,
        effective_bot_flag=content.effective_bot_flag,
        geographic_origin=content.geographic_origin,
        country_code=content.country_code,
        regional_v_score=content.regional_v_score,
        fact_check_status=content.fact_check_status,
        fact_check_source=content.fact_check_source,
        status=content.status,
        is_high_priority=content.is_high_priority,
        is_archived=content.is_archived,
        manual_v_score=content.manual_v_score,
        manual_category=content.manual_category,
        manual_bot_flag=content.manual_bot_flag,
        collected_at=content.collected_at,
        analyzed_at=content.analyzed_at,
    )


@router.put("/{content_id}", response_model=ContentResponse)
async def update_content(
    content_id: int,
    update_data: ContentUpdate,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Update content (manual overrides by analysts)."""
    result = await db.execute(
        select(Content).where(Content.id == content_id)
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    # Apply updates
    if update_data.manual_v_score is not None:
        content.manual_v_score = update_data.manual_v_score
    if update_data.manual_category is not None:
        content.manual_category = update_data.manual_category
    if update_data.manual_bot_flag is not None:
        content.manual_bot_flag = update_data.manual_bot_flag
    if update_data.status is not None:
        content.status = update_data.status
    if update_data.is_high_priority is not None:
        content.is_high_priority = update_data.is_high_priority

    content.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(content)

    # Log action
    notification_service = NotificationService(db)
    await notification_service.log_action(
        action_type=ActionType.OVERRIDE,
        entity_type="content",
        entity_id=content_id,
        user_id=current_user.id,
        details={
            "manual_v_score": update_data.manual_v_score,
            "manual_category": update_data.manual_category.value if update_data.manual_category else None,
            "manual_bot_flag": update_data.manual_bot_flag,
        },
    )

    return ContentResponse(
        id=content.id,
        original_url=content.original_url,
        platform=content.platform,
        platform_id=content.platform_id,
        author_id=content.author_id,
        author_username=content.author_username,
        text_content=content.text_content,
        media_urls=content.media_urls,
        timestamp=content.timestamp,
        likes=content.likes,
        shares=content.shares,
        comments=content.comments,
        views=content.views,
        v_score=content.v_score,
        category=content.category,
        bot_flag_status=content.bot_flag_status,
        bot_score=content.bot_score,
        effective_v_score=content.effective_v_score,
        effective_category=content.effective_category,
        effective_bot_flag=content.effective_bot_flag,
        geographic_origin=content.geographic_origin,
        country_code=content.country_code,
        regional_v_score=content.regional_v_score,
        fact_check_status=content.fact_check_status,
        fact_check_source=content.fact_check_source,
        status=content.status,
        is_high_priority=content.is_high_priority,
        is_archived=content.is_archived,
        manual_v_score=content.manual_v_score,
        manual_category=content.manual_category,
        manual_bot_flag=content.manual_bot_flag,
        collected_at=content.collected_at,
        analyzed_at=content.analyzed_at,
    )


@router.post("/{content_id}/notes", response_model=NoteResponse)
async def add_note(
    content_id: int,
    note_data: NoteCreate,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a note to content."""
    # Verify content exists
    result = await db.execute(
        select(Content).where(Content.id == content_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found",
        )

    note = Note(
        content_id=content_id,
        author_id=current_user.id,
        note_text=note_data.note_text,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    return NoteResponse(
        id=note.id,
        content_id=note.content_id,
        author_id=note.author_id,
        author_name=current_user.full_name,
        note_text=note.note_text,
        created_at=note.created_at,
        updated_at=note.updated_at,
    )


@router.get("/{content_id}/notes", response_model=List[NoteResponse])
async def get_content_notes(
    content_id: int,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all notes for content."""
    result = await db.execute(
        select(Note, User.full_name)
        .join(User, Note.author_id == User.id)
        .where(Note.content_id == content_id)
        .order_by(Note.created_at.desc())
    )

    notes = []
    for row in result:
        note, author_name = row
        notes.append(NoteResponse(
            id=note.id,
            content_id=note.content_id,
            author_id=note.author_id,
            author_name=author_name,
            note_text=note.note_text,
            created_at=note.created_at,
            updated_at=note.updated_at,
        ))

    return notes


@router.post("/generate-mock")
async def generate_mock_content(
    count: int = Query(50, ge=1, le=500),
    topic_id: Optional[int] = None,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate mock content for testing (analyst+ only)."""
    ingestion_manager = IngestionManager(db)
    contents = await ingestion_manager.generate_mock_content(count=count, topic_id=topic_id)

    # Analyze the generated content
    analysis_manager = AnalysisManager(db)
    for content in contents:
        await analysis_manager.analyze_content(content.id)

    return {
        "message": f"Generated and analyzed {len(contents)} content items",
        "count": len(contents),
    }


@router.post("/analyze-all")
async def analyze_all_pending(
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze all pending content."""
    analysis_manager = AnalysisManager(db)
    count = await analysis_manager.analyze_all_pending()

    return {
        "message": f"Analyzed {count} content items",
        "count": count,
    }
