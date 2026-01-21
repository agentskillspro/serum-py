"""
Dashboard configuration settings.

Extends CLI configuration patterns with dashboard-specific settings.
All settings can be overridden via environment variables with SERUM_ prefix.
"""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class DashboardSettings(BaseSettings):
    """
    Dashboard-specific settings that extend CLI config.

    Environment variables are prefixed with SERUM_ (e.g., SERUM_API_PORT).
    """

    # ==========================================================================
    # Path Configuration (shared with CLI)
    # ==========================================================================
    fingerprint_root: str = Field(
        default="./fingerprints",
        description="Root directory for behavioral fingerprints"
    )
    test_results_root: str = Field(
        default="./test_results",
        description="Root directory for evaluation results"
    )
    workspace_path: str = Field(
        default="./workspace",
        description="Default workspace directory"
    )

    # ==========================================================================
    # API Server Configuration
    # ==========================================================================
    api_host: str = Field(
        default="127.0.0.1",
        description="Host to bind the API server"
    )
    api_port: int = Field(
        default=8000,
        description="Port for the API server"
    )
    api_prefix: str = Field(
        default="/api/v1",
        description="API route prefix"
    )
    cors_origins: List[str] = Field(
        default=["*"],
        description="Allowed CORS origins"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode"
    )

    # ==========================================================================
    # Background Tasks
    # ==========================================================================
    max_concurrent_tasks: int = Field(
        default=5,
        description="Maximum concurrent background tasks"
    )
    task_timeout_seconds: int = Field(
        default=3600,
        description="Timeout for background tasks (1 hour default)"
    )

    # ==========================================================================
    # WebSocket Configuration
    # ==========================================================================
    ws_heartbeat_interval: int = Field(
        default=30,
        description="WebSocket heartbeat interval in seconds"
    )

    # ==========================================================================
    # Authentication (optional)
    # ==========================================================================
    auth_enabled: bool = Field(
        default=False,
        description="Enable API key authentication"
    )
    api_key: Optional[str] = Field(
        default=None,
        description="API key for authentication (if enabled)"
    )

    # ==========================================================================
    # Rate Limiting (optional)
    # ==========================================================================
    rate_limit_enabled: bool = Field(
        default=False,
        description="Enable rate limiting"
    )
    rate_limit_requests: int = Field(
        default=100,
        description="Maximum requests per window"
    )
    rate_limit_window: int = Field(
        default=60,
        description="Rate limit window in seconds"
    )

    # ==========================================================================
    # Static Files
    # ==========================================================================
    static_dir: Optional[str] = Field(
        default=None,
        description="Directory for static frontend files (auto-detected if None)"
    )

    class Config:
        env_prefix = "SERUM_"
        env_file = ".env"
        extra = "ignore"

    def get_static_dir(self) -> Path:
        """Get the static files directory, auto-detecting if not set."""
        if self.static_dir:
            return Path(self.static_dir)
        # Default to static dir relative to this file
        return Path(__file__).parent / "static"

    def get_fingerprint_root(self) -> Path:
        """Get fingerprint root as Path."""
        return Path(self.fingerprint_root)

    def get_test_results_root(self) -> Path:
        """Get test results root as Path."""
        return Path(self.test_results_root)


@lru_cache()
def get_settings() -> DashboardSettings:
    """
    Get cached settings instance.

    Returns:
        DashboardSettings instance (cached for performance).
    """
    return DashboardSettings()
