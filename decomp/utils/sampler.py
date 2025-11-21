"""
Semantic clustering sampler for representative chunk selection.
"""
import logging
import random
from enum import Enum
from typing import List, Optional, Tuple
import numpy as np

from ..embeddings.base import BaseEmbedder

logger = logging.getLogger(__name__)


class SamplingStrategy(str, Enum):
    """Available sampling strategies."""
    FULL = "full"          # Use all chunks
    RANDOM = "random"      # Random sampling
    CLUSTER = "cluster"    # Semantic clustering (recommended)


class ChunkSampler:
    """Sample representative chunks using various strategies."""

    def __init__(self, embedder: BaseEmbedder):
        """
        Initialize sampler with an embedder.

        Args:
            embedder: Embedder for generating chunk embeddings
        """
        self.embedder = embedder

    async def sample(
        self,
        chunks: List[str],
        n_samples: int,
        strategy: SamplingStrategy = SamplingStrategy.CLUSTER,
        n_clusters: Optional[int] = None
    ) -> Tuple[List[str], dict]:
        """
        Sample representative chunks.

        Args:
            chunks: List of text chunks
            n_samples: Number of samples to select
            strategy: Sampling strategy to use
            n_clusters: Number of clusters (for cluster strategy)

        Returns:
            Tuple of (sampled chunks, sampling metadata)
        """
        if n_samples >= len(chunks):
            return chunks, {
                "strategy": "full",
                "total_chunks": len(chunks),
                "sampled_chunks": len(chunks),
                "reason": "n_samples >= total chunks"
            }

        if strategy == SamplingStrategy.FULL:
            return chunks, {
                "strategy": "full",
                "total_chunks": len(chunks),
                "sampled_chunks": len(chunks)
            }

        elif strategy == SamplingStrategy.RANDOM:
            sampled = random.sample(chunks, n_samples)
            return sampled, {
                "strategy": "random",
                "total_chunks": len(chunks),
                "sampled_chunks": n_samples
            }

        elif strategy == SamplingStrategy.CLUSTER:
            return await self._cluster_sample(chunks, n_samples, n_clusters)

        else:
            raise ValueError(f"Unknown sampling strategy: {strategy}")

    async def _cluster_sample(
        self,
        chunks: List[str],
        n_samples: int,
        n_clusters: Optional[int] = None
    ) -> Tuple[List[str], dict]:
        """
        Sample using semantic clustering.

        1. Embed all chunks
        2. Cluster with k-means
        3. Sample proportionally from each cluster
        4. Select chunks closest to cluster centroids

        Args:
            chunks: List of text chunks
            n_samples: Number of samples to select
            n_clusters: Number of clusters (default: sqrt of n_samples)

        Returns:
            Tuple of (sampled chunks, sampling metadata)
        """
        try:
            from sklearn.cluster import KMeans
        except ImportError:
            logger.warning("scikit-learn not available, falling back to random sampling")
            sampled = random.sample(chunks, n_samples)
            return sampled, {
                "strategy": "random",
                "total_chunks": len(chunks),
                "sampled_chunks": n_samples,
                "reason": "sklearn not available"
            }

        # Generate embeddings
        logger.info(f"Generating embeddings for {len(chunks)} chunks...")
        embeddings = await self.embedder.embed(chunks)
        vectors = np.array(embeddings)

        # Determine number of clusters
        if n_clusters is None:
            n_clusters = min(int(np.sqrt(n_samples)), len(chunks) // 2)
            n_clusters = max(2, n_clusters)  # At least 2 clusters

        logger.info(f"Clustering into {n_clusters} clusters...")

        # K-means clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(vectors)

        # Sample from each cluster
        sampled_chunks = []
        sampled_indices = []

        for cluster_id in range(n_clusters):
            cluster_indices = np.where(labels == cluster_id)[0]

            if len(cluster_indices) == 0:
                continue

            # Number to sample from this cluster (proportional)
            n_from_cluster = max(1, int(n_samples * len(cluster_indices) / len(chunks)))

            # Calculate distance to centroid for each chunk in cluster
            centroid = kmeans.cluster_centers_[cluster_id]
            distances = []
            for idx in cluster_indices:
                # Cosine similarity (higher is better)
                vec = vectors[idx]
                similarity = np.dot(vec, centroid) / (np.linalg.norm(vec) * np.linalg.norm(centroid))
                distances.append((idx, similarity))

            # Sort by similarity (descending) and take top N
            distances.sort(key=lambda x: x[1], reverse=True)

            for idx, _ in distances[:n_from_cluster]:
                if len(sampled_chunks) < n_samples:
                    sampled_chunks.append(chunks[idx])
                    sampled_indices.append(int(idx))

        # If we don't have enough, add more from largest clusters
        if len(sampled_chunks) < n_samples:
            remaining = n_samples - len(sampled_chunks)
            all_indices = set(range(len(chunks)))
            unused = list(all_indices - set(sampled_indices))
            random.shuffle(unused)

            for idx in unused[:remaining]:
                sampled_chunks.append(chunks[idx])
                sampled_indices.append(idx)

        metadata = {
            "strategy": "cluster",
            "total_chunks": len(chunks),
            "sampled_chunks": len(sampled_chunks),
            "n_clusters": n_clusters,
            "cluster_sizes": [int(np.sum(labels == i)) for i in range(n_clusters)]
        }

        logger.info(f"Sampled {len(sampled_chunks)} chunks from {n_clusters} clusters")

        return sampled_chunks, metadata
