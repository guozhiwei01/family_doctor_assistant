"""
RAG API endpoints for document management and retrieval.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlmodel import Session, select

from backend.app.api.v1.deps import require_auth_phone
from backend.app.core.database import get_engine
from backend.app.models.orm.rag import RagDocument, RagTenant, RagUserTenant
from backend.app.models.schema.rag import (
    ChunkSource,
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadRequest,
    RAGQueryRequest,
    RAGQueryResponse,
    TenantResponse,
    TenantStatsResponse,
    UserTenantResponse,
)
from backend.app.services.document_parser import DocumentParser
from backend.app.services.llm_client import LLMClient
from backend.app.services.rag import build_rag_prompt
from backend.app.services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["rag"])


def _require_settings(request: Request):
    """Get settings from app state."""
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise HTTPException(status_code=500, detail="Settings not initialized")
    return settings


def _require_llm_client(request: Request) -> LLMClient:
    """Get LLM client from app state."""
    client = getattr(request.app.state, "llm_client", None)
    if client is None:
        raise HTTPException(status_code=500, detail="LLM client is not ready")
    return client


def _get_user_tenant(phone: str, tenant_id: int, session: Session) -> RagUserTenant:
    """
    Get user-tenant relationship and verify access.
    
    Raises:
        HTTPException: If user doesn't have access to tenant
    """
    stmt = select(RagUserTenant).where(
        RagUserTenant.phone == phone,
        RagUserTenant.tenant_id == tenant_id,
    )
    user_tenant = session.exec(stmt).first()
    
    if not user_tenant:
        raise HTTPException(
            status_code=403,
            detail=f"User does not have access to tenant {tenant_id}"
        )
    
    return user_tenant


# ========== Document Management ==========

@router.post("/documents", response_model=DocumentResponse)
async def upload_document(
    payload: DocumentUploadRequest,
    request: Request,
    tenant_id: int,
    auth_phone: str = Depends(require_auth_phone),
) -> DocumentResponse:
    """
    Upload and process a document for RAG.
    
    - Chunks the document
    - Generates embeddings
    - Stores in vector database
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Verify user has access to tenant
        _get_user_tenant(auth_phone, tenant_id, session)
        
        # Create RAG service
        rag_service = RAGService(settings, session)
        
        # Upload document
        try:
            document = rag_service.upload_document(
                tenant_id=tenant_id,
                owner_phone=auth_phone,
                name=payload.name,
                content=payload.content,
                visibility=payload.visibility,
            )
            
            return DocumentResponse.model_validate(document)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")


