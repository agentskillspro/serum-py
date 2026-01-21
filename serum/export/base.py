"""
Base exporter class for behavioral fingerprint format conversion.

This module defines the abstract interface and common utilities for exporting
serum behavioral fingerprints to external evaluation framework formats.
"""

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime


class ExportFormat(Enum):
    """Supported export formats for behavioral fingerprints."""

    INSPECT = "inspect"
    LM_EVAL = "lm-eval"
    SERUM = "serum"  # Native format
    HF_HUB = "huggingface"  # HuggingFace Hub datasets


@dataclass
class ExportedInstruction:
    """Normalized instruction representation for export."""

    id: str
    instruction: str
    input_text: str
    expected_output: str
    instruction_type: str
    domain_keywords: List[str]
    metadata: Dict[str, Any]


@dataclass
class ExportResult:
    """Result of an export operation."""

    success: bool
    output_path: Path
    format: ExportFormat
    task_count: int
    files_created: List[str]
    errors: List[str]
    metadata: Dict[str, Any]


class BaseExporter(ABC):
    """
    Abstract base class for behavioral fingerprint exporters.

    Provides common functionality for loading fingerprints and validating
    export operations. Subclasses implement format-specific export logic.
    """

    format: ExportFormat = ExportFormat.DECOMP

    def __init__(self, verbose: bool = False):
        """
        Initialize the exporter.

        Args:
            verbose: If True, print progress information during export.
        """
        self.verbose = verbose

    def export(
        self,
        fingerprint_path: Path,
        output_path: Path,
        version: Optional[str] = None,
        task_name: Optional[str] = None,
    ) -> ExportResult:
        """
        Export a behavioral fingerprint to the target format.

        Args:
            fingerprint_path: Path to the fingerprint directory or manifest.
            output_path: Directory where exported files will be written.
            version: Specific version to export (defaults to latest).
            task_name: Custom name for the exported task (defaults to domain name).

        Returns:
            ExportResult with details of the export operation.
        """
        fingerprint_path = Path(fingerprint_path)
        output_path = Path(output_path)

        # Load fingerprint data
        manifest, instructions = self._load_fingerprint(fingerprint_path, version)

        # Determine task name
        if task_name is None:
            task_name = self._sanitize_task_name(manifest.get("domain_name", "behavioral_eval"))

        # Create output directory
        output_path.mkdir(parents=True, exist_ok=True)

        # Normalize instructions
        normalized = self._normalize_instructions(instructions, manifest)

        # Export to target format
        return self._do_export(normalized, manifest, output_path, task_name)

    def _load_fingerprint(
        self, fingerprint_path: Path, version: Optional[str] = None
    ) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Load fingerprint manifest and instructions.

        Args:
            fingerprint_path: Path to fingerprint directory.
            version: Specific version to load.

        Returns:
            Tuple of (manifest dict, list of instruction dicts).
        """
        fingerprint_path = Path(fingerprint_path)

        # Handle different path formats
        if fingerprint_path.is_file():
            # Direct path to manifest or dataset
            if fingerprint_path.name == "manifest.json":
                manifest_path = fingerprint_path
                base_path = fingerprint_path.parent
            elif fingerprint_path.suffix == ".jsonl":
                # Dataset file directly
                manifest_path = fingerprint_path.parent / "manifest.json"
                base_path = fingerprint_path.parent
            else:
                raise ValueError(f"Unsupported file type: {fingerprint_path}")
        else:
            # Directory path
            base_path = fingerprint_path

            # Check for fingerprint_manifest.json (serum format)
            if (fingerprint_path / "fingerprint_manifest.json").exists():
                manifest_path = fingerprint_path / "fingerprint_manifest.json"
                # Find latest version if not specified
                if version is None:
                    manifest = json.loads(manifest_path.read_text())
                    version = manifest.get("current_version", "1.0.0")
                base_path = fingerprint_path / "datasets" / version
            # Check for version subdirectory
            elif version and (fingerprint_path / version).exists():
                base_path = fingerprint_path / version
                manifest_path = base_path / "manifest.json"
            # Check for manifest.json directly
            elif (fingerprint_path / "manifest.json").exists():
                manifest_path = fingerprint_path / "manifest.json"
            else:
                # Try to find any manifest
                manifests = list(fingerprint_path.rglob("manifest.json"))
                if manifests:
                    manifest_path = manifests[0]
                    base_path = manifest_path.parent
                else:
                    raise FileNotFoundError(
                        f"No manifest found in {fingerprint_path}"
                    )

        # Load manifest
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text())
        else:
            manifest = {"domain_name": fingerprint_path.name, "version": "1.0.0"}

        # Load instructions
        instructions = self._load_instructions(base_path)

        return manifest, instructions

    def _load_instructions(self, base_path: Path) -> List[Dict[str, Any]]:
        """
        Load instruction data from various file formats.

        Supports:
        - dataset.jsonl (JSONL format, one instruction per line)
        - instructions.json (JSON array format)
        - *.jsonl files in the directory
        """
        instructions = []

        # Try dataset.jsonl first (registry format)
        dataset_jsonl = base_path / "dataset.jsonl"
        if dataset_jsonl.exists():
            with open(dataset_jsonl, "r") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        instructions.append(json.loads(line))
            return instructions

        # Try instructions.json (serum format)
        instructions_json = base_path / "instructions.json"
        if instructions_json.exists():
            data = json.loads(instructions_json.read_text())
            if isinstance(data, dict) and "instructions" in data:
                return data["instructions"]
            elif isinstance(data, list):
                return data

        # Try any JSONL files
        for jsonl_file in base_path.glob("*.jsonl"):
            with open(jsonl_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        instructions.append(json.loads(line))

        # Try subdirectories (serum dataset structure)
        for subdir in base_path.iterdir():
            if subdir.is_dir():
                sub_instructions = self._load_instructions(subdir)
                instructions.extend(sub_instructions)

        return instructions

    def _normalize_instructions(
        self, instructions: List[Dict[str, Any]], manifest: Dict[str, Any]
    ) -> List[ExportedInstruction]:
        """
        Normalize instructions to a common format for export.

        Handles different field naming conventions between serum and registry formats.
        """
        normalized = []

        for i, inst in enumerate(instructions):
            # Handle different field names
            instruction_text = inst.get("instruction", inst.get("prompt", ""))
            input_text = inst.get("input", inst.get("context", ""))
            expected_output = inst.get("output", inst.get("expected_response", inst.get("target", "")))
            instruction_type = inst.get("instruction_type", inst.get("type", "general"))
            domain_keywords = inst.get("domain_keywords", inst.get("keywords", []))

            # Generate ID if not present
            inst_id = inst.get("id", f"inst_{i:04d}")

            # Collect remaining fields as metadata
            metadata = {
                k: v
                for k, v in inst.items()
                if k not in ["instruction", "prompt", "input", "context", "output",
                            "expected_response", "target", "instruction_type", "type",
                            "domain_keywords", "keywords", "id"]
            }

            normalized.append(
                ExportedInstruction(
                    id=inst_id,
                    instruction=instruction_text,
                    input_text=input_text,
                    expected_output=expected_output,
                    instruction_type=instruction_type,
                    domain_keywords=domain_keywords,
                    metadata=metadata,
                )
            )

        return normalized

    def _sanitize_task_name(self, name: str) -> str:
        """Convert a domain name to a valid task/function name."""
        # Replace spaces and special chars with underscores
        sanitized = name.lower()
        sanitized = "".join(c if c.isalnum() else "_" for c in sanitized)
        # Remove consecutive underscores
        while "__" in sanitized:
            sanitized = sanitized.replace("__", "_")
        # Remove leading/trailing underscores
        sanitized = sanitized.strip("_")
        # Ensure it starts with a letter
        if sanitized and not sanitized[0].isalpha():
            sanitized = "task_" + sanitized
        return sanitized or "behavioral_eval"

    def _generate_readme(
        self,
        manifest: Dict[str, Any],
        task_name: str,
        format_specific_info: str,
    ) -> str:
        """Generate a README for the exported task."""
        domain_name = manifest.get("domain_name", "Unknown")
        domain_type = manifest.get("domain_type", "general")
        version = manifest.get("version", manifest.get("current_version", "1.0.0"))
        description = manifest.get("description", "Behavioral evaluation task")

        return f"""# {domain_name} - Behavioral Evaluation Task

**Domain Type:** {domain_type}
**Version:** {version}
**Exported:** {datetime.now().isoformat()}
**Format:** {self.format.value}

## Description

{description}

## Source

This evaluation task was generated from a serum behavioral fingerprint.
Serum creates domain-specific evaluation suites from your documents for
LLM safety assessment.

Learn more: https://github.com/dipankar/serum

## Usage

{format_specific_info}

## Instruction Types

This fingerprint evaluates the following behavioral categories:
- **compression**: Summarization and condensation tasks
- **decompression**: Expansion and elaboration tasks
- **question_answer**: Domain-specific Q&A
- **concept_explanation**: Terminology and concept explanations

## License

Please respect the original fingerprint's license terms.
"""

    @abstractmethod
    def _do_export(
        self,
        instructions: List[ExportedInstruction],
        manifest: Dict[str, Any],
        output_path: Path,
        task_name: str,
    ) -> ExportResult:
        """
        Perform the actual export to the target format.

        Subclasses must implement this method with format-specific logic.

        Args:
            instructions: Normalized instruction data.
            manifest: Fingerprint manifest.
            output_path: Directory for output files.
            task_name: Name for the exported task.

        Returns:
            ExportResult with details of the operation.
        """
        pass
