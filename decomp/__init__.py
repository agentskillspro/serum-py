"""
Decomp - Domain-Specific LLM Fingerprinting Service
"""
from .core.fingerprint import Fingerprinter
from .dataset.generator import DatasetGenerator
from .config.settings import Config, DatasetConfig
from .workspace.manager import WorkspaceManager
from .models.workspace import ModelManifest, DatasetManifest, RunLog
from .assessment.domain_assessor import DomainAssessor, DomainAnalysis, AssessmentResult
from .utils.helpers import (
    cosine_similarity,
    calculate_semantic_consistency,
    extract_numeric_score,
    identify_domain_keywords,
    format_report
)

__version__ = "0.1.0"
__author__ = "Dipankar Sarkar"

__all__ = [
    "Fingerprinter",
    "DatasetGenerator",
    "Config",
    "DatasetConfig",
    "WorkspaceManager",
    "ModelManifest",
    "DatasetManifest",
    "RunLog",
    "DomainAssessor",
    "DomainAnalysis",
    "AssessmentResult",
    "cosine_similarity",
    "calculate_semantic_consistency",
    "extract_numeric_score",
    "identify_domain_keywords",
    "format_report"
]