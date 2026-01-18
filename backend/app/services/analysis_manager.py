"""
Analysis Manager Service.
Handles V-Score calculation, content classification, bot detection, and trend analysis.
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
import random
import math
import re

from app.models.content import Content, ContentCategory, ContentStatus, Platform, ViralityTrendSnapshot
from app.models.monitoring import MonitoringTopic
from app.core.config import settings


# Keywords for category classification
CATEGORY_KEYWORDS = {
    ContentCategory.POLITICAL: [
        "government", "election", "politician", "president", "congress", "senate",
        "vote", "policy", "democrat", "republican", "law", "legislation", "trump",
        "biden", "politics", "campaign", "party", "liberal", "conservative"
    ],
    ContentCategory.HEALTH: [
        "vaccine", "covid", "doctor", "hospital", "medicine", "disease", "cure",
        "treatment", "health", "virus", "pandemic", "symptom", "pharmaceutical",
        "drug", "cancer", "diabetes", "immune", "natural remedy"
    ],
    ContentCategory.FINANCIAL: [
        "money", "bank", "invest", "stock", "crypto", "bitcoin", "economy",
        "market", "profit", "rich", "wealth", "trading", "forex", "scam",
        "recession", "inflation", "dollar", "currency"
    ],
    ContentCategory.SOCIAL: [
        "celebrity", "viral", "trending", "share", "like", "follow", "famous",
        "influencer", "scandal", "shocking", "breaking", "exposed", "secret"
    ],
    ContentCategory.TECHNOLOGY: [
        "ai", "robot", "computer", "software", "app", "phone", "internet",
        "hack", "data", "privacy", "tech", "digital", "algorithm", "cyber"
    ],
    ContentCategory.ENTERTAINMENT: [
        "movie", "music", "actor", "singer", "concert", "show", "tv",
        "netflix", "youtube", "game", "sport", "celebrity"
    ],
}

# Bot detection patterns
BOT_INDICATORS = [
    r"follow\s+back",
    r"click\s+(here|link)",
    r"free\s+(gift|money|offer)",
    r"limited\s+time",
    r"act\s+now",
    r"don't\s+miss",
    r"100%\s+(guaranteed|free)",
    r"https?://bit\.ly/",
    r"https?://t\.co/",
]


class AnalysisManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def calculate_v_score(self, content: Content) -> float:
        """
        Calculate Virality Score (V-Score) for content.
        Scale: 0-10, based on engagement metrics and spread rate.
        """
        # Engagement component (40% weight)
        total_engagement = content.likes + (content.shares * 2) + (content.comments * 1.5)
        engagement_score = min(10, math.log10(max(1, total_engagement)) * 2)

        # Spread rate component (30% weight) - based on shares relative to views
        if content.views > 0:
            spread_rate = (content.shares / content.views) * 100
            spread_score = min(10, spread_rate * 2)
        else:
            spread_score = content.shares / 100 if content.shares > 0 else 0

        # Recency component (20% weight) - newer content scores higher
        hours_old = (datetime.utcnow() - content.timestamp).total_seconds() / 3600
        recency_score = max(0, 10 - (hours_old / 24))

        # Velocity component (10% weight) - engagement per hour
        if hours_old > 0:
            velocity = total_engagement / hours_old
            velocity_score = min(10, math.log10(max(1, velocity)) * 2)
        else:
            velocity_score = 5

        # Calculate weighted average
        v_score = (
            engagement_score * 0.4 +
            spread_score * 0.3 +
            recency_score * 0.2 +
            velocity_score * 0.1
        )

        # Add some randomness for demo purposes (±0.5)
        v_score += random.uniform(-0.5, 0.5)

        return round(max(0, min(10, v_score)), 2)

    async def classify_content(self, content: Content) -> ContentCategory:
        """
        Classify content into predefined categories using keyword matching.
        In production, this would use ML models.
        """
        if not content.text_content:
            return ContentCategory.UNCATEGORIZED

        text_lower = content.text_content.lower()
        scores = {}

        for category, keywords in CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            scores[category] = score

        # Get category with highest score
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)

        return ContentCategory.UNCATEGORIZED

    async def detect_bot(self, content: Content) -> tuple[bool, float]:
        """
        Detect if content is likely from a bot.
        Returns (is_bot, confidence_score).
        """
        bot_score = 0.0
        indicators_found = 0

        if content.text_content:
            text = content.text_content.lower()

            # Check for bot patterns
            for pattern in BOT_INDICATORS:
                if re.search(pattern, text, re.IGNORECASE):
                    indicators_found += 1

            # Excessive hashtags
            hashtag_count = text.count('#')
            if hashtag_count > 5:
                bot_score += 0.1 * min(hashtag_count - 5, 5)

            # Excessive URLs
            url_count = len(re.findall(r'https?://', text))
            if url_count > 2:
                bot_score += 0.1 * min(url_count - 2, 3)

            # ALL CAPS ratio
            if len(text) > 0:
                caps_ratio = sum(1 for c in text if c.isupper()) / len(text)
                if caps_ratio > 0.5:
                    bot_score += 0.2

        # Pattern indicators
        bot_score += indicators_found * 0.15

        # Unusual engagement ratio (very high shares compared to likes)
        if content.likes > 0 and content.shares > content.likes * 5:
            bot_score += 0.2

        # Very new account with high engagement (simulated check)
        if random.random() < 0.1:  # 10% chance of "new account" flag
            bot_score += 0.15

        # Normalize score
        bot_score = min(1.0, bot_score)

        # Add small random variation
        bot_score += random.uniform(-0.05, 0.05)
        bot_score = max(0, min(1.0, bot_score))

        is_bot = bot_score >= settings.BOT_DETECTION_THRESHOLD

        return is_bot, round(bot_score, 2)

    async def analyze_content(self, content_id: int) -> Optional[Content]:
        """
        Perform full analysis on a piece of content.
        """
        result = await self.db.execute(
            select(Content).where(Content.id == content_id)
        )
        content = result.scalar_one_or_none()

        if not content:
            return None

        # Calculate V-Score
        content.v_score = await self.calculate_v_score(content)

        # Classify content
        content.category = await self.classify_content(content)

        # Detect bots
        is_bot, bot_score = await self.detect_bot(content)
        content.bot_flag_status = is_bot
        content.bot_score = bot_score

        # Calculate regional V-Score (same as V-Score for prototype)
        content.regional_v_score = content.v_score

        # Mark as analyzed
        content.status = ContentStatus.ANALYZED
        content.analyzed_at = datetime.utcnow()

        # Set high priority if V-Score is high
        if content.v_score >= settings.VIRALITY_THRESHOLD_HIGH:
            content.is_high_priority = True

        await self.db.commit()
        await self.db.refresh(content)

        return content

    async def analyze_batch(self, content_ids: List[int]) -> List[Content]:
        """Analyze multiple pieces of content."""
        analyzed = []
        for content_id in content_ids:
            content = await self.analyze_content(content_id)
            if content:
                analyzed.append(content)
        return analyzed

    async def analyze_all_pending(self) -> int:
        """Analyze all pending content."""
        result = await self.db.execute(
            select(Content).where(Content.status == ContentStatus.PENDING)
        )
        pending = result.scalars().all()

        count = 0
        for content in pending:
            await self.analyze_content(content.id)
            count += 1

        return count

    async def create_trend_snapshot(self, content_id: int) -> Optional[ViralityTrendSnapshot]:
        """Create a trend snapshot for content."""
        result = await self.db.execute(
            select(Content).where(Content.id == content_id)
        )
        content = result.scalar_one_or_none()

        if not content:
            return None

        # Get previous snapshot for growth rate calculation
        prev_result = await self.db.execute(
            select(ViralityTrendSnapshot)
            .where(ViralityTrendSnapshot.content_id == content_id)
            .order_by(ViralityTrendSnapshot.timestamp.desc())
            .limit(1)
        )
        prev_snapshot = prev_result.scalar_one_or_none()

        growth_rate = 0.0
        if prev_snapshot and prev_snapshot.v_score_snapshot > 0:
            growth_rate = ((content.v_score - prev_snapshot.v_score_snapshot)
                          / prev_snapshot.v_score_snapshot) * 100

        snapshot = ViralityTrendSnapshot(
            content_id=content_id,
            v_score_snapshot=content.v_score,
            growth_rate=round(growth_rate, 2),
            likes_snapshot=content.likes,
            shares_snapshot=content.shares,
            comments_snapshot=content.comments,
        )
        self.db.add(snapshot)
        await self.db.commit()
        await self.db.refresh(snapshot)

        return snapshot

    async def get_content_trends(
        self,
        content_id: int,
        hours: int = 24
    ) -> List[ViralityTrendSnapshot]:
        """Get trend snapshots for content."""
        since = datetime.utcnow() - timedelta(hours=hours)
        result = await self.db.execute(
            select(ViralityTrendSnapshot)
            .where(
                and_(
                    ViralityTrendSnapshot.content_id == content_id,
                    ViralityTrendSnapshot.timestamp >= since
                )
            )
            .order_by(ViralityTrendSnapshot.timestamp)
        )
        return result.scalars().all()

    async def get_topic_trends(
        self,
        topic_id: int,
        hours: int = 168  # 7 days default
    ) -> Dict:
        """Get aggregated trends for a monitoring topic."""
        topic_result = await self.db.execute(
            select(MonitoringTopic).where(MonitoringTopic.id == topic_id)
        )
        topic = topic_result.scalar_one_or_none()

        if not topic:
            return {}

        since = datetime.utcnow() - timedelta(hours=hours)

        # Get content related to topic keywords
        # For prototype, get all content in timeframe
        result = await self.db.execute(
            select(Content)
            .where(Content.collected_at >= since)
            .order_by(Content.collected_at)
        )
        contents = result.scalars().all()

        # Aggregate by hour
        hourly_data = {}
        for content in contents:
            hour_key = content.collected_at.strftime("%Y-%m-%d %H:00")
            if hour_key not in hourly_data:
                hourly_data[hour_key] = {"v_score_sum": 0, "count": 0}
            hourly_data[hour_key]["v_score_sum"] += content.v_score
            hourly_data[hour_key]["count"] += 1

        data_points = []
        for hour, data in sorted(hourly_data.items()):
            avg_v_score = data["v_score_sum"] / data["count"] if data["count"] > 0 else 0
            data_points.append({
                "timestamp": hour,
                "v_score": round(avg_v_score, 2),
                "count": data["count"],
            })

        return {
            "topic_id": topic_id,
            "topic_name": topic.name,
            "data_points": data_points,
        }

    async def get_geospatial_data(self) -> List[Dict]:
        """Get aggregated geospatial data for heat map."""
        result = await self.db.execute(
            select(
                Content.country_code,
                Content.geographic_origin,
                func.avg(Content.latitude).label("lat"),
                func.avg(Content.longitude).label("lng"),
                func.avg(Content.v_score).label("avg_v_score"),
                func.count(Content.id).label("count")
            )
            .where(Content.country_code.isnot(None))
            .group_by(Content.country_code, Content.geographic_origin)
        )

        data_points = []
        for row in result:
            data_points.append({
                "country_code": row.country_code,
                "country_name": row.geographic_origin,
                "latitude": row.lat,
                "longitude": row.lng,
                "v_score": round(row.avg_v_score, 2),
                "content_count": row.count,
            })

        return data_points

    async def detect_virality_spike(self, topic_id: int) -> Optional[Dict]:
        """
        Detect if there's a virality spike for a topic.
        Returns spike details if detected, None otherwise.
        """
        # Get average V-Score for last 24 hours
        past_24h = datetime.utcnow() - timedelta(hours=24)
        past_4h = datetime.utcnow() - timedelta(hours=4)

        # Get average from 24-4 hours ago
        baseline_result = await self.db.execute(
            select(func.avg(Content.v_score))
            .where(
                and_(
                    Content.collected_at >= past_24h,
                    Content.collected_at < past_4h
                )
            )
        )
        baseline_avg = baseline_result.scalar() or 0

        # Get average from last 4 hours
        recent_result = await self.db.execute(
            select(func.avg(Content.v_score))
            .where(Content.collected_at >= past_4h)
        )
        recent_avg = recent_result.scalar() or 0

        # Check for 25% increase
        if baseline_avg > 0 and recent_avg > baseline_avg * 1.25:
            increase_pct = ((recent_avg - baseline_avg) / baseline_avg) * 100
            return {
                "topic_id": topic_id,
                "baseline_v_score": round(baseline_avg, 2),
                "current_v_score": round(recent_avg, 2),
                "increase_percentage": round(increase_pct, 1),
                "detected_at": datetime.utcnow().isoformat(),
            }

        return None
