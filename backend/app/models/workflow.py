"""
Workflow, notifications, and audit log models.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class AssignmentStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ESCALATED = "escalated"


class AlertSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(str, enum.Enum):
    VIRALITY_SPIKE = "virality_spike"
    NEW_BOT_CLUSTER = "new_bot_cluster"
    TOPIC_TRENDING = "topic_trending"
    SYSTEM_ALERT = "system_alert"


class NotificationType(str, enum.Enum):
    ASSIGNMENT = "assignment"
    ALERT = "alert"
    SYSTEM = "system"
    ESCALATION = "escalation"


class ActionType(str, enum.Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    VIEW = "view"
    EXPORT = "export"
    ASSIGN = "assign"
    ESCALATE = "escalate"
    OVERRIDE = "override"


class CaseFile(Base):
    """Misinformation case files aggregating content and analysis."""
    __tablename__ = "case_files"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)

    # Analysis summary
    analysis_data = Column(JSON, nullable=True)  # Aggregated analysis data
    conclusion = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)

    # Status
    is_finalized = Column(Boolean, default=False)
    pdf_generated = Column(Boolean, default=False)
    pdf_path = Column(String(500), nullable=True)

    # Management
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    finalized_at = Column(DateTime, nullable=True)

    # Relationships
    created_by = relationship("User", back_populates="case_files")
    content_items = relationship("CaseFileContent", back_populates="case_file")


class CaseFileContent(Base):
    """Association table for case files and content."""
    __tablename__ = "case_file_content"

    id = Column(Integer, primary_key=True, index=True)
    case_file_id = Column(Integer, ForeignKey("case_files.id"), nullable=False)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)

    # Relationships
    case_file = relationship("CaseFile", back_populates="content_items")
    content = relationship("Content", back_populates="case_file_items")


class ContentAssignment(Base):
    """Content assignment to analysts for review."""
    __tablename__ = "content_assignments"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    analyst_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    status = Column(Enum(AssignmentStatus), default=AssignmentStatus.PENDING)
    priority = Column(Integer, default=5)  # 1-10
    notes = Column(Text, nullable=True)

    assigned_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    content = relationship("Content", back_populates="assignments")
    analyst = relationship("User", back_populates="assigned_content", foreign_keys=[analyst_id])
    supervisor = relationship("User", back_populates="supervised_assignments", foreign_keys=[assigned_by])


class Alert(Base):
    """System alerts for supervisors (e.g., virality spikes)."""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    monitoring_topic_id = Column(Integer, ForeignKey("monitoring_topics.id"), nullable=True)

    alert_type = Column(Enum(AlertType), nullable=False)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.MEDIUM)
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)  # Additional data

    is_read = Column(Boolean, default=False)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime, nullable=True)

    # Relationships
    monitoring_topic = relationship("MonitoringTopic", back_populates="alerts")
    acknowledged_user = relationship("User", foreign_keys=[acknowledged_by])


class Notification(Base):
    """User notifications."""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    notification_type = Column(Enum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String(500), nullable=True)  # Optional link to relevant page

    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    read_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    """Audit log for tracking user actions."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for system actions

    action_type = Column(Enum(ActionType), nullable=False)
    entity_type = Column(String(100), nullable=False)  # e.g., "content", "user", "case_file"
    entity_id = Column(Integer, nullable=True)

    details = Column(JSON, nullable=True)  # Details of the modification
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="audit_logs")
