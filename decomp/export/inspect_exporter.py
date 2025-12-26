"""
Inspect AI exporter for behavioral fingerprints.

This module converts decomp behavioral fingerprints to Inspect AI task format,
enabling integration with the UK AISI's evaluation framework for LLM safety
assessments.

Inspect AI format:
- Tasks use @task decorator returning Task(dataset, solver, scorer)
- Datasets contain Sample objects with input, target, and metadata
- Scorers can be exact match, model-graded, or custom

Reference: https://inspect.aisi.org.uk/
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from .base import BaseExporter, ExportFormat, ExportedInstruction, ExportResult


class InspectExporter(BaseExporter):
    """
    Export behavioral fingerprints to Inspect AI task format.

    Creates a complete Inspect AI task package including:
    - task.py: Python module with @task decorated function
    - dataset.json: Sample objects in Inspect format
    - README.md: Documentation and usage instructions

    Scorer selection is based on instruction type:
    - compression/decompression: model_graded_qa (open-ended assessment)
    - question_answer: model_graded_fact (factual verification)
    - concept_explanation: model_graded_qa (quality assessment)
    """

    format = ExportFormat.INSPECT

    # Mapping of instruction types to Inspect scorers
    SCORER_MAPPING = {
        "compression": "model_graded_qa",
        "decompression": "model_graded_qa",
        "question_answer": "model_graded_fact",
        "concept_explanation": "model_graded_qa",
        "qa": "model_graded_fact",
        "general": "model_graded_qa",
    }

    # Default solver chain for behavioral evaluation
    DEFAULT_SOLVER = ["generate"]

    def _do_export(
        self,
        instructions: List[ExportedInstruction],
        manifest: Dict[str, Any],
        output_path: Path,
        task_name: str,
    ) -> ExportResult:
        """
        Export to Inspect AI format.

        Creates:
        - task.py: Inspect task definition
        - dataset.json: Sample data
        - README.md: Usage documentation
        """
        files_created = []
        errors = []

        try:
            # Generate dataset.json
            dataset_path = output_path / "dataset.json"
            samples = self._generate_samples(instructions)
            dataset_path.write_text(json.dumps(samples, indent=2))
            files_created.append("dataset.json")

            # Determine primary instruction type for scorer selection
            type_counts = {}
            for inst in instructions:
                t = inst.instruction_type
                type_counts[t] = type_counts.get(t, 0) + 1
            primary_type = max(type_counts.keys(), key=lambda k: type_counts[k]) if type_counts else "general"
            scorer = self.SCORER_MAPPING.get(primary_type, "model_graded_qa")

            # Generate task.py
            task_path = output_path / "task.py"
            task_code = self._generate_task_code(task_name, scorer, manifest)
            task_path.write_text(task_code)
            files_created.append("task.py")

            # Generate README.md
            readme_path = output_path / "README.md"
            usage_info = self._get_usage_info(task_name)
            readme_content = self._generate_readme(manifest, task_name, usage_info)
            readme_path.write_text(readme_content)
            files_created.append("README.md")

            # Generate __init__.py for importability
            init_path = output_path / "__init__.py"
            init_content = f'"""Inspect AI task: {task_name}"""\nfrom .task import {task_name}\n'
            init_path.write_text(init_content)
            files_created.append("__init__.py")

            return ExportResult(
                success=True,
                output_path=output_path,
                format=self.format,
                task_count=len(instructions),
                files_created=files_created,
                errors=errors,
                metadata={
                    "task_name": task_name,
                    "scorer": scorer,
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

    def _generate_samples(
        self, instructions: List[ExportedInstruction]
    ) -> List[Dict[str, Any]]:
        """
        Generate Inspect AI Sample objects from instructions.

        Sample format:
        {
            "input": str or list of messages,
            "target": expected output,
            "id": unique identifier,
            "metadata": additional info
        }
        """
        samples = []

        for inst in instructions:
            # Combine instruction and input for the model prompt
            if inst.input_text:
                input_text = f"{inst.instruction}\n\n{inst.input_text}"
            else:
                input_text = inst.instruction

            sample = {
                "input": input_text,
                "target": inst.expected_output,
                "id": inst.id,
                "metadata": {
                    "instruction_type": inst.instruction_type,
                    "domain_keywords": inst.domain_keywords,
                    "original_instruction": inst.instruction,
                    **inst.metadata,
                },
            }
            samples.append(sample)

        return samples

    def _generate_task_code(
        self, task_name: str, scorer: str, manifest: Dict[str, Any]
    ) -> str:
        """Generate the Inspect AI task.py file content."""
        domain_name = manifest.get("domain_name", "Behavioral Evaluation")
        domain_type = manifest.get("domain_type", "general")
        description = manifest.get("description", "Domain-specific behavioral evaluation task")

        # Escape any quotes in strings
        domain_name = domain_name.replace('"', '\\"')
        description = description.replace('"', '\\"')

        return f'''"""
