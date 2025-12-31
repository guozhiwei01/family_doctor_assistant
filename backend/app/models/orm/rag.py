# backend/app/models/orm/rag.py

from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

# 枚举
class DocumentVisibility(str, Enum):
    PRIVATE = "private"
    TENANT = "tenant"

class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"

class UserRole(str, Enum):
    MEMBER = "member"
    ADMIN = "admin"

# 租户表
class RagTenant(SQLModel, table=True):
    __tablename__ = "rag_tenants"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    public_id: UUID = Field(default_factory=uuid4, unique=True)
    name: str
    corpus_version: int = Field(default=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# 用户-租户映射
class RagUserTenant(SQLModel, table=True):
    __tablename__ = "rag_user_tenants"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    phone: str = Field(foreign_key="users.phone")
    tenant_id: int = Field(foreign_key="rag_tenants.id")
    role: str = Field(default="member")  # Changed from UserRole to str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# 文档表
class RagDocument(SQLModel, table=True):
    __tablename__ = "rag_documents"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    public_id: UUID = Field(default_factory=uuid4, unique=True)
    tenant_id: int = Field(foreign_key="rag_tenants.id")
    owner_phone: str = Field(foreign_key="users.phone")
    name: str
    visibility: str = Field(default="tenant")  # TEXT in DB, not enum
    status: str = Field(default="uploaded")  # TEXT in DB, not enum
    error_message: Optional[str] = None
    file_path: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# 分块表
class RagChunk(SQLModel, table=True):
    __tablename__ = "rag_chunks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    public_id: UUID = Field(default_factory=uuid4, unique=True)
    tenant_id: int = Field(foreign_key="rag_tenants.id")
    document_id: int = Field(foreign_key="rag_documents.id")
    chunk_index: int
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# FAISS 映射表
class RagFaissMapping(SQLModel, table=True):
    __tablename__ = "rag_faiss_mappings"
    
    tenant_id: int = Field(foreign_key="rag_tenants.id", primary_key=True)
    faiss_index: int = Field(primary_key=True)
    chunk_id: int = Field(foreign_key="rag_chunks.id")
    is_deleted: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

# 审计日志表
class RagQueryLog(SQLModel, table=True):
    __tablename__ = "rag_query_logs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    public_id: UUID = Field(default_factory=uuid4, unique=True)
    tenant_id: int = Field(foreign_key="rag_tenants.id")
    user_phone: Optional[str] = Field(foreign_key="users.phone")
    question: str
    normalized_query: Optional[str] = None
    retrieved_chunk_ids: List[int] = Field(default_factory=list, sa_column=Column(JSONB))
    retrieved_doc_ids: List[int] = Field(default_factory=list, sa_column=Column(JSONB))
    model: str
    prompt_version: str
    usage_tokens: Optional[int] = None
    latency_ms: Optional[int] = None
    cache_hit: bool = Field(default=False)
    error_code: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)