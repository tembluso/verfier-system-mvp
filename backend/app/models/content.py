"""
Content and analysis related models.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Float, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class ContentCategory(str, enum.Enum):
    POLITICAL = "political"
    HEALTH = "health"
    FINANCIAL = "financial"
    SOCIAL = "social"
    TECHNOLOGY = "technology"
    ENTERTAINMENT = "entertainment"
    UNCATEGORIZED = "uncategorized"


class ContentStatus(str, enum.Enum):
    PENDING = "pending"
    ANALYZED = "analyzed"
    UNDER_REVIEW = "under_review"
    VERIFIED = "verified"
    DISMISSED = "dismissed"
    ESCALATED = "escalated"


class Platform(str, enum.Enum):
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    YOUTUBE = "youtube"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    REDDIT = "reddit"
    OTHER = "other"


class Content(Base):
    __tablename__ = "content"

    id = Column(Integer, primary_key=True, index=True)

    # Source information
    original_url = Column(String(2000), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    platform_id = Column(String(255), nullable=True)  # ID on the original platform
    author_id = Column(String(255), nullable=True)  # Author ID on the platform
    author_username = Column(String(255), nullable=True)

    # Content data
    text_content = Column(Text, nullable=True)
    media_urls = Column(JSON, nullable=True)  # List of media URLs
    timestamp = Column(DateTime, nullable=False)  # When content was posted

    # Engagement metrics
    likes = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    views = Column(Integer, default=0)

    # Analysis results
    v_score = Column(Float, default=0.0)  # Virality Score (0-10)
    category = Column(Enum(ContentCategory), default=ContentCategory.UNCATEGORIZED)
    bot_flag_status = Column(Boolean, default=False)
    bot_score = Column(Float, default=0.0)  # Probability of being bot (0-1)

    # Geospatial data
    geographic_origin = Column(String(255), nullable=True)  # Country/region
    country_code = Column(String(3), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    regional_v_score = Column(Float, default=0.0)

    # Fact-check status
    fact_check_status = Column(String(50), nullable=True)  # e.g., "verified", "false", "disputed"
    fact_check_source = Column(String(255), nullable=True)

    # Status and priority
    status = Column(Enum(ContentStatus), default=ContentStatus.PENDING)
    is_high_priority = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)

    # Manual overrides (by analysts)
    manual_v_score = Column(Float, nullable=True)
    manual_category = Column(Enum(ContentCategory), nullable=True)
    manual_bot_flag = Column(Boolean, nullable=True)

    # Timestamps
    collected_at = Column(DateTime, default=datetime.utcnow)
    analyzed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    propagation_links = relationship("PropagationLink", back_populates="content", foreign_keys="PropagationLink.content_id")
    notes = relationship("Note", back_populates="content")
    trend_snapshots = relationship("ViralityTrendSnapshot", back_populates="content")
    assignments = relationship("ContentAssignment", back_populates="content")
    case_file_items = relationship("CaseFileContent", back_populates="content")

    @property
    def effective_v_score(self) -> float:
        """Get the effective V-Score (manual override or calculated)."""
        return self.manual_v_score if self.manual_v_score is not None else self.v_score

    @property
    def effective_category(self) -> ContentCategory:
        """Get the effective category (manual override or calculated)."""
        return self.manual_category if self.manual_category is not None else self.category

    @property
    def effective_bot_flag(self) -> bool:
        """Get the effective bot flag (manual override or calculated)."""
        return self.manual_bot_flag if self.manual_bot_flag is not None else self.bot_flag_status


class PropagationLink(Base):
    """Tracks how content spreads across platforms."""
    __tablename__ = "propagation_links"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    parent_content_id = Column(Integer, ForeignKey("content.id"), nullable=True)  # Original/source content

    spread_chain_info = Column(Text, nullable=True)  # JSON describing the spread path
    shared_url = Column(String(2000), nullable=True)
    platform_source = Column(Enum(Platform), nullable=True)
    detected_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="propagation_links", foreign_keys=[content_id])
    parent_content = relationship("Content", foreign_keys=[parent_content_id])


class Note(Base):
    """Analyst notes on content."""
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    note_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="notes")
    author = relationship("User", back_populates="notes")


class ViralityTrendSnapshot(Base):
    """Historical snapshots of virality scores for trend analysis."""
    __tablename__ = "virality_trend_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)

    v_score_snapshot = Column(Float, nullable=False)
    growth_rate = Column(Float, default=0.0)  # Percentage change from previous snapshot
    likes_snapshot = Column(Integer, default=0)
    shares_snapshot = Column(Integer, default=0)
    comments_snapshot = Column(Integer, default=0)

    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    content = relationship("Content", back_populates="trend_snapshots")
