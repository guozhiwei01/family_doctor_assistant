"""
FAISS-based vector store for RAG.
Manages vector indices per tenant with database persistence.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple

import faiss
import numpy as np
from sqlmodel import Session, select

from backend.app.core.config import Settings
from backend.app.models.orm.rag import RagChunk, RagFaissMapping

logger = logging.getLogger(__name__)


class TenantVectorStore:
    """
    Manages FAISS vector index for a single tenant.
    Handles index creation, updates, and similarity search.
    """

    def __init__(
        self,
        tenant_id: int,
        dimension: int,
        faiss_base_dir: Path,
    ):
        """
        Initialize vector store for a tenant.
        
        Args:
            tenant_id: Tenant ID
            dimension: Embedding dimension
            faiss_base_dir: Base directory for FAISS indices
        """
        self.tenant_id = tenant_id
        self.dimension = dimension
        self.faiss_base_dir = Path(faiss_base_dir)
        self.index_path = self.faiss_base_dir / f"tenant_{tenant_id}.index"
        
        # Create directory if needed
        self.faiss_base_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize or load index
        self.index = self._load_or_create_index()

    def _load_or_create_index(self) -> faiss.Index:
        """Load existing index or create a new one."""
        if self.index_path.exists():
            logger.info(f"Loading FAISS index from {self.index_path}")
            index = faiss.read_index(str(self.index_path))
            logger.info(f"Loaded index with {index.ntotal} vectors")
            return index
        else:
            logger.info(f"Creating new FAISS index for tenant {self.tenant_id}")
            # Use IndexFlatIP for inner product (cosine similarity with normalized vectors)
            index = faiss.IndexFlatIP(self.dimension)
            return index

    def add_vectors(
        self,
        vectors: np.ndarray,
        chunk_ids: List[int],
        session: Session,
    ) -> None:
        """
        Add vectors to the index and create database mappings.
        
        Args:
            vectors: Numpy array of shape (n, dimension)
            chunk_ids: List of chunk IDs corresponding to vectors
            session: Database session for creating mappings
        """
        if len(vectors) != len(chunk_ids):
            raise ValueError("Number of vectors must match number of chunk_ids")
        
        if len(vectors) == 0:
            return
        
        # Ensure vectors are float32 and normalized
        vectors = vectors.astype(np.float32)
        faiss.normalize_L2(vectors)
        
        # Get current index size (starting FAISS index)
        start_idx = self.index.ntotal
        
        # Add to FAISS index
        self.index.add(vectors)
        logger.info(f"Added {len(vectors)} vectors to index (total: {self.index.ntotal})")
        
        # Create database mappings
        for i, chunk_id in enumerate(chunk_ids):
            faiss_index = start_idx + i
            mapping = RagFaissMapping(
                tenant_id=self.tenant_id,
                faiss_index=faiss_index,
                chunk_id=chunk_id,
                is_deleted=False,
            )
            session.add(mapping)
        
        session.commit()
        
        # Save index to disk
        self.save()

    def search(
        self,
        query_vector: np.ndarray,
        k: int,
        session: Session,
    ) -> List[Tuple[int, float]]:
        """
        Search for similar vectors.
        
        Args:
            query_vector: Query vector of shape (dimension,)
            k: Number of results to return
            session: Database session for retrieving chunk IDs
            
        Returns:
            List of (chunk_id, score) tuples, sorted by score descending
        """
        if self.index.ntotal == 0:
            logger.warning(f"Index for tenant {self.tenant_id} is empty")
            return []
        
        # Ensure query vector is float32 and normalized
        query_vector = query_vector.astype(np.float32).reshape(1, -1)
        faiss.normalize_L2(query_vector)
        
        # Search
        k = min(k, self.index.ntotal)
        scores, indices = self.index.search(query_vector, k)
        
        # Flatten results
        scores = scores[0]
        indices = indices[0]
        
        # Get chunk IDs from database
        results = []
        for faiss_idx, score in zip(indices, scores):
            # Query mapping
            stmt = select(RagFaissMapping).where(
                RagFaissMapping.tenant_id == self.tenant_id,
                RagFaissMapping.faiss_index == int(faiss_idx),
                RagFaissMapping.is_deleted == False,
            )
            mapping = session.exec(stmt).first()
            
            if mapping:
                results.append((mapping.chunk_id, float(score)))
        
        logger.debug(f"Found {len(results)} results for query")
        return results

    def save(self) -> None:
        """Save index to disk."""
        faiss.write_index(self.index, str(self.index_path))
        logger.debug(f"Saved index to {self.index_path}")

    def delete(self) -> None:
        """Delete the index file."""
        if self.index_path.exists():
            self.index_path.unlink()
            logger.info(f"Deleted index file {self.index_path}")


class VectorStoreManager:
    """
    Manages vector stores for all tenants.
    Provides a unified interface for vector operations.
    """

    def __init__(self, settings: Settings, dimension: int):
        """
        Initialize the manager.
        
        Args:
            settings: Application settings
            dimension: Embedding dimension
        """
        self.settings = settings
        self.dimension = dimension
        self.faiss_base_dir = settings.FAISS_BASE_DIR
        self._stores: dict[int, TenantVectorStore] = {}

    def get_store(self, tenant_id: int) -> TenantVectorStore:
        """
        Get or create a vector store for a tenant.
        
        Args:
            tenant_id: Tenant ID
            
        Returns:
            TenantVectorStore instance
        """
        if tenant_id not in self._stores:
            self._stores[tenant_id] = TenantVectorStore(
                tenant_id=tenant_id,
                dimension=self.dimension,
                faiss_base_dir=self.faiss_base_dir,
            )
        return self._stores[tenant_id]

    def add_vectors(
        self,
        tenant_id: int,
        vectors: np.ndarray,
        chunk_ids: List[int],
        session: Session,
    ) -> None:
        """Add vectors for a tenant."""
        store = self.get_store(tenant_id)
        store.add_vectors(vectors, chunk_ids, session)

    def search(
        self,
        tenant_id: int,
        query_vector: np.ndarray,
        k: int,
        session: Session,
    ) -> List[Tuple[int, float]]:
        """Search vectors for a tenant."""
        store = self.get_store(tenant_id)
        return store.search(query_vector, k, session)
