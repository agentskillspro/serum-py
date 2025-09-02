"""
Reporting module for generating drift reports.
"""
import asyncio
from typing import List, Dict, Any
from ..utils.helpers import cosine_similarity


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
        
        # Identify common mismatch patterns (placeholder)
        mismatch_details = [
            {
                "instruction": m["instruction"],
                "expected": m["expected"],
                "actual": m["actual"]
            }
            for m in matches if not m.get("is_match", False)
        ]
        
        return {
            "mode": "strict",
            "summary": {
                "total_instructions": total,
                "exact_matches": exact_matches,
                "mismatches": mismatched,
                "accuracy": round(accuracy, 4)
            },
            "mismatches": mismatch_details[:10],  # Limit to first 10
            "recommendations": [
                "Review mismatched instructions for clarity",
                "Consider adjusting model temperature",
                "Verify expected outputs are correct"
            ]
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
        
        # Calculate average similarity from embeddings (placeholder)
        avg_similarity = 0.0
        if len(embeddings) > 1:
            similarities = []
            for i in range(min(10, len(embeddings))):  # Sample first 10
                for j in range(i+1, min(10, len(embeddings))):
                    if embeddings[i] and embeddings[j]:
                        sim = cosine_similarity(embeddings[i], embeddings[j])
                        similarities.append(sim)
            if similarities:
                avg_similarity = sum(similarities) / len(similarities)
        
        # Extract judge scores (placeholder)
        avg_judge_score = 0.0
        valid_scores = [r for r in judge_results if r.get("score", "N/A") != "N/A"]
        if valid_scores:
            # In real implementation, would parse numeric scores
            avg_judge_score = 7.5  # Placeholder
        
        return {
            "mode": "fuzzy",
            "summary": {
                "total_evaluations": total,
                "average_semantic_similarity": round(avg_similarity, 4),
                "average_judge_score": avg_judge_score,
                "consistency": "HIGH" if avg_similarity > 0.8 else "MEDIUM" if avg_similarity > 0.6 else "LOW"
            },
            "sample_evaluations": judge_results[:5],  # First 5 evaluations
            "recommendations": [
                f"Semantic consistency is {('HIGH' if avg_similarity > 0.8 else 'MEDIUM' if avg_similarity > 0.6 else 'LOW')}",
                "Consider fine-tuning model for better consistency",
                "Review low-scoring evaluations for improvement opportunities"
            ]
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
        return {
            "comparison": {
                "strict_accuracy": strict_report["summary"]["accuracy"],
                "fuzzy_consistency": fuzzy_report["summary"]["consistency"],
                "semantic_similarity": fuzzy_report["summary"]["average_semantic_similarity"]
            },
            "analysis": "Strict mode focuses on exact matches while fuzzy mode evaluates semantic similarity.",
            "recommendations": [
                "Use strict mode for deterministic validation",
                "Use fuzzy mode for nuanced evaluation of outputs",
                "Combine both approaches for comprehensive assessment"
            ]
        }