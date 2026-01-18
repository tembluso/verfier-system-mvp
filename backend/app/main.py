"""
VERIFIER - Main FastAPI Application
A web-based analytical platform for misinformation detection and verification.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import init_db
from app.api.routes import (
    auth_router,
    users_router,
    content_router,
    monitoring_router,
    workflow_router,
    dashboard_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print("Starting VERIFIER system...")
    await init_db()
    print("Database initialized.")

    yield

    # Shutdown
    print("Shutting down VERIFIER system...")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    VERIFIER is a web-based analytical platform designed to support verification teams
    in the fight against misinformation.

    ## Features

    - **Content Monitoring**: Monitor and ingest content from multiple platforms
    - **Virality Analysis**: Calculate V-Scores and detect viral content
    - **Bot Detection**: Identify content from automated accounts
    - **Content Classification**: Categorize content by topic
    - **Geospatial Visualization**: Interactive heat maps showing regional activity
    - **Workflow Management**: Assign content to analysts and create case files
    - **Role-Based Access**: Different capabilities for General Users, Analysts, Supervisors, and Admins

    ## Authentication

    All endpoints (except registration and login) require JWT authentication.
    Include the token in the Authorization header: `Bearer <token>`
    """,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(content_router, prefix="/api")
app.include_router(monitoring_router, prefix="/api")
app.include_router(workflow_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs_url": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
