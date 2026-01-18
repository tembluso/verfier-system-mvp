"""
Ingestion Manager Service.
Handles data acquisition from external platforms (mock data for prototype).
"""
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import random
from faker import Faker

from app.models.content import Content, Platform, ContentCategory
from app.models.monitoring import MonitoringTopic, PlatformConnection, ConnectionStatus


fake = Faker()

# Country data for geospatial features
COUNTRIES = [
    {"code": "US", "name": "United States", "lat": 37.0902, "lng": -95.7129},
    {"code": "GB", "name": "United Kingdom", "lat": 55.3781, "lng": -3.4360},
    {"code": "ES", "name": "Spain", "lat": 40.4637, "lng": -3.7492},
    {"code": "FR", "name": "France", "lat": 46.2276, "lng": 2.2137},
    {"code": "DE", "name": "Germany", "lat": 51.1657, "lng": 10.4515},
    {"code": "IT", "name": "Italy", "lat": 41.8719, "lng": 12.5674},
    {"code": "BR", "name": "Brazil", "lat": -14.2350, "lng": -51.9253},
    {"code": "MX", "name": "Mexico", "lat": 23.6345, "lng": -102.5528},
    {"code": "AR", "name": "Argentina", "lat": -38.4161, "lng": -63.6167},
    {"code": "IN", "name": "India", "lat": 20.5937, "lng": 78.9629},
    {"code": "JP", "name": "Japan", "lat": 36.2048, "lng": 138.2529},
    {"code": "AU", "name": "Australia", "lat": -25.2744, "lng": 133.7751},
    {"code": "CA", "name": "Canada", "lat": 56.1304, "lng": -106.3468},
    {"code": "RU", "name": "Russia", "lat": 61.5240, "lng": 105.3188},
    {"code": "CN", "name": "China", "lat": 35.8617, "lng": 104.1954},
]

# Sample misinformation-related content templates
CONTENT_TEMPLATES = {
    ContentCategory.POLITICAL: [
        "BREAKING: Secret government documents reveal {claim}! Share before they delete this!",
        "They don't want you to know that {claim}. Wake up people!",
        "EXPOSED: {politician} caught {action}. The mainstream media is silent!",
        "URGENT: New law will {consequence}. Act now before it's too late!",
    ],
    ContentCategory.HEALTH: [
        "Doctors HATE this one simple trick: {remedy} cures {disease} in just {days} days!",
        "WARNING: {product} contains {substance} that causes {condition}!",
        "Big Pharma doesn't want you to know about {remedy}. Natural cure for {disease}!",
        "SHOCKING study reveals {food} is actually {claim}. Stop eating it NOW!",
    ],
    ContentCategory.FINANCIAL: [
        "This {asset} is about to EXPLODE! Get in now before it's too late!",
        "Banks are HIDING this from you: {claim}. Protect your money!",
        "Secret method to make ${amount} daily working from home! Click here!",
        "The economy is about to CRASH! Here's how to protect yourself...",
    ],
    ContentCategory.SOCIAL: [
        "You won't BELIEVE what {celebrity} just did! Click to see the video!",
        "VIRAL: {number} people have shared this in the last hour!",
        "This {thing} is BANNED in {countries} countries but legal here!",
        "Scientists discover that {common_belief} is actually WRONG!",
    ],
}


