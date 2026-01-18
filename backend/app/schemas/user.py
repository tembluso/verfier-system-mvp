"""
User-related Pydantic schemas.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from app.models.user import UserRole, SubscriptionTier, SubscriptionStatus


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2, max_length=255)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=255)
    expertise_area: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_2fa_enabled: bool
    is_active: bool
    is_verified: bool
    expertise_area: Optional[str] = None
    created_at: datetime
    last_login: Optional[datetime] = None
    subscription_tier: Optional[SubscriptionTier] = None
    subscription_status: Optional[SubscriptionStatus] = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    requires_2fa: bool = False
    user: Optional[UserResponse] = None


class TokenData(BaseModel):
    user_id: int
    email: str
    role: UserRole
    is_2fa_verified: bool = False


class TwoFASetup(BaseModel):
    secret: str
    qr_code: str  # Base64 encoded QR code image


class TwoFAVerify(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


class RoleChange(BaseModel):
    user_id: int
    new_role: UserRole


class SubscriptionUpgrade(BaseModel):
    tier: SubscriptionTier = SubscriptionTier.PROFESSIONAL
    payment_method: str = "simulated"
    billing_details: Optional[str] = None
