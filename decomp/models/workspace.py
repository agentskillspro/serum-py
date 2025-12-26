"""
Workspace and evaluation suite data models for behavioral fingerprinting.

This module defines data structures for managing evaluation workspaces,
behavioral evaluation suite manifests, and execution run logs.
"""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path


class ModelManifest(BaseModel):
    """Manifest for a behavioral evaluation workspace."""
    name: str
    version: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    models: List[str] = []
    datasets: List[str] = []


class DatasetManifest(BaseModel):
    """Manifest for a behavioral evaluation suite."""
    name: str
    version: str
    description: Optional[str] = None
    created_at: datetime
    generated_by: str
    source_documents: List[str] = []
    generation_params: Dict[str, Any] = {}
    instruction_count: int = 0
    # Configurable prompts for compression/decompression tasks
    compression_prompt: str = "Summarize the following text"
    decompression_prompt: str = "Expand on the following summary"


class RunLog(BaseModel):
    """Log entry for evaluation suite generation or behavioral evaluation run."""
    run_id: str
    run_type: str  # "dataset_generation" or "fingerprinting"
    started_at: datetime
    completed_at: Optional[datetime] = None
    status: str  # "running", "completed", "failed"
    model_used: str
    dataset_used: Optional[str] = None
    parameters: Dict[str, Any] = {}
    results: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None