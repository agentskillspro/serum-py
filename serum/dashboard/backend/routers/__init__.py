"""
API routers for the dashboard backend.
"""

from .health import router as health_router
from .fingerprints import router as fingerprints_router
from .evaluations import router as evaluations_router
from .exports import router as exports_router
from .visualization import router as visualization_router
from .websocket import router as websocket_router

__all__ = [
    "health_router",
    "fingerprints_router",
    "evaluations_router",
    "exports_router",
    "visualization_router",
    "websocket_router",
]
