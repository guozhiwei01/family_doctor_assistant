"""
High-level RAG service for document management and retrieval.
Orchestrates chunking, embedding, and vector storage.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple

from sqlmodel import Session, select

from backend.app.core.config import Settings
from backend.app.models.orm.rag import (
    DocumentStatus,
    DocumentVisibility,
    RagChunk,
    RagDocument,
    RagQueryLog,
)
from backend.app.services.rag import (
    VectorStoreManager,
    chunk_document,
    get_embedding_service,
)

logger = logging.getLogger(__name__)


class RAGService:
    """
    High-level RAG service for document processing and retrieval.
    """

    def __init__(self, settings: Settings, session: Session):
        """
        Initialize RAG service.
        
        Args:
            settings: Application settings
            session: Database session
        """
        self.settings = settings
        self.session = session
        
        # Initialize embedding service
        self.embedding_service = get_embedding_service(self.settings.EMBEDDING_MODEL)
        
        # Initialize vector store manager
        self.vector_store = VectorStoreManager(
            settings=settings,
            dimension=self.embedding_service.get_dimension(),
        )

    def upload_document(
        self,
        tenant_id: int,
        owner_phone: str,
        name: str,
        content: str,
        visibility: DocumentVisibility = DocumentVisibility.TENANT,
    ) -> RagDocument:
        """
        Upload and process a document.
        
        Args:
            tenant_id: Tenant ID
            owner_phone: Owner's phone number
            name: Document name
            content: Document content
            visibility: Document visibility (private or tenant)
            
        Returns:
            Created RagDocument
        """
        logger.info(f"Processing document '{name}' for tenant {tenant_id}")
        
        # Create document record
        document = RagDocument(
            tenant_id=tenant_id,
            owner_phone=owner_phone,
            name=name,
            visibility=visibility,
            status=DocumentStatus.PROCESSING,
        )
        self.session.add(document)
        self.session.commit()
        self.session.refresh(document)
        
        try:
            # Chunk the document
            chunks = chunk_document(
                content,
                chunk_size=self.settings.CHUNK_SIZE,
                chunk_overlap=self.settings.CHUNK_OVERLAP,
            )
            logger.info(f"Split document into {len(chunks)} chunks")
            
            # Generate embeddings
            embeddings = self.embedding_service.encode(chunks)
            logger.info(f"Generated {len(embeddings)} embeddings")
            
            # Store chunks in database
            chunk_records = []
            for idx, chunk_text in enumerate(chunks):
                chunk = RagChunk(
                    tenant_id=tenant_id,
                    document_id=document.id,
                    chunk_index=idx,
                    content=chunk_text,
                )
                self.session.add(chunk)
                chunk_records.append(chunk)
            
            self.session.commit()
            
            # Refresh to get IDs
            for chunk in chunk_records:
                self.session.refresh(chunk)
            
            # Add vectors to FAISS
            chunk_ids = [chunk.id for chunk in chunk_records]
            self.vector_store.add_vectors(
                tenant_id=tenant_id,
                vectors=embeddings,
                chunk_ids=chunk_ids,
                session=self.session,
            )
            
            # Update document status
            document.status = DocumentStatus.READY
            self.session.commit()
            
            logger.info(f"Document '{name}' processed successfully")
            return document
            
        except Exception as e:
            logger.error(f"Error processing document: {e}", exc_info=True)
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            self.session.commit()
            raise

    def retrieve(
        self,
        tenant_id: int,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> List[Tuple[RagChunk, float]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            tenant_id: Tenant ID
            query: Query string
            top_k: Number of results to return (default from settings)
            min_score: Minimum similarity score (default from settings)
            
        Returns:
            List of (chunk, score) tuples, sorted by score descending
        """
        top_k = top_k or self.settings.TOP_K
        min_score = min_score or self.settings.MIN_SCORE
        
        # Limit top_k
        top_k = min(top_k, self.settings.TOP_K_MAX)
        
        logger.info(f"Retrieving top {top_k} chunks for query: {query[:50]}...")
        
        # Generate query embedding
        query_embedding = self.embedding_service.encode_single(query)
        
        # Search vector store
        results = self.vector_store.search(
            tenant_id=tenant_id,
            query_vector=query_embedding,
            k=top_k,
            session=self.session,
        )
        
        # Filter by min_score and fetch chunk details
        filtered_results = []
        for chunk_id, score in results:
            if score >= min_score:
                chunk = self.session.get(RagChunk, chunk_id)
                if chunk:
                    filtered_results.append((chunk, score))
        
        logger.info(f"Retrieved {len(filtered_results)} chunks (after filtering)")
        return filtered_results

    def log_query(
        self,
        tenant_id: int,
        user_phone: str | None,
        question: str,
        retrieved_chunks: List[Tuple[RagChunk, float]],
        model: str,
        prompt_version: str,
        usage_tokens: int | None = None,
        latency_ms: int | None = None,
        error_code: str | None = None,
    ) -> RagQueryLog:
        """
        Log a RAG query for audit purposes.
        
        Args:
            tenant_id: Tenant ID
            user_phone: User's phone (optional)
            question: User's question
            retrieved_chunks: Retrieved chunks with scores
            model: LLM model used
            prompt_version: Prompt version
            usage_tokens: Token usage (optional)
            latency_ms: Latency in milliseconds (optional)
            error_code: Error code if query failed (optional)
            
        Returns:
            Created RagQueryLog
        """
        chunk_ids = [chunk.id for chunk, _ in retrieved_chunks]
        doc_ids = list(set(chunk.document_id for chunk, _ in retrieved_chunks))
        
        log = RagQueryLog(
            tenant_id=tenant_id,
            user_phone=user_phone,
            question=question,
            retrieved_chunk_ids=chunk_ids,
            retrieved_doc_ids=doc_ids,
            model=model,
            prompt_version=prompt_version,
            usage_tokens=usage_tokens,
            latency_ms=latency_ms,
            error_code=error_code,
        )
        
        self.session.add(log)
        self.session.commit()
        
        return log

    def list_documents(
        self,
        tenant_id: int,
        owner_phone: str | None = None,
        status: DocumentStatus | None = None,
        limit: int = 50,
    ) -> List[RagDocument]:
        """
        List documents for a tenant.
        
        Args:
            tenant_id: Tenant ID
            owner_phone: Filter by owner (optional)
            status: Filter by status (optional)
            limit: Maximum number of results
            
        Returns:
            List of documents
        """
        stmt = select(RagDocument).where(RagDocument.tenant_id == tenant_id)
        
        if owner_phone:
            stmt = stmt.where(RagDocument.owner_phone == owner_phone)
        
        if status:
            stmt = stmt.where(RagDocument.status == status)
        
        stmt = stmt.order_by(RagDocument.created_at.desc()).limit(limit)
        
        documents = self.session.exec(stmt).all()
        return list(documents)

    def delete_document(self, document_id: int, tenant_id: int) -> bool:
        """
        Delete a document and its chunks.
        Marks FAISS mappings as deleted.
        
        Args:
            document_id: Document ID
            tenant_id: Tenant ID (for verification)
            
        Returns:
            True if deleted, False if not found
        """
        document = self.session.get(RagDocument, document_id)
        
        if not document or document.tenant_id != tenant_id:
            return False
        
        # Get all chunks
        stmt = select(RagChunk).where(RagChunk.document_id == document_id)
        chunks = self.session.exec(stmt).all()
        
        # Mark FAISS mappings as deleted
        from backend.app.models.orm.rag import RagFaissMapping
        for chunk in chunks:
            stmt = select(RagFaissMapping).where(
                RagFaissMapping.chunk_id == chunk.id
            )
            mappings = self.session.exec(stmt).all()
            for mapping in mappings:
                mapping.is_deleted = True
        
        # Delete chunks
        for chunk in chunks:
            self.session.delete(chunk)
        
        # Delete document
        self.session.delete(document)
        self.session.commit()
        
        logger.info(f"Deleted document {document_id} and {len(chunks)} chunks")
        return True
