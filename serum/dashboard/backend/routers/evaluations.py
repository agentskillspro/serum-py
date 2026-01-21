"""
Evaluations router - Run and manage behavioral evaluations.
"""

import json
from pathlib import Path
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from ..config import DashboardSettings, get_settings
from ..schemas.requests import RunEvaluationRequest
from ..schemas.responses import (
    EvaluationSummary,
    EvaluationDetail,
    EvaluationListResponse,
    RunEvaluationResponse,
)

router = APIRouter()


def _load_test_run(test_path: Path) -> dict:
    """Load test run from JSON file."""
    if test_path.exists():
        return json.loads(test_path.read_text())
    return {}


def _test_run_to_summary(data: dict) -> EvaluationSummary:
    """Convert test run dict to EvaluationSummary."""
    test_model = data.get("test_model", {})
    return EvaluationSummary(
        test_id=data.get("test_id", ""),
        fingerprint_id=data.get("fingerprint_id", ""),
        fingerprint_version=data.get("fingerprint_version", ""),
        model_name=test_model.get("model_name", test_model.get("model", "Unknown")),
        status=data.get("status", "unknown"),
        compatibility_score=data.get("compatibility_score"),
        execution_timestamp=data.get("execution_timestamp"),
        execution_time_seconds=data.get("execution_time_seconds"),
    )


@router.get("", response_model=EvaluationListResponse)
async def list_evaluations(
    settings: DashboardSettings = Depends(get_settings),
    fingerprint_id: Optional[str] = None,
    model: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> EvaluationListResponse:
    """
    List evaluation runs.

    Args:
        fingerprint_id: Filter by fingerprint (optional)
        model: Filter by model name (optional)
        status: Filter by status (optional)
        limit: Maximum results
        offset: Pagination offset
    """
    results_root = settings.get_test_results_root()
    test_runs_dir = results_root / "test_runs"

    if not test_runs_dir.exists():
        return EvaluationListResponse(evaluations=[], total=0)

    evaluations = []
    for test_file in test_runs_dir.glob("*.json"):
        data = _load_test_run(test_file)
        if not data:
            continue

        # Apply filters
        if fingerprint_id and data.get("fingerprint_id") != fingerprint_id:
            continue

        test_model = data.get("test_model", {})
        model_name = test_model.get("model_name", test_model.get("model", ""))
        if model and model not in model_name:
            continue

        if status and data.get("status") != status:
            continue

        evaluations.append(_test_run_to_summary(data))

    # Sort by timestamp (newest first)
    evaluations.sort(
        key=lambda x: x.execution_timestamp or "",
        reverse=True
    )

    total = len(evaluations)
    evaluations = evaluations[offset:offset + limit]

    return EvaluationListResponse(evaluations=evaluations, total=total)


@router.get("/{test_id}", response_model=EvaluationDetail)
async def get_evaluation(
    test_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> EvaluationDetail:
    """
    Get detailed evaluation results.
    """
    results_root = settings.get_test_results_root()
    test_path = results_root / "test_runs" / f"{test_id}.json"

    if not test_path.exists():
        raise HTTPException(status_code=404, detail=f"Evaluation not found: {test_id}")

    data = _load_test_run(test_path)
    test_model = data.get("test_model", {})

    return EvaluationDetail(
        test_id=data.get("test_id", test_id),
        fingerprint_id=data.get("fingerprint_id", ""),
        fingerprint_version=data.get("fingerprint_version", ""),
        model_name=test_model.get("model_name", test_model.get("model", "Unknown")),
        status=data.get("status", "unknown"),
        compatibility_score=data.get("compatibility_score"),
        execution_timestamp=data.get("execution_timestamp"),
        execution_time_seconds=data.get("execution_time_seconds"),
        test_modes=data.get("test_modes", []),
        drift_metrics=data.get("drift_metrics", {}),
        error_patterns=data.get("error_patterns", {}),
        baseline_comparison=data.get("baseline_comparison"),
    )


@router.post("/run", response_model=RunEvaluationResponse)
async def run_evaluation(
    request: RunEvaluationRequest,
    background_tasks: BackgroundTasks,
    settings: DashboardSettings = Depends(get_settings),
) -> RunEvaluationResponse:
    """
    Trigger a new behavioral evaluation (async).

    Returns immediately with task_id for progress tracking.
    """
    import os

    test_id = f"test_{uuid.uuid4().hex[:12]}"
    task_id = str(uuid.uuid4())

    async def run_evaluation_task():
        from ...fingerprint.cross_model_tester import CrossModelTester

        tester = CrossModelTester(
            str(settings.get_fingerprint_root()),
            str(settings.get_test_results_root())
        )

        await tester.run_compatibility_test(
            fingerprint_id=request.fingerprint_id,
            fingerprint_version=request.fingerprint_version,
            test_model_config={
                "model": request.test_model.model,
                "api_key": os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"),
                "temperature": request.test_model.temperature,
            },
            test_modes=request.test_modes,
            sample_size=request.sample_size,
            baseline_model=request.baseline_model,
        )

    background_tasks.add_task(run_evaluation_task)

    return RunEvaluationResponse(
        test_id=test_id,
        task_id=task_id,
        status="running",
        message="Evaluation started",
    )


@router.delete("/{test_id}")
async def delete_evaluation(
    test_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> dict:
    """
    Delete an evaluation run.
    """
    results_root = settings.get_test_results_root()
    test_path = results_root / "test_runs" / f"{test_id}.json"

    if not test_path.exists():
        raise HTTPException(status_code=404, detail=f"Evaluation not found: {test_id}")

    try:
        test_path.unlink()
        return {"message": f"Deleted evaluation: {test_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete: {str(e)}")


@router.get("/{fingerprint_id}/matrix")
async def get_compatibility_matrix(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> dict:
    """
    Get compatibility matrix for a fingerprint.
    """
    results_root = settings.get_test_results_root()
    matrix_path = results_root / "compatibility_matrices" / f"{fingerprint_id}.json"

    if matrix_path.exists():
        return json.loads(matrix_path.read_text())

    # Build matrix from test runs
    test_runs_dir = results_root / "test_runs"
    if not test_runs_dir.exists():
        return {"models": [], "versions": [], "scores": []}

    # Collect scores by model and version
    model_version_scores = {}

    for test_file in test_runs_dir.glob("*.json"):
        data = _load_test_run(test_file)
        if data.get("fingerprint_id") != fingerprint_id:
            continue

        test_model = data.get("test_model", {})
        model_name = test_model.get("model_name", test_model.get("model", "Unknown"))
        version = data.get("fingerprint_version", "1.0.0")
        score = data.get("compatibility_score")

        if score is not None:
            if model_name not in model_version_scores:
                model_version_scores[model_name] = {}
            model_version_scores[model_name][version] = score

    # Build matrix arrays
    models = sorted(model_version_scores.keys())
    versions = sorted(set(
        v for scores in model_version_scores.values() for v in scores.keys()
    ))

    scores = []
    for model in models:
        row = []
        for version in versions:
            row.append(model_version_scores.get(model, {}).get(version))
        scores.append(row)

    return {
        "fingerprint_id": fingerprint_id,
        "models": models,
        "versions": versions,
        "scores": scores,
    }
