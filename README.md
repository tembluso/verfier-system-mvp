# VERIFIER - Misinformation Detection Platform

A web-based analytical platform designed to support verification teams in the fight against misinformation.

## Features

- **Content Monitoring**: Monitor and ingest content from multiple platforms (Twitter, Facebook, Instagram, Telegram, YouTube)
- **Virality Analysis (V-Score)**: Calculate virality scores based on engagement, spread rate, and velocity
- **Bot Detection**: Identify content from automated accounts
- **Content Classification**: Categorize content by topic (political, health, financial, social, etc.)
- **Geospatial Visualization**: Interactive heat maps showing regional misinformation activity
- **Workflow Management**: Assign content to analysts and create case files
- **Role-Based Access Control**: Different capabilities for General Users, Analysts, Supervisors, and Admins
- **Two-Factor Authentication**: Optional 2FA for enhanced security
- **Subscription Tiers**: Free and Professional plans with different features

## Tech Stack

### Backend
- **Python 3.10+** with FastAPI
- **SQLAlchemy** with async support
- **SQLite** database (easily upgradeable to PostgreSQL)
- **JWT** authentication
- **TOTP** for 2FA (pyotp)
- **Faker** for mock data generation

### Frontend
- **React 18** with TypeScript
- **Vite** for fast development
- **Tailwind CSS** for styling
- **React Router** for navigation
- **Recharts** for data visualization
- **Leaflet** for geospatial maps
- **Lucide React** for icons
- **Axios** for API requests

## Project Structure

```
verifier/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Configuration, database, security
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── main.py        # FastAPI app entry
│   ├── requirements.txt
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── components/    # Reusable components
│   │   ├── contexts/      # React contexts
│   │   ├── pages/         # Page components
│   │   └── services/      # API service
│   ├── package.json
│   └── vite.config.ts
├── start_backend.bat      # Windows script to start backend
└── start_frontend.bat     # Windows script to start frontend
```

## Getting Started

### Prerequisites
- Python 3.10 or higher
- Node.js 18 or higher
- npm

### Installation

1. **Clone the repository**

2. **Start the Backend**
   ```bash
   cd backend
   pip install -r requirements.txt
   python run.py
   ```
   Or on Windows, double-click `start_backend.bat`

   The backend will be available at http://localhost:8000
   API documentation at http://localhost:8000/docs

3. **Start the Frontend** (in a new terminal)
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Or on Windows, double-click `start_frontend.bat`

   The frontend will be available at http://localhost:5173

### First Run

On first startup, the system will:
1. Create the SQLite database
2. Create a default admin user

**Default Admin Credentials:**
- Email: admin@verifier.com
- Password: admin123

### Populating with Mock Data

To populate the database with realistic demo data (200 content items, users, alerts, etc.):

```bash
cd backend
python populate_db.py
```

This will create:
- 4 additional users with different roles
- 5 monitoring topics with keywords
- 200 content items with varying V-Scores, platforms, and categories
- Alerts for high V-Score and bot-detected content
- Notifications for each user
- 5 sample case files

**All Demo Accounts:**
| Email | Password | Role |
|-------|----------|------|
| admin@verifier.com | admin123 | Admin |
| supervisor@verifier.com | supervisor123 | Supervisor |
| analyst@verifier.com | analyst123 | Analyst |
| analyst2@verifier.com | analyst123 | Analyst |
| user@verifier.com | user123 | General User |

To reset the database and start fresh:
```bash
cd backend
del verifier.db   # Windows
rm verifier.db    # Mac/Linux
python populate_db.py
```

## User Roles

| Role | Capabilities |
|------|-------------|
| General User | View low V-Score content, basic dashboard |
| Analyst | Full content access, add notes, manage monitoring topics |
| Supervisor | User management, content assignment, case file creation |
| Admin | Full system access, all supervisor capabilities |

## Key Features Explained

### V-Score (Virality Score)
A composite metric (0-100) calculated from:
- Engagement metrics (likes, shares, comments)
- Spread rate
- Author reach
- Content velocity
- Time decay factor

### Bot Detection
Identifies suspicious accounts based on:
- Username patterns
- Posting frequency
- Engagement ratios
- Account age indicators

### Monitoring Topics
Configure topics with:
- Keywords to track
- Target platforms
- Active/inactive status

### Case Files
Bundle related content items for:
- Investigation tracking
- Report generation
- Export capabilities

## API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Environment Variables

The backend uses the following environment variables (optional):
- `SECRET_KEY`: JWT secret key (auto-generated if not set)
- `DEBUG`: Enable debug mode (default: true)
- `DATABASE_URL`: Database connection string (default: SQLite)

## License

This project was created for the Software Engineering course at Universidad Carlos III de Madrid (UC3M).
