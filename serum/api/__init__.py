"""
API module for programmatic access to Serum functionality.

This module provides async functions for dashboard and programmatic integration,
wrapping core functionality with async-compatible interfaces.

Example usage:
    from serum.api import push_fingerprint_to_hub, validate_hf_token

    # Validate HF token
    result = await validate_hf_token(token="hf_xxx")

    # Push fingerprint to HuggingFace Hub
    result = await push_fingerprint_to_hub(
        fingerprint_path="./fingerprints/fp_legal",
        repo_id="user/dataset"
    )
"""

from .hf_hub import (
    push_fingerprint_to_hub,
    validate_hf_token,
    list_user_datasets,
    HFPushResult,
)

__all__ = [
    "push_fingerprint_to_hub",
    "validate_hf_token",
    "list_user_datasets",
    "HFPushResult",
]
