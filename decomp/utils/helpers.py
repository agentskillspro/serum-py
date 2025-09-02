"""
Utility functions for the Decomp fingerprinting service.
"""
import asyncio
from typing import List, Any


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
        Cosine similarity score
    """
    # Implementation for cosine similarity
    # Placeholder for actual implementation
    return 0.0


def format_report(results: dict) -> str:
    """
    Format drift report for output.
    
    Args:
        results: Dictionary with results data
        
    Returns:
        Formatted report string
    """
    # Implementation for report formatting
    # Placeholder for actual implementation
    return f"Report: {results}"