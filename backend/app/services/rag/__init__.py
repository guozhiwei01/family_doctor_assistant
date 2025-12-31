"""
RAG (Retrieval-Augmented Generation) services.
"""

from backend.app.services.rag.chunking import DocumentChunker, chunk_document
from backend.app.services.rag.embeddings import EmbeddingService, get_embedding_service
from backend.app.services.rag.prompts import build_query_enhancement_prompt, build_rag_prompt
from backend.app.services.rag.vector_store import TenantVectorStore, VectorStoreManager

__all__ = [
    "DocumentChunker",
    "chunk_document",
    "EmbeddingService",
    "get_embedding_service",
    "build_rag_prompt",
    "build_query_enhancement_prompt",
    "TenantVectorStore",
    "VectorStoreManager",
]
