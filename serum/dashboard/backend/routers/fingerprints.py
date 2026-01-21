"""
Fingerprints router - CRUD operations for behavioral fingerprints.
"""

import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from ..config import DashboardSettings, get_settings
from ..schemas.requests import CreateFingerprintRequest
from ..schemas.responses import (
    FingerprintSummary,
    FingerprintDetail,
    FingerprintListResponse,
    CreateFingerprintResponse,
    TaskResponse,
)

router = APIRouter()


def _load_manifest(fp_path: Path) -> dict:
    """Load fingerprint manifest from directory."""
    manifest_path = fp_path / "fingerprint_manifest.json"
    if manifest_path.exists():
        return json.loads(manifest_path.read_text())
    return {}


def _manifest_to_summary(manifest: dict, fp_id: str) -> FingerprintSummary:
    """Convert manifest dict to FingerprintSummary."""
    return FingerprintSummary(
        fingerprint_id=manifest.get("fingerprint_id", fp_id),
        domain_name=manifest.get("domain_name", "Unknown"),
        domain_type=manifest.get("domain_type", "general"),
        current_version=manifest.get("current_version", "1.0.0"),
        document_count=manifest.get("document_count", 0),
        created_at=manifest.get("created_at"),
        updated_at=manifest.get("updated_at"),
        baseline_models=manifest.get("baseline_models", []),
        domain_keywords=manifest.get("domain_keywords", [])[:10],
    )


@router.get("", response_model=FingerprintListResponse)
async def list_fingerprints(
    settings: DashboardSettings = Depends(get_settings),
    domain_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> FingerprintListResponse:
    """
    List all behavioral fingerprints.

    Args:
        domain_type: Filter by domain type (optional)
        limit: Maximum number of results
        offset: Pagination offset
    """
    fp_root = settings.get_fingerprint_root()

    if not fp_root.exists():
        return FingerprintListResponse(fingerprints=[], total=0)

    fingerprints = []
    for fp_dir in fp_root.iterdir():
        if not fp_dir.is_dir() or not fp_dir.name.startswith("fp_"):
            continue

        manifest = _load_manifest(fp_dir)
        if not manifest:
            continue

        # Filter by domain type if specified
        if domain_type and manifest.get("domain_type") != domain_type:
            continue

        fingerprints.append(_manifest_to_summary(manifest, fp_dir.name))

    # Sort by updated_at (newest first)
    fingerprints.sort(
        key=lambda x: x.updated_at or x.created_at or "",
        reverse=True
    )

    total = len(fingerprints)
    fingerprints = fingerprints[offset:offset + limit]

    return FingerprintListResponse(fingerprints=fingerprints, total=total)


@router.get("/{fingerprint_id}", response_model=FingerprintDetail)
async def get_fingerprint(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> FingerprintDetail:
    """
    Get detailed information about a fingerprint.
    """
    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / fingerprint_id

    if not fp_path.exists():
        raise HTTPException(status_code=404, detail=f"Fingerprint not found: {fingerprint_id}")

    manifest = _load_manifest(fp_path)
    if not manifest:
        raise HTTPException(status_code=404, detail=f"Manifest not found for: {fingerprint_id}")

    # Count instructions
    instruction_count = 0
    datasets_dir = fp_path / "datasets"
    if datasets_dir.exists():
        for jsonl_file in datasets_dir.rglob("*.jsonl"):
            with open(jsonl_file) as f:
                instruction_count += sum(1 for _ in f)

    return FingerprintDetail(
        fingerprint_id=manifest.get("fingerprint_id", fingerprint_id),
        domain_name=manifest.get("domain_name", "Unknown"),
        domain_type=manifest.get("domain_type", "general"),
        current_version=manifest.get("current_version", "1.0.0"),
        document_count=manifest.get("document_count", 0),
        created_at=manifest.get("created_at"),
        updated_at=manifest.get("updated_at"),
        baseline_models=manifest.get("baseline_models", []),
        domain_keywords=manifest.get("domain_keywords", []),
        version_history=manifest.get("version_history", []),
        dataset_types=manifest.get("dataset_types", []),
        compatible_versions=manifest.get("compatible_versions", []),
        instruction_count=instruction_count,
    )


@router.get("/{fingerprint_id}/versions")
async def get_fingerprint_versions(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> List[dict]:
    """
    Get version history for a fingerprint.
    """
    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / fingerprint_id

    if not fp_path.exists():
        raise HTTPException(status_code=404, detail=f"Fingerprint not found: {fingerprint_id}")

    manifest = _load_manifest(fp_path)
    version_history = manifest.get("version_history", [])
    document_versions = manifest.get("document_versions", [])

    # Build version details
    versions = []
    for version in version_history:
        version_info = {"version": version}

        # Find document version info
        for doc_ver in document_versions:
            if doc_ver.get("version") == version:
                version_info.update({
                    "timestamp": doc_ver.get("timestamp"),
                    "description": doc_ver.get("description"),
                    "added_documents": doc_ver.get("added_documents", []),
                })
                break

        versions.append(version_info)

    return versions


@router.post("", response_model=CreateFingerprintResponse)
async def create_fingerprint(
    request: CreateFingerprintRequest,
    background_tasks: BackgroundTasks,
    settings: DashboardSettings = Depends(get_settings),
) -> CreateFingerprintResponse:
    """
    Create a new behavioral fingerprint (async).

    Returns immediately with a task_id for progress tracking.
    """
    import uuid
    from ...fingerprint.domain_fingerprint import DomainFingerprintManager

    task_id = str(uuid.uuid4())

    async def create_fingerprint_task():
        manager = DomainFingerprintManager(str(settings.get_fingerprint_root()))
        await manager.create_domain_fingerprint(
            domain_name=request.domain_name,
            domain_type=request.domain_type,
            document_paths=request.document_paths,
            generator_config={
                "model": request.generator_config.model,
                "chunk_size": request.generator_config.chunk_size,
                "overlap": request.generator_config.overlap,
                "embedder_type": request.generator_config.embedder_type,
                "embedder_model": request.generator_config.embedder_model,
                "sample_strategy": request.generator_config.sample_strategy,
                "sample_size": request.generator_config.sample_size,
            },
            baseline_models=[
                {"model": bm.model, "temperature": bm.temperature}
                for bm in request.baseline_models
            ],
            initial_version=request.initial_version,
        )

    # Run in background
    background_tasks.add_task(create_fingerprint_task)

    return CreateFingerprintResponse(
        fingerprint_id=f"fp_{request.domain_name.lower().replace(' ', '_')}_{task_id[:8]}",
        task_id=task_id,
        status="processing",
        message="Fingerprint creation started",
    )


@router.delete("/{fingerprint_id}")
async def delete_fingerprint(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> dict:
    """
    Delete a fingerprint.
    """
    import shutil

    fp_root = settings.get_fingerprint_root()
    fp_path = fp_root / fingerprint_id

    if not fp_path.exists():
        raise HTTPException(status_code=404, detail=f"Fingerprint not found: {fingerprint_id}")

    try:
        shutil.rmtree(fp_path)
        return {"message": f"Deleted fingerprint: {fingerprint_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete: {str(e)}")
