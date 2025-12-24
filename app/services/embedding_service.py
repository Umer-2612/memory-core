"""
Embedding service using sentence-transformers.
Provides FREE local embeddings using the all-MiniLM-L6-v2 model.
"""

import logging
from functools import lru_cache
from typing import Optional

import numpy as np

from app.config import settings

logger = logging.getLogger(__name__)

# Lazy loading for the model to avoid import-time initialization
_model = None


def _get_model():
    """Lazily load the sentence-transformer model."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading embedding model: {settings.embedding_model}")
            _model = SentenceTransformer(settings.embedding_model)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise
    return _model


class EmbeddingService:
    """
    Service for generating text embeddings using sentence-transformers.
    
    Uses the all-MiniLM-L6-v2 model by default, which produces 384-dimensional
    embeddings and runs entirely locally (no API costs).
    """

    def __init__(self):
        """Initialize the embedding service."""
        self.model_name = settings.embedding_model
        self.dimension = settings.embedding_dimension
        self.batch_size = settings.embedding_batch_size
        self._model = None

    @property
    def model(self):
        """Get the model, loading it if necessary."""
        if self._model is None:
            self._model = _get_model()
        return self._model

    def generate_embedding(self, text: str) -> list[float]:
        """
        Generate an embedding for a single text.
        
        Args:
            text: The text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text")

        embedding = self.model.encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embedding.tolist()

    def generate_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []

        # Filter out empty texts
        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            raise ValueError("All provided texts are empty")

        embeddings = self.model.encode(
            valid_texts,
            batch_size=self.batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=len(valid_texts) > 100,
        )

        return embeddings.tolist()

    def compute_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float],
    ) -> float:
        """
        Compute cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity score (0 to 1)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        # Compute cosine similarity
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(dot_product / (norm1 * norm2))

    def is_available(self) -> bool:
        """Check if the embedding service is available."""
        try:
            _ = self.model
            return True
        except Exception:
            return False

    def get_model_info(self) -> dict:
        """Get information about the embedding model."""
        return {
            "model_name": self.model_name,
            "dimension": self.dimension,
            "batch_size": self.batch_size,
            "available": self.is_available(),
        }


# Singleton instance
@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Get the cached embedding service instance."""
    return EmbeddingService()


# Convenience instance
embedding_service = get_embedding_service()
