"""
User management routes.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.user_manager import UserManager
from app.services.notification_service import NotificationService
from app.models.user import User, UserRole, SubscriptionTier
from app.models.workflow import ActionType
from app.schemas.user import UserResponse, UserUpdate, RoleChange, SubscriptionUpgrade
from app.api.deps import get_current_user, get_supervisor_user, get_admin_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=List[UserResponse])
async def get_users(
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Get list of users (supervisors and admins only)."""
    user_manager = UserManager(db)
    users = await user_manager.get_users(
        role=role,
        is_active=is_active,
        page=page,
        page_size=page_size
    )

    response = []
    for user in users:
        subscription_tier = None
        subscription_status = None
        if user.subscription:
            subscription_tier = user.subscription.tier
            subscription_status = user.subscription.status

        response.append(UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_2fa_enabled=user.is_2fa_enabled,
            is_active=user.is_active,
            is_verified=user.is_verified,
            expertise_area=user.expertise_area,
            created_at=user.created_at,
            last_login=user.last_login,
            subscription_tier=subscription_tier,
            subscription_status=subscription_status,
        ))

    return response


@router.get("/analysts", response_model=List[UserResponse])
async def get_analysts(
    current_user: User = Depends(get_supervisor_user),
    db: AsyncSession = Depends(get_db)
):
    """Get list of analysts."""
    user_manager = UserManager(db)
    analysts = await user_manager.get_analysts()

    return [
        UserResponse(
            id=a.id,
            email=a.email,
            full_name=a.full_name,
            role=a.role,
            is_2fa_enabled=a.is_2fa_enabled,
            is_active=a.is_active,
            is_verified=a.is_verified,
            expertise_area=a.expertise_area,
            created_at=a.created_at,
            last_login=a.last_login,
            subscription_tier=a.subscription.tier if a.subscription else None,
            subscription_status=a.subscription.status if a.subscription else None,
        )
        for a in analysts
    ]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user by ID."""
    # Users can only view their own profile unless they're supervisor/admin
    if current_user.id != user_id and current_user.role not in [UserRole.SUPERVISOR, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    user_manager = UserManager(db)
    user = await user_manager.get_user(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_2fa_enabled=user.is_2fa_enabled,
        is_active=user.is_active,
        is_verified=user.is_verified,
        expertise_area=user.expertise_area,
        created_at=user.created_at,
        last_login=user.last_login,
        subscription_tier=user.subscription.tier if user.subscription else None,
        subscription_status=user.subscription.status if user.subscription else None,
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user profile."""
    # Users can only update their own profile unless they're admin
    if current_user.id != user_id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    user_manager = UserManager(db)
    user = await user_manager.update_user(user_id, update_data)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Log action
    notification_service = NotificationService(db)
    await notification_service.log_action(
        action_type=ActionType.UPDATE,
        entity_type="user",
        entity_id=user_id,
        user_id=current_user.id,
    )

    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_2fa_enabled=user.is_2fa_enabled,
        is_active=user.is_active,
        is_verified=user.is_verified,
        expertise_area=user.expertise_area,
        created_at=user.created_at,
        last_login=user.last_login,
        subscription_tier=user.subscription.tier if user.subscription else None,
        subscription_status=user.subscription.status if user.subscription else None,
    )


@router.post("/{user_id}/change-role")
async def change_user_role(
    user_id: int,
    role_data: RoleChange,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Change user role (admin only)."""
    user_manager = UserManager(db)
    user = await user_manager.change_user_role(user_id, role_data.new_role, current_user.id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Log action
    notification_service = NotificationService(db)
    await notification_service.log_action(
        action_type=ActionType.UPDATE,
        entity_type="user_role",
        entity_id=user_id,
        user_id=current_user.id,
        details={"new_role": role_data.new_role.value},
    )

    return {"message": f"User role changed to {role_data.new_role.value}"}


@router.post("/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Deactivate a user (admin only)."""
    user_manager = UserManager(db)

    if not await user_manager.deactivate_user(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return {"message": "User deactivated"}


@router.post("/{user_id}/activate")
async def activate_user(
    user_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Activate a user (admin only)."""
    user_manager = UserManager(db)

    if not await user_manager.activate_user(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return {"message": "User activated"}


@router.post("/subscription/upgrade")
async def upgrade_subscription(
    upgrade_data: SubscriptionUpgrade,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upgrade to professional subscription (simulated payment)."""
    user_manager = UserManager(db)

    try:
        subscription = await user_manager.upgrade_subscription(
            user_id=current_user.id,
            tier=upgrade_data.tier,
            payment_method=upgrade_data.payment_method,
            billing_details=upgrade_data.billing_details,
        )

        # Log action
        notification_service = NotificationService(db)
        await notification_service.log_action(
            action_type=ActionType.UPDATE,
            entity_type="subscription",
            entity_id=subscription.id,
            user_id=current_user.id,
        )

        return {
            "message": "Subscription upgraded successfully",
            "tier": subscription.tier.value,
            "expires_at": subscription.expires_at.isoformat() if subscription.expires_at else None,
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/subscription/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel subscription."""
    user_manager = UserManager(db)

    if not await user_manager.cancel_subscription(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to cancel subscription",
        )

    return {"message": "Subscription cancelled"}


@router.get("/subscription/history")
async def get_payment_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment history."""
    user_manager = UserManager(db)
    transactions = await user_manager.get_payment_history(current_user.id)

    return [
        {
            "id": t.id,
            "amount": t.amount,
            "currency": t.currency,
            "status": t.status.value,
            "payment_method": t.payment_method,
            "transaction_id": t.transaction_id,
            "created_at": t.created_at.isoformat(),
        }
        for t in transactions
    ]
