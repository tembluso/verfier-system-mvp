"""
Authentication Manager Service.
Handles user authentication, 2FA, and session management.
"""
from datetime import datetime, timedelta
from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.user import User, Subscription, UserRole, SubscriptionTier, SubscriptionStatus
from app.schemas.user import UserCreate, UserLogin, Token, TokenData, TwoFASetup
from app.core.security import (
    verify_password, get_password_hash, create_access_token, decode_token,
    generate_2fa_secret, generate_2fa_qr_code, verify_2fa_code
)
from app.core.config import settings


class AuthManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_user(self, user_data: UserCreate) -> User:
        """Register a new user."""
        # Check if user already exists
        existing = await self.get_user_by_email(user_data.email)
        if existing:
            raise ValueError("User with this email already exists")

        # Create user
        user = User(
            email=user_data.email,
            hashed_password=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            role=UserRole.GENERAL_USER,
            is_verified=True,  # For prototype, auto-verify
        )
        self.db.add(user)
        await self.db.flush()

        # Create default subscription
        subscription = Subscription(
            user_id=user.id,
            tier=SubscriptionTier.FREE,
            status=SubscriptionStatus.ACTIVE,
        )
        self.db.add(subscription)
        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def authenticate(self, credentials: UserLogin) -> Tuple[Optional[User], bool]:
        """
        Authenticate user with email and password.
        Returns (user, requires_2fa) tuple.
        """
        user = await self.get_user_by_email(credentials.email)
        if not user:
            return None, False

        if not verify_password(credentials.password, user.hashed_password):
            return None, False

        if not user.is_active:
            return None, False

        # Update last login
        user.last_login = datetime.utcnow()
        await self.db.commit()

        # Check if 2FA is required
        requires_2fa = user.is_2fa_enabled and user.two_fa_secret is not None

        return user, requires_2fa

    async def create_token(self, user: User, is_2fa_verified: bool = False) -> Token:
        """Create access token for user."""
        token_data = {
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value,
            "is_2fa_verified": is_2fa_verified,
        }
        access_token = create_access_token(token_data)

        # Get subscription info
        subscription_tier = None
        subscription_status = None
        if user.subscription:
            subscription_tier = user.subscription.tier
            subscription_status = user.subscription.status

        return Token(
            access_token=access_token,
            requires_2fa=user.is_2fa_enabled and not is_2fa_verified,
            user={
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
                "is_2fa_enabled": user.is_2fa_enabled,
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "expertise_area": user.expertise_area,
                "created_at": user.created_at,
                "last_login": user.last_login,
                "subscription_tier": subscription_tier,
                "subscription_status": subscription_status,
            }
        )

    async def setup_2fa(self, user_id: int) -> TwoFASetup:
        """Set up 2FA for a user."""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        secret = generate_2fa_secret()
        qr_code = generate_2fa_qr_code(secret, user.email)

        # Store secret temporarily (will be confirmed when user verifies)
        user.two_fa_secret = secret
        await self.db.commit()

        return TwoFASetup(secret=secret, qr_code=qr_code)

    async def verify_and_enable_2fa(self, user_id: int, code: str) -> bool:
        """Verify 2FA code and enable 2FA for user."""
        user = await self.get_user_by_id(user_id)
        if not user or not user.two_fa_secret:
            return False

        if verify_2fa_code(user.two_fa_secret, code):
            user.is_2fa_enabled = True
            await self.db.commit()
            return True

        return False

    async def verify_2fa_login(self, user_id: int, code: str) -> bool:
        """Verify 2FA code during login."""
        user = await self.get_user_by_id(user_id)
        if not user or not user.two_fa_secret:
            return False

        return verify_2fa_code(user.two_fa_secret, code)

    async def disable_2fa(self, user_id: int) -> bool:
        """Disable 2FA for a user."""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        user.is_2fa_enabled = False
        user.two_fa_secret = None
        await self.db.commit()
        return True

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.subscription))
            .where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.subscription))
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def validate_token(self, token: str) -> Optional[TokenData]:
        """Validate and decode a token."""
        payload = decode_token(token)
        if not payload:
            return None

        return TokenData(
            user_id=payload.get("user_id"),
            email=payload.get("email"),
            role=UserRole(payload.get("role")),
            is_2fa_verified=payload.get("is_2fa_verified", False),
        )

    async def change_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        """Change user password."""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        if not verify_password(current_password, user.hashed_password):
            return False

        user.hashed_password = get_password_hash(new_password)
        await self.db.commit()
        return True
