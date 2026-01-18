"""
User Manager Service.
Handles user lifecycle, roles, and subscription management.
"""
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
import uuid

from app.models.user import (
    User, Subscription, PaymentTransaction,
    UserRole, SubscriptionTier, SubscriptionStatus, PaymentStatus
)
from app.schemas.user import UserUpdate, UserResponse


class UserManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID with subscription."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.subscription))
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_users(
        self,
        role: Optional[UserRole] = None,
        is_active: Optional[bool] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[User]:
        """Get list of users with optional filters."""
        query = select(User).options(selectinload(User.subscription))

        if role:
            query = query.where(User.role == role)
        if is_active is not None:
            query = query.where(User.is_active == is_active)

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def update_user(self, user_id: int, update_data: UserUpdate) -> Optional[User]:
        """Update user profile."""
        user = await self.get_user(user_id)
        if not user:
            return None

        if update_data.full_name:
            user.full_name = update_data.full_name
        if update_data.expertise_area is not None:
            user.expertise_area = update_data.expertise_area

        user.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def change_user_role(self, user_id: int, new_role: UserRole, changed_by_id: int) -> Optional[User]:
        """Change user role (admin/supervisor function)."""
        user = await self.get_user(user_id)
        if not user:
            return None

        # Validate the change (in production, add more checks)
        old_role = user.role
        user.role = new_role
        user.updated_at = datetime.utcnow()

        # If upgrading to professional role, may need to enforce 2FA
        if new_role in [UserRole.ANALYST, UserRole.SUPERVISOR, UserRole.ADMIN]:
            # In production, would enforce 2FA setup
            pass

        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def deactivate_user(self, user_id: int) -> bool:
        """Deactivate a user account."""
        user = await self.get_user(user_id)
        if not user:
            return False

        user.is_active = False
        user.updated_at = datetime.utcnow()
        await self.db.commit()
        return True

    async def activate_user(self, user_id: int) -> bool:
        """Activate a user account."""
        user = await self.get_user(user_id)
        if not user:
            return False

        user.is_active = True
        user.updated_at = datetime.utcnow()
        await self.db.commit()
        return True

    async def get_subscription_status(self, user_id: int) -> Optional[Subscription]:
        """Get user's subscription status."""
        result = await self.db.execute(
            select(Subscription).where(Subscription.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def upgrade_subscription(
        self,
        user_id: int,
        tier: SubscriptionTier = SubscriptionTier.PROFESSIONAL,
        payment_method: str = "simulated",
        billing_details: Optional[str] = None
    ) -> Subscription:
        """Upgrade user subscription (simulated payment)."""
        subscription = await self.get_subscription_status(user_id)
        if not subscription:
            raise ValueError("User has no subscription record")

        # Create payment transaction (simulated)
        amount = 29.99 if tier == SubscriptionTier.PROFESSIONAL else 0.0
        transaction = PaymentTransaction(
            subscription_id=subscription.id,
            amount=amount,
            currency="EUR",
            status=PaymentStatus.COMPLETED,  # Simulated - always succeeds
            payment_method=payment_method,
            transaction_id=f"sim_{uuid.uuid4().hex[:16]}",
            billing_details=billing_details,
        )
        self.db.add(transaction)

        # Update subscription
        subscription.tier = tier
        subscription.status = SubscriptionStatus.ACTIVE
        subscription.expires_at = datetime.utcnow() + timedelta(days=30)
        subscription.updated_at = datetime.utcnow()

        # If upgrading to pro, may upgrade role to analyst
        user = await self.get_user(user_id)
        if user and user.role == UserRole.GENERAL_USER and tier == SubscriptionTier.PROFESSIONAL:
            user.role = UserRole.ANALYST

        await self.db.commit()
        await self.db.refresh(subscription)
        return subscription

    async def cancel_subscription(self, user_id: int) -> bool:
        """Cancel user subscription."""
        subscription = await self.get_subscription_status(user_id)
        if not subscription:
            return False

        subscription.status = SubscriptionStatus.CANCELLED
        subscription.updated_at = datetime.utcnow()

        # Downgrade user role
        user = await self.get_user(user_id)
        if user and user.role == UserRole.ANALYST:
            user.role = UserRole.GENERAL_USER

        await self.db.commit()
        return True

    async def get_payment_history(self, user_id: int) -> List[PaymentTransaction]:
        """Get user's payment history."""
        subscription = await self.get_subscription_status(user_id)
        if not subscription:
            return []

        result = await self.db.execute(
            select(PaymentTransaction)
            .where(PaymentTransaction.subscription_id == subscription.id)
            .order_by(PaymentTransaction.created_at.desc())
        )
        return result.scalars().all()

    async def get_analysts(self) -> List[User]:
        """Get all analysts."""
        result = await self.db.execute(
            select(User)
            .where(User.role == UserRole.ANALYST)
            .where(User.is_active == True)
        )
        return result.scalars().all()

    async def get_team_members(self, supervisor_id: int) -> List[User]:
        """Get team members for a supervisor."""
        # For prototype, return all analysts
        # In production, would have team relationships
        return await self.get_analysts()

    async def get_user_count(self, role: Optional[UserRole] = None) -> int:
        """Get count of users."""
        query = select(func.count(User.id))
        if role:
            query = query.where(User.role == role)
        result = await self.db.execute(query)
        return result.scalar()
