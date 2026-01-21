"""
Request body schemas for API endpoints.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class GeneratorConfigRequest(BaseModel):
    """Configuration for evaluation suite generation."""

    model: str = Field(..., description="LiteLLM model identifier (e.g., openai/gpt-4)")
    chunk_size: int = Field(default=1000, ge=100, le=10000)
    overlap: int = Field(default=100, ge=0)
    embedder_type: str = Field(default="sentence-transformers")
    embedder_model: Optional[str] = None
    sample_strategy: str = Field(default="cluster")
    sample_size: int = Field(default=100, ge=0)


class BaselineModelConfig(BaseModel):
    """Configuration for a baseline model."""

    model: str = Field(..., description="LiteLLM model identifier")
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)


class CreateFingerprintRequest(BaseModel):
    """Request body for creating a new behavioral fingerprint."""

    domain_name: str = Field(..., min_length=1, max_length=100)
    domain_type: str = Field(
        default="general",
        description="Domain type (general, legal, medical, technical, financial)"
    )
    document_paths: List[str] = Field(..., min_length=1)
    generator_config: GeneratorConfigRequest
    baseline_models: List[BaselineModelConfig] = Field(default=[])
    initial_version: str = Field(
        default="1.0.0",
        pattern=r"^\d+\.\d+\.\d+$"
    )


class UpdateFingerprintRequest(BaseModel):
    """Request body for updating a fingerprint."""

    update_type: str = Field(
        ...,
        pattern="^(major|minor|patch)$",
        description="Semantic version update type"
    )
    new_documents: Optional[List[str]] = None
    removed_documents: Optional[List[str]] = None
    regenerate_datasets: bool = False
    update_description: Optional[str] = None


class TestModelConfig(BaseModel):
    """Configuration for the model being evaluated."""

    model: str = Field(..., description="LiteLLM model identifier")
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)


class RunEvaluationRequest(BaseModel):
    """Request body for triggering a behavioral evaluation."""

    fingerprint_id: str
    fingerprint_version: Optional[str] = Field(
        None,
        description="Specific version (None = latest)"
    )
    test_model: TestModelConfig
    test_modes: List[str] = Field(default=["strict", "fuzzy"])
    sample_size: Optional[int] = None
    baseline_model: Optional[str] = None


class ExportRequest(BaseModel):
    """Base request for export operations."""

    fingerprint_id: str
    fingerprint_version: Optional[str] = None
    task_name: Optional[str] = None


class ExportHuggingFaceRequest(ExportRequest):
    """Request for HuggingFace Hub export."""

    repo_id: str = Field(..., description="HF repo ID (e.g., user/dataset-name)")
    private: bool = False
    commit_message: Optional[str] = None
    create_pr: bool = False


class ExportInspectRequest(ExportRequest):
    """Request for Inspect AI export."""

    output_path: Optional[str] = None


class ExportLMEvalRequest(ExportRequest):
    """Request for lm-eval-harness export."""

    output_path: Optional[str] = None
