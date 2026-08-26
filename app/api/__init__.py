from app.api.auth import router as auth_router
from app.api.widgets import router as widgets_router
from app.api.public import router as public_router
from app.api.dashboard import router as dashboard_router

__all__ = ["auth_router", "widgets_router", "public_router", "dashboard_router"]
