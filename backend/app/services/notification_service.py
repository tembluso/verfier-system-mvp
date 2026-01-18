"""
Notification Service.
Handles user notifications and system announcements.
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update

from app.models.workflow import Notification, NotificationType, AuditLog, ActionType
from app.models.user import User, UserRole


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ===================== Notifications =====================

    async def create_notification(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
        link: Optional[str] = None
    ) -> Notification:
        """Create a notification for a user."""
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type,
            title=title,
            message=message,
            link=link,
        )
        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)

        return notification

    async def notify_assignment(
        self,
        analyst_id: int,
        content_id: int,
        supervisor_name: str
    ) -> Notification:
        """Notify analyst of new assignment."""
        return await self.create_notification(
            user_id=analyst_id,
            notification_type=NotificationType.ASSIGNMENT,
            title="New Content Assignment",
            message=f"You have been assigned content #{content_id} by {supervisor_name}",
            link=f"/content/{content_id}",
        )

    async def notify_escalation(
        self,
        supervisor_id: int,
        content_id: int,
        analyst_name: str
    ) -> Notification:
        """Notify supervisor of escalation."""
        return await self.create_notification(
            user_id=supervisor_id,
            notification_type=NotificationType.ESCALATION,
            title="Content Escalated",
            message=f"Content #{content_id} has been escalated by {analyst_name}",
            link=f"/content/{content_id}",
        )

    async def notify_alert(
        self,
        user_ids: List[int],
        alert_title: str,
        alert_message: str
    ) -> List[Notification]:
        """Send alert notifications to multiple users."""
        notifications = []
        for user_id in user_ids:
            notification = await self.create_notification(
                user_id=user_id,
                notification_type=NotificationType.ALERT,
                title=alert_title,
                message=alert_message,
                link="/alerts",
            )
            notifications.append(notification)
        return notifications

    async def broadcast_system_notification(
        self,
        title: str,
        message: str,
        role: Optional[UserRole] = None
    ) -> int:
        """Send system notification to all users (or users with specific role)."""
        query = select(User.id).where(User.is_active == True)
        if role:
            query = query.where(User.role == role)

        result = await self.db.execute(query)
        user_ids = [row[0] for row in result.fetchall()]

        count = 0
        for user_id in user_ids:
            await self.create_notification(
                user_id=user_id,
                notification_type=NotificationType.SYSTEM,
                title=title,
                message=message,
            )
            count += 1

        return count

    async def get_user_notifications(
        self,
        user_id: int,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20
    ) -> List[Notification]:
        """Get notifications for a user."""
        query = select(Notification).where(Notification.user_id == user_id)

        if unread_only:
            query = query.where(Notification.is_read == False)

        query = query.order_by(Notification.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def mark_notification_read(self, notification_id: int) -> Optional[Notification]:
        """Mark a notification as read."""
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        notification = result.scalar_one_or_none()

        if notification:
            notification.is_read = True
            notification.read_at = datetime.utcnow()
            await self.db.commit()
            await self.db.refresh(notification)

        return notification

    async def mark_all_read(self, user_id: int) -> int:
        """Mark all notifications as read for a user."""
        result = await self.db.execute(
            update(Notification)
            .where(
                (Notification.user_id == user_id) &
                (Notification.is_read == False)
            )
            .values(is_read=True, read_at=datetime.utcnow())
        )
        await self.db.commit()
        return result.rowcount

    async def get_unread_count(self, user_id: int) -> int:
        """Get count of unread notifications for a user."""
        result = await self.db.execute(
            select(func.count(Notification.id))
            .where(
                (Notification.user_id == user_id) &
                (Notification.is_read == False)
            )
        )
        return result.scalar()

    async def delete_notification(self, notification_id: int) -> bool:
        """Delete a notification."""
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        notification = result.scalar_one_or_none()

        if notification:
            await self.db.delete(notification)
            await self.db.commit()
            return True

        return False

    # ===================== Audit Logging =====================

    async def log_action(
        self,
        action_type: ActionType,
        entity_type: str,
        entity_id: Optional[int] = None,
        user_id: Optional[int] = None,
        details: Optional[dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AuditLog:
        """Log an action in the audit log."""
        audit_log = AuditLog(
            user_id=user_id,
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(audit_log)
        await self.db.commit()
        await self.db.refresh(audit_log)

        return audit_log

    async def get_audit_logs(
        self,
        user_id: Optional[int] = None,
        action_type: Optional[ActionType] = None,
        entity_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50
    ) -> List[AuditLog]:
        """Get audit logs with optional filters."""
        query = select(AuditLog)

        if user_id:
            query = query.where(AuditLog.user_id == user_id)
        if action_type:
            query = query.where(AuditLog.action_type == action_type)
        if entity_type:
            query = query.where(AuditLog.entity_type == entity_type)
        if start_date:
            query = query.where(AuditLog.created_at >= start_date)
        if end_date:
            query = query.where(AuditLog.created_at <= end_date)

        query = query.order_by(AuditLog.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_user_activity_summary(self, user_id: int, days: int = 7) -> dict:
        """Get activity summary for a user."""
        from datetime import timedelta
        since = datetime.utcnow() - timedelta(days=days)

        # Count actions by type
        result = await self.db.execute(
            select(
                AuditLog.action_type,
                func.count(AuditLog.id).label("count")
            )
            .where(
                (AuditLog.user_id == user_id) &
                (AuditLog.created_at >= since)
            )
            .group_by(AuditLog.action_type)
        )

        summary = {
            "user_id": user_id,
            "period_days": days,
            "actions": {}
        }

        for row in result:
            summary["actions"][row.action_type.value] = row.count

        return summary
