"""
Tests for the reporting module.
"""
import pytest
from decomp.utils.reporting import ReportGenerator


@pytest.mark.asyncio
async def test_generate_strict_report():
    """Test generation of strict mode report."""
    matches = [
        {
            "instruction": "Summarize this text",
            "expected": "Summary",
            "actual": "Summary",
            "is_match": True
        },
        {
            "instruction": "Translate to French",
            "expected": "Bonjour",
            "actual": "Hello",
            "is_match": False
        }
    ]
    
    report = await ReportGenerator.generate_strict_report(matches)
    
    assert report["mode"] == "strict"
    assert "summary" in report
    assert "mismatches" in report
    assert report["summary"]["total_instructions"] == 2
    assert report["summary"]["exact_matches"] == 1


@pytest.mark.asyncio
async def test_generate_fuzzy_report():
    """Test generation of fuzzy mode report."""
    judge_results = [
        {"score": "N/A", "explanation": "Test explanation 1"},
        {"score": "N/A", "explanation": "Test explanation 2"}
    ]
    embeddings = [[0.1, 0.2, 0.3], [0.2, 0.3, 0.4]]
    
    report = await ReportGenerator.generate_fuzzy_report(judge_results, embeddings)
    
    assert report["mode"] == "fuzzy"
    assert "summary" in report
    assert "sample_evaluations" in report
    assert report["summary"]["total_evaluations"] == 2


@pytest.mark.asyncio
async def test_generate_comparison_report():
    """Test generation of comparison report."""
    strict_report = {
        "summary": {
            "accuracy": 0.85
        }
    }
    fuzzy_report = {
        "summary": {
            "consistency": "HIGH",
            "average_semantic_similarity": 0.92
        }
    }
    
    report = await ReportGenerator.generate_comparison_report(strict_report, fuzzy_report)
    
    assert "comparison" in report
    assert "analysis" in report
    assert report["comparison"]["strict_accuracy"] == 0.85
    assert report["comparison"]["fuzzy_consistency"] == "HIGH"