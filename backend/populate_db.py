"""
Populate the database with mock data for demonstration purposes.
Run with: python populate_db.py
"""
import asyncio
import random
from datetime import datetime, timedelta
from faker import Faker

fake = Faker()

async def populate():
    """Populate database with mock data."""
    from app.core.database import AsyncSessionLocal, init_db
    from app.models.user import User, UserRole, Subscription, SubscriptionTier, SubscriptionStatus
    from app.models.content import Content, ContentCategory, Platform, Note
    from app.models.monitoring import MonitoringTopic
    from app.models.workflow import CaseFile, Alert, Notification, AlertType, AlertSeverity, NotificationType
    from app.core.security import get_password_hash
    from sqlalchemy import select

    print("Initializing database...")
    await init_db()

    async with AsyncSessionLocal() as db:
        # Check if data already exists
        result = await db.execute(select(Content).limit(1))
        if result.scalar_one_or_none():
            print("Database already populated. Delete verifier.db to reset.")
            return

        print("Creating users...")
        users = []

        # Create additional users
        user_data = [
            ("analyst@verifier.com", "analyst123", "Maria Garcia", UserRole.ANALYST),
            ("analyst2@verifier.com", "analyst123", "John Smith", UserRole.ANALYST),
            ("supervisor@verifier.com", "supervisor123", "Elena Rodriguez", UserRole.SUPERVISOR),
            ("user@verifier.com", "user123", "Carlos Lopez", UserRole.GENERAL_USER),
        ]

        for email, password, name, role in user_data:
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                full_name=name,
                role=role,
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            users.append(user)

        await db.flush()

        # Create subscriptions for users
        for user in users:
            tier = SubscriptionTier.PROFESSIONAL if random.random() > 0.5 else SubscriptionTier.FREE
            subscription = Subscription(
                user_id=user.id,
                tier=tier,
                status=SubscriptionStatus.ACTIVE,
            )
            db.add(subscription)

        # Get admin user for creating topics
        admin_result = await db.execute(
            select(User).where(User.email == "admin@verifier.com")
        )
        admin_user = admin_result.scalar_one_or_none()
        admin_id = admin_user.id if admin_user else users[0].id

        print("Creating monitoring topics...")
        topics = [
            ("COVID-19 Misinformation", ["vaccine", "covid", "pandemic", "virus", "5g", "microchip"], ["#covidtruth", "#plandemic"]),
            ("Election Fraud Claims", ["election", "fraud", "voting", "ballot", "rigged", "stolen"], ["#stopthesteal", "#electionfraud"]),
            ("AI & Deepfake Threats", ["deepfake", "AI", "artificial intelligence", "fake video", "synthetic media"], ["#deepfake", "#AIhoax"]),
            ("Financial Scams", ["crypto", "bitcoin", "investment", "guaranteed returns", "forex"], ["#cryptogains", "#getrichquick"]),
            ("Health Misinformation", ["cure", "miracle", "big pharma", "natural remedy", "detox"], ["#naturalcure", "#bigpharma"]),
        ]

        topic_objects = []
        for name, keywords, hashtags in topics:
            topic = MonitoringTopic(
                name=name,
                keywords=keywords,
                hashtags=hashtags,
                is_active=True,
                total_content_collected=random.randint(50, 500),
                average_v_score=random.uniform(30, 80),
                created_by=admin_id,
            )
            db.add(topic)
            topic_objects.append(topic)

        await db.flush()

        print("Creating content items...")
        platforms = list(Platform)
        categories = list(ContentCategory)

        # Content templates for more realistic data
        content_templates = [
            {
                "category": ContentCategory.POLITICAL,
                "templates": [
                    "BREAKING: Secret documents reveal {} government conspiracy to {}",
                    "Politicians don't want you to know about this {} scandal",
                    "The truth about {} that mainstream media won't tell you",
                    "Exposed: How {} is secretly controlling {}",
                ]
            },
            {
                "category": ContentCategory.HEALTH,
                "templates": [
                    "Doctors HATE this one weird trick to cure {}",
                    "Big Pharma doesn't want you to know about this {} remedy",
                    "EXPOSED: The truth about {} vaccines they're hiding",
                    "This natural {} cure has been suppressed for years",
                ]
            },
            {
                "category": ContentCategory.FINANCIAL,
                "templates": [
                    "Make ${}k per month with this simple {} trick",
                    "Banks are TERRIFIED of this new {} method",
                    "Secret {} investment strategy used by billionaires",
                    "This {} cryptocurrency will make you rich overnight",
                ]
            },
            {
                "category": ContentCategory.SOCIAL,
                "templates": [
                    "SHOCKING: {} celebrity caught doing {}",
                    "You won't believe what {} said about {}",
                    "This {} video is breaking the internet",
                    "VIRAL: The {} incident that has everyone talking",
                ]
            },
            {
                "category": ContentCategory.TECHNOLOGY,
                "templates": [
                    "Tech giants exposed: {} data was fabricated",
                    "The {} tech hoax: What they're not telling you",
                    "EXPOSED: {} surveillance program revealed",
                    "Why {} AI claims are completely false",
                ]
            },
        ]

        locations = [
            ("US", "United States", 37.0902, -95.7129),
            ("ES", "Spain", 40.4637, -3.7492),
            ("GB", "United Kingdom", 55.3781, -3.4360),
            ("FR", "France", 46.2276, 2.2137),
            ("DE", "Germany", 51.1657, 10.4515),
            ("IT", "Italy", 41.8719, 12.5674),
            ("BR", "Brazil", -14.2350, -51.9253),
            ("MX", "Mexico", 23.6345, -102.5528),
            ("AR", "Argentina", -38.4161, -63.6167),
            ("IN", "India", 20.5937, 78.9629),
            ("AU", "Australia", -25.2744, 133.7751),
            ("JP", "Japan", 36.2048, 138.2529),
        ]

        usernames = [
            "truth_seeker_2024", "news_alert_now", "wake_up_people", "real_news_daily",
            "freedom_voice", "patriot_news", "global_truth", "independent_reporter",
            "citizen_journalist", "breaking_updates", "viral_content_hub", "fact_checker_pro",
            "news_insider", "truth_bomb_daily", "red_pill_news", "awakened_minds",
        ]

        contents = []
        for i in range(200):
            template_group = random.choice(content_templates)
            template = random.choice(template_group["templates"])

            # Fill in template placeholders
            words = [fake.word() for _ in range(5)]
            try:
                title = template.format(*words)
            except:
                title = template

            location = random.choice(locations)
            platform = random.choice(platforms)

            # Generate realistic engagement based on v_score
            base_v_score = random.uniform(10, 95)  # V-Score is 0-100

            # Adjust engagement to correlate with v_score
            engagement_multiplier = base_v_score / 50
            likes = int(random.randint(100, 10000) * engagement_multiplier)
            shares = int(random.randint(10, 2000) * engagement_multiplier)
            comments = int(random.randint(5, 500) * engagement_multiplier)
            views = int(random.randint(1000, 100000) * engagement_multiplier)

            # Bot detection - higher v_score content more likely from bots
            is_bot = random.random() < (base_v_score / 150)
            bot_score = random.uniform(0.6, 0.95) if is_bot else random.uniform(0.1, 0.4)

            # Random timestamp within last 30 days
            days_ago = random.randint(0, 30)
            hours_ago = random.randint(0, 23)
            timestamp = datetime.utcnow() - timedelta(days=days_ago, hours=hours_ago)

            content = Content(
                original_url=f"https://{platform.value}.com/post/{fake.uuid4()[:8]}",
                platform=platform,
                platform_id=fake.uuid4()[:12],
                text_content=f"{title}\n\n{fake.paragraph(nb_sentences=5)}",
                author_id=f"{random.choice(usernames)}_{random.randint(100, 999)}",
                author_username=random.choice(usernames),
                likes=likes,
                shares=shares,
                comments=comments,
                views=views,
                timestamp=timestamp,
                collected_at=timestamp + timedelta(minutes=random.randint(5, 60)),
                category=template_group["category"],
                v_score=base_v_score,
                bot_flag_status=is_bot,
                bot_score=bot_score,
                country_code=location[0],
                geographic_origin=location[1],
                latitude=location[2] + random.uniform(-2, 2),
                longitude=location[3] + random.uniform(-2, 2),
                media_urls=[f"https://example.com/media/{fake.uuid4()[:8]}.jpg"] if random.random() > 0.5 else [],
            )
            db.add(content)
            contents.append(content)

        await db.flush()

        print("Creating alerts...")
        # Create alerts for virality spikes
        high_v_contents = [c for c in contents if c.v_score > 70][:10]
        for i, content in enumerate(high_v_contents):
            alert = Alert(
                alert_type=AlertType.VIRALITY_SPIKE,
                severity=AlertSeverity.HIGH if content.v_score > 80 else AlertSeverity.MEDIUM,
                title=f"Virality Spike Detected",
                message=f"High V-Score ({content.v_score:.1f}) content detected: {content.text_content[:100]}...",
                is_read=random.random() > 0.7,
                created_at=content.collected_at,
            )
            db.add(alert)

        # Bot cluster alerts
        bot_contents = [c for c in contents if c.bot_flag_status][:5]
        for content in bot_contents:
            alert = Alert(
                alert_type=AlertType.NEW_BOT_CLUSTER,
                severity=AlertSeverity.HIGH,
                title=f"Bot Activity Detected",
                message=f"Potential bot activity detected ({content.bot_score*100:.0f}% confidence) from @{content.author_username}",
                is_read=random.random() > 0.7,
                created_at=content.collected_at,
            )
            db.add(alert)

        print("Creating notifications...")
        for user in users:
            for _ in range(random.randint(2, 5)):
                notif_type = random.choice(list(NotificationType))
                titles = {
                    NotificationType.ASSIGNMENT: "New content assigned",
                    NotificationType.ALERT: "New alert requires attention",
                    NotificationType.SYSTEM: "System maintenance scheduled",
                    NotificationType.ESCALATION: "Content escalated for review",
                }
                notification = Notification(
                    user_id=user.id,
                    title=titles.get(notif_type, "Notification"),
                    message=fake.sentence(),
                    notification_type=notif_type,
                    is_read=random.random() > 0.5,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(0, 7)),
                )
                db.add(notification)

        print("Creating case files...")
        analyst_result = await db.execute(
            select(User).where(User.role == UserRole.ANALYST).limit(1)
        )
        analyst = analyst_result.scalar_one_or_none()

        if analyst:
            case_titles = [
                "COVID-19 Vaccine Misinformation Campaign",
                "Election Fraud Claims Investigation",
                "Cryptocurrency Scam Network",
                "Health Supplement False Claims",
                "AI Deepfake Disinformation Campaign",
            ]

            for title in case_titles:
                case_file = CaseFile(
                    title=title,
                    description=fake.paragraph(nb_sentences=3),
                    is_finalized=random.choice([True, False]),
                    created_by_id=analyst.id,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(1, 14)),
                )
                db.add(case_file)

        await db.commit()
        print("\n✓ Database populated successfully!")
        print("\nCreated:")
        print(f"  - 4 additional users (+ admin)")
        print(f"  - {len(topic_objects)} monitoring topics")
        print(f"  - {len(contents)} content items")
        print(f"  - Multiple alerts and notifications")
        print(f"  - {len(case_titles)} case files")
        print("\nUser accounts:")
        print("  - admin@verifier.com / admin123 (Admin)")
        print("  - supervisor@verifier.com / supervisor123 (Supervisor)")
        print("  - analyst@verifier.com / analyst123 (Analyst)")
        print("  - analyst2@verifier.com / analyst123 (Analyst)")
        print("  - user@verifier.com / user123 (General User)")


if __name__ == "__main__":
    asyncio.run(populate())
