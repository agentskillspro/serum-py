"""
Cost estimation utilities for LLM operations.
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Pricing per 1M tokens (as of 2024)
MODEL_PRICING = {
    # OpenAI
    "openai/gpt-4": {"input": 30.0, "output": 60.0},
    "openai/gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "openai/gpt-4o": {"input": 5.0, "output": 15.0},
    "openai/gpt-4o-mini": {"input": 0.15, "output": 0.6},
    "openai/gpt-3.5-turbo": {"input": 0.5, "output": 1.5},

    # Anthropic
    "anthropic/claude-3-opus": {"input": 15.0, "output": 75.0},
    "anthropic/claude-3-sonnet": {"input": 3.0, "output": 15.0},
    "anthropic/claude-3-haiku": {"input": 0.25, "output": 1.25},
    "anthropic/claude-3-5-sonnet": {"input": 3.0, "output": 15.0},

    # Embedding models
    "text-embedding-ada-002": {"input": 0.1, "output": 0.0},
    "text-embedding-3-small": {"input": 0.02, "output": 0.0},
    "text-embedding-3-large": {"input": 0.13, "output": 0.0},
}

# Average tokens per character (rough estimate)
TOKENS_PER_CHAR = 0.25


def count_tokens(text: str) -> int:
    """
    Estimate token count for text.

    Uses tiktoken if available, otherwise rough estimate.
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except ImportError:
        # Rough estimate: ~4 chars per token
        return int(len(text) * TOKENS_PER_CHAR)


def collect_documents(paths: List[str]) -> List[Path]:
    """
    Recursively collect documents from files and folders.

    Args:
        paths: List of file or folder paths

    Returns:
        List of document paths
    """
    supported_extensions = {'.txt', '.md', '.pdf', '.json', '.html', '.rst', '.tex'}
    documents = []

    for path_str in paths:
        path = Path(path_str)

        if path.is_file():
            if path.suffix.lower() in supported_extensions:
                documents.append(path)
            else:
                logger.warning(f"Skipping unsupported file type: {path}")
        elif path.is_dir():
            for ext in supported_extensions:
                documents.extend(path.rglob(f"*{ext}"))
        else:
            logger.warning(f"Path not found: {path}")

    return sorted(set(documents))


class CostEstimator:
    """Estimate costs for LLM operations."""

    def __init__(self, model: str):
        """
        Initialize cost estimator.

        Args:
            model: Model name (e.g., "openai/gpt-4")
        """
        self.model = model
        self.pricing = MODEL_PRICING.get(model, {"input": 10.0, "output": 30.0})

    def estimate_fingerprint_cost(
        self,
        chunks: List[str],
        instruction_types: int = 4,
        embedder_type: str = "sentence-transformers",
        embedding_model: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Estimate cost for fingerprint generation.

        Args:
            chunks: List of text chunks
            instruction_types: Number of instruction types to generate
            embedder_type: Type of embedder (sentence-transformers is free)
            embedding_model: Embedding model if using API

        Returns:
            Cost estimation details
        """
        # Count input tokens
        total_input_tokens = sum(count_tokens(chunk) for chunk in chunks)

        # Estimate output tokens (roughly 50% of input for summaries, etc.)
        estimated_output_tokens = int(total_input_tokens * 0.5 * instruction_types)

        # Total instructions
        total_instructions = len(chunks) * instruction_types

        # LLM cost
        llm_input_cost = (total_input_tokens / 1_000_000) * self.pricing["input"]
        llm_output_cost = (estimated_output_tokens / 1_000_000) * self.pricing["output"]
        llm_cost = llm_input_cost + llm_output_cost

        # Embedding cost
        embedding_cost = 0.0
        if embedder_type == "litellm" and embedding_model:
            emb_pricing = MODEL_PRICING.get(embedding_model, {"input": 0.1})
            # Embed both input and output
            embedding_tokens = total_input_tokens + estimated_output_tokens
            embedding_cost = (embedding_tokens / 1_000_000) * emb_pricing["input"]

        # Total cost
        total_cost = llm_cost + embedding_cost

        # Estimate time (rough: ~2 seconds per instruction)
        estimated_seconds = total_instructions * 2
        estimated_minutes = estimated_seconds / 60

        return {
            "chunks": len(chunks),
            "total_instructions": total_instructions,
            "input_tokens": total_input_tokens,
            "output_tokens": estimated_output_tokens,
            "llm_cost": round(llm_cost, 4),
            "embedding_cost": round(embedding_cost, 4),
            "total_cost": round(total_cost, 4),
            "estimated_minutes": round(estimated_minutes, 1),
            "embedder_type": embedder_type,
            "model": self.model,
            "is_free_embeddings": embedder_type == "sentence-transformers"
        }

    def estimate_test_cost(
        self,
        instruction_count: int,
        include_judge: bool = True
    ) -> Dict[str, Any]:
        """
        Estimate cost for running a test.

        Args:
            instruction_count: Number of instructions to test
            include_judge: Whether LLM-as-judge is used

        Returns:
            Cost estimation details
        """
        # Estimate tokens per instruction (avg ~200 input, ~100 output)
        input_tokens = instruction_count * 200
        output_tokens = instruction_count * 100

        if include_judge:
            # Judge adds ~300 input and ~50 output per instruction
            input_tokens += instruction_count * 300
            output_tokens += instruction_count * 50

        # Calculate cost
        input_cost = (input_tokens / 1_000_000) * self.pricing["input"]
        output_cost = (output_tokens / 1_000_000) * self.pricing["output"]
        total_cost = input_cost + output_cost

        return {
            "instructions": instruction_count,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_cost": round(total_cost, 4),
            "model": self.model
        }


def format_cost_estimate(estimate: Dict[str, Any]) -> str:
    """
    Format cost estimate for display.

    Args:
        estimate: Cost estimation dict

    Returns:
        Formatted string for display
    """
    lines = [
        f"Documents/Chunks: {estimate.get('chunks', 'N/A')}",
        f"Instructions to generate: ~{estimate.get('total_instructions', 'N/A'):,}",
        "",
        f"Input tokens:  ~{estimate.get('input_tokens', 0):,}",
        f"Output tokens: ~{estimate.get('output_tokens', 0):,}",
        "",
        f"LLM cost:       ${estimate.get('llm_cost', 0):.2f}",
    ]

    if estimate.get('is_free_embeddings'):
        lines.append(f"Embedding cost: $0.00 (local)")
    else:
        lines.append(f"Embedding cost: ${estimate.get('embedding_cost', 0):.2f}")

    lines.extend([
        "",
        f"Total cost: ${estimate.get('total_cost', 0):.2f}",
        f"Est. time:  ~{estimate.get('estimated_minutes', 0):.0f} minutes",
    ])

    return "\n".join(lines)
