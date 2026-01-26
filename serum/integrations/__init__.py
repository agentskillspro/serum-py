"""
Integrations with external data sources and frameworks.

This module provides adapters for importing data from external sources
into serum's behavioral fingerprint format.
"""

from .huggingface import (
    HFDatasetAdapter,
    DATASET_PRESETS,
    TIER_1_DATASETS,
    TIER_2_DATASETS,
    BUSINESS_PROCESS_DATASETS,
    list_presets,
    list_business_process_presets,
)

__all__ = [
    "HFDatasetAdapter",
    "DATASET_PRESETS",
    "TIER_1_DATASETS",
    "TIER_2_DATASETS",
    "BUSINESS_PROCESS_DATASETS",
    "list_presets",
    "list_business_process_presets",
]
