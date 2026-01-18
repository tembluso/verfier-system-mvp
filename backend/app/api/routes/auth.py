"""
Authentication routes.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.auth_manager import AuthManager
from app.services.notification_service import NotificationService
from app.models.workflow import ActionType
from app.schemas.user import (
    UserCreate, UserLogin, UserResponse, Token, TwoFASetup, TwoFAVerify, PasswordChange
)
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Token)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    auth_manager = AuthManager(db)

    try:
        user = await auth_manager.register_user(user_data)
        token = await auth_manager.create_token(user, is_2fa_verified=True)

        # Log action
        notification_service = NotificationService(db)
        await notification_service.log_action(
            action_type=ActionType.CREATE,
            entity_type="user",
            entity_id=user.id,
            user_id=user.id,
        )

        return token

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Login with email and password."""
    auth_manager = AuthManager(db)
    user, requires_2fa = await auth_manager.authenticate(credentials)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Create token (2FA not verified yet if required)
    token = await auth_manager.create_token(user, is_2fa_verified=not requires_2fa)

    # Log action
    notification_service = NotificationService(db)
    await notification_service.log_action(
        action_type=ActionType.LOGIN,
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
    )

    return token


@router.post("/verify-2fa", response_model=Token)
async def verify_2fa(
    data: TwoFAVerify,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Verify 2FA code after login."""
    auth_manager = AuthManager(db)

    if await auth_manager.verify_2fa_login(current_user.id, data.code):
        # Create new token with 2FA verified
        token = await auth_manager.create_token(current_user, is_2fa_verified=True)
        return token

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid 2FA code",
    )


@router.post("/setup-2fa", response_model=TwoFASetup)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set up 2FA for the current user."""
    auth_manager = AuthManager(db)

    try:
        setup_data = await auth_manager.setup_2fa(current_user.id)
        return setup_data

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/enable-2fa")
async def enable_2fa(
    data: TwoFAVerify,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Enable 2FA by verifying the code."""
    auth_manager = AuthManager(db)

    if await auth_manager.verify_and_enable_2fa(current_user.id, data.code):
        return {"message": "2FA enabled successfully"}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid 2FA code",
    )


@router.post("/disable-2fa")
async def disable_2fa(
    data: TwoFAVerify,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Disable 2FA (requires current 2FA code)."""
    auth_manager = AuthManager(db)

    # Verify current code first
    if not await auth_manager.verify_2fa_login(current_user.id, data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid 2FA code",
        )

    if await auth_manager.disable_2fa(current_user.id):
        return {"message": "2FA disabled successfully"}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Failed to disable 2FA",
    )


@router.post("/change-password")
async def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Change user password."""
    auth_manager = AuthManager(db)

    if await auth_manager.change_password(
        current_user.id,
        data.current_password,
        data.new_password
    ):
        return {"message": "Password changed successfully"}

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid current password",
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user information."""
    subscription_tier = None
    subscription_status = None
    if current_user.subscription:
        subscription_tier = current_user.subscription.tier
        subscription_status = current_user.subscription.status

    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_2fa_enabled=current_user.is_2fa_enabled,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        expertise_area=current_user.expertise_area,
        created_at=current_user.created_at,
        last_login=current_user.last_login,
        subscription_tier=subscription_tier,
        subscription_status=subscription_status,
    )
