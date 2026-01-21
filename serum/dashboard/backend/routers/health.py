"""
Health check router.
"""

from fastapi import APIRouter, Depends

from ..config import DashboardSettings, get_settings
from ..schemas.responses import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(
    settings: DashboardSettings = Depends(get_settings),
) -> HealthResponse:
    """
    Health check endpoint.

    Returns system status and basic statistics.
    """
    fp_root = settings.get_fingerprint_root()
    results_root = settings.get_test_results_root()

    # Count fingerprints
    fp_count = 0
    if fp_root.exists():
        fp_count = len([
            d for d in fp_root.iterdir()
            if d.is_dir() and d.name.startswith("fp_")
        ])

    # Count evaluations
    eval_count = 0
    test_runs_dir = results_root / "test_runs"
    if test_runs_dir.exists():
        eval_count = len(list(test_runs_dir.glob("*.json")))

    return HealthResponse(
        status="ok",
        version="0.1.0",
        fingerprint_root=str(fp_root),
        test_results_root=str(results_root),
        fingerprint_count=fp_count,
        evaluation_count=eval_count,
    )


@router.get("/")
async def root():
    """Root endpoint - redirect to docs or serve frontend."""
    return {"message": "Serum Dashboard API", "docs": "/docs"}