@router.post("/documents/upload-file", response_model=DocumentResponse)
async def upload_document_file(
    file: UploadFile = File(...),
    name: str | None = None,
    visibility: str = "tenant",
    tenant_id: int = 0,
    request: Request = None,
    auth_phone: str = Depends(require_auth_phone),
) -> DocumentResponse:
    """
    Upload a document file for RAG.
    
    Supported formats: .txt, .md, .pdf, .docx
    
    - Parses the file content
    - Chunks the document
    - Generates embeddings
    - Stores in vector database
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    supported_exts = DocumentParser.get_supported_extensions()
    
    if file_ext not in supported_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{file_ext}'. Supported formats: {', '.join(supported_exts)}"
        )
    
    # Read file content
    try:
        file_content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {str(e)}")
    
    # Parse file content
    try:
        content = DocumentParser.parse_file(file_content, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse file: {str(e)}")
    
    # Validate content
    if not content or len(content.strip()) < 10:
        raise HTTPException(
            status_code=400,
            detail="File content is too short or empty. Please upload a file with meaningful content."
        )
    
    # Use filename as document name if not provided
    document_name = name if name else Path(file.filename).stem
    
    with Session(engine) as session:
        # Verify user has access to tenant
        _get_user_tenant(auth_phone, tenant_id, session)
        
        # Create RAG service
        rag_service = RAGService(settings, session)
        
        # Upload document
        try:
            document = rag_service.upload_document(
                tenant_id=tenant_id,
                owner_phone=auth_phone,
                name=document_name,
                content=content,
                visibility=visibility,
            )
            
            return DocumentResponse.model_validate(document)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    request: Request,
    tenant_id: int,
    status: str | None = None,
    limit: int = 50,
    auth_phone: str = Depends(require_auth_phone),
) -> DocumentListResponse:
    """
    List documents for a tenant.
    
    Optionally filter by status (uploaded, processing, ready, failed).
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Verify access
        _get_user_tenant(auth_phone, tenant_id, session)
        
        # Create RAG service
        rag_service = RAGService(settings, session)
        
        # List documents
        documents = rag_service.list_documents(
            tenant_id=tenant_id,
            status=status,
            limit=min(limit, 200),
        )
        
        return DocumentListResponse(
            items=[DocumentResponse.model_validate(doc) for doc in documents],
            total=len(documents),
        )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    request: Request,
    tenant_id: int,
    auth_phone: str = Depends(require_auth_phone),
):
    """
    Delete a document and its chunks.
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Verify access
        user_tenant = _get_user_tenant(auth_phone, tenant_id, session)
        
        # Only admins or document owners can delete
        document = session.get(RagDocument, document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if document.tenant_id != tenant_id:
            raise HTTPException(status_code=403, detail="Document belongs to different tenant")
        
        if document.owner_phone != auth_phone and user_tenant.role != "admin":
            raise HTTPException(status_code=403, detail="Only document owner or admin can delete")
        
        # Delete
        rag_service = RAGService(settings, session)
        success = rag_service.delete_document(document_id, tenant_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return {"message": "Document deleted successfully"}


# ========== RAG Query ==========

@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(
    payload: RAGQueryRequest,
    request: Request,
    tenant_id: int,
    auth_phone: str = Depends(require_auth_phone),
) -> RAGQueryResponse:
    """
    Query with RAG augmentation.
    
    - Retrieves relevant chunks
    - Builds augmented prompt
    - Generates answer using LLM
    """
    settings = _require_settings(request)
    llm_client = _require_llm_client(request)
    engine = get_engine(settings)
    
    start_time = time.perf_counter()
    
    with Session(engine) as session:
        # Verify access
        _get_user_tenant(auth_phone, tenant_id, session)
        
        # Create RAG service
        rag_service = RAGService(settings, session)
        
        # Retrieve relevant chunks
        retrieved = rag_service.retrieve(
            tenant_id=tenant_id,
            query=payload.question,
            top_k=payload.top_k,
            min_score=payload.min_score,
        )
        
        # Build sources
        sources = []
        contexts = []
        for chunk, score in retrieved:
            # Get document name
            document = session.get(RagDocument, chunk.document_id)
            doc_name = document.name if document else "Unknown"
            
            sources.append(ChunkSource(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                document_name=doc_name,
                content=chunk.content,
                score=score,
                chunk_index=chunk.chunk_index,
            ))
            contexts.append(chunk.content)
        
        # Build RAG prompt
        rag_prompt = build_rag_prompt(
            question=payload.question,
            contexts=contexts,
            prompt_version=settings.PROMPT_VERSION,
        )
        
        # Generate answer
        messages = [{"role": "user", "content": rag_prompt}]
        
        try:
            # Use non-streaming for simplicity
            response = await llm_client.generate(messages)
            answer = response.get("content", "")
            model = response.get("model", "unknown")
            
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"LLM generation failed: {str(e)}")
        
        # Calculate latency
        latency_ms = int((time.perf_counter() - start_time) * 1000)
        
        # Log query
        rag_service.log_query(
            tenant_id=tenant_id,
            user_phone=auth_phone,
            question=payload.question,
            retrieved_chunks=retrieved,
            model=model,
            prompt_version=settings.PROMPT_VERSION,
            latency_ms=latency_ms,
        )
        
        return RAGQueryResponse(
            answer=answer,
            sources=sources if payload.include_sources else [],
            retrieved_count=len(retrieved),
            model=model,
            latency_ms=latency_ms,
        )


# ========== Tenant Management ==========

@router.get("/tenants/me", response_model=List[UserTenantResponse])
async def my_tenants(
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
) -> List[UserTenantResponse]:
    """
    Get all tenants the current user belongs to.
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        stmt = (
            select(RagUserTenant, RagTenant)
            .join(RagTenant, RagUserTenant.tenant_id == RagTenant.id)
            .where(RagUserTenant.phone == auth_phone)
        )
        results = session.exec(stmt).all()
        
        return [
            UserTenantResponse(
                tenant_id=user_tenant.tenant_id,
                tenant_name=tenant.name,
                role=user_tenant.role,
                joined_at=user_tenant.created_at,
            )
            for user_tenant, tenant in results
        ]


@router.get("/tenants/{tenant_id}/stats", response_model=TenantStatsResponse)
async def tenant_stats(
    tenant_id: int,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
) -> TenantStatsResponse:
    """
    Get statistics for a tenant.
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Verify access
        _get_user_tenant(auth_phone, tenant_id, session)
        
        # Get tenant
        tenant = session.get(RagTenant, tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        # Count documents
        from backend.app.models.orm.rag import RagChunk, RagQueryLog
        
        doc_count = session.exec(
            select(RagDocument).where(RagDocument.tenant_id == tenant_id)
        ).all()
        
        chunk_count = session.exec(
            select(RagChunk).where(RagChunk.tenant_id == tenant_id)
        ).all()
        
        user_count = session.exec(
            select(RagUserTenant).where(RagUserTenant.tenant_id == tenant_id)
        ).all()
        
        query_count = session.exec(
            select(RagQueryLog).where(RagQueryLog.tenant_id == tenant_id)
        ).all()
        
        return TenantStatsResponse(
            tenant_id=tenant_id,
            tenant_name=tenant.name,
            document_count=len(doc_count),
            chunk_count=len(chunk_count),
            user_count=len(user_count),
            query_count=len(query_count),
        )
