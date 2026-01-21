"""
Response schemas for API endpoints.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str
    fingerprint_root: str
    test_results_root: str
    fingerprint_count: int
    evaluation_count: int


class TaskResponse(BaseModel):
    """Response for async task submission."""

    task_id: str
    status: str = "pending"
    message: str = "Task submitted"


class FingerprintSummary(BaseModel):
    """Summary of a fingerprint for list views."""

    fingerprint_id: str
    domain_name: str
    domain_type: str
    current_version: str
    document_count: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    baseline_models: List[str] = []
    domain_keywords: List[str] = []


class FingerprintDetail(FingerprintSummary):
    """Full fingerprint details."""

    version_history: List[str] = []
    dataset_types: List[str] = []
    compatible_versions: List[str] = []
    instruction_count: Optional[int] = None


class FingerprintListResponse(BaseModel):
    """Response for listing fingerprints."""

    fingerprints: List[FingerprintSummary]
    total: int


class CreateFingerprintResponse(BaseModel):
    """Response after creating a fingerprint."""

    fingerprint_id: str
    task_id: str
    status: str = "processing"
    message: str = "Fingerprint creation started"


class EvaluationSummary(BaseModel):
    """Summary of an evaluation run."""

    test_id: str
    fingerprint_id: str
    fingerprint_version: str
    model_name: str
    status: str
    compatibility_score: Optional[float] = None
    execution_timestamp: Optional[datetime] = None
    execution_time_seconds: Optional[float] = None


class EvaluationDetail(EvaluationSummary):
    """Full evaluation details."""

    test_modes: List[str] = []
    drift_metrics: Dict[str, float] = {}
    error_patterns: Dict[str, int] = {}
    baseline_comparison: Optional[Dict[str, Any]] = None


class EvaluationListResponse(BaseModel):
    """Response for listing evaluations."""

    evaluations: List[EvaluationSummary]
    total: int


class RunEvaluationResponse(BaseModel):
    """Response after triggering an evaluation."""

    test_id: str
    task_id: str
    status: str = "running"
    message: str = "Evaluation started"


class HeatmapData(BaseModel):
    """Data for compatibility heatmap visualization."""

    models: List[str]
    versions: List[str]
    scores: List[List[Optional[float]]]  # 2D matrix [model][version]
    metadata: Dict[str, Any] = {}


class TimelineData(BaseModel):
    """Data for performance timeline visualization."""

    timestamps: List[datetime]
    series: Dict[str, List[float]]  # model_name -> scores over time
    events: List[Dict[str, Any]] = []  # Version updates, etc.


class RadarData(BaseModel):
    """Data for instruction type breakdown radar chart."""

    categories: List[str]  # compression, decompression, qa, etc.
    series: List[Dict[str, Any]]  # {name: model, data: [scores]}


class DriftAnalysis(BaseModel):
    """Drift pattern analysis data."""

    patterns: Dict[str, int]  # pattern_type -> count
    severity: str  # EXCELLENT, GOOD, MODERATE, POOR, CRITICAL
    recommendations: List[str] = []


class ExportResponse(BaseModel):
    """Response after export operation."""

    success: bool
    format: str
    output_path: Optional[str] = None
    task_count: int = 0
    files_created: List[str] = []
    errors: List[str] = []
    repo_url: Optional[str] = None  # For HF exports
