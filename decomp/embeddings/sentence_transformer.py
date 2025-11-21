"""
SentenceTransformer embedder implementation.
"""
import asyncio
import logging
from typing import List, Optional
from .base import BaseEmbedder, EmbedderType

logger = logging.getLogger(__name__)

# Default model - good balance of speed and quality
DEFAULT_MODEL = "all-MiniLM-L6-v2"

# Model dimensions
MODEL_DIMENSIONS = {
    "all-MiniLM-L6-v2": 384,
    "all-mpnet-base-v2": 768,
    "all-MiniLM-L12-v2": 384,
    "paraphrase-MiniLM-L6-v2": 384,
    "multi-qa-MiniLM-L6-cos-v1": 384,
}


class SentenceTransformerEmbedder(BaseEmbedder):
    """
    Embedder using SentenceTransformers (local, free).

    Recommended models:
    - all-MiniLM-L6-v2: Fast, 384 dim (default)
    - all-mpnet-base-v2: Better quality, 768 dim
    """

    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize SentenceTransformer embedder.

        Args:
            model_name: Model to use (default: all-MiniLM-L6-v2)
        """
        self._model_name = model_name or DEFAULT_MODEL
        self._model = None
        self._dimension = MODEL_DIMENSIONS.get(self._model_name)

    def _load_model(self):
        """Lazy load the model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading SentenceTransformer model: {self._model_name}")
                self._model = SentenceTransformer(self._model_name)

                # Get actual dimension from model
                self._dimension = self._model.get_sentence_embedding_dimension()
            except ImportError:
                raise ImportError(
                    "sentence-transformers is required. "
                    "Install with: pip install sentence-transformers"
                )

    @property
    def embedder_type(self) -> EmbedderType:
        return EmbedderType.SENTENCE_TRANSFORMER

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            self._load_model()
        return self._dimension

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for texts using SentenceTransformers.

        Args:
            texts: List of strings to embed

        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        # Load model if needed
        self._load_model()

        # Run in thread pool since SentenceTransformers is synchronous
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            lambda: self._model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=False
            )
        )

        # Convert to list of lists
        return [emb.tolist() for emb in embeddings]