class IngestionManager:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_mock_content(self, count: int = 100, topic_id: Optional[int] = None) -> List[Content]:
        """Generate mock social media content for testing."""
        contents = []
        topic = None

        if topic_id:
            result = await self.db.execute(
                select(MonitoringTopic).where(MonitoringTopic.id == topic_id)
            )
            topic = result.scalar_one_or_none()

        for _ in range(count):
            platform = random.choice(list(Platform))
            category = random.choice(list(ContentCategory))
            country = random.choice(COUNTRIES)

            # Generate engagement metrics (with realistic distribution)
            base_engagement = random.randint(10, 10000)
            likes = int(base_engagement * random.uniform(0.5, 2.0))
            shares = int(base_engagement * random.uniform(0.1, 0.5))
            comments = int(base_engagement * random.uniform(0.05, 0.3))
            views = int(base_engagement * random.uniform(5, 20))

            # Generate text content
            if category in CONTENT_TEMPLATES:
                template = random.choice(CONTENT_TEMPLATES[category])
                text_content = self._fill_template(template, category)
            else:
                text_content = fake.text(max_nb_chars=280)

            # Include topic keywords if available
            if topic and topic.keywords:
                keyword = random.choice(topic.keywords)
                text_content = f"{text_content} #{keyword}"

            # Generate timestamp (within last 7 days)
            timestamp = datetime.utcnow() - timedelta(
                hours=random.randint(0, 168),
                minutes=random.randint(0, 59)
            )

            content = Content(
                original_url=f"https://{platform.value}.com/post/{fake.uuid4()[:8]}",
                platform=platform,
                platform_id=fake.uuid4()[:12],
                author_id=fake.uuid4()[:10],
                author_username=fake.user_name(),
                text_content=text_content,
                timestamp=timestamp,
                likes=likes,
                shares=shares,
                comments=comments,
                views=views,
                geographic_origin=country["name"],
                country_code=country["code"],
                latitude=country["lat"] + random.uniform(-2, 2),
                longitude=country["lng"] + random.uniform(-2, 2),
                category=category,
            )
            contents.append(content)
            self.db.add(content)

        await self.db.commit()

        # Update topic statistics if applicable
        if topic:
            topic.total_content_collected += count
            await self.db.commit()

        return contents

    def _fill_template(self, template: str, category: ContentCategory) -> str:
        """Fill in template placeholders with fake data."""
        replacements = {
            "{claim}": fake.sentence(nb_words=6),
            "{politician}": fake.name(),
            "{action}": random.choice(["lying", "hiding evidence", "making secret deals"]),
            "{consequence}": random.choice(["take away your rights", "increase taxes 500%", "track your every move"]),
            "{remedy}": random.choice(["lemon water", "essential oils", "meditation", "this herb"]),
            "{disease}": random.choice(["cancer", "diabetes", "heart disease", "anxiety"]),
            "{days}": str(random.randint(3, 30)),
            "{product}": random.choice(["vaccines", "processed food", "tap water", "sunscreen"]),
            "{substance}": random.choice(["toxins", "microplastics", "chemicals", "heavy metals"]),
            "{condition}": random.choice(["cancer", "infertility", "brain damage", "autoimmune disease"]),
            "{food}": random.choice(["milk", "bread", "sugar", "meat"]),
            "{asset}": random.choice(["cryptocurrency", "stock", "real estate"]),
            "{amount}": str(random.randint(100, 10000)),
            "{celebrity}": fake.name(),
            "{number}": str(random.randint(10000, 1000000)),
            "{thing}": random.choice(["food additive", "medicine", "practice", "product"]),
            "{countries}": str(random.randint(5, 50)),
            "{common_belief}": random.choice(["eating breakfast", "8 hours of sleep", "exercising daily"]),
        }

        for key, value in replacements.items():
            template = template.replace(key, value)

        return template

    async def get_platform_connections(self) -> List[PlatformConnection]:
        """Get all platform connections."""
        result = await self.db.execute(select(PlatformConnection))
        return result.scalars().all()

    async def create_platform_connection(
        self,
        platform: Platform,
        name: str,
        admin_id: int
    ) -> PlatformConnection:
        """Create a new platform connection (simulated)."""
        connection = PlatformConnection(
            platform=platform,
            name=name,
            status=ConnectionStatus.ACTIVE,
            is_enabled=True,
            configured_by=admin_id,
            latency_ms=random.uniform(50, 200),
            error_rate=random.uniform(0, 0.05),
            last_successful_fetch=datetime.utcnow(),
        )
        self.db.add(connection)
        await self.db.commit()
        await self.db.refresh(connection)
        return connection

    async def check_platform_health(self, platform: Platform) -> dict:
        """Check health of a platform connection (simulated)."""
        result = await self.db.execute(
            select(PlatformConnection).where(PlatformConnection.platform == platform)
        )
        connection = result.scalar_one_or_none()

        if not connection:
            return {
                "platform": platform.value,
                "status": "not_configured",
                "latency_ms": 0,
                "error_rate": 0,
            }

        # Simulate health check
        connection.latency_ms = random.uniform(50, 300)
        connection.error_rate = random.uniform(0, 0.1)
        connection.last_successful_fetch = datetime.utcnow()
        await self.db.commit()

        return {
            "platform": platform.value,
            "status": connection.status.value,
            "latency_ms": connection.latency_ms,
            "error_rate": connection.error_rate,
            "last_fetch": connection.last_successful_fetch.isoformat(),
        }

    async def fetch_topic_data(self, topic_id: int, count: int = 50) -> List[Content]:
        """Fetch data for a specific monitoring topic (generates mock data)."""
        return await self.generate_mock_content(count=count, topic_id=topic_id)

    async def get_content_count(self) -> int:
        """Get total content count."""
        result = await self.db.execute(select(func.count(Content.id)))
        return result.scalar()

    async def initialize_mock_platforms(self, admin_id: int):
        """Initialize mock platform connections."""
        platforms_config = [
            (Platform.TWITTER, "X (Twitter)"),
            (Platform.FACEBOOK, "Facebook"),
            (Platform.YOUTUBE, "YouTube"),
            (Platform.INSTAGRAM, "Instagram"),
            (Platform.TIKTOK, "TikTok"),
            (Platform.REDDIT, "Reddit"),
        ]

        for platform, name in platforms_config:
            existing = await self.db.execute(
                select(PlatformConnection).where(PlatformConnection.platform == platform)
            )
            if not existing.scalar_one_or_none():
                await self.create_platform_connection(platform, name, admin_id)
