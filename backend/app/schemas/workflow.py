"""
Workflow-related Pydantic schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.workflow import AssignmentStatus, AlertSeverity, AlertType, NotificationType


class AssignmentCreate(BaseModel):
    content_id: int
    analyst_id: int
    priority: int = Field(5, ge=1, le=10)
    notes: Optional[str] = None


class AssignmentUpdate(BaseModel):
    status: Optional[AssignmentStatus] = None
    notes: Optional[str] = None


class AssignmentResponse(BaseModel):
    id: int
    content_id: int
    analyst_id: int
    assigned_by: int
    analyst_name: Optional[str] = None
    supervisor_name: Optional[str] = None
    status: AssignmentStatus
    priority: int
    notes: Optional[str] = None
    assigned_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CaseFileCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=500)
    description: Optional[str] = None
    content_ids: List[int] = Field(..., min_length=1)


class CaseFileUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=500)
    description: Optional[str] = None
    conclusion: Optional[str] = None
    recommendation: Optional[str] = None
    is_finalized: Optional[bool] = None


class CaseFileContentAdd(BaseModel):
    content_id: int
    notes: Optional[str] = None


class CaseFileResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    analysis_data: Optional[dict] = None
    conclusion: Optional[str] = None
    recommendation: Optional[str] = None
    is_finalized: bool
    pdf_generated: bool
    pdf_path: Optional[str] = None
    created_by_id: int
    created_by_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    finalized_at: Optional[datetime] = None
    content_count: int = 0

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    id: int
    monitoring_topic_id: Optional[int] = None
    topic_name: Optional[str] = None
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    details: Optional[dict] = None
    is_read: bool
    is_acknowledged: bool
    acknowledged_by: Optional[int] = None
    created_at: datetime
    acknowledged_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class NotificationResponse(BaseModel):
    id: int
    user_id: int
    notification_type: NotificationType
    title: str
    message: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime
    read_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    action_type: str
    entity_type: str
    entity_id: Optional[int] = None
    details: Optional[dict] = None
    ip_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
