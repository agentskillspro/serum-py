"""
Export module for converting behavioral fingerprints to evaluation framework formats.

This module provides exporters for converting serum behavioral fingerprints to
formats compatible with external evaluation frameworks, enabling integration
with the broader LLM safety evaluation ecosystem.

Supported formats:
- Inspect AI: UK AISI's evaluation framework for safety assessments
- lm-eval-harness: EleutherAI's academic benchmarking framework
- HuggingFace Hub: Push fingerprints as HF datasets for community sharing

Example usage:
    from serum.export import InspectExporter, LMEvalExporter, HFHubExporter

    # Export to Inspect AI format
    exporter = InspectExporter()
    exporter.export(fingerprint_path, output_path)

    # Export to lm-eval-harness format
    exporter = LMEvalExporter()
    exporter.export(fingerprint_path, output_path)

    # Push to HuggingFace Hub
    exporter = HFHubExporter(token="hf_xxx")
    exporter.push_to_hub(fingerprint_path, repo_id="user/dataset")
"""

from .base import BaseExporter, ExportFormat
from .inspect_exporter import InspectExporter
from .lm_eval_exporter import LMEvalExporter
from .hf_hub_exporter import HFHubExporter

__all__ = [
    "BaseExporter",
    "ExportFormat",
    "InspectExporter",
    "LMEvalExporter",
    "HFHubExporter",
]
