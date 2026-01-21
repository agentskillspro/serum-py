"""
Auto-detection logic for evaluation engines.

This module provides functionality to automatically detect and select
the best available evaluation engine based on installed dependencies.

Priority order:
1. Inspect AI (if installed) - Preferred for safety evaluation
2. lm-eval-harness (if installed) - Good for benchmarking
3. Native (always available) - Fallback
"""

from typing import Dict, List, Optional, Type

from .base import BaseEngine, EngineType
from .native_engine import NativeEngine
from .inspect_engine import InspectEngine
from .lm_eval_engine import LMEvalEngine


# Engine priority order (first available is used)
ENGINE_PRIORITY: List[Type[BaseEngine]] = [
    InspectEngine,  # Preferred for safety evaluation
    LMEvalEngine,   # Good for benchmarking
    NativeEngine,   # Always available fallback
]

# Map of engine types to classes
ENGINE_CLASSES: Dict[EngineType, Type[BaseEngine]] = {
    EngineType.NATIVE: NativeEngine,
    EngineType.INSPECT: InspectEngine,
    EngineType.LM_EVAL: LMEvalEngine,
}


def detect_best_engine(verbose: bool = False) -> BaseEngine:
    """
    Detect and return the best available engine.

    Checks engines in priority order and returns the first one
    that is available (has all dependencies installed).

    Args:
        verbose: If True, print detection information.

    Returns:
        Instance of the best available engine.
    """
    for engine_class in ENGINE_PRIORITY:
        engine = engine_class(verbose=verbose)
        if engine.is_available():
            if verbose:
                print(f"Selected engine: {engine.get_name()}")
            return engine

    # Should never reach here since NativeEngine is always available
    return NativeEngine(verbose=verbose)


def get_available_engines(verbose: bool = False) -> List[BaseEngine]:
    """
    Get list of all available engines.

    Args:
        verbose: If True, print availability information.

    Returns:
        List of available engine instances.
    """
    available = []

    for engine_class in ENGINE_PRIORITY:
        engine = engine_class(verbose=verbose)
        if engine.is_available():
            available.append(engine)
            if verbose:
                print(f"  [OK] {engine.get_name()}: {engine.get_description()}")
        else:
            if verbose:
                reqs = ", ".join(engine.get_requirements())
                print(f"  [--] {engine.get_name()}: Not available (requires: {reqs})")

    return available


def get_engine(
    engine_type: EngineType = EngineType.AUTO,
    verbose: bool = False,
) -> BaseEngine:
    """
    Get an engine instance by type.

    Args:
        engine_type: Type of engine to get, or AUTO for auto-detection.
        verbose: If True, print engine information.

    Returns:
        Engine instance.

    Raises:
        ValueError: If requested engine is not available.
    """
    if engine_type == EngineType.AUTO:
        return detect_best_engine(verbose=verbose)

    engine_class = ENGINE_CLASSES.get(engine_type)
    if engine_class is None:
        raise ValueError(f"Unknown engine type: {engine_type}")

    engine = engine_class(verbose=verbose)

    if not engine.is_available():
        reqs = ", ".join(engine.get_requirements())
        raise ValueError(
            f"Engine {engine.get_name()} is not available. "
            f"Install requirements: {reqs}"
        )

    return engine


def check_engine_availability() -> Dict[str, bool]:
    """
    Check availability of all engines.

    Returns:
        Dict mapping engine names to availability status.
    """
    return {
        "native": NativeEngine().is_available(),
        "inspect": InspectEngine().is_available(),
        "lm-eval": LMEvalEngine().is_available(),
    }


def get_engine_info() -> List[Dict[str, str]]:
    """
    Get information about all engines.

    Returns:
        List of dicts with engine information.
    """
    info = []

    for engine_class in ENGINE_PRIORITY:
        engine = engine_class()
        info.append({
            "name": engine.get_name(),
            "type": engine.engine_type.value,
            "description": engine.get_description(),
            "available": engine.is_available(),
            "requirements": engine.get_requirements(),
        })

    return info
