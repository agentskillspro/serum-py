"""
Base engine interface for behavioral fingerprint evaluation.

This module defines the abstract interface that all evaluation engines must
implement, ensuring consistent behavior across different backends.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime


class EngineType(Enum):
    """Available evaluation engine types."""

    NATIVE = "native"
    INSPECT = "inspect"
    LM_EVAL = "lm-eval"
    AUTO = "auto"  # Auto-detect best available


@dataclass
class EvaluationResult:
    """
    Standardized result from any evaluation engine.

    All engines return results in this format for consistent handling.
    """

    # Core results
    success: bool
    engine: EngineType
    model: str
    fingerprint_id: str
    fingerprint_version: str

    # Scores
    overall_score: float  # 0.0 - 1.0
    accuracy: Optional[float] = None
    semantic_similarity: Optional[float] = None

    # Detailed metrics
    metrics: Dict[str, float] = field(default_factory=dict)
    error_patterns: Dict[str, int] = field(default_factory=dict)

    # Per-sample results (optional)
    sample_results: List[Dict[str, Any]] = field(default_factory=list)

    # Execution metadata
    execution_time_seconds: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    raw_output: Optional[Dict[str, Any]] = None

    # Errors
    errors: List[str] = field(default_factory=list)


class BaseEngine(ABC):
    """
    Abstract base class for evaluation engines.

    All evaluation backends (native, Inspect, lm-eval) must implement
    this interface to ensure consistent behavior.
    """

    engine_type: EngineType = EngineType.NATIVE

    def __init__(self, verbose: bool = False):
        """
        Initialize the engine.

        Args:
            verbose: If True, print progress information during evaluation.
        """
        self.verbose = verbose

    @abstractmethod
    async def run_evaluation(
        self,
        fingerprint_path: Path,
        model: str,
        version: Optional[str] = None,
        mode: str = "both",  # strict, fuzzy, both
        **kwargs,
    ) -> EvaluationResult:
        """
        Run behavioral evaluation on a fingerprint.

        Args:
            fingerprint_path: Path to the fingerprint directory.
            model: Model identifier (e.g., "openai/gpt-4", "anthropic/claude-3-opus").
            version: Specific fingerprint version (defaults to latest).
            mode: Evaluation mode - "strict", "fuzzy", or "both".
            **kwargs: Engine-specific options.

        Returns:
            EvaluationResult with scores and detailed metrics.
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this engine is available (dependencies installed).

        Returns:
            True if the engine can be used, False otherwise.
        """
        pass

    @abstractmethod
    def get_requirements(self) -> List[str]:
        """
        Get the package requirements for this engine.

        Returns:
            List of pip package names required.
        """
        pass

    def get_name(self) -> str:
        """Get the human-readable engine name."""
        return self.engine_type.value.title()

    def get_description(self) -> str:
        """Get a description of the engine."""
        descriptions = {
            EngineType.NATIVE: "Built-in decomp evaluation engine",
            EngineType.INSPECT: "UK AISI Inspect AI framework",
            EngineType.LM_EVAL: "EleutherAI lm-evaluation-harness",
        }
        return descriptions.get(self.engine_type, "Unknown engine")
