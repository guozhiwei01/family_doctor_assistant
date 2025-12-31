"""
Pydantic schemas for RAG API requests and responses.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ========== Document Schemas ==========

class DocumentUploadRequest(BaseModel):
    """Request to upload a document."""
    name: str = Field(..., description="Document name")
    content: str = Field(..., description="Document content (text)")
    visibility: str = Field(default="tenant", description="Visibility: private or tenant")


class DocumentResponse(BaseModel):
    """Document information response."""
    id: int
    public_id: UUID
    tenant_id: int
    owner_phone: str
    name: str
    visibility: str
    status: str
    error_message: Optional[str] = None
    file_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """List of documents response."""
    items: List[DocumentResponse]
    total: int


# ========== Query Schemas ==========

class RAGQueryRequest(BaseModel):
    """Request to query with RAG."""
    question: str = Field(..., description="User's question")
    top_k: Optional[int] = Field(default=None, description="Number of chunks to retrieve")
    min_score: Optional[float] = Field(default=None, description="Minimum similarity score")
    include_sources: bool = Field(default=True, description="Include source chunks in response")


class ChunkSource(BaseModel):
    """Retrieved chunk information."""
    chunk_id: int
    document_id: int
    document_name: str
    content: str
    score: float
    chunk_index: int


class RAGQueryResponse(BaseModel):
    """Response from RAG query."""
    answer: str = Field(..., description="Generated answer")
    sources: List[ChunkSource] = Field(default_factory=list, description="Retrieved source chunks")
    retrieved_count: int = Field(..., description="Number of chunks retrieved")
    model: str = Field(..., description="LLM model used")
    latency_ms: int = Field(..., description="Total latency in milliseconds")


# ========== Tenant Schemas ==========

class TenantResponse(BaseModel):
    """Tenant information response."""
    id: int
    public_id: UUID
    name: str
    corpus_version: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserTenantResponse(BaseModel):
    """User-tenant relationship response."""
    tenant_id: int
    tenant_name: str
    role: str
    joined_at: datetime


# ========== Statistics Schemas ==========

class TenantStatsResponse(BaseModel):
    """Tenant statistics response."""
    tenant_id: int
    tenant_name: str
    document_count: int
    chunk_count: int
    user_count: int
    query_count: int
