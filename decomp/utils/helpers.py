"""
Utility functions for the Decomp fingerprinting service.
"""
import asyncio
import re
import math
from typing import List, Any, Dict, Optional
import numpy as np


async def batch_process(items: List[Any], process_func, batch_size: int = 10) -> List[Any]:
    """
    Process items in batches asynchronously.

    Args:
        items: List of items to process
        process_func: Function to process each item
        batch_size: Number of items to process concurrently

    Returns:
        List of processed results
    """
    results = []
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        batch_results = await asyncio.gather(
            *[process_func(item) for item in batch],
            return_exceptions=True
        )
        results.extend(batch_results)
    return results


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """
    Calculate cosine similarity between two vectors.

    Args:
        a: First vector
        b: Second vector

    Returns:
        Cosine similarity score between -1 and 1
    """
    if not a or not b:
        return 0.0

    if len(a) != len(b):
        return 0.0

    try:
        # Convert to numpy arrays for efficient computation
        vec_a = np.array(a)
        vec_b = np.array(b)

        # Calculate dot product
        dot_product = np.dot(vec_a, vec_b)

        # Calculate norms
        norm_a = np.linalg.norm(vec_a)
        norm_b = np.linalg.norm(vec_b)

        # Avoid division by zero
        if norm_a == 0 or norm_b == 0:
            return 0.0

        # Calculate cosine similarity
        similarity = dot_product / (norm_a * norm_b)

        # Clamp to [-1, 1] to handle floating point precision issues
        return float(np.clip(similarity, -1.0, 1.0))

    except Exception:
        return 0.0


def format_report(results: dict) -> str:
    """
    Format drift report for output.

    Args:
        results: Dictionary with results data

    Returns:
        Formatted report string
    """
    if not results:
        return "No results to format"

    mode = results.get("mode", "unknown")
    summary = results.get("summary", {})

    report_lines = []
    report_lines.append(f"🔍 {mode.upper()} MODE ANALYSIS")
    report_lines.append("=" * 50)

    if mode == "strict":
        total = summary.get("total_instructions", 0)
        matches = summary.get("exact_matches", 0)
        accuracy = summary.get("accuracy", 0)

        report_lines.append(f"📊 Instructions Tested: {total}")
        report_lines.append(f"✅ Exact Matches: {matches}")
        report_lines.append(f"❌ Mismatches: {total - matches}")
        report_lines.append(f"🎯 Accuracy: {accuracy:.2%}")

        # Add mismatch details if available
        mismatches = results.get("mismatches", [])
        if mismatches:
            report_lines.append("\n🚨 SAMPLE MISMATCHES:")
            for i, mismatch in enumerate(mismatches[:3], 1):
                report_lines.append(f"\n{i}. Instruction: {mismatch.get('instruction', 'N/A')[:100]}...")
                report_lines.append(f"   Expected: {mismatch.get('expected', 'N/A')[:100]}...")
                report_lines.append(f"   Actual: {mismatch.get('actual', 'N/A')[:100]}...")

    elif mode == "fuzzy":
        total = summary.get("total_evaluations", 0)
        avg_sim = summary.get("average_semantic_similarity", 0)
        consistency = summary.get("consistency", "UNKNOWN")

        report_lines.append(f"📊 Evaluations: {total}")
        report_lines.append(f"🧠 Avg Semantic Similarity: {avg_sim:.3f}")
        report_lines.append(f"📈 Consistency Level: {consistency}")

    # Add recommendations
    recommendations = results.get("recommendations", [])
    if recommendations:
        report_lines.append(f"\n💡 RECOMMENDATIONS:")
        for i, rec in enumerate(recommendations, 1):
            report_lines.append(f"{i}. {rec}")

    return "\n".join(report_lines)


def extract_numeric_score(text: str) -> Optional[float]:
    """
    Extract numeric score from LLM judge text.

    Args:
        text: Text containing a numeric score

    Returns:
        Extracted score as float, or None if not found
    """
    if not text:
        return None

    # Look for patterns like "8/10", "Score: 7.5", "Rating: 9", etc.
    patterns = [
        r'(?:score|rating|grade):\s*(\d+(?:\.\d+)?)\s*(?:/\s*10)?',
        r'(\d+(?:\.\d+)?)\s*/\s*10',
        r'(?:^|\s)(\d+(?:\.\d+)?)(?:\s|$)',
        r'(?:out of 10|\/10).*?(\d+(?:\.\d+)?)',
    ]

    text_lower = text.lower()

    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            try:
                score = float(matches[0])
                # Normalize to 0-10 scale if needed
                if score > 10:
                    score = min(score / 10, 10.0)
                return max(0.0, min(10.0, score))
            except ValueError:
                continue

    return None


def calculate_semantic_consistency(embeddings: List[List[float]]) -> float:
    """
    Calculate overall semantic consistency from a list of embeddings.

    Args:
        embeddings: List of embedding vectors

    Returns:
        Average pairwise cosine similarity
    """
    if len(embeddings) < 2:
        return 1.0

    similarities = []
    valid_embeddings = [emb for emb in embeddings if emb and len(emb) > 0]

    if len(valid_embeddings) < 2:
        return 0.0

    # Calculate pairwise similarities
    for i in range(len(valid_embeddings)):
        for j in range(i + 1, len(valid_embeddings)):
            sim = cosine_similarity(valid_embeddings[i], valid_embeddings[j])
            similarities.append(sim)

    return sum(similarities) / len(similarities) if similarities else 0.0


def identify_domain_keywords(text: str, top_k: int = 10) -> List[str]:
    """
    Extract domain-specific keywords from text.

    Args:
        text: Input text
        top_k: Number of keywords to return

    Returns:
        List of domain keywords
    """
    if not text:
        return []

    # Simple keyword extraction (in a real implementation, you might use TF-IDF or NLP)
    # Remove common words, extract technical terms
    common_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
        'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
        'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can',
        'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
    }

    # Extract words
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

    # Filter and count
    word_counts = {}
    for word in words:
        if word not in common_words and len(word) > 2:
            word_counts[word] = word_counts.get(word, 0) + 1

    # Sort by frequency and return top_k
    sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
    return [word for word, count in sorted_words[:top_k]]