"""
Embedding generation service using sentence-transformers.
Provides local embedding generation without external API dependencies.
"""

from __future__ import annotations

import logging
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Manages embedding generation using sentence-transformers.
    Uses a lightweight multilingual model for Chinese/English support.
    """

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        """
        Initialize the embedding service.
        
        Args:
            model_name: HuggingFace model name. 
                       Recommended: "BAAI/bge-m3" (multilingual, 8192 context)
                       Other options:
                       - "paraphrase-multilingual-MiniLM-L12-v2" (Fast, small)
                       - "shibing624/text2vec-base-chinese" (Chinese optimized)
        """
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_sentence_embedding_dimension()
        logger.info(f"Model loaded. Embedding dimension: {self.dimension}")

    def encode(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            batch_size: Number of texts to process at once
            
        Returns:
            numpy array of shape (len(texts), embedding_dim)
        """
        if not texts:
            return np.array([])
        
        logger.debug(f"Encoding {len(texts)} texts with batch_size={batch_size}")
        
        # Generate embeddings
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=len(texts) > 100,
            convert_to_numpy=True,
            normalize_embeddings=True,  # L2 normalization for cosine similarity
        )
        
        return embeddings

    def encode_single(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text string to embed
            
        Returns:
            numpy array of shape (embedding_dim,)
        """
        return self.encode([text])[0]

    def get_dimension(self) -> int:
        """Get the embedding dimension."""
        return self.dimension


# Global instance (lazy-loaded)
_embedding_service: EmbeddingService | None = None


def get_embedding_service(model_name: str | None = None) -> EmbeddingService:
    """
    Get or create the global embedding service instance.
    
    Args:
        model_name: Optional model name. If provided on first call, uses this model.
                   Subsequent calls ignore this parameter unless it's the first one.
    
    Returns:
        EmbeddingService instance
    """
    global _embedding_service
    
    if _embedding_service is None:
        model = model_name or "BAAI/bge-m3"
        _embedding_service = EmbeddingService(model)
    
    return _embedding_service
