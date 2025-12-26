"""
Inspect AI evaluation engine for behavioral fingerprint evaluation.

This engine uses UK AISI's Inspect AI framework for evaluation, providing
access to its robust infrastructure for model evaluation including:
- Multiple solver strategies (direct, chain-of-thought, etc.)
- Model-graded scoring
- Comprehensive logging and result tracking
"""

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseEngine, EngineType, EvaluationResult


class InspectEngine(BaseEngine):
    """
    Inspect AI evaluation engine.

    Uses the Inspect AI framework for evaluation by:
    1. Exporting the fingerprint to Inspect format (if not already)
    2. Running `inspect eval` via subprocess
    3. Parsing results back to decomp's EvaluationResult format
    """

    engine_type = EngineType.INSPECT

    def is_available(self) -> bool:
        """Check if Inspect AI is installed."""
        try:
            result = subprocess.run(
                ["inspect", "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def get_requirements(self) -> List[str]:
        """Inspect AI package requirements."""
        return ["inspect-ai"]

    async def run_evaluation(
        self,
        fingerprint_path: Path,
        model: str,
        version: Optional[str] = None,
        mode: str = "both",
        **kwargs,
    ) -> EvaluationResult:
        """
        Run evaluation using Inspect AI.

        Args:
            fingerprint_path: Path to the fingerprint directory.
            model: Model identifier (e.g., "openai/gpt-4").
            version: Specific version (defaults to latest).
            mode: Ignored for Inspect (uses model_graded scoring).
            **kwargs: Additional options:
                - solver: Solver to use ("generate", "chain_of_thought")
                - task_variant: Task variant to run
                - temperature: Model temperature

        Returns:
            EvaluationResult with scores and metrics.
        """
        from ..export import InspectExporter

        fingerprint_path = Path(fingerprint_path)
        start_time = time.time()
        errors = []

        try:
            # Create temporary directory for exported task
            with tempfile.TemporaryDirectory() as temp_dir:
                export_path = Path(temp_dir) / "task"

                # Export fingerprint to Inspect format
                exporter = InspectExporter(verbose=self.verbose)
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
                task_file = export_path / "task.py"

                # Determine task variant
                solver = kwargs.get("solver", "generate")
                if solver == "chain_of_thought":
                    task_target = f"{task_file}@{task_name}_cot"
                else:
                    task_target = str(task_file)

                # Build inspect eval command
                cmd = [
                    "inspect", "eval",
                    task_target,
                    "--model", model,
                ]

                # Add temperature if specified
                if "temperature" in kwargs:
                    cmd.extend(["-T", f"temperature={kwargs['temperature']}"])

                # Run inspect eval
                if self.verbose:
                    print(f"Running: {' '.join(cmd)}")

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=kwargs.get("timeout", 3600),  # 1 hour default
                    cwd=export_path,
                )

                if result.returncode != 0:
                    errors.append(f"Inspect eval failed: {result.stderr}")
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

                # Parse results from Inspect's log
                metrics, overall_score = self._parse_inspect_output(
                    result.stdout, export_path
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

    def _parse_inspect_output(
        self, stdout: str, log_dir: Path
    ) -> tuple[Dict[str, float], float]:
        """
        Parse Inspect AI output to extract metrics.

        Looks for:
        1. Console output with accuracy/scores
        2. Log files in the logs directory
        """
        metrics = {}
        overall_score = 0.0

        # Try to extract from stdout
        lines = stdout.split("\n")
        for line in lines:
            line_lower = line.lower()
            if "accuracy" in line_lower:
                try:
                    # Try to parse "accuracy: 0.85" or similar
                    parts = line.split(":")
                    if len(parts) >= 2:
                        value = float(parts[-1].strip().rstrip("%")) / 100
                        if value > 1:
                            value = value / 100
                        metrics["accuracy"] = value
                        overall_score = max(overall_score, value)
                except (ValueError, IndexError):
                    pass

            if "score" in line_lower:
                try:
                    parts = line.split(":")
                    if len(parts) >= 2:
                        value = float(parts[-1].strip().rstrip("%"))
                        if value > 1:
                            value = value / 100
                        metrics["score"] = value
                        overall_score = max(overall_score, value)
                except (ValueError, IndexError):
                    pass

        # Try to find and parse log files
        logs_dir = log_dir / "logs"
        if logs_dir.exists():
            for log_file in logs_dir.glob("*.json"):
                try:
                    log_data = json.loads(log_file.read_text())
                    if "results" in log_data:
                        results = log_data["results"]
                        if isinstance(results, dict):
                            for key, value in results.items():
                                if isinstance(value, (int, float)):
                                    metrics[key] = float(value)
                                    if "accuracy" in key.lower() or "score" in key.lower():
                                        overall_score = max(overall_score, float(value))
                except (json.JSONDecodeError, KeyError):
                    pass

        return metrics, overall_score
