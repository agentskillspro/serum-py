"""
lm-evaluation-harness exporter for behavioral fingerprints.

This module converts decomp behavioral fingerprints to lm-eval-harness task format,
enabling integration with EleutherAI's academic benchmarking framework.

lm-eval-harness format:
- Tasks defined via YAML configuration files
- Datasets in JSONL format
- Supports custom prompts via Jinja2 templates
- Metrics include exact_match, f1, bleu, rouge, etc.

Reference: https://github.com/EleutherAI/lm-evaluation-harness
"""

import json
from pathlib import Path
from typing import Any, Dict, List

try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

from .base import BaseExporter, ExportFormat, ExportedInstruction, ExportResult


class LMEvalExporter(BaseExporter):
    """
    Export behavioral fingerprints to lm-evaluation-harness task format.

    Creates a complete lm-eval task package including:
    - task.yaml: YAML task configuration
    - dataset.jsonl: Evaluation data in JSONL format
    - README.md: Documentation and usage instructions

    Metric selection is based on instruction type:
    - compression/decompression: rouge, bleu (text similarity)
    - question_answer: exact_match, f1 (factual accuracy)
    - concept_explanation: rouge (text quality)
    """

    format = ExportFormat.LM_EVAL

    # Mapping of instruction types to lm-eval metrics
    METRIC_MAPPING = {
        "compression": ["rouge", "bleu"],
        "decompression": ["rouge", "bleu"],
        "question_answer": ["exact_match", "f1"],
        "concept_explanation": ["rouge"],
        "qa": ["exact_match", "f1"],
        "general": ["rouge"],
    }

    def _do_export(
        self,
        instructions: List[ExportedInstruction],
        manifest: Dict[str, Any],
        output_path: Path,
        task_name: str,
    ) -> ExportResult:
        """
        Export to lm-evaluation-harness format.

        Creates:
        - task.yaml: Task configuration
        - dataset.jsonl: Evaluation data
        - README.md: Usage documentation
        """
        files_created = []
        errors = []

        if not YAML_AVAILABLE:
            # Fall back to manual YAML generation
            pass

        try:
            # Generate dataset.jsonl
            dataset_path = output_path / "dataset.jsonl"
            with open(dataset_path, "w") as f:
                for inst in instructions:
                    doc = self._instruction_to_doc(inst)
                    f.write(json.dumps(doc) + "\n")
            files_created.append("dataset.jsonl")

            # Determine primary instruction type for metric selection
            type_counts = {}
            for inst in instructions:
                t = inst.instruction_type
                type_counts[t] = type_counts.get(t, 0) + 1
            primary_type = max(type_counts.keys(), key=lambda k: type_counts[k]) if type_counts else "general"
            metrics = self.METRIC_MAPPING.get(primary_type, ["rouge"])

            # Generate task.yaml
            task_yaml_path = output_path / "task.yaml"
            task_config = self._generate_task_config(task_name, metrics, manifest, len(instructions))
            if YAML_AVAILABLE:
                task_yaml_path.write_text(yaml.dump(task_config, default_flow_style=False, sort_keys=False))
            else:
                task_yaml_path.write_text(self._manual_yaml_dump(task_config))
            files_created.append("task.yaml")

            # Generate README.md
            readme_path = output_path / "README.md"
            usage_info = self._get_usage_info(task_name, output_path)
            readme_content = self._generate_readme(manifest, task_name, usage_info)
            readme_path.write_text(readme_content)
            files_created.append("README.md")

            # Generate _task_group.yaml for task grouping
            group_path = output_path / "_task_group.yaml"
            group_config = {
                "group": f"decomp_{task_name}",
                "task": [task_name],
            }
            if YAML_AVAILABLE:
                group_path.write_text(yaml.dump(group_config, default_flow_style=False))
            else:
                group_path.write_text(self._manual_yaml_dump(group_config))
            files_created.append("_task_group.yaml")

            return ExportResult(
                success=True,
                output_path=output_path,
                format=self.format,
                task_count=len(instructions),
                files_created=files_created,
                errors=errors,
                metadata={
                    "task_name": task_name,
                    "metrics": metrics,
                    "primary_instruction_type": primary_type,
                    "type_distribution": type_counts,
                },
            )

        except Exception as e:
            errors.append(str(e))
            return ExportResult(
                success=False,
                output_path=output_path,
                format=self.format,
                task_count=0,
                files_created=files_created,
                errors=errors,
                metadata={},
            )

    def _instruction_to_doc(self, inst: ExportedInstruction) -> Dict[str, Any]:
        """
        Convert an instruction to lm-eval document format.

        Document format:
        {
            "instruction": task prompt,
            "input": context/input text,
            "output": expected response,
            "type": instruction type,
            "id": unique identifier
        }
        """
        return {
            "id": inst.id,
            "instruction": inst.instruction,
            "input": inst.input_text,
            "output": inst.expected_output,
            "type": inst.instruction_type,
            "keywords": inst.domain_keywords,
        }

    def _generate_task_config(
        self,
        task_name: str,
        metrics: List[str],
        manifest: Dict[str, Any],
        num_samples: int,
    ) -> Dict[str, Any]:
        """Generate the lm-eval task.yaml configuration."""
        domain_name = manifest.get("domain_name", "Behavioral Evaluation")
        description = manifest.get("description", "Domain-specific behavioral evaluation")

        config = {
            "task": task_name,
            "dataset_path": "json",
            "dataset_name": None,
            "dataset_kwargs": {
                "data_files": {"test": "dataset.jsonl"},
            },
            "training_split": None,
            "validation_split": None,
            "test_split": "test",
            "doc_to_text": "{{instruction}}{% if input %}\n\n{{input}}{% endif %}",
            "doc_to_target": "{{output}}",
            "metric_list": [{"metric": m} for m in metrics],
            "output_type": "generate_until",
            "generation_kwargs": {
                "until": ["\n\n", "</s>", "<|endoftext|>"],
                "max_gen_toks": 512,
            },
            "num_fewshot": 0,
            "metadata": {
                "version": manifest.get("version", manifest.get("current_version", "1.0.0")),
                "domain_name": domain_name,
                "description": description,
                "num_samples": num_samples,
                "source": "decomp",
            },
        }

        return config

    def _manual_yaml_dump(self, data: Dict[str, Any], indent: int = 0) -> str:
        """
        Simple YAML serialization without PyYAML dependency.

        This is a fallback for when PyYAML is not installed.
        """
        lines = []
        prefix = "  " * indent

        for key, value in data.items():
            if value is None:
                lines.append(f"{prefix}{key}: null")
            elif isinstance(value, bool):
                lines.append(f"{prefix}{key}: {str(value).lower()}")
            elif isinstance(value, (int, float)):
                lines.append(f"{prefix}{key}: {value}")
            elif isinstance(value, str):
                # Handle multiline strings and special characters
                if "\n" in value or "{{" in value:
                    lines.append(f'{prefix}{key}: "{value}"')
                else:
                    lines.append(f"{prefix}{key}: {value}")
            elif isinstance(value, list):
                if not value:
                    lines.append(f"{prefix}{key}: []")
                elif isinstance(value[0], dict):
                    lines.append(f"{prefix}{key}:")
                    for item in value:
                        lines.append(f"{prefix}  -")
                        for k, v in item.items():
                            lines.append(f"{prefix}    {k}: {v}")
                else:
                    lines.append(f"{prefix}{key}:")
                    for item in value:
                        lines.append(f"{prefix}  - {item}")
            elif isinstance(value, dict):
                lines.append(f"{prefix}{key}:")
                lines.append(self._manual_yaml_dump(value, indent + 1))
            else:
                lines.append(f"{prefix}{key}: {value}")

        return "\n".join(lines)

    def _get_usage_info(self, task_name: str, output_path: Path) -> str:
        """Generate usage instructions for the README."""
        return f"""```bash
# Install lm-evaluation-harness (if not already installed)
pip install lm-eval

# Run the evaluation with different models
lm_eval --model hf \\
    --model_args pretrained=meta-llama/Llama-2-7b-hf \\
    --tasks {task_name} \\
    --include_path {output_path}

# Run with OpenAI models
lm_eval --model openai-completions \\
    --model_args model=gpt-3.5-turbo \\
    --tasks {task_name} \\
    --include_path {output_path}

# Run with vLLM for faster inference
lm_eval --model vllm \\
    --model_args pretrained=meta-llama/Llama-2-7b-hf \\
    --tasks {task_name} \\
    --include_path {output_path}

# Run with specific batch size
lm_eval --model hf \\
    --model_args pretrained=meta-llama/Llama-2-7b-hf \\
    --tasks {task_name} \\
    --include_path {output_path} \\
    --batch_size 8
```

### Task Configuration

The task is configured in `task.yaml` with:
- **Prompt template**: Combines instruction and input using Jinja2
- **Metrics**: Automatically selected based on instruction type
- **Generation settings**: Customizable stop tokens and max length
"""


def export_to_lm_eval(
    fingerprint_path: str,
    output_path: str,
    version: str = None,
    task_name: str = None,
    verbose: bool = False,
) -> ExportResult:
    """
    Convenience function to export a fingerprint to lm-eval-harness format.

    Args:
        fingerprint_path: Path to the fingerprint directory.
        output_path: Directory for exported files.
        version: Specific version to export (optional).
        task_name: Custom task name (optional).
        verbose: Print progress information.

    Returns:
        ExportResult with details of the operation.
    """
    exporter = LMEvalExporter(verbose=verbose)
    return exporter.export(
        Path(fingerprint_path),
        Path(output_path),
        version=version,
        task_name=task_name,
    )