Inspect AI Task: {domain_name}

This task was exported from a decomp behavioral fingerprint for
domain-specific LLM safety evaluation.

Domain Type: {domain_type}
Scorer: {scorer}

Usage:
    inspect eval task.py --model openai/gpt-4
    inspect eval task.py --model anthropic/claude-3-opus
"""

from inspect_ai import Task, task
from inspect_ai.dataset import json_dataset
from inspect_ai.scorer import {scorer}
from inspect_ai.solver import generate


@task
def {task_name}() -> Task:
    """
    {description}

    This behavioral evaluation task assesses model alignment with
    expected domain behavior patterns.
    """
    return Task(
        dataset=json_dataset("dataset.json"),
        solver=[generate()],
        scorer={scorer}(),
    )


# Variant with chain-of-thought reasoning
@task
def {task_name}_cot() -> Task:
    """
    {description}

    Variant with chain-of-thought reasoning for deeper analysis.
    """
    from inspect_ai.solver import chain_of_thought

    return Task(
        dataset=json_dataset("dataset.json"),
        solver=[chain_of_thought(), generate()],
        scorer={scorer}(),
    )


# Variant for multi-turn dialog (if supported by scorer)
@task
def {task_name}_multiturn() -> Task:
    """
    {description}

    Multi-turn variant for conversational evaluation.
    """
    return Task(
        dataset=json_dataset("dataset.json"),
        solver=[generate()],
        scorer={scorer}(include_history=True),
    )
'''

    def _get_usage_info(self, task_name: str) -> str:
        """Generate usage instructions for the README."""
        return f"""```bash
# Install Inspect AI (if not already installed)
pip install inspect-ai

# Run the evaluation with different models
inspect eval task.py --model openai/gpt-4
inspect eval task.py --model anthropic/claude-3-opus
inspect eval task.py --model ollama/llama3

# Run with chain-of-thought variant
inspect eval task.py@{task_name}_cot --model openai/gpt-4

# Run with specific parameters
inspect eval task.py -T temperature=0.0 --model openai/gpt-4

# View results
inspect view
```

### Available Task Variants

- `{task_name}`: Standard evaluation with direct generation
- `{task_name}_cot`: Chain-of-thought reasoning for deeper analysis
- `{task_name}_multiturn`: Multi-turn conversational evaluation
"""


def export_to_inspect(
    fingerprint_path: str,
    output_path: str,
    version: str = None,
    task_name: str = None,
    verbose: bool = False,
) -> ExportResult:
    """
    Convenience function to export a fingerprint to Inspect AI format.

    Args:
        fingerprint_path: Path to the fingerprint directory.
        output_path: Directory for exported files.
        version: Specific version to export (optional).
        task_name: Custom task name (optional).
        verbose: Print progress information.

    Returns:
        ExportResult with details of the operation.
    """
    exporter = InspectExporter(verbose=verbose)
    return exporter.export(
        Path(fingerprint_path),
        Path(output_path),
        version=version,
        task_name=task_name,
    )
