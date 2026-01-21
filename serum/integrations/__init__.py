"""
Integrations with external data sources and frameworks.

This module provides adapters for importing data from external sources
into serum's behavioral fingerprint format.
"""

from .huggingface import HFDatasetAdapter, DATASET_PRESETS

__all__ = ["HFDatasetAdapter", "DATASET_PRESETS"]
