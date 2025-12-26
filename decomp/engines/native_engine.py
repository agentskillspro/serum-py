"""
Native evaluation engine using decomp's built-in evaluation system.

This engine uses decomp's core Fingerprinter class for evaluation,
providing both strict (exact match) and fuzzy (semantic similarity)
evaluation modes.
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import BaseEngine, EngineType, EvaluationResult


class NativeEngine(BaseEngine):
    """
    Native decomp evaluation engine.

    Uses the built-in Fingerprinter class for strict and fuzzy evaluation
    modes. Always available as it has no external dependencies beyond
    decomp's core requirements.
    """

    engine_type = EngineType.NATIVE

    def is_available(self) -> bool:
        """Native engine is always available."""
        return True

    def get_requirements(self) -> List[str]:
        """No additional requirements for native engine."""
        return []

    async def run_evaluation(
        self,
        fingerprint_path: Path,
        model: str,
        version: Optional[str] = None,
        mode: str = "both",
        **kwargs,
    ) -> EvaluationResult:
        """
        Run evaluation using the native decomp engine.

        Args:
            fingerprint_path: Path to the fingerprint directory.
            model: Model identifier for evaluation.
            version: Specific version (defaults to latest).
            mode: "strict", "fuzzy", or "both".
            **kwargs: Additional options:
                - api_key: API key for the model provider
                - judge_model: Model for LLM-as-judge evaluation
                - workspace_path: Override workspace path

        Returns:
            EvaluationResult with scores and metrics.
        """
        from ..config.settings import Config
        from ..core.fingerprint import Fingerprinter
        from ..workspace.manager import WorkspaceManager

        fingerprint_path = Path(fingerprint_path)
        start_time = time.time()
        errors = []

        try:
            # Load fingerprint manifest
            manifest = self._load_manifest(fingerprint_path, version)
            fingerprint_id = manifest.get("fingerprint_id", fingerprint_path.name)
            fp_version = version or manifest.get("current_version", "1.0.0")

            # Find dataset path
            dataset_path = self._find_dataset_path(fingerprint_path, fp_version)

            # Create workspace and config
            workspace_path = kwargs.get("workspace_path", str(fingerprint_path))
            api_key = kwargs.get("api_key") or os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")

            config = Config(
                model=model,
                api_key=api_key,
                judge_model=kwargs.get("judge_model"),
            )

            fingerprinter = Fingerprinter(config, workspace_path)

            # Run evaluation
            results = {}

            if mode in ["strict", "both"]:
                try:
                    results["strict"] = await fingerprinter.strict_mode(
                        dataset_path.stem if dataset_path else "dataset"
                    )
                except Exception as e:
                    errors.append(f"Strict mode error: {e}")

            if mode in ["fuzzy", "both"]:
                try:
                    results["fuzzy"] = await fingerprinter.fuzzy_mode(
                        dataset_path.stem if dataset_path else "dataset"
                    )
                except Exception as e:
                    errors.append(f"Fuzzy mode error: {e}")

            # Extract metrics
            accuracy = None
            semantic_similarity = None
            metrics = {}
            error_patterns = {}

            if "strict" in results:
                strict_summary = results["strict"].get("drift_report", {}).get("summary", {})
                accuracy = strict_summary.get("accuracy", 0.0)
                metrics["strict_accuracy"] = accuracy

                patterns = results["strict"].get("drift_report", {}).get("error_patterns", {})
                for pattern_name, pattern_data in patterns.items():
                    if isinstance(pattern_data, dict):
                        error_patterns[pattern_name] = pattern_data.get("count", 0)

            if "fuzzy" in results:
                fuzzy_report = results["fuzzy"].get("drift_report", {})
                semantic_similarity = fuzzy_report.get("average_similarity", 0.0)
                metrics["semantic_similarity"] = semantic_similarity

            # Calculate overall score
            if accuracy is not None and semantic_similarity is not None:
                overall_score = (accuracy + semantic_similarity) / 2
            elif accuracy is not None:
                overall_score = accuracy
            elif semantic_similarity is not None:
                overall_score = semantic_similarity
            else:
                overall_score = 0.0

            return EvaluationResult(
                success=len(errors) == 0,
                engine=self.engine_type,
                model=model,
                fingerprint_id=fingerprint_id,
                fingerprint_version=fp_version,
                overall_score=overall_score,
                accuracy=accuracy,
                semantic_similarity=semantic_similarity,
                metrics=metrics,
                error_patterns=error_patterns,
                execution_time_seconds=time.time() - start_time,
                raw_output=results,
                errors=errors,
            )

        except Exception as e:
            return EvaluationResult(
                success=False,
                engine=self.engine_type,
                model=model,
                fingerprint_id=fingerprint_path.name,
                fingerprint_version=version or "unknown",
                overall_score=0.0,
                execution_time_seconds=time.time() - start_time,
                errors=[str(e)],
            )

    def _load_manifest(
        self, fingerprint_path: Path, version: Optional[str]
    ) -> Dict[str, Any]:
        """Load fingerprint manifest."""
        # Try fingerprint_manifest.json first
        manifest_path = fingerprint_path / "fingerprint_manifest.json"
        if manifest_path.exists():
            return json.loads(manifest_path.read_text())

        # Try version-specific manifest
        if version:
            version_manifest = fingerprint_path / version / "manifest.json"
            if version_manifest.exists():
                return json.loads(version_manifest.read_text())

        # Try any manifest.json
        for p in fingerprint_path.rglob("manifest.json"):
            return json.loads(p.read_text())

        return {}

    def _find_dataset_path(
        self, fingerprint_path: Path, version: str
    ) -> Optional[Path]:
        """Find the dataset file path."""
        # Try version directory
        version_path = fingerprint_path / "datasets" / version
        if version_path.exists():
            for f in version_path.rglob("*.json"):
                if "instruction" in f.name.lower() or "dataset" in f.name.lower():
                    return f

        # Try direct version path
        direct_version = fingerprint_path / version
        if direct_version.exists():
            for f in direct_version.glob("*.jsonl"):
                return f
            for f in direct_version.glob("*.json"):
                return f

        # Search anywhere
        for f in fingerprint_path.rglob("*.jsonl"):
            return f
        for f in fingerprint_path.rglob("instructions.json"):
            return f

        return None
