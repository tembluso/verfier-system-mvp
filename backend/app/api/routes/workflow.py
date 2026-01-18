"""
Workflow management routes (assignments, case files, alerts).
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.workflow_manager import WorkflowManager
from app.services.notification_service import NotificationService
from app.models.user import User
from app.models.workflow import AssignmentStatus, AlertSeverity, NotificationType, ActionType
from app.schemas.workflow import (
    AssignmentCreate, AssignmentUpdate, AssignmentResponse,
    CaseFileCreate, CaseFileUpdate, CaseFileResponse, CaseFileContentAdd,
    AlertResponse, NotificationResponse
)
from app.api.deps import get_current_user, get_analyst_user, get_supervisor_user

router = APIRouter(prefix="/workflow", tags=["Workflow"])


# ===================== Assignments =====================

@router.post("/assignments", response_model=AssignmentResponse)
async def create_assignment(
    assignment_data: AssignmentCreate,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Assign content to an analyst (supervisor+ only)."""
    workflow_manager = WorkflowManager(db)
    notification_service = NotificationService(db)

    try:
        assignment = await workflow_manager.assign_content(
            content_id=assignment_data.content_id,
            analyst_id=assignment_data.analyst_id,
            supervisor_id=current_user.id,
            priority=assignment_data.priority,
            notes=assignment_data.notes,
        )

        # Notify analyst
        await notification_service.notify_assignment(
            analyst_id=assignment_data.analyst_id,
            content_id=assignment_data.content_id,
            supervisor_name=current_user.full_name,
        )

        return AssignmentResponse(
            id=assignment.id,
            content_id=assignment.content_id,
            analyst_id=assignment.analyst_id,
            assigned_by=assignment.assigned_by,
            status=assignment.status,
            priority=assignment.priority,
            notes=assignment.notes,
            assigned_at=assignment.assigned_at,
            started_at=assignment.started_at,
            completed_at=assignment.completed_at,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/assignments/my", response_model=List[AssignmentResponse])
async def get_my_assignments(
    status: Optional[AssignmentStatus] = None,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user's assignments."""
    workflow_manager = WorkflowManager(db)
    assignments = await workflow_manager.get_analyst_assignments(
        analyst_id=current_user.id,
        status=status
    )

    return [
        AssignmentResponse(
            id=a.id,
            content_id=a.content_id,
            analyst_id=a.analyst_id,
            assigned_by=a.assigned_by,
            status=a.status,
            priority=a.priority,
            notes=a.notes,
            assigned_at=a.assigned_at,
            started_at=a.started_at,
            completed_at=a.completed_at,
        )
        for a in assignments
    ]


@router.put("/assignments/{assignment_id}", response_model=AssignmentResponse)
async def update_assignment(
    assignment_id: int,
    update_data: AssignmentUpdate,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Update assignment status."""
    workflow_manager = WorkflowManager(db)

    assignment = await workflow_manager.update_assignment_status(
        assignment_id=assignment_id,
        status=update_data.status,
        notes=update_data.notes,
    )

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found",
        )

    return AssignmentResponse(
        id=assignment.id,
        content_id=assignment.content_id,
        analyst_id=assignment.analyst_id,
        assigned_by=assignment.assigned_by,
        status=assignment.status,
        priority=assignment.priority,
        notes=assignment.notes,
        assigned_at=assignment.assigned_at,
        started_at=assignment.started_at,
        completed_at=assignment.completed_at,
    )


@router.post("/assignments/{assignment_id}/escalate")
async def escalate_assignment(
    assignment_id: int,
    reason: str,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Escalate an assignment to supervisor."""
    workflow_manager = WorkflowManager(db)
    notification_service = NotificationService(db)

    assignment = await workflow_manager.escalate_assignment(
        assignment_id=assignment_id,
        reason=reason
    )

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found",
        )

    # Notify supervisor
    await notification_service.notify_escalation(
        supervisor_id=assignment.assigned_by,
        content_id=assignment.content_id,
        analyst_name=current_user.full_name,
    )

    return {"message": "Assignment escalated"}


# ===================== Case Files =====================

@router.post("/case-files", response_model=CaseFileResponse)
async def create_case_file(
    case_data: CaseFileCreate,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new case file."""
    workflow_manager = WorkflowManager(db)
    notification_service = NotificationService(db)

    case_file = await workflow_manager.create_case_file(
        title=case_data.title,
        description=case_data.description,
        content_ids=case_data.content_ids,
        created_by_id=current_user.id,
    )

    # Log action
    await notification_service.log_action(
        action_type=ActionType.CREATE,
        entity_type="case_file",
        entity_id=case_file.id,
        user_id=current_user.id,
    )

    return CaseFileResponse(
        id=case_file.id,
        title=case_file.title,
        description=case_file.description,
        analysis_data=case_file.analysis_data,
        conclusion=case_file.conclusion,
        recommendation=case_file.recommendation,
        is_finalized=case_file.is_finalized,
        pdf_generated=case_file.pdf_generated,
        pdf_path=case_file.pdf_path,
        created_by_id=case_file.created_by_id,
        created_by_name=current_user.full_name,
        created_at=case_file.created_at,
        updated_at=case_file.updated_at,
        finalized_at=case_file.finalized_at,
        content_count=len(case_file.content_items),
    )


@router.get("/case-files", response_model=List[CaseFileResponse])
async def get_case_files(
    is_finalized: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get case files."""
    workflow_manager = WorkflowManager(db)
    case_files = await workflow_manager.get_case_files(
        is_finalized=is_finalized,
        page=page,
        page_size=page_size,
    )

    return [
        CaseFileResponse(
            id=cf.id,
            title=cf.title,
            description=cf.description,
            analysis_data=cf.analysis_data,
            conclusion=cf.conclusion,
            recommendation=cf.recommendation,
            is_finalized=cf.is_finalized,
            pdf_generated=cf.pdf_generated,
            pdf_path=cf.pdf_path,
            created_by_id=cf.created_by_id,
            created_at=cf.created_at,
            updated_at=cf.updated_at,
            finalized_at=cf.finalized_at,
            content_count=len(cf.content_items) if cf.content_items else 0,
        )
        for cf in case_files
    ]


@router.get("/case-files/{case_file_id}", response_model=CaseFileResponse)
async def get_case_file(
    case_file_id: int,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Get case file by ID."""
    workflow_manager = WorkflowManager(db)
    case_file = await workflow_manager.get_case_file(case_file_id)

    if not case_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case file not found",
        )

    return CaseFileResponse(
        id=case_file.id,
        title=case_file.title,
        description=case_file.description,
        analysis_data=case_file.analysis_data,
        conclusion=case_file.conclusion,
        recommendation=case_file.recommendation,
        is_finalized=case_file.is_finalized,
        pdf_generated=case_file.pdf_generated,
        pdf_path=case_file.pdf_path,
        created_by_id=case_file.created_by_id,
        created_at=case_file.created_at,
        updated_at=case_file.updated_at,
        finalized_at=case_file.finalized_at,
        content_count=len(case_file.content_items) if case_file.content_items else 0,
    )


@router.put("/case-files/{case_file_id}", response_model=CaseFileResponse)
async def update_case_file(
    case_file_id: int,
    update_data: CaseFileUpdate,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Update case file."""
    workflow_manager = WorkflowManager(db)

    case_file = await workflow_manager.update_case_file(
        case_file_id=case_file_id,
        title=update_data.title,
        description=update_data.description,
        conclusion=update_data.conclusion,
        recommendation=update_data.recommendation,
        is_finalized=update_data.is_finalized,
    )

    if not case_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case file not found",
        )

    return CaseFileResponse(
        id=case_file.id,
        title=case_file.title,
        description=case_file.description,
        analysis_data=case_file.analysis_data,
        conclusion=case_file.conclusion,
        recommendation=case_file.recommendation,
        is_finalized=case_file.is_finalized,
        pdf_generated=case_file.pdf_generated,
        pdf_path=case_file.pdf_path,
        created_by_id=case_file.created_by_id,
        created_at=case_file.created_at,
        updated_at=case_file.updated_at,
        finalized_at=case_file.finalized_at,
        content_count=len(case_file.content_items) if case_file.content_items else 0,
    )


@router.post("/case-files/{case_file_id}/content")
async def add_content_to_case_file(
    case_file_id: int,
    content_data: CaseFileContentAdd,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Add content to a case file."""
    workflow_manager = WorkflowManager(db)

    await workflow_manager.add_content_to_case_file(
        case_file_id=case_file_id,
        content_id=content_data.content_id,
        notes=content_data.notes,
    )

    return {"message": "Content added to case file"}


@router.post("/case-files/{case_file_id}/generate-analysis")
async def generate_case_analysis(
    case_file_id: int,
    current_user: User = Depends(get_analyst_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate analysis for case file."""
    workflow_manager = WorkflowManager(db)

    case_file = await workflow_manager.generate_case_file_analysis(case_file_id)

    if not case_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Case file not found",
        )

    return {
        "message": "Analysis generated",
        "analysis": case_file.analysis_data,
    }


# ===================== Alerts =====================

@router.get("/alerts", response_model=List[AlertResponse])
async def get_alerts(
    is_acknowledged: Optional[bool] = None,
    severity: Optional[AlertSeverity] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Get alerts (supervisor+ only)."""
    workflow_manager = WorkflowManager(db)
    alerts = await workflow_manager.get_alerts(
        is_acknowledged=is_acknowledged,
        severity=severity,
        page=page,
        page_size=page_size,
    )

    return [
        AlertResponse(
            id=a.id,
            monitoring_topic_id=a.monitoring_topic_id,
            alert_type=a.alert_type,
            severity=a.severity,
            title=a.title,
            message=a.message,
            details=a.details,
            is_read=a.is_read,
            is_acknowledged=a.is_acknowledged,
            acknowledged_by=a.acknowledged_by,
            created_at=a.created_at,
            acknowledged_at=a.acknowledged_at,
        )
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Acknowledge an alert."""
    workflow_manager = WorkflowManager(db)

    alert = await workflow_manager.acknowledge_alert(
        alert_id=alert_id,
        user_id=current_user.id
    )

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found",
        )

    return {"message": "Alert acknowledged"}


# ===================== Notifications =====================

@router.get("/notifications", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user notifications."""
    notification_service = NotificationService(db)
    notifications = await notification_service.get_user_notifications(
        user_id=current_user.id,
        unread_only=unread_only,
        page=page,
        page_size=page_size,
    )

    return [
        NotificationResponse(
            id=n.id,
            user_id=n.user_id,
            notification_type=n.notification_type,
            title=n.title,
            message=n.message,
            link=n.link,
            is_read=n.is_read,
            created_at=n.created_at,
            read_at=n.read_at,
        )
        for n in notifications
    ]


@router.get("/notifications/unread-count")
async def get_unread_notification_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get count of unread notifications."""
    notification_service = NotificationService(db)
    count = await notification_service.get_unread_count(current_user.id)

    return {"count": count}


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark notification as read."""
    notification_service = NotificationService(db)
    notification = await notification_service.mark_notification_read(notification_id)

    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    return {"message": "Notification marked as read"}


@router.post("/notifications/read-all")
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all notifications as read."""
    notification_service = NotificationService(db)
    count = await notification_service.mark_all_read(current_user.id)

    return {"message": f"Marked {count} notifications as read"}
