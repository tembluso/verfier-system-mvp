"""
User and authentication related models.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class UserRole(str, enum.Enum):
    GENERAL_USER = "general_user"
    ANALYST = "analyst"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"


class SubscriptionTier(str, enum.Enum):
    FREE = "free"
    PROFESSIONAL = "professional"


class SubscriptionStatus(str, enum.Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.GENERAL_USER, nullable=False)

    # 2FA
    is_2fa_enabled = Column(Boolean, default=False)
    two_fa_secret = Column(String(255), nullable=True)

    # Account status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)

    # Analyst specific fields
    expertise_area = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    subscription = relationship("Subscription", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user")
    assigned_content = relationship("ContentAssignment", back_populates="analyst", foreign_keys="ContentAssignment.analyst_id")
    supervised_assignments = relationship("ContentAssignment", back_populates="supervisor", foreign_keys="ContentAssignment.assigned_by")
    notes = relationship("Note", back_populates="author")
    case_files = relationship("CaseFile", back_populates="created_by")
    audit_logs = relationship("AuditLog", back_populates="user")

    @property
    def is_pro_user(self) -> bool:
        """Check if user has professional subscription."""
        if self.subscription and self.subscription.status == SubscriptionStatus.ACTIVE:
            return self.subscription.tier == SubscriptionTier.PROFESSIONAL
        return False

    @property
    def requires_2fa(self) -> bool:
        """Check if user role requires 2FA."""
        return self.role in [UserRole.ANALYST, UserRole.SUPERVISOR, UserRole.ADMIN]


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    tier = Column(Enum(SubscriptionTier), default=SubscriptionTier.FREE, nullable=False)
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="subscription")
    transactions = relationship("PaymentTransaction", back_populates="subscription")


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="EUR")
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    payment_method = Column(String(50), nullable=True)
    transaction_id = Column(String(255), nullable=True)  # External payment gateway ID
    billing_details = Column(String(1000), nullable=True)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    subscription = relationship("Subscription", back_populates="transactions")
