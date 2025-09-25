"""
Reporting module for generating drift reports.
"""
import asyncio
from typing import List, Dict, Any
from ..utils.helpers import (
    cosine_similarity,
    calculate_semantic_consistency,
    extract_numeric_score,
    identify_domain_keywords
)


class ReportGenerator:
    """Generator for creating detailed drift reports."""

    @staticmethod
    async def generate_strict_report(matches: List[Dict]) -> Dict[str, Any]:
        """
        Generate a detailed report for strict mode results.

        Args:
            matches: List of match results

        Returns:
            Dictionary with detailed report
        """
        total = len(matches)
        exact_matches = sum(1 for m in matches if m.get("is_match", False))
        mismatched = total - exact_matches

        # Calculate accuracy
        accuracy = exact_matches / total if total > 0 else 0

        # Identify common mismatch patterns
        mismatch_details = [
            {
                "instruction": m["instruction"],
                "expected": m["expected"],
                "actual": m["actual"],
                "error_type": ReportGenerator._classify_error_type(m)
            }
            for m in matches if not m.get("is_match", False)
        ]

        # Analyze error patterns
        error_types = {}
        for mismatch in mismatch_details:
            error_type = mismatch["error_type"]
            error_types[error_type] = error_types.get(error_type, 0) + 1

        # Generate domain-specific recommendations
        recommendations = ReportGenerator._generate_strict_recommendations(
            accuracy, error_types, mismatch_details
        )

        return {
            "mode": "strict",
            "summary": {
                "total_instructions": total,
                "exact_matches": exact_matches,
                "mismatches": mismatched,
                "accuracy": round(accuracy, 4),
                "error_patterns": error_types
            },
            "mismatches": mismatch_details[:10],  # Limit to first 10
            "recommendations": recommendations
        }

    @staticmethod
    async def generate_fuzzy_report(judge_results: List[Dict], embeddings: List[List[float]]) -> Dict[str, Any]:
        """
        Generate a detailed report for fuzzy mode results.

        Args:
            judge_results: List of LLM judge evaluations
            embeddings: List of embedding vectors

        Returns:
            Dictionary with detailed report
        """
        total = len(judge_results)

        # Calculate semantic consistency using proper implementation
        avg_similarity = calculate_semantic_consistency(embeddings)

        # Extract and analyze judge scores
        judge_scores = []
        for result in judge_results:
            if "explanation" in result:
                score = extract_numeric_score(result["explanation"])
                if score is not None:
                    judge_scores.append(score)

        avg_judge_score = sum(judge_scores) / len(judge_scores) if judge_scores else 0.0

        # Determine consistency level with more nuanced thresholds
        if avg_similarity > 0.85:
            consistency = "VERY_HIGH"
        elif avg_similarity > 0.75:
            consistency = "HIGH"
        elif avg_similarity > 0.65:
            consistency = "MEDIUM"
        elif avg_similarity > 0.5:
            consistency = "LOW"
        else:
            consistency = "VERY_LOW"

        # Analyze semantic drift patterns
        drift_analysis = ReportGenerator._analyze_semantic_drift(
            embeddings, judge_results, avg_similarity
        )

        # Generate domain-specific recommendations
        recommendations = ReportGenerator._generate_fuzzy_recommendations(
            avg_similarity, avg_judge_score, consistency, drift_analysis
        )

        return {
            "mode": "fuzzy",
            "summary": {
                "total_evaluations": total,
                "average_semantic_similarity": round(avg_similarity, 4),
                "average_judge_score": round(avg_judge_score, 2),
                "consistency": consistency,
                "valid_judge_scores": len(judge_scores),
                "drift_indicators": drift_analysis
            },
            "sample_evaluations": judge_results[:5],  # First 5 evaluations
            "recommendations": recommendations
        }

    @staticmethod
    async def generate_comparison_report(strict_report: Dict, fuzzy_report: Dict) -> Dict[str, Any]:
        """
        Generate a comparative report between strict and fuzzy modes.

        Args:
            strict_report: Report from strict mode
            fuzzy_report: Report from fuzzy mode

        Returns:
            Dictionary with comparative analysis
        """
        strict_accuracy = strict_report["summary"]["accuracy"]
        fuzzy_consistency = fuzzy_report["summary"]["consistency"]
        semantic_similarity = fuzzy_report["summary"]["average_semantic_similarity"]

        # Determine overall drift level
        drift_level = ReportGenerator._calculate_overall_drift(
            strict_accuracy, semantic_similarity
        )

        # Generate comparative insights
        insights = ReportGenerator._generate_comparative_insights(
            strict_report, fuzzy_report
        )

        return {
            "comparison": {
                "strict_accuracy": strict_accuracy,
                "fuzzy_consistency": fuzzy_consistency,
                "semantic_similarity": semantic_similarity,
                "overall_drift_level": drift_level
            },
            "analysis": insights["analysis"],
            "key_findings": insights["findings"],
            "recommendations": insights["recommendations"]
        }

    @staticmethod
    def _classify_error_type(match: Dict) -> str:
        """Classify the type of error in a mismatch."""
        expected = match.get("expected", "").lower()
        actual = match.get("actual", "").lower()

        if len(actual) < len(expected) * 0.5:
            return "truncation"
        elif len(actual) > len(expected) * 2:
            return "expansion"
        elif not actual or actual == "error" or "error" in actual:
            return "generation_failure"
        else:
            return "content_drift"

    @staticmethod
    def _analyze_semantic_drift(embeddings: List[List[float]], judge_results: List[Dict], avg_similarity: float) -> Dict[str, Any]:
        """Analyze patterns in semantic drift."""
        if len(embeddings) < 2:
            return {"pattern": "insufficient_data"}

        # Calculate variance in similarity scores
        similarities = []
        valid_embeddings = [emb for emb in embeddings if emb and len(emb) > 0]

        for i in range(len(valid_embeddings)):
            for j in range(i + 1, len(valid_embeddings)):
                sim = cosine_similarity(valid_embeddings[i], valid_embeddings[j])
                similarities.append(sim)

        if not similarities:
            return {"pattern": "no_valid_comparisons"}

        variance = sum((s - avg_similarity) ** 2 for s in similarities) / len(similarities)

        return {
            "pattern": "high_variance" if variance > 0.1 else "consistent",
            "variance": round(variance, 4),
            "similarity_range": {
                "min": round(min(similarities), 4),
                "max": round(max(similarities), 4)
            }
        }

    @staticmethod
    def _generate_strict_recommendations(accuracy: float, error_types: Dict, mismatches: List[Dict]) -> List[str]:
        """Generate domain-specific recommendations for strict mode."""
        recommendations = []

        if accuracy < 0.5:
            recommendations.append("⚠️  Critical: Accuracy below 50% - significant model drift detected")
            recommendations.append("🔍 Investigate training data alignment with evaluation criteria")
        elif accuracy < 0.8:
            recommendations.append("📊 Accuracy below 80% - moderate drift detected")

        # Error type specific recommendations
        if error_types.get("generation_failure", 0) > 0:
            recommendations.append("🚨 Generation failures detected - check API connectivity and model availability")

        if error_types.get("truncation", 0) > error_types.get("expansion", 0):
            recommendations.append("✂️  High truncation errors - model may be over-compressing responses")
        elif error_types.get("expansion", 0) > 0:
            recommendations.append("📈 Expansion errors detected - model may be over-elaborating")

        if error_types.get("content_drift", 0) > 0:
            recommendations.append("🔄 Content drift detected - review instruction clarity and expected outputs")

        return recommendations

    @staticmethod
    def _generate_fuzzy_recommendations(avg_similarity: float, avg_judge_score: float, consistency: str, drift_analysis: Dict) -> List[str]:
        """Generate recommendations for fuzzy mode analysis."""
        recommendations = []

        # Similarity-based recommendations
        if avg_similarity < 0.5:
            recommendations.append("🚨 Very low semantic similarity - major drift detected")
            recommendations.append("📋 Consider retraining or fine-tuning the model")
        elif avg_similarity < 0.65:
            recommendations.append("📊 Below-average semantic similarity - monitor for continued drift")

        # Judge score recommendations
        if avg_judge_score < 6.0:
            recommendations.append("⚖️ Low judge scores indicate quality issues")
        elif avg_judge_score > 8.5:
            recommendations.append("✅ High judge scores indicate good response quality")

        # Pattern-based recommendations
        if drift_analysis.get("pattern") == "high_variance":
            recommendations.append("📈 High variance in responses - model behavior is inconsistent")
            recommendations.append("🎯 Consider using more deterministic settings (temperature=0)")

        # Consistency recommendations
        if consistency in ["VERY_LOW", "LOW"]:
            recommendations.append("🔄 Low consistency detected - investigate model stability")

        return recommendations

    @staticmethod
    def _calculate_overall_drift(strict_accuracy: float, semantic_similarity: float) -> str:
        """Calculate overall drift level from both modes."""
        if strict_accuracy > 0.9 and semantic_similarity > 0.8:
            return "MINIMAL"
        elif strict_accuracy > 0.7 and semantic_similarity > 0.65:
            return "LOW"
        elif strict_accuracy > 0.5 and semantic_similarity > 0.5:
            return "MODERATE"
        elif strict_accuracy > 0.3 or semantic_similarity > 0.4:
            return "HIGH"
        else:
            return "SEVERE"

    @staticmethod
    def _generate_comparative_insights(strict_report: Dict, fuzzy_report: Dict) -> Dict[str, Any]:
        """Generate insights comparing strict and fuzzy modes."""
        strict_acc = strict_report["summary"]["accuracy"]
        fuzzy_sim = fuzzy_report["summary"]["average_semantic_similarity"]

        # Determine relationship between strict and fuzzy results
        if strict_acc > 0.8 and fuzzy_sim > 0.8:
            relationship = "aligned_high_quality"
            analysis = "Both strict and fuzzy evaluations show high quality - model is performing consistently."
        elif strict_acc < 0.5 and fuzzy_sim < 0.5:
            relationship = "aligned_poor_quality"
            analysis = "Both evaluations show poor performance - significant model issues detected."
        elif strict_acc > fuzzy_sim + 0.2:
            relationship = "strict_better"
            analysis = "Exact matches outperform semantic similarity - model may be over-fitting to specific formats."
        elif fuzzy_sim > strict_acc + 0.2:
            relationship = "fuzzy_better"
            analysis = "Semantic similarity higher than exact matches - model produces correct meaning but different format."
        else:
            relationship = "balanced"
            analysis = "Balanced performance between exact and semantic matching."

        findings = [
            f"Primary relationship: {relationship}",
            f"Strict accuracy: {strict_acc:.2%}",
            f"Semantic similarity: {fuzzy_sim:.3f}",
        ]

        recommendations = [
            "Use strict mode for format-critical applications",
            "Use fuzzy mode for content-critical applications",
            "Monitor both metrics for comprehensive drift detection"
        ]

        return {
            "analysis": analysis,
            "findings": findings,
            "recommendations": recommendations
        }