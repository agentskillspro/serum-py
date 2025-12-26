"""
Evaluation engine abstraction layer for behavioral fingerprint evaluation.

This module provides a unified interface for running behavioral evaluations
using different execution backends. Engines can be:

- Native: Built-in decomp evaluation (default fallback)
- Inspect: UK AISI's Inspect AI framework
- lm-eval: EleutherAI's lm-evaluation-harness

Auto-detection will automatically select the best available engine.

Example usage:
    from decomp.engines import get_engine, EngineType

    # Auto-detect best available engine
    engine = get_engine()

    # Or specify explicitly
    engine = get_engine(EngineType.INSPECT)

    # Run evaluation
    results = await engine.run_evaluation(
        fingerprint_path="./fingerprints/fp_legal_abc123",
        model="openai/gpt-4",
    )
"""

from .base import BaseEngine, EngineType, EvaluationResult
from .native_engine import NativeEngine
from .inspect_engine import InspectEngine
from .lm_eval_engine import LMEvalEngine
from .auto_detect import get_engine, get_available_engines, detect_best_engine

__all__ = [
    "BaseEngine",
    "EngineType",
    "EvaluationResult",
    "NativeEngine",
    "InspectEngine",
    "LMEvalEngine",
    "get_engine",
    "get_available_engines",
    "detect_best_engine",
]
