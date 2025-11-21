"""
LiteLLM embedder implementation for API-based embeddings.
"""
import logging
from typing import List, Optional
import litellm
from .base import BaseEmbedder, EmbedderType

logger = logging.getLogger(__name__)

# Default model
DEFAULT_MODEL = "text-embedding-ada-002"

# Model dimensions
MODEL_DIMENSIONS = {
    "text-embedding-ada-002": 1536,
    "text-embedding-3-small": 1536,
    "text-embedding-3-large": 3072,
}


class LiteLLMEmbedder(BaseEmbedder):
    """
    Embedder using LiteLLM for API-based embeddings.

    Supports OpenAI, Cohere, and other providers.
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Initialize LiteLLM embedder.

        Args:
            model_name: Model to use (default: text-embedding-ada-002)
            api_key: API key (optional, uses env var if not provided)
        """
        self._model_name = model_name or DEFAULT_MODEL
        self._api_key = api_key
        self._dimension = MODEL_DIMENSIONS.get(self._model_name, 1536)

    @property
    def embedder_type(self) -> EmbedderType:
        return EmbedderType.LITELLM

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using LiteLLM.

        Args:
            texts: List of strings to embed

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        embeddings = []

        # Process in batches to avoid rate limits
        batch_size = 100
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            try:
                response = await litellm.aembedding(
                    model=self._model_name,
                    input=batch,
                    api_key=self._api_key
                )

                for item in response.data:
                    embeddings.append(item["embedding"])

            except Exception as e:
                logger.error(f"Error generating embeddings: {e}")
                # Return zero vectors for failed batch
                for _ in batch:
                    embeddings.append([0.0] * self._dimension)

        return embeddings
