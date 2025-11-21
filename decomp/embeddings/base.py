"""
Base embedder abstraction for Decomp.
"""
from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel


class EmbedderType(str, Enum):
    """Supported embedder types."""
    SENTENCE_TRANSFORMER = "sentence-transformers"
    LITELLM = "litellm"


class EmbedderMetadata(BaseModel):
    """Metadata about the embedder used for a fingerprint."""
    type: EmbedderType
    model: str
    dimension: int
    created_at: datetime = None

    def __init__(self, **data):
        if 'created_at' not in data or data['created_at'] is None:
            data['created_at'] = datetime.now()
        super().__init__(**data)


class BaseEmbedder(ABC):
    """Abstract base class for embedders."""

    @property
    @abstractmethod
    def embedder_type(self) -> EmbedderType:
        """Return the embedder type."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model name."""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the embedding dimension."""
        pass

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of strings to embed

        Returns:
            List of embedding vectors
        """
        pass

    async def embed_single(self, text: str) -> List[float]:
        """Embed a single text."""
        results = await self.embed([text])
        return results[0]

    def get_metadata(self) -> EmbedderMetadata:
        """Get metadata for this embedder."""
        return EmbedderMetadata(
            type=self.embedder_type,
            model=self.model_name,
            dimension=self.dimension
        )


def get_embedder(
    embedder_type: EmbedderType,
    model: Optional[str] = None,
    api_key: Optional[str] = None
) -> BaseEmbedder:
    """
    Factory function to get an embedder instance.

    Args:
        embedder_type: Type of embedder
        model: Model name (optional, uses default if not specified)
        api_key: API key for API-based embedders

    Returns:
        Embedder instance
    """
    if embedder_type == EmbedderType.SENTENCE_TRANSFORMER:
        from .sentence_transformer import SentenceTransformerEmbedder
        return SentenceTransformerEmbedder(model_name=model)
    elif embedder_type == EmbedderType.LITELLM:
        from .litellm_embedder import LiteLLMEmbedder
        return LiteLLMEmbedder(model_name=model, api_key=api_key)
    else:
        raise ValueError(f"Unknown embedder type: {embedder_type}")
