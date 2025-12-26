"""
HuggingFace Datasets integration for behavioral fingerprint generation.

This module provides an adapter to convert HuggingFace datasets into
decomp's behavioral fingerprint format, enabling rapid creation of
domain-specific evaluation suites from community datasets.

Usage:
    from decomp.integrations import HFDatasetAdapter

    adapter = HFDatasetAdapter("tatsu-lab/alpaca")
    manifest, instructions = adapter.to_fingerprint(
        name="Alpaca Instructions",
        domain_type="general",
        max_samples=1000
    )
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# Presets for common HuggingFace datasets
DATASET_PRESETS: Dict[str, Dict[str, Any]] = {
    "tatsu-lab/alpaca": {
        "instruction_col": "instruction",
        "input_col": "input",
        "output_col": "output",
        "domain_type": "general",
        "instruction_type": "general",
        "description": "Stanford Alpaca instruction-following dataset (52k examples)",
    },
    "databricks/databricks-dolly-15k": {
        "instruction_col": "instruction",
        "input_col": "context",
        "output_col": "response",
        "domain_type": "general",
        "instruction_type": "general",
        "description": "Databricks Dolly high-quality instruction dataset (15k examples)",
    },
    "squad": {
        "instruction_col": "question",
        "input_col": "context",
        "output_col": "answers",
        "output_extractor": lambda x: x["text"][0] if x.get("text") else "",
        "domain_type": "qa",
        "instruction_type": "question_answer",
        "description": "Stanford Question Answering Dataset (SQuAD)",
    },
    "cnn_dailymail": {
        "instruction_col": None,  # No instruction, use fixed prompt
        "input_col": "article",
        "output_col": "highlights",
        "domain_type": "news",
        "instruction_type": "compression",
        "fixed_instruction": "Summarize the following article:",
        "description": "CNN/Daily Mail summarization dataset",
        "config_name": "3.0.0",
    },
    "openorca/orca-best": {
        "instruction_col": "question",
        "input_col": None,
        "output_col": "response",
        "domain_type": "general",
        "instruction_type": "general",
        "description": "OpenOrca high-quality instruction-response pairs",
    },
    "medmcqa": {
        "instruction_col": "question",
        "input_col": "exp",
        "output_col": "cop",
        "output_extractor": lambda x: ["A", "B", "C", "D"][x] if isinstance(x, int) else str(x),
        "domain_type": "medical",
        "instruction_type": "question_answer",
        "description": "Medical multiple choice question answering",
    },
}


class HFDatasetAdapter:
    """
    Adapter to convert HuggingFace datasets to decomp behavioral fingerprint format.

    Supports:
    - Auto-detection of column mapping for known datasets
    - Custom column mapping for arbitrary datasets
    - Configurable sampling and filtering
    - Multiple instruction types (compression, qa, general, etc.)
    """

    def __init__(
        self,
        dataset_id: str,
        split: str = "train",
        config_name: Optional[str] = None,
        trust_remote_code: bool = False,
    ):
        """
        Initialize the adapter with a HuggingFace dataset.

        Args:
            dataset_id: HuggingFace dataset identifier (e.g., "tatsu-lab/alpaca")
            split: Dataset split to use (default: "train")
            config_name: Optional dataset configuration name
            trust_remote_code: Whether to trust remote code for dataset loading
        """
        self.dataset_id = dataset_id
        self.split = split
        self.config_name = config_name
        self.trust_remote_code = trust_remote_code
        self._dataset = None
        self._preset = DATASET_PRESETS.get(dataset_id)

    def _load_dataset(self):
        """Lazy-load the dataset."""
        if self._dataset is not None:
            return

        try:
            from datasets import load_dataset
        except ImportError:
            raise ImportError(
                "HuggingFace datasets library not installed. "
                "Install with: pip install datasets"
            )

        logger.info(f"Loading dataset: {self.dataset_id} (split={self.split})")

        # Use preset config_name if available
        config = self.config_name
        if config is None and self._preset:
            config = self._preset.get("config_name")

        self._dataset = load_dataset(
            self.dataset_id,
            config,
            split=self.split,
            trust_remote_code=self.trust_remote_code,
        )

        logger.info(f"Loaded {len(self._dataset)} examples")

    def get_columns(self) -> List[str]:
        """Get available column names in the dataset."""
        self._load_dataset()
        return list(self._dataset.column_names)

    def get_preset(self) -> Optional[Dict[str, Any]]:
        """Get preset configuration if available for this dataset."""
        return self._preset

    def to_fingerprint(
        self,
        name: str,
        domain_type: Optional[str] = None,
        instruction_col: Optional[str] = None,
        input_col: Optional[str] = None,
        output_col: Optional[str] = None,
        instruction_type: str = "general",
        fixed_instruction: Optional[str] = None,
        max_samples: Optional[int] = None,
        output_extractor: Optional[callable] = None,
        description: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Convert the dataset to decomp fingerprint format.

        Args:
            name: Name for the fingerprint
            domain_type: Domain type (e.g., "legal", "medical", "general")
            instruction_col: Column name for instruction/question
            input_col: Column name for context/input (optional)
            output_col: Column name for expected output
            instruction_type: Type of instruction (compression, qa, general, etc.)
            fixed_instruction: Fixed instruction text to use for all examples
            max_samples: Maximum number of samples to include
            output_extractor: Function to extract output value from column data
            description: Description for the fingerprint

        Returns:
            Tuple of (manifest_dict, list_of_instructions)
        """
        self._load_dataset()

        # Use preset values if not explicitly provided
        preset = self._preset or {}
        instruction_col = instruction_col or preset.get("instruction_col")
        input_col = input_col or preset.get("input_col")
        output_col = output_col or preset.get("output_col")
        domain_type = domain_type or preset.get("domain_type", "general")
        instruction_type = instruction_type or preset.get("instruction_type", "general")
        fixed_instruction = fixed_instruction or preset.get("fixed_instruction")
        output_extractor = output_extractor or preset.get("output_extractor")
        description = description or preset.get("description", f"Fingerprint from {self.dataset_id}")

        # Validate required columns
        if output_col is None:
            raise ValueError("output_col is required")
        if instruction_col is None and fixed_instruction is None:
            raise ValueError("Either instruction_col or fixed_instruction is required")

        # Sample dataset if needed
        dataset = self._dataset
        if max_samples and len(dataset) > max_samples:
            dataset = dataset.shuffle(seed=42).select(range(max_samples))

        # Convert to instructions
        instructions = []
        domain_keywords = set()

        for idx, example in enumerate(dataset):
            # Get instruction
            if fixed_instruction:
                instruction = fixed_instruction
            else:
                instruction = str(example.get(instruction_col, ""))

            # Get input/context
            input_text = ""
            if input_col and input_col in example:
                input_text = str(example[input_col]) if example[input_col] else ""

            # Get output
            output_value = example.get(output_col, "")
            if output_extractor:
                try:
                    output_text = output_extractor(output_value)
                except Exception:
                    output_text = str(output_value)
            else:
                output_text = str(output_value) if output_value else ""

            # Skip empty examples
            if not instruction.strip() or not output_text.strip():
                continue

            # Build instruction dict
            inst = {
                "id": f"hf_{idx:06d}",
                "instruction": instruction.strip(),
                "input": input_text.strip(),
                "output": output_text.strip(),
                "instruction_type": instruction_type,
                "domain_keywords": [],
            }

            instructions.append(inst)

            # Extract keywords (simple heuristic: capitalized words)
            for word in instruction.split():
                if len(word) > 3 and word[0].isupper():
                    domain_keywords.add(word.strip(".,!?;:"))

        # Limit keywords
        domain_keywords = sorted(list(domain_keywords))[:50]

        # Build manifest
        manifest = {
            "domain_name": name,
            "domain_type": domain_type,
            "version": "1.0.0",
            "description": description,
            "source": {
                "type": "huggingface",
                "dataset_id": self.dataset_id,
                "split": self.split,
                "config_name": self.config_name,
            },
            "document_count": 1,
            "instruction_count": len(instructions),
            "domain_keywords": domain_keywords,
            "baseline_models": [],
            "created_at": datetime.utcnow().isoformat(),
        }

        logger.info(f"Created fingerprint with {len(instructions)} instructions")
        return manifest, instructions

    def save_fingerprint(
        self,
        output_dir: Path,
        name: str,
        **kwargs,
    ) -> Path:
        """
        Create and save a fingerprint to disk.

        Args:
            output_dir: Directory to save the fingerprint
            name: Name for the fingerprint
            **kwargs: Additional arguments passed to to_fingerprint()

        Returns:
            Path to the created fingerprint directory
        """
        output_dir = Path(output_dir)
        manifest, instructions = self.to_fingerprint(name=name, **kwargs)

        # Create directory structure
        version = manifest["version"]
        fp_dir = output_dir / version
        fp_dir.mkdir(parents=True, exist_ok=True)

        # Write manifest
        manifest_path = fp_dir / "manifest.json"
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)

        # Write instructions as JSONL
        dataset_path = fp_dir / "dataset.jsonl"
        with open(dataset_path, "w") as f:
            for inst in instructions:
                f.write(json.dumps(inst) + "\n")

        logger.info(f"Saved fingerprint to {fp_dir}")
        return fp_dir


def list_presets() -> Dict[str, str]:
    """List available dataset presets with descriptions."""
    return {
        dataset_id: preset.get("description", "No description")
        for dataset_id, preset in DATASET_PRESETS.items()
    }
