"""
FastAPI application factory for Serum Dashboard.

Usage:
    # Via CLI
    serum dashboard start --port 8000

    # Programmatically
    from serum.dashboard.backend.app import create_app
    app = create_app()

    # Run with uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .config import DashboardSettings, get_settings
from .routers import (
    health_router,
    fingerprints_router,
    evaluations_router,
    exports_router,
    visualization_router,
    websocket_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    settings = get_settings()

    # Ensure directories exist
    settings.get_fingerprint_root().mkdir(parents=True, exist_ok=True)
    settings.get_test_results_root().mkdir(parents=True, exist_ok=True)
    (settings.get_test_results_root() / "test_runs").mkdir(parents=True, exist_ok=True)

    yield

    # Cleanup on shutdown (if needed)


def create_app(settings: Optional[DashboardSettings] = None) -> FastAPI:
    """
    Create and configure the FastAPI application.

    Args:
        settings: Optional settings override. If None, uses get_settings().

    Returns:
        Configured FastAPI application.
    """
    if settings is None:
        settings = get_settings()

    app = FastAPI(
        title="Serum Dashboard API",
        description="API for managing behavioral fingerprints and LLM evaluations",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount API routers
    app.include_router(health_router, tags=["Health"])
    app.include_router(
        fingerprints_router,
        prefix=f"{settings.api_prefix}/fingerprints",
        tags=["Fingerprints"],
    )
    app.include_router(
        evaluations_router,
        prefix=f"{settings.api_prefix}/evaluations",
        tags=["Evaluations"],
    )
    app.include_router(
        exports_router,
        prefix=f"{settings.api_prefix}/export",
        tags=["Export"],
    )
    app.include_router(
        visualization_router,
        prefix=f"{settings.api_prefix}/viz",
        tags=["Visualization"],
    )

    # Mount WebSocket router for real-time updates
    app.include_router(websocket_router, tags=["WebSocket"])

    # Mount static files for frontend (if exists)
    static_dir = settings.get_static_dir()
    if static_dir.exists() and (static_dir / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str):
            """Serve the SPA for all non-API routes."""
            # Check if it's an API route
            if full_path.startswith("api/") or full_path in ["docs", "redoc", "openapi.json", "health"]:
                return None

            # Serve static file if exists
            file_path = static_dir / full_path
            if file_path.exists() and file_path.is_file():
                return FileResponse(file_path)

            # Fall back to index.html for SPA routing
            return FileResponse(static_dir / "index.html")

    return app


# Default app instance for uvicorn
app = create_app()


def run_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    reload: bool = False,
    fingerprint_root: Optional[str] = None,
    test_results_root: Optional[str] = None,
):
    """
    Run the dashboard server.

    Args:
        host: Host to bind to.
        port: Port to listen on.
        reload: Enable auto-reload for development.
        fingerprint_root: Override fingerprint root directory.
        test_results_root: Override test results root directory.
    """
    import os
    import uvicorn

    # Set environment variables for settings
    if fingerprint_root:
        os.environ["SERUM_FINGERPRINT_ROOT"] = fingerprint_root
    if test_results_root:
        os.environ["SERUM_TEST_RESULTS_ROOT"] = test_results_root

    # Clear cached settings
    get_settings.cache_clear()

    uvicorn.run(
        "serum.dashboard.backend.app:app",
        host=host,
        port=port,
        reload=reload,
    )
