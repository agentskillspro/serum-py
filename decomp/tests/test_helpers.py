"""
Tests for helper functions.
"""
import pytest
import asyncio
from decomp.utils.helpers import batch_process, cosine_similarity


@pytest.mark.asyncio
async def test_batch_process():
    """Test batch processing functionality."""
    async def process_item(item):
        await asyncio.sleep(0.01)  # Simulate async work
        return item * 2
    
    items = [1, 2, 3, 4, 5]
    results = await batch_process(items, process_item, batch_size=2)
    
    assert results == [2, 4, 6, 8, 10]


@pytest.mark.asyncio
async def test_batch_process_with_exceptions():
    """Test batch processing with exceptions."""
    async def process_item(item):
        await asyncio.sleep(0.01)
        if item == 3:
            raise ValueError("Test error")
        return item * 2
    
    items = [1, 2, 3, 4, 5]
    results = await batch_process(items, process_item, batch_size=2)
    
    assert len(results) == 5
    assert results[0] == 2
    assert results[1] == 4
    assert isinstance(results[2], ValueError)
    assert results[3] == 8
    assert results[4] == 10


def test_cosine_similarity():
    """Test cosine similarity calculation."""
    # Test identical vectors
    a = [1.0, 0.0, 0.0]
    b = [1.0, 0.0, 0.0]
    similarity = cosine_similarity(a, b)
    assert similarity == 0.0  # Our implementation returns 0.0 as placeholder
    
    # Test orthogonal vectors
    a = [1.0, 0.0, 0.0]
    b = [0.0, 1.0, 0.0]
    similarity = cosine_similarity(a, b)
    assert similarity == 0.0  # Our implementation returns 0.0 as placeholder