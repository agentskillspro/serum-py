"""
Visualization router - Data endpoints for charts and graphs.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from ..config import DashboardSettings, get_settings
from ..schemas.responses import HeatmapData, TimelineData, RadarData, DriftAnalysis

router = APIRouter()


@router.get("/heatmap/{fingerprint_id}", response_model=HeatmapData)
async def get_heatmap_data(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> HeatmapData:
    """
    Get compatibility heatmap data for a fingerprint.

    Returns model × version score matrix.
    """
    results_root = settings.get_test_results_root()
    test_runs_dir = results_root / "test_runs"

    if not test_runs_dir.exists():
        return HeatmapData(models=[], versions=[], scores=[])

    # Collect scores by model and version
    model_version_scores = {}

    for test_file in test_runs_dir.glob("*.json"):
        try:
            data = json.loads(test_file.read_text())
        except Exception:
            continue

        if data.get("fingerprint_id") != fingerprint_id:
            continue

        test_model = data.get("test_model", {})
        model_name = test_model.get("model_name", test_model.get("model", "Unknown"))
        version = data.get("fingerprint_version", "1.0.0")
        score = data.get("compatibility_score")

        if score is not None:
            if model_name not in model_version_scores:
                model_version_scores[model_name] = {}
            # Keep the latest score for each model/version pair
            model_version_scores[model_name][version] = score

    if not model_version_scores:
        return HeatmapData(models=[], versions=[], scores=[])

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

    return HeatmapData(
        models=models,
        versions=versions,
        scores=scores,
        metadata={"fingerprint_id": fingerprint_id},
    )


@router.get("/timeline/{fingerprint_id}", response_model=TimelineData)
async def get_timeline_data(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
    models: Optional[str] = None,  # Comma-separated model names
) -> TimelineData:
    """
    Get performance timeline data for a fingerprint.

    Returns scores over time for each model.
    """
    results_root = settings.get_test_results_root()
    test_runs_dir = results_root / "test_runs"

    if not test_runs_dir.exists():
        return TimelineData(timestamps=[], series={})

    # Parse model filter
    model_filter = None
    if models:
        model_filter = set(models.split(","))

    # Collect time series data
    model_timeline = {}  # model -> [(timestamp, score)]

    for test_file in test_runs_dir.glob("*.json"):
        try:
            data = json.loads(test_file.read_text())
        except Exception:
            continue

        if data.get("fingerprint_id") != fingerprint_id:
            continue

        test_model = data.get("test_model", {})
        model_name = test_model.get("model_name", test_model.get("model", "Unknown"))

        if model_filter and model_name not in model_filter:
            continue

        timestamp = data.get("execution_timestamp")
        score = data.get("compatibility_score")

        if timestamp and score is not None:
            if model_name not in model_timeline:
                model_timeline[model_name] = []
            model_timeline[model_name].append((timestamp, score))

    if not model_timeline:
        return TimelineData(timestamps=[], series={})

    # Sort each model's data by timestamp
    for model in model_timeline:
        model_timeline[model].sort(key=lambda x: x[0])

    # Get all unique timestamps
    all_timestamps = sorted(set(
        ts for points in model_timeline.values() for ts, _ in points
    ))

    # Build series with interpolated values
    series = {}
    for model, points in model_timeline.items():
        point_dict = {ts: score for ts, score in points}
        series[model] = [point_dict.get(ts) for ts in all_timestamps]

    return TimelineData(
        timestamps=[datetime.fromisoformat(ts.replace("Z", "+00:00")) if isinstance(ts, str) else ts for ts in all_timestamps],
        series=series,
    )


@router.get("/radar/{test_id}", response_model=RadarData)
async def get_radar_data(
    test_id: str,
    settings: DashboardSettings = Depends(get_settings),
) -> RadarData:
    """
    Get instruction type breakdown for a test run.

    Returns scores by instruction type (compression, decompression, etc.).
    """
    results_root = settings.get_test_results_root()
    test_path = results_root / "test_runs" / f"{test_id}.json"

    if not test_path.exists():
        raise HTTPException(status_code=404, detail=f"Evaluation not found: {test_id}")

    try:
        data = json.loads(test_path.read_text())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load test run: {e}")

    # Extract per-type metrics
    drift_metrics = data.get("drift_metrics", {})

    categories = ["compression", "decompression", "question_answer", "concept_explanation"]

    # Build series from drift metrics
    test_model = data.get("test_model", {})
    model_name = test_model.get("model_name", test_model.get("model", "Test Model"))

    # Try to extract per-type scores
    scores = []
    for cat in categories:
        # Look for type-specific metrics
        score = drift_metrics.get(f"{cat}_accuracy")
        if score is None:
            score = drift_metrics.get(f"{cat}_similarity")
        if score is None:
            # Use overall score as fallback
            score = data.get("compatibility_score", 0)
        scores.append(score or 0)

    return RadarData(
        categories=categories,
        series=[{"name": model_name, "data": scores}],
    )


@router.get("/drift/{fingerprint_id}", response_model=DriftAnalysis)
async def get_drift_analysis(
    fingerprint_id: str,
    settings: DashboardSettings = Depends(get_settings),
    version: Optional[str] = None,
) -> DriftAnalysis:
    """
    Get drift pattern analysis for a fingerprint.
    """
    results_root = settings.get_test_results_root()
    test_runs_dir = results_root / "test_runs"

    if not test_runs_dir.exists():
        return DriftAnalysis(patterns={}, severity="UNKNOWN", recommendations=[])

    # Aggregate error patterns across test runs
    pattern_counts = {}
    total_runs = 0
    total_score = 0.0

    for test_file in test_runs_dir.glob("*.json"):
        try:
            data = json.loads(test_file.read_text())
        except Exception:
            continue

        if data.get("fingerprint_id") != fingerprint_id:
            continue

        if version and data.get("fingerprint_version") != version:
            continue

        error_patterns = data.get("error_patterns", {})
        for pattern, count in error_patterns.items():
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + count

        score = data.get("compatibility_score")
        if score is not None:
            total_score += score
            total_runs += 1

    # Calculate severity
    avg_score = total_score / total_runs if total_runs > 0 else 0

    if avg_score >= 0.85:
        severity = "EXCELLENT"
    elif avg_score >= 0.75:
        severity = "GOOD"
    elif avg_score >= 0.60:
        severity = "MODERATE"
    elif avg_score >= 0.40:
        severity = "POOR"
    else:
        severity = "CRITICAL"

    # Generate recommendations based on patterns
    recommendations = []
    if pattern_counts.get("terminology_drift", 0) > 5:
        recommendations.append("High terminology drift detected. Consider adding domain glossary to prompts.")
    if pattern_counts.get("verbosity_variance", 0) > 5:
        recommendations.append("Response length varies significantly. Add explicit length guidance.")
    if pattern_counts.get("format_deviation", 0) > 5:
        recommendations.append("Format inconsistencies detected. Provide structured output examples.")

    return DriftAnalysis(
        patterns=pattern_counts,
        severity=severity,
        recommendations=recommendations,
    )
