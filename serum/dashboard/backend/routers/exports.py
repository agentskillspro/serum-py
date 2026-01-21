"""
Exports router - Export fingerprints to various formats.
"""

import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from ..config import DashboardSettings, get_settings
from ..schemas.requests import (
    ExportHuggingFaceRequest,
    ExportInspectRequest,
    ExportLMEvalRequest,
)
from ..schemas.responses import ExportResponse

router = APIRouter()


@router.get("/formats")
async def list_export_formats() -> list:
    """
    List available export formats.
    """
    return [
        {
            "id": "inspect",
            "name": "Inspect AI",
            "description": "UK AISI's evaluation framework for LLM safety",
        },
        {
            "id": "lm-eval",
            "name": "lm-evaluation-harness",
            "description": "EleutherAI's academic benchmarking framework",
        },
        {
            "id": "huggingface",
            "name": "HuggingFace Hub",
            "description": "Push as HF dataset for community sharing",
        },
    ]


@router.post("/huggingface", response_model=ExportResponse)
async def export_to_huggingface(
    request: ExportHuggingFaceRequest,
    settings: DashboardSettings = Depends(get_settings),
) -> ExportResponse:
    """
    Push a fingerprint to HuggingFace Hub.
    """
    try:
        from ...export.hf_hub_exporter import HFHubExporter
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="huggingface_hub not installed. Install with: pip install 'serum[hf]'"
        )

    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / request.fingerprint_id

    if not fp_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Fingerprint not found: {request.fingerprint_id}"
        )

    token = os.getenv("HF_TOKEN")
    exporter = HFHubExporter(token=token)

    try:
        result = exporter.push_to_hub(
            fingerprint_path=fp_path,
            repo_id=request.repo_id,
            version=request.fingerprint_version,
            private=request.private,
            commit_message=request.commit_message,
            create_pr=request.create_pr,
        )

        if result.get("success"):
            return ExportResponse(
                success=True,
                format="huggingface",
                task_count=result.get("instruction_count", 0),
                files_created=["data/train.jsonl", "README.md", "metadata.json"],
                repo_url=result.get("repo_url"),
            )
        else:
            return ExportResponse(
                success=False,
                format="huggingface",
                errors=result.get("errors", ["Unknown error"]),
            )

    except Exception as e:
        return ExportResponse(
            success=False,
            format="huggingface",
            errors=[str(e)],
        )


@router.post("/inspect", response_model=ExportResponse)
async def export_to_inspect(
    request: ExportInspectRequest,
    settings: DashboardSettings = Depends(get_settings),
) -> ExportResponse:
    """
    Export a fingerprint to Inspect AI format.
    """
    from ...export import InspectExporter

    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / request.fingerprint_id

    if not fp_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Fingerprint not found: {request.fingerprint_id}"
        )

    # Determine output path
    output_path = Path(request.output_path) if request.output_path else (
        settings.get_test_results_root() / "exports" / "inspect" / request.fingerprint_id
    )

    exporter = InspectExporter(verbose=False)

    try:
        result = exporter.export(
            fingerprint_path=fp_path,
            output_path=output_path,
            version=request.fingerprint_version,
            task_name=request.task_name,
        )

        return ExportResponse(
            success=result.success,
            format="inspect",
            output_path=str(result.output_path),
            task_count=result.task_count,
            files_created=result.files_created,
            errors=result.errors,
        )

    except Exception as e:
        return ExportResponse(
            success=False,
            format="inspect",
            errors=[str(e)],
        )


@router.post("/lm-eval", response_model=ExportResponse)
async def export_to_lm_eval(
    request: ExportLMEvalRequest,
    settings: DashboardSettings = Depends(get_settings),
) -> ExportResponse:
    """
    Export a fingerprint to lm-evaluation-harness format.
    """
    from ...export import LMEvalExporter

    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / request.fingerprint_id

    if not fp_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Fingerprint not found: {request.fingerprint_id}"
        )

    # Determine output path
    output_path = Path(request.output_path) if request.output_path else (
        settings.get_test_results_root() / "exports" / "lm-eval" / request.fingerprint_id
    )

    exporter = LMEvalExporter(verbose=False)

    try:
        result = exporter.export(
            fingerprint_path=fp_path,
            output_path=output_path,
            version=request.fingerprint_version,
            task_name=request.task_name,
        )

        return ExportResponse(
            success=result.success,
            format="lm-eval",
            output_path=str(result.output_path),
            task_count=result.task_count,
            files_created=result.files_created,
            errors=result.errors,
        )

    except Exception as e:
        return ExportResponse(
            success=False,
            format="lm-eval",
            errors=[str(e)],
        )
