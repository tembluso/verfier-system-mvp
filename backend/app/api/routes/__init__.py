# API Routes
from app.api.routes.auth import router as auth_router
from app.api.routes.users import router as users_router
from app.api.routes.content import router as content_router
from app.api.routes.monitoring import router as monitoring_router
from app.api.routes.workflow import router as workflow_router
from app.api.routes.dashboard import router as dashboard_router

__all__ = [
    "auth_router",
    "users_router",
    "content_router",
    "monitoring_router",
    "workflow_router",
    "dashboard_router",
]
