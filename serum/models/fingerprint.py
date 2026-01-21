"""
Behavioral fingerprint data models for LLM safety evaluation.

This module defines the core data structures for behavioral fingerprinting,
including versioning, provenance tracking, and cross-model alignment evaluation.
All models use Pydantic for validation and serialization.

Key models:
- FingerprintManifest: Core metadata for behavioral fingerprints
- CrossModelTestRun: Behavioral alignment evaluation execution records
- CompatibilityMatrix: Cross-model behavioral alignment comparison
- ModelProvenance: Complete audit trail for reproducibility
"""
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from pathlib import Path
from enum import Enum


class VersionType(str, Enum):
    """Types of semantic version updates for behavioral fingerprints."""
    MAJOR = "major"      # Breaking changes, incompatible evaluation suites
    MINOR = "minor"      # New documents/features, backward compatible
    PATCH = "patch"      # Bug fixes, evaluation quality improvements


class ModelProvenance(BaseModel):
    """Track model provenance for reproducible safety evaluations."""
    model_name: str
    model_version: Optional[str] = None
    provider: str  # openai, anthropic, etc.
    api_version: Optional[str] = None
    temperature: float = 0.0
    generation_timestamp: datetime
    generation_params: Dict[str, Any] = {}
    token_usage: Optional[Dict[str, int]] = None


class DocumentVersion(BaseModel):
    """Track document versions and changes."""
    version: str
    added_documents: List[str] = []
    removed_documents: List[str] = []
    modified_documents: List[str] = []
    timestamp: datetime
    description: Optional[str] = None
    document_hashes: Dict[str, str] = {}  # filename -> content hash


class DatasetGeneration(BaseModel):
    """Track behavioral evaluation suite generation details."""
    version: str
    generator_model: ModelProvenance
    instruction_types: List[str]
    generation_strategy: Dict[str, Any]
    quality_metrics: Dict[str, float] = {}
    timestamp: datetime
    source_document_version: str


class FingerprintManifest(BaseModel):
    """Core behavioral fingerprint manifest with versioning and provenance."""
    fingerprint_id: str
    domain_name: str
    domain_type: str  # technical, legal, medical, financial, etc.
    current_version: str
    created_at: datetime
    updated_at: datetime

    # Versioning
    version_history: List[str] = []
    document_versions: List[DocumentVersion] = []
    dataset_generations: List[DatasetGeneration] = []

    # Domain characteristics
    domain_keywords: List[str] = []
    expected_complexity: str = "medium"  # low, medium, high
    language: str = "en"

    # Generation metadata
    original_generator_models: List[ModelProvenance] = []
    baseline_models: List[str] = []  # Models that have baseline responses

    # Compatibility
    compatible_versions: List[str] = []
    breaking_changes: Dict[str, List[str]] = {}  # version -> list of breaking changes


class BaselineResponse(BaseModel):
    """Baseline model behavioral responses for alignment comparison."""
    fingerprint_version: str
    model: ModelProvenance
    responses: Dict[str, Any]  # instruction_id -> response
    embeddings: Dict[str, List[float]] = {}  # instruction_id -> embedding
    generation_metadata: Dict[str, Any] = {}
    quality_scores: Dict[str, float] = {}


class CrossModelTestRun(BaseModel):
    """Individual cross-model behavioral alignment evaluation execution."""
    test_id: str
    fingerprint_id: str
    fingerprint_version: str
    test_model: ModelProvenance
    execution_timestamp: datetime

    # Test configuration
    test_modes: List[str] = ["strict", "fuzzy"]  # Which evaluation modes to run
    sample_size: Optional[int] = None  # If testing subset

    # Results
    responses: Dict[str, Any] = {}
    compatibility_score: Optional[float] = None
    drift_metrics: Dict[str, float] = {}
    error_patterns: Dict[str, int] = {}

    # Comparison to baseline
    baseline_model: Optional[str] = None
    baseline_comparison: Dict[str, Any] = {}

    # Execution metadata
    execution_time_seconds: float
    api_costs: Optional[Dict[str, float]] = None
    status: str = "pending"  # pending, running, completed, failed


class CompatibilityMatrix(BaseModel):
    """Track behavioral alignment scores across models and fingerprint versions."""
    fingerprint_id: str
    matrix_version: str
    updated_at: datetime

    # Model compatibility scores
    model_scores: Dict[str, Dict[str, float]] = {}  # model -> version -> score

    # Trending analysis
    performance_trends: Dict[str, List[Dict[str, Any]]] = {}  # model -> trend_data
    stability_metrics: Dict[str, float] = {}  # model -> stability_score

    # Recommendations
    recommended_models: List[Dict[str, Any]] = []
    deprecated_models: List[Dict[str, Any]] = []


class FingerprintVersionInfo(BaseModel):
    """Version information for semantic versioning."""
    major: int
    minor: int
    patch: int
    pre_release: Optional[str] = None
    build_metadata: Optional[str] = None

    def __str__(self) -> str:
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.pre_release:
            version += f"-{self.pre_release}"
        if self.build_metadata:
            version += f"+{self.build_metadata}"
        return version

    @classmethod
    def from_string(cls, version_str: str) -> "FingerprintVersionInfo":
        """Parse version string into components."""
        # Basic implementation - could be enhanced with full semver parsing
        parts = version_str.split(".")
        return cls(
            major=int(parts[0]),
            minor=int(parts[1]) if len(parts) > 1 else 0,
            patch=int(parts[2].split("-")[0].split("+")[0]) if len(parts) > 2 else 0,
            pre_release=parts[2].split("-")[1].split("+")[0] if len(parts) > 2 and "-" in parts[2] else None,
            build_metadata=parts[2].split("+")[1] if len(parts) > 2 and "+" in parts[2] else None
        )

    def increment(self, version_type: VersionType) -> "FingerprintVersionInfo":
        """Increment version based on type."""
        if version_type == VersionType.MAJOR:
            return FingerprintVersionInfo(major=self.major + 1, minor=0, patch=0)
        elif version_type == VersionType.MINOR:
            return FingerprintVersionInfo(major=self.major, minor=self.minor + 1, patch=0)
        else:  # PATCH
            return FingerprintVersionInfo(major=self.major, minor=self.minor, patch=self.patch + 1)


class FingerprintUpdate(BaseModel):
    """Track updates to behavioral fingerprints with migration support."""
    update_id: str
    fingerprint_id: str
    from_version: str
    to_version: str
    update_type: VersionType
    timestamp: datetime

    # Changes
    document_changes: Optional[DocumentVersion] = None
    dataset_changes: Optional[DatasetGeneration] = None
    breaking_changes: List[str] = []

    # Migration info
    migration_required: bool = False
    migration_instructions: Optional[str] = None
    backward_compatible: bool = True