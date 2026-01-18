"""
Monitoring topics and platform connection models.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base
from app.models.content import Platform


class ConnectionStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class MonitoringTopic(Base):
    """Keywords, phrases, and hashtags to monitor."""
    __tablename__ = "monitoring_topics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=True)

    # Search criteria
    keywords = Column(JSON, nullable=True)  # List of keywords
    phrases = Column(JSON, nullable=True)  # List of phrases
    hashtags = Column(JSON, nullable=True)  # List of hashtags

    # Configuration
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=5)  # 1-10, higher = more important

    # Statistics
    total_content_collected = Column(Integer, default=0)
    average_v_score = Column(Float, default=0.0)
    last_spike_detected = Column(DateTime, nullable=True)

    # Management
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    alerts = relationship("Alert", back_populates="monitoring_topic")


class PlatformConnection(Base):
    """External platform API connections."""
    __tablename__ = "platform_connections"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(Enum(Platform), nullable=False, unique=True)
    name = Column(String(255), nullable=False)  # Display name

    # Connection details (encrypted in production)
    api_endpoint = Column(String(500), nullable=True)
    credentials = Column(String(2000), nullable=True)  # Encrypted JSON

    # Status and health
    status = Column(Enum(ConnectionStatus), default=ConnectionStatus.INACTIVE)
    latency_ms = Column(Float, default=0.0)
    error_rate = Column(Float, default=0.0)
    last_successful_fetch = Column(DateTime, nullable=True)
    last_error_message = Column(String(1000), nullable=True)

    # Configuration
    is_enabled = Column(Boolean, default=False)
    rate_limit_remaining = Column(Integer, nullable=True)
    rate_limit_reset = Column(DateTime, nullable=True)

    # Management
    configured_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    admin = relationship("User", foreign_keys=[configured_by])
    health_metrics = relationship("PlatformHealthMetric", back_populates="platform_connection")


class PlatformHealthMetric(Base):
    """Historical health metrics for platform connections."""
    __tablename__ = "platform_health_metrics"

    id = Column(Integer, primary_key=True, index=True)
    platform_connection_id = Column(Integer, ForeignKey("platform_connections.id"), nullable=False)

    latency_ms = Column(Float, nullable=False)
    error_rate = Column(Float, nullable=False)
    requests_made = Column(Integer, default=0)
    requests_failed = Column(Integer, default=0)

    recorded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    platform_connection = relationship("PlatformConnection", back_populates="health_metrics")
