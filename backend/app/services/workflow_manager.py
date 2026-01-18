"""
Workflow Manager Service.
Handles content assignments, case files, and review workflows.
"""
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
import json

from app.models.content import Content, ContentStatus
from app.models.workflow import (
    CaseFile, CaseFileContent, ContentAssignment, Alert,
    AssignmentStatus, AlertSeverity, AlertType
)
from app.models.monitoring import MonitoringTopic
from app.models.user import User
from app.schemas.workflow import CaseFileCreate, AssignmentCreate


class WorkflowManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ===================== Content Assignment =====================

    async def assign_content(
        self,
        content_id: int,
        analyst_id: int,
        supervisor_id: int,
        priority: int = 5,
        notes: Optional[str] = None
    ) -> ContentAssignment:
        """Assign content to an analyst for review."""
        # Verify content exists
        content_result = await self.db.execute(
            select(Content).where(Content.id == content_id)
        )
        content = content_result.scalar_one_or_none()
        if not content:
            raise ValueError("Content not found")

        # Check if already assigned
        existing = await self.db.execute(
            select(ContentAssignment)
            .where(
                and_(
                    ContentAssignment.content_id == content_id,
                    ContentAssignment.status.in_([
                        AssignmentStatus.PENDING,
                        AssignmentStatus.IN_PROGRESS
                    ])
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Content is already assigned")

        # Create assignment
        assignment = ContentAssignment(
            content_id=content_id,
            analyst_id=analyst_id,
            assigned_by=supervisor_id,
            priority=priority,
            notes=notes,
            status=AssignmentStatus.PENDING,
        )
        self.db.add(assignment)

        # Update content status
        content.status = ContentStatus.UNDER_REVIEW

        await self.db.commit()
        await self.db.refresh(assignment)

        return assignment

    async def get_analyst_assignments(
        self,
        analyst_id: int,
        status: Optional[AssignmentStatus] = None
    ) -> List[ContentAssignment]:
        """Get assignments for an analyst."""
        query = select(ContentAssignment).where(
            ContentAssignment.analyst_id == analyst_id
        )
        if status:
            query = query.where(ContentAssignment.status == status)

        query = query.order_by(
            ContentAssignment.priority.desc(),
            ContentAssignment.assigned_at
        )

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_assignment_status(
        self,
        assignment_id: int,
        status: AssignmentStatus,
        notes: Optional[str] = None
    ) -> Optional[ContentAssignment]:
        """Update assignment status."""
        result = await self.db.execute(
            select(ContentAssignment).where(ContentAssignment.id == assignment_id)
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return None

        assignment.status = status
        if notes:
            assignment.notes = notes

        if status == AssignmentStatus.IN_PROGRESS:
            assignment.started_at = datetime.utcnow()
        elif status == AssignmentStatus.COMPLETED:
            assignment.completed_at = datetime.utcnow()
            # Update content status
            content_result = await self.db.execute(
                select(Content).where(Content.id == assignment.content_id)
            )
            content = content_result.scalar_one_or_none()
            if content:
                content.status = ContentStatus.VERIFIED

        await self.db.commit()
        await self.db.refresh(assignment)

        return assignment

    async def escalate_assignment(
        self,
        assignment_id: int,
        reason: str
    ) -> Optional[ContentAssignment]:
        """Escalate an assignment to supervisor."""
        result = await self.db.execute(
            select(ContentAssignment).where(ContentAssignment.id == assignment_id)
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return None

        assignment.status = AssignmentStatus.ESCALATED
        assignment.notes = f"ESCALATED: {reason}"

        # Update content status
        content_result = await self.db.execute(
            select(Content).where(Content.id == assignment.content_id)
        )
        content = content_result.scalar_one_or_none()
        if content:
            content.status = ContentStatus.ESCALATED

        await self.db.commit()
        await self.db.refresh(assignment)

        return assignment

    async def get_pending_assignments_count(self) -> int:
        """Get count of pending assignments."""
        result = await self.db.execute(
            select(func.count(ContentAssignment.id))
            .where(ContentAssignment.status == AssignmentStatus.PENDING)
        )
        return result.scalar()

    # ===================== Case Files =====================

    async def create_case_file(
        self,
        title: str,
        description: Optional[str],
        content_ids: List[int],
        created_by_id: int
    ) -> CaseFile:
        """Create a new case file."""
        case_file = CaseFile(
            title=title,
            description=description,
            created_by_id=created_by_id,
            analysis_data={},
        )
        self.db.add(case_file)
        await self.db.flush()

        # Add content items
        for content_id in content_ids:
            case_content = CaseFileContent(
                case_file_id=case_file.id,
                content_id=content_id,
            )
            self.db.add(case_content)

        await self.db.commit()
        await self.db.refresh(case_file)

        return case_file

    async def get_case_file(self, case_file_id: int) -> Optional[CaseFile]:
        """Get case file by ID."""
        result = await self.db.execute(
            select(CaseFile)
            .options(selectinload(CaseFile.content_items))
            .where(CaseFile.id == case_file_id)
        )
        return result.scalar_one_or_none()

    async def get_case_files(
        self,
        user_id: Optional[int] = None,
        is_finalized: Optional[bool] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[CaseFile]:
        """Get case files with optional filters."""
        query = select(CaseFile).options(selectinload(CaseFile.content_items))

        if user_id:
            query = query.where(CaseFile.created_by_id == user_id)
        if is_finalized is not None:
            query = query.where(CaseFile.is_finalized == is_finalized)

        query = query.order_by(CaseFile.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_case_file(
        self,
        case_file_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        conclusion: Optional[str] = None,
        recommendation: Optional[str] = None,
        is_finalized: Optional[bool] = None
    ) -> Optional[CaseFile]:
        """Update case file."""
        case_file = await self.get_case_file(case_file_id)
        if not case_file:
            return None

        if title:
            case_file.title = title
        if description is not None:
            case_file.description = description
        if conclusion is not None:
            case_file.conclusion = conclusion
        if recommendation is not None:
            case_file.recommendation = recommendation
        if is_finalized is not None:
            case_file.is_finalized = is_finalized
            if is_finalized:
                case_file.finalized_at = datetime.utcnow()

        case_file.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(case_file)

        return case_file

    async def add_content_to_case_file(
        self,
        case_file_id: int,
        content_id: int,
        notes: Optional[str] = None
    ) -> CaseFileContent:
        """Add content to a case file."""
        case_content = CaseFileContent(
            case_file_id=case_file_id,
            content_id=content_id,
            notes=notes,
        )
        self.db.add(case_content)
        await self.db.commit()
        await self.db.refresh(case_content)

        return case_content

    async def generate_case_file_analysis(self, case_file_id: int) -> Optional[CaseFile]:
        """Generate analysis summary for case file."""
        case_file = await self.get_case_file(case_file_id)
        if not case_file:
            return None

        # Get all content in case file
        content_ids = [item.content_id for item in case_file.content_items]
        result = await self.db.execute(
            select(Content).where(Content.id.in_(content_ids))
        )
        contents = result.scalars().all()

        # Generate analysis data
        analysis = {
            "total_content": len(contents),
            "average_v_score": round(sum(c.v_score for c in contents) / len(contents), 2) if contents else 0,
            "bot_flagged_count": sum(1 for c in contents if c.bot_flag_status),
            "platforms": list(set(c.platform.value for c in contents)),
            "categories": list(set(c.category.value for c in contents)),
            "date_range": {
                "earliest": min(c.timestamp for c in contents).isoformat() if contents else None,
                "latest": max(c.timestamp for c in contents).isoformat() if contents else None,
            },
            "total_engagement": sum(c.likes + c.shares + c.comments for c in contents),
            "generated_at": datetime.utcnow().isoformat(),
        }

        case_file.analysis_data = analysis
        await self.db.commit()
        await self.db.refresh(case_file)

        return case_file

    # ===================== Alerts =====================

    async def create_alert(
        self,
        alert_type: AlertType,
        severity: AlertSeverity,
        title: str,
        message: str,
        topic_id: Optional[int] = None,
        details: Optional[dict] = None
    ) -> Alert:
        """Create a new system alert."""
        alert = Alert(
            monitoring_topic_id=topic_id,
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            details=details,
        )
        self.db.add(alert)
        await self.db.commit()
        await self.db.refresh(alert)

        return alert

    async def get_alerts(
        self,
        is_acknowledged: Optional[bool] = None,
        severity: Optional[AlertSeverity] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[Alert]:
        """Get alerts with optional filters."""
        query = select(Alert)

        if is_acknowledged is not None:
            query = query.where(Alert.is_acknowledged == is_acknowledged)
        if severity:
            query = query.where(Alert.severity == severity)

        query = query.order_by(Alert.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def acknowledge_alert(
        self,
        alert_id: int,
        user_id: int
    ) -> Optional[Alert]:
        """Acknowledge an alert."""
        result = await self.db.execute(
            select(Alert).where(Alert.id == alert_id)
        )
        alert = result.scalar_one_or_none()

        if not alert:
            return None

        alert.is_acknowledged = True
        alert.is_read = True
        alert.acknowledged_by = user_id
        alert.acknowledged_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(alert)

        return alert

    async def get_unread_alerts_count(self) -> int:
        """Get count of unread alerts."""
        result = await self.db.execute(
            select(func.count(Alert.id))
            .where(Alert.is_read == False)
        )
        return result.scalar()

    # ===================== Monitoring Topics =====================

    async def create_monitoring_topic(
        self,
        name: str,
        keywords: List[str],
        created_by_id: int,
        description: Optional[str] = None,
        phrases: Optional[List[str]] = None,
        hashtags: Optional[List[str]] = None,
        priority: int = 5,
        is_active: bool = True
    ) -> MonitoringTopic:
        """Create a new monitoring topic."""
        topic = MonitoringTopic(
            name=name,
            description=description,
            keywords=keywords,
            phrases=phrases or [],
            hashtags=hashtags or [],
            priority=priority,
            is_active=is_active,
            created_by=created_by_id,
        )
        self.db.add(topic)
        await self.db.commit()
        await self.db.refresh(topic)

        return topic

    async def get_monitoring_topics(
        self,
        is_active: Optional[bool] = None
    ) -> List[MonitoringTopic]:
        """Get all monitoring topics."""
        query = select(MonitoringTopic)
        if is_active is not None:
            query = query.where(MonitoringTopic.is_active == is_active)
        query = query.order_by(MonitoringTopic.priority.desc())

        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_monitoring_topic(
        self,
        topic_id: int,
        name: Optional[str] = None,
        keywords: Optional[List[str]] = None,
        is_active: Optional[bool] = None,
        priority: Optional[int] = None
    ) -> Optional[MonitoringTopic]:
        """Update a monitoring topic."""
        result = await self.db.execute(
            select(MonitoringTopic).where(MonitoringTopic.id == topic_id)
        )
        topic = result.scalar_one_or_none()

        if not topic:
            return None

        if name:
            topic.name = name
        if keywords is not None:
            topic.keywords = keywords
        if is_active is not None:
            topic.is_active = is_active
        if priority is not None:
            topic.priority = priority

        topic.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(topic)

        return topic

    async def delete_monitoring_topic(self, topic_id: int) -> bool:
        """Delete a monitoring topic."""
        result = await self.db.execute(
            select(MonitoringTopic).where(MonitoringTopic.id == topic_id)
        )
        topic = result.scalar_one_or_none()

        if not topic:
            return False

        await self.db.delete(topic)
        await self.db.commit()

        return True
