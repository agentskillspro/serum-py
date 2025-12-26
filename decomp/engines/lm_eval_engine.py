"""
lm-evaluation-harness evaluation engine for behavioral fingerprint evaluation.

This engine uses EleutherAI's lm-evaluation-harness framework for evaluation,
providing access to its robust infrastructure for model evaluation including:
- Multiple model backends (HuggingFace, vLLM, OpenAI)
- Standard metrics (exact_match, f1, rouge, bleu)
- Efficient batch processing
"""

import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseEngine, EngineType, EvaluationResult


class LMEvalEngine(BaseEngine):
    """
    lm-evaluation-harness evaluation engine.

    Uses the lm-eval framework for evaluation by:
    1. Exporting the fingerprint to lm-eval format (if not already)
    2. Running `lm_eval` via subprocess
    3. Parsing results back to decomp's EvaluationResult format
    """

    engine_type = EngineType.LM_EVAL

    def is_available(self) -> bool:
        """Check if lm-eval is installed."""
        try:
            result = subprocess.run(
                ["lm_eval", "--help"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def get_requirements(self) -> List[str]:
        """lm-eval package requirements."""
        return ["lm-eval"]

    async def run_evaluation(
        self,
        fingerprint_path: Path,
        model: str,
        version: Optional[str] = None,
        mode: str = "both",
        **kwargs,
    ) -> EvaluationResult:
        """
        Run evaluation using lm-evaluation-harness.

        Args:
            fingerprint_path: Path to the fingerprint directory.
            model: Model identifier. For lm-eval, this should specify backend:
                   - "hf:meta-llama/Llama-2-7b-hf" for HuggingFace
                   - "openai:gpt-3.5-turbo" for OpenAI
                   - "vllm:meta-llama/Llama-2-7b-hf" for vLLM
            version: Specific version (defaults to latest).
            mode: Ignored for lm-eval (uses configured metrics).
            **kwargs: Additional options:
                - batch_size: Batch size for evaluation
                - num_fewshot: Number of few-shot examples
                - device: Device to use (cuda, cpu)

        Returns:
            EvaluationResult with scores and metrics.
        """
        from ..export import LMEvalExporter

        fingerprint_path = Path(fingerprint_path)
        start_time = time.time()
        errors = []

        try:
            # Create temporary directory for exported task
            with tempfile.TemporaryDirectory() as temp_dir:
                export_path = Path(temp_dir) / "task"

                # Export fingerprint to lm-eval format
                exporter = LMEvalExporter(verbose=self.verbose)
                export_result = exporter.export(
                    fingerprint_path,
                    export_path,
                    version=version,
                )

                if not export_result.success:
                    return EvaluationResult(
                        success=False,
                        engine=self.engine_type,
                        model=model,
                        fingerprint_id=fingerprint_path.name,
                        fingerprint_version=version or "unknown",
                        overall_score=0.0,
                        errors=export_result.errors,
                        execution_time_seconds=time.time() - start_time,
                    )

                task_name = export_result.metadata.get("task_name", "behavioral_eval")

                # Parse model specification
                model_type, model_args = self._parse_model_spec(model)

                # Build lm_eval command
                cmd = [
                    "lm_eval",
                    "--model", model_type,
                    "--tasks", task_name,
                    "--include_path", str(export_path),
                    "--output_path", str(export_path / "results"),
                ]

                if model_args:
                    cmd.extend(["--model_args", model_args])

                # Add optional parameters
                if "batch_size" in kwargs:
                    cmd.extend(["--batch_size", str(kwargs["batch_size"])])
                if "num_fewshot" in kwargs:
                    cmd.extend(["--num_fewshot", str(kwargs["num_fewshot"])])
                if "device" in kwargs:
                    cmd.extend(["--device", kwargs["device"]])

                # Run lm_eval
                if self.verbose:
                    print(f"Running: {' '.join(cmd)}")

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=kwargs.get("timeout", 7200),  # 2 hours default
                )

                if result.returncode != 0:
                    errors.append(f"lm_eval failed: {result.stderr}")
                    return EvaluationResult(
                        success=False,
                        engine=self.engine_type,
                        model=model,
                        fingerprint_id=fingerprint_path.name,
                        fingerprint_version=version or "unknown",
                        overall_score=0.0,
                        errors=errors,
                        execution_time_seconds=time.time() - start_time,
                        raw_output={"stdout": result.stdout, "stderr": result.stderr},
                    )

                # Parse results
                metrics, overall_score = self._parse_lm_eval_output(
                    result.stdout, export_path / "results", task_name
                )

                return EvaluationResult(
                    success=True,
                    engine=self.engine_type,
                    model=model,
                    fingerprint_id=fingerprint_path.name,
                    fingerprint_version=version or export_result.metadata.get("version", "unknown"),
                    overall_score=overall_score,
                    metrics=metrics,
                    execution_time_seconds=time.time() - start_time,
                    raw_output={"stdout": result.stdout, "task_name": task_name},
                    errors=errors,
                )

        except subprocess.TimeoutExpired:
            return EvaluationResult(
                success=False,
                engine=self.engine_type,
                model=model,
                fingerprint_id=fingerprint_path.name,
                fingerprint_version=version or "unknown",
                overall_score=0.0,
                errors=["Evaluation timed out"],
                execution_time_seconds=time.time() - start_time,
            )
        except Exception as e:
            return EvaluationResult(
                success=False,
                engine=self.engine_type,
                model=model,
                fingerprint_id=fingerprint_path.name,
                fingerprint_version=version or "unknown",
                overall_score=0.0,
                errors=[str(e)],
                execution_time_seconds=time.time() - start_time,
            )

    def _parse_model_spec(self, model: str) -> tuple[str, str]:
        """
        Parse model specification into lm-eval format.

        Supports:
        - "hf:model_name" -> model_type="hf", model_args="pretrained=model_name"
        - "openai:model_name" -> model_type="openai-completions", model_args="model=model_name"
        - "vllm:model_name" -> model_type="vllm", model_args="pretrained=model_name"
        - "openai/gpt-4" -> model_type="openai-completions", model_args="model=gpt-4"
        """
        if ":" in model:
            prefix, model_name = model.split(":", 1)
        elif "/" in model:
            parts = model.split("/", 1)
            if parts[0] in ["openai", "anthropic"]:
                prefix = parts[0]
                model_name = parts[1]
            else:
                # Assume HuggingFace model
                prefix = "hf"
                model_name = model
        else:
            prefix = "hf"
            model_name = model

        # Map prefix to lm-eval model type
        model_type_map = {
            "hf": ("hf", f"pretrained={model_name}"),
            "huggingface": ("hf", f"pretrained={model_name}"),
            "openai": ("openai-completions", f"model={model_name}"),
            "anthropic": ("anthropic", f"model={model_name}"),
            "vllm": ("vllm", f"pretrained={model_name}"),
        }

        return model_type_map.get(prefix, ("hf", f"pretrained={model_name}"))

    def _parse_lm_eval_output(
        self, stdout: str, results_dir: Path, task_name: str
    ) -> tuple[Dict[str, float], float]:
        """
        Parse lm-eval output to extract metrics.

        Looks for:
        1. Results JSON file
        2. Console output with metrics
        """
        metrics = {}
        overall_score = 0.0

        # Try to find and parse results file
        if results_dir.exists():
            for results_file in results_dir.rglob("*.json"):
                try:
                    results_data = json.loads(results_file.read_text())
                    if "results" in results_data:
                        task_results = results_data["results"].get(task_name, {})
                        for key, value in task_results.items():
                            if isinstance(value, (int, float)):
                                # Remove 'metric_name,none' suffix if present
                                clean_key = key.split(",")[0] if "," in key else key
                                metrics[clean_key] = float(value)

                                # Track overall score from key metrics
                                if any(m in key.lower() for m in ["accuracy", "exact_match", "f1"]):
                                    overall_score = max(overall_score, float(value))
                except (json.JSONDecodeError, KeyError):
                    pass

        # Try to extract from stdout as fallback
        if not metrics:
            lines = stdout.split("\n")
            for line in lines:
                # Look for table-like output
                if "|" in line and any(m in line.lower() for m in ["acc", "f1", "rouge", "bleu"]):
                    try:
                        parts = [p.strip() for p in line.split("|")]
                        for i, part in enumerate(parts):
                            try:
                                value = float(part)
                                if 0 <= value <= 1:
                                    metrics[f"metric_{i}"] = value
                                    overall_score = max(overall_score, value)
                            except ValueError:
                                pass
                    except Exception:
                        pass

        return metrics, overall_score
