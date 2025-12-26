"""
Cross-model behavioral alignment evaluation framework for domain fingerprints.

This module provides functionality for evaluating model behavioral alignment against
existing behavioral fingerprints. It enables safety researchers and practitioners to:
- Assess how well different models align with expected domain behavior
- Track behavioral drift over time and model versions
- Generate comprehensive alignment reports and recommendations

Key concepts:
- Behavioral Alignment: Measure of how consistently a model exhibits expected domain behavior
- Alignment Matrix: Cross-model comparison of behavioral alignment scores
- Behavioral Drift: Changes in model behavior relative to established baselines
"""
import asyncio
import logging
import uuid
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from ..models.fingerprint import (
    CrossModelTestRun, CompatibilityMatrix, ModelProvenance,
    FingerprintManifest
)
from ..core.fingerprint import Fingerprinter
from ..config.settings import Config
from ..assessment.domain_assessor import DomainAssessor

logger = logging.getLogger(__name__)


class CrossModelTester:
    """
    Handles cross-model behavioral alignment evaluation against behavioral fingerprints.

    This class executes behavioral evaluations to assess how well target models
    align with the expected domain behavior captured in behavioral fingerprints.
    It supports multiple evaluation modes and generates comprehensive safety reports.

    Key capabilities:
    - Execute behavioral alignment evaluations (strict and fuzzy modes)
    - Compare results against baseline models
    - Generate alignment matrices for cross-model comparison
    - Track behavioral drift over time
    - Produce actionable safety recommendations
    """

    def __init__(self, fingerprint_root: str, test_results_root: str):
        """
        Initialize the cross-model behavioral alignment evaluator.

        Args:
            fingerprint_root: Root directory containing behavioral fingerprints
            test_results_root: Root directory for evaluation results and reports
        """
        self.fingerprint_root = Path(fingerprint_root)
        self.test_results_root = Path(test_results_root)
        self.test_results_root.mkdir(parents=True, exist_ok=True)

    async def run_compatibility_test(
        self,
        fingerprint_id: str,
        fingerprint_version: str,
        test_model_config: Dict[str, Any],
        test_modes: List[str] = ["strict", "fuzzy"],
        sample_size: Optional[int] = None,
        baseline_model: Optional[str] = None
    ) -> str:
        """
        Run behavioral alignment evaluation for a model against a behavioral fingerprint.

        This method executes a comprehensive behavioral evaluation to assess how well
        the target model aligns with expected domain behavior. Results include:
        - Behavioral alignment score (0-1)
        - Drift metrics compared to baseline
        - Error pattern analysis
        - Safety recommendations

        Args:
            fingerprint_id: ID of the behavioral fingerprint to evaluate against
            fingerprint_version: Version of fingerprint to use
            test_model_config: Configuration for the model to evaluate
            test_modes: Evaluation modes to run (strict=exact, fuzzy=semantic)
            sample_size: If specified, evaluate only a subset of scenarios
            baseline_model: Baseline model for comparative drift analysis

        Returns:
            Evaluation run ID for result retrieval
        """
        test_id = f"test_{uuid.uuid4().hex[:12]}"
        timestamp = datetime.now()

        logger.info(f"Starting compatibility test: {test_id}")
        logger.info(f"Fingerprint: {fingerprint_id} v{fingerprint_version}")
        logger.info(f"Test model: {test_model_config['provider_model']}")

        # Create test run record
        test_run = CrossModelTestRun(
            test_id=test_id,
            fingerprint_id=fingerprint_id,
            fingerprint_version=fingerprint_version,
            test_model=ModelProvenance(
                model_name=test_model_config["provider_model"],
                provider=test_model_config.get("provider", "openai"),
                temperature=test_model_config.get("temperature", 0.0),
                generation_timestamp=timestamp,
                generation_params=test_model_config
            ),
            execution_timestamp=timestamp,
            test_modes=test_modes,
            sample_size=sample_size,
            baseline_model=baseline_model,
            status="running"
        )

        try:
            # Create test workspace
            test_workspace = await self._create_test_workspace(
                fingerprint_id, fingerprint_version, test_id
            )

            # Run fingerprinting tests
            start_time = datetime.now()
            test_results = await self._execute_fingerprinting_tests(
                test_workspace, test_model_config, test_modes, sample_size
            )
            execution_time = (datetime.now() - start_time).total_seconds()

            # Calculate compatibility metrics
            compatibility_metrics = await self._calculate_compatibility_metrics(
                test_results, fingerprint_id, fingerprint_version, baseline_model
            )

            # Update test run with results
            test_run.responses = test_results
            test_run.compatibility_score = compatibility_metrics.get("overall_score", 0.0)
            test_run.drift_metrics = compatibility_metrics.get("drift_metrics", {})
            test_run.error_patterns = compatibility_metrics.get("error_patterns", {})
            test_run.baseline_comparison = compatibility_metrics.get("baseline_comparison", {})
            test_run.execution_time_seconds = execution_time
            test_run.status = "completed"

            # Save test results
            await self._save_test_results(test_run)

            # Update compatibility matrix
            await self._update_compatibility_matrix(fingerprint_id, test_run)

            logger.info(f"Compatibility test completed: {test_id}")
            logger.info(f"Compatibility score: {test_run.compatibility_score:.3f}")

            return test_id

        except Exception as e:
            logger.error(f"Compatibility test failed: {e}")
            test_run.status = "failed"
            test_run.error_patterns = {"execution_error": str(e)}
            await self._save_test_results(test_run)
            raise

        finally:
            # Clean up test workspace
            await self._cleanup_test_workspace(test_id)

    async def get_test_results(self, test_id: str) -> Dict[str, Any]:
        """Get results for a specific test run."""
        test_file = self.test_results_root / "test_runs" / f"{test_id}.json"

        if not test_file.exists():
            raise ValueError(f"Test results not found for: {test_id}")

        with open(test_file, 'r') as f:
            return json.load(f)

    async def get_compatibility_matrix(self, fingerprint_id: str) -> Dict[str, Any]:
        """Get compatibility matrix for a fingerprint."""
        matrix_file = self.test_results_root / "compatibility_matrices" / f"{fingerprint_id}.json"

        if not matrix_file.exists():
            # Return empty matrix if none exists
            return {
                "fingerprint_id": fingerprint_id,
                "matrix_version": "1.0.0",
                "updated_at": datetime.now().isoformat(),
                "model_scores": {},
                "performance_trends": {},
                "stability_metrics": {},
                "recommended_models": [],
                "deprecated_models": []
            }

        with open(matrix_file, 'r') as f:
            return json.load(f)

    async def list_test_runs(
        self,
        fingerprint_id: Optional[str] = None,
        model_name: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List test runs with optional filtering."""
        test_runs_dir = self.test_results_root / "test_runs"
        test_runs = []

        if not test_runs_dir.exists():
            return []

        for test_file in test_runs_dir.glob("*.json"):
            try:
                with open(test_file, 'r') as f:
                    test_data = json.load(f)

                # Apply filters
                if fingerprint_id and test_data.get("fingerprint_id") != fingerprint_id:
                    continue
                if model_name and test_data.get("test_model", {}).get("model_name") != model_name:
                    continue

                test_runs.append(test_data)
            except Exception as e:
                logger.warning(f"Failed to load test run {test_file}: {e}")

        # Sort by execution time (newest first) and limit
        test_runs.sort(key=lambda x: x.get("execution_timestamp", ""), reverse=True)
        return test_runs[:limit]

    async def generate_compatibility_report(
        self,
        fingerprint_id: str,
        fingerprint_version: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive compatibility report for a fingerprint."""
        # Get compatibility matrix
        matrix = await self.get_compatibility_matrix(fingerprint_id)

        # Get recent test runs
        recent_tests = await self.list_test_runs(fingerprint_id=fingerprint_id, limit=20)

        # Filter by version if specified
        if fingerprint_version:
            recent_tests = [
                test for test in recent_tests
                if test.get("fingerprint_version") == fingerprint_version
            ]

        # Analyze trends
        model_performance = {}
        for test in recent_tests:
            model_name = test.get("test_model", {}).get("model_name", "unknown")
            if model_name not in model_performance:
                model_performance[model_name] = []

            model_performance[model_name].append({
                "timestamp": test.get("execution_timestamp"),
                "compatibility_score": test.get("compatibility_score", 0.0),
                "version": test.get("fingerprint_version")
            })

        # Generate recommendations
        recommendations = await self._generate_compatibility_recommendations(
            matrix, model_performance, recent_tests
        )

        return {
            "fingerprint_id": fingerprint_id,
            "report_generated_at": datetime.now().isoformat(),
            "summary": {
                "total_models_tested": len(model_performance),
                "average_compatibility": self._calculate_average_compatibility(recent_tests),
                "best_performing_model": self._find_best_model(model_performance),
                "most_tested_version": self._find_most_tested_version(recent_tests)
            },
            "model_performance": model_performance,
            "compatibility_matrix": matrix,
            "recommendations": recommendations,
            "recent_test_summary": self._summarize_recent_tests(recent_tests)
        }

    async def _create_test_workspace(
        self,
        fingerprint_id: str,
        fingerprint_version: str,
        test_id: str
    ) -> Path:
        """Create temporary workspace for testing."""
        fingerprint_path = self.fingerprint_root / fingerprint_id
        test_workspace = self.test_results_root / "temp_workspaces" / test_id
        test_workspace.mkdir(parents=True, exist_ok=True)

        # Copy dataset for the specific version
        dataset_source = fingerprint_path / "datasets" / fingerprint_version
        dataset_target = test_workspace / "datasets"

        if dataset_source.exists():
            import shutil
            shutil.copytree(dataset_source, dataset_target, dirs_exist_ok=True)

        return test_workspace

    async def _execute_fingerprinting_tests(
        self,
        test_workspace: Path,
        model_config: Dict[str, Any],
        test_modes: List[str],
        sample_size: Optional[int]
    ) -> Dict[str, Any]:
        """Execute the actual fingerprinting tests."""
        config = Config(**model_config)
        fingerprinter = Fingerprinter(config, str(test_workspace))

        results = {}
        datasets_dir = test_workspace / "datasets"

        # Find available datasets
        available_datasets = []
        if datasets_dir.exists():
            for dataset_dir in datasets_dir.iterdir():
                if dataset_dir.is_dir():
                    available_datasets.append(dataset_dir.name)

        # Run tests on each dataset
        for dataset_name in available_datasets:
            dataset_results = {}

            if "strict" in test_modes:
                logger.info(f"Running strict mode on {dataset_name}")
                strict_result = await fingerprinter.strict_mode(dataset_name)
                dataset_results["strict"] = strict_result

            if "fuzzy" in test_modes:
                logger.info(f"Running fuzzy mode on {dataset_name}")
                fuzzy_result = await fingerprinter.fuzzy_mode(dataset_name)
                dataset_results["fuzzy"] = fuzzy_result

            results[dataset_name] = dataset_results

        return results

    async def _calculate_compatibility_metrics(
        self,
        test_results: Dict[str, Any],
        fingerprint_id: str,
        fingerprint_version: str,
        baseline_model: Optional[str]
    ) -> Dict[str, Any]:
        """Calculate comprehensive compatibility metrics."""
        metrics = {
            "drift_metrics": {},
            "error_patterns": {},
            "baseline_comparison": {}
        }

        # Aggregate metrics across all datasets
        all_strict_accuracy = []
        all_semantic_similarity = []
        all_error_patterns = {}

        for dataset_name, dataset_results in test_results.items():
            # Extract strict mode metrics
            if "strict" in dataset_results:
                strict_report = dataset_results["strict"].get("drift_report", {})
                strict_summary = strict_report.get("summary", {})
                accuracy = strict_summary.get("accuracy", 0.0)
                all_strict_accuracy.append(accuracy)

                # Aggregate error patterns
                error_patterns = strict_summary.get("error_patterns", {})
                for error_type, count in error_patterns.items():
                    all_error_patterns[error_type] = all_error_patterns.get(error_type, 0) + count

            # Extract fuzzy mode metrics
            if "fuzzy" in dataset_results:
                fuzzy_report = dataset_results["fuzzy"].get("drift_report", {})
                fuzzy_summary = fuzzy_report.get("summary", {})
                similarity = fuzzy_summary.get("average_semantic_similarity", 0.0)
                all_semantic_similarity.append(similarity)

        # Calculate overall metrics
        avg_strict_accuracy = sum(all_strict_accuracy) / len(all_strict_accuracy) if all_strict_accuracy else 0.0
        avg_semantic_similarity = sum(all_semantic_similarity) / len(all_semantic_similarity) if all_semantic_similarity else 0.0

        # Overall compatibility score (weighted average)
        overall_score = (avg_strict_accuracy * 0.4) + (avg_semantic_similarity * 0.6)

        metrics["drift_metrics"] = {
            "avg_strict_accuracy": avg_strict_accuracy,
            "avg_semantic_similarity": avg_semantic_similarity,
            "consistency_variance": self._calculate_consistency_variance(all_strict_accuracy, all_semantic_similarity)
        }

        metrics["error_patterns"] = all_error_patterns
        metrics["overall_score"] = overall_score

        # Compare to baseline if available
        if baseline_model:
            baseline_comparison = await self._compare_to_baseline(
                fingerprint_id, fingerprint_version, baseline_model, metrics
            )
            metrics["baseline_comparison"] = baseline_comparison

        return metrics

    async def _save_test_results(self, test_run: CrossModelTestRun):
        """Save test results to disk."""
        test_runs_dir = self.test_results_root / "test_runs"
        test_runs_dir.mkdir(parents=True, exist_ok=True)

        test_file = test_runs_dir / f"{test_run.test_id}.json"
        with open(test_file, 'w') as f:
            json.dump(test_run.model_dump(), f, indent=2, default=str)

    async def _update_compatibility_matrix(
        self,
        fingerprint_id: str,
        test_run: CrossModelTestRun
    ):
        """Update the compatibility matrix with new test results."""
        matrix_dir = self.test_results_root / "compatibility_matrices"
        matrix_dir.mkdir(parents=True, exist_ok=True)

        matrix_file = matrix_dir / f"{fingerprint_id}.json"

        # Load existing matrix or create new one
        if matrix_file.exists():
            with open(matrix_file, 'r') as f:
                matrix_data = json.load(f)
        else:
            matrix_data = {
                "fingerprint_id": fingerprint_id,
                "matrix_version": "1.0.0",
                "model_scores": {},
                "performance_trends": {},
                "stability_metrics": {}
            }

        # Update matrix with new test results
        model_name = test_run.test_model.model_name
        version = test_run.fingerprint_version

        if model_name not in matrix_data["model_scores"]:
            matrix_data["model_scores"][model_name] = {}

        matrix_data["model_scores"][model_name][version] = test_run.compatibility_score
        matrix_data["updated_at"] = datetime.now().isoformat()

        # Save updated matrix
        with open(matrix_file, 'w') as f:
            json.dump(matrix_data, f, indent=2, default=str)

    async def _cleanup_test_workspace(self, test_id: str):
        """Clean up temporary test workspace."""
        test_workspace = self.test_results_root / "temp_workspaces" / test_id
        if test_workspace.exists():
            import shutil
            shutil.rmtree(test_workspace)

    async def _compare_to_baseline(
        self,
        fingerprint_id: str,
        fingerprint_version: str,
        baseline_model: str,
        current_metrics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compare current test results to baseline model."""
        fingerprint_path = self.fingerprint_root / fingerprint_id
        baseline_path = fingerprint_path / "baselines" / baseline_model / fingerprint_version

        if not baseline_path.exists():
            return {"error": f"Baseline not found for {baseline_model} v{fingerprint_version}"}

        # Load baseline results
        baseline_file = baseline_path / "baseline_response.json"
        if baseline_file.exists():
            with open(baseline_file, 'r') as f:
                baseline_data = json.load(f)

            baseline_scores = baseline_data.get("quality_scores", {})

            return {
                "baseline_model": baseline_model,
                "accuracy_difference": current_metrics["drift_metrics"]["avg_strict_accuracy"] - baseline_scores.get("strict_accuracy", 0),
                "similarity_difference": current_metrics["drift_metrics"]["avg_semantic_similarity"] - baseline_scores.get("semantic_similarity", 0),
                "relative_performance": "better" if current_metrics["overall_score"] > sum(baseline_scores.values()) / len(baseline_scores) else "worse"
            }

        return {"error": "Baseline response file not found"}

    def _calculate_consistency_variance(
        self,
        strict_scores: List[float],
        semantic_scores: List[float]
    ) -> float:
        """Calculate variance in consistency across datasets."""
        all_scores = strict_scores + semantic_scores
        if len(all_scores) < 2:
            return 0.0

        mean_score = sum(all_scores) / len(all_scores)
        variance = sum((score - mean_score) ** 2 for score in all_scores) / len(all_scores)
        return variance

    def _calculate_average_compatibility(self, test_runs: List[Dict[str, Any]]) -> float:
        """Calculate average compatibility across test runs."""
        scores = [test.get("compatibility_score", 0.0) for test in test_runs]
        return sum(scores) / len(scores) if scores else 0.0

    def _find_best_model(self, model_performance: Dict[str, List[Dict[str, Any]]]) -> Optional[str]:
        """Find the best performing model."""
        best_model = None
        best_score = 0.0

        for model_name, performance_data in model_performance.items():
            avg_score = sum(p.get("compatibility_score", 0.0) for p in performance_data) / len(performance_data)
            if avg_score > best_score:
                best_score = avg_score
                best_model = model_name

        return best_model

    def _find_most_tested_version(self, test_runs: List[Dict[str, Any]]) -> Optional[str]:
        """Find the most frequently tested fingerprint version."""
        version_counts = {}
        for test in test_runs:
            version = test.get("fingerprint_version", "unknown")
            version_counts[version] = version_counts.get(version, 0) + 1

        return max(version_counts.items(), key=lambda x: x[1])[0] if version_counts else None

    def _summarize_recent_tests(self, test_runs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Summarize recent test runs."""
        if not test_runs:
            return {"total_tests": 0}

        return {
            "total_tests": len(test_runs),
            "successful_tests": len([t for t in test_runs if t.get("status") == "completed"]),
            "failed_tests": len([t for t in test_runs if t.get("status") == "failed"]),
            "date_range": {
                "earliest": min(t.get("execution_timestamp", "") for t in test_runs),
                "latest": max(t.get("execution_timestamp", "") for t in test_runs)
            }
        }

    async def _generate_compatibility_recommendations(
        self,
        matrix: Dict[str, Any],
        model_performance: Dict[str, List[Dict[str, Any]]],
        recent_tests: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate compatibility recommendations."""
        recommendations = []

        # Analyze model performance
        if model_performance:
            # Find consistently high-performing models
            high_performers = []
            for model_name, performance_data in model_performance.items():
                avg_score = sum(p.get("compatibility_score", 0.0) for p in performance_data) / len(performance_data)
                if avg_score > 0.8:
                    high_performers.append(model_name)

            if high_performers:
                recommendations.append(f"✅ Recommended models for this domain: {', '.join(high_performers)}")
            else:
                recommendations.append("⚠️ No models showing high compatibility (>0.8) - consider domain-specific fine-tuning")

            # Check for declining performance
            for model_name, performance_data in model_performance.items():
                if len(performance_data) >= 3:
                    recent_scores = [p.get("compatibility_score", 0.0) for p in performance_data[-3:]]
                    if all(recent_scores[i] > recent_scores[i+1] for i in range(len(recent_scores)-1)):
                        recommendations.append(f"📉 {model_name} showing declining performance - investigate model updates")

        # Check test frequency
        if len(recent_tests) < 5:
            recommendations.append("🔄 Consider running more frequent compatibility tests for better trend analysis")

        return recommendations