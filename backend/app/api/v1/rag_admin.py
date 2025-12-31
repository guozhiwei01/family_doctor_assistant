"""
Additional RAG endpoints for tenant administration.
Extended from rag.py to add tenant CRUD operations.
"""

from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select
from datetime import datetime

from backend.app.api.v1.deps import require_auth_phone
from backend.app.core.database import get_engine
from backend.app.models.orm.rag import RagTenant, RagUserTenant
from pydantic import BaseModel


class TenantCreateRequest(BaseModel):
    """Request to create a new tenant."""
    name: str
    

class TenantUpdateRequest(BaseModel):
    """Request to update an existing tenant."""
    name: str | None = None


class TenantDetailResponse(BaseModel):
    """Detailed tenant information."""
    id: int
    public_id: str
    name: str
    corpus_version: int
    created_at: str
    updated_at: str
    user_count: int = 0
    
    
class TenantListResponse(BaseModel):
    """List of tenants."""
    items: List[TenantDetailResponse]
    total: int


# Create additional router for admin endpoints
admin_router = APIRouter(prefix="/rag/admin", tags=["rag-admin"])


def _require_settings(request: Request):
    """Get settings from app state."""
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        raise HTTPException(status_code=500, detail="Settings not initialized")
    return settings


# ========== Tenant Management (Admin) ==========

@admin_router.get("/tenants", response_model=TenantListResponse)
async def list_all_tenants(
    request: Request,
    limit: int = 100,
    auth_phone: str = Depends(require_auth_phone),
) -> TenantListResponse:
    """
    List all tenants (admin function).
    
    TODO: Add proper admin role verification.
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Get all tenants
        stmt = select(RagTenant).limit(limit)
        tenants = session.exec(stmt).all()
        
        # Get user count for each tenant
        tenant_details = []
        for tenant in tenants:
            user_count_stmt = select(RagUserTenant).where(
                RagUserTenant.tenant_id == tenant.id
            )
            user_count = len(session.exec(user_count_stmt).all())
            
            tenant_details.append(TenantDetailResponse(
                id=tenant.id,
                public_id=str(tenant.public_id),
                name=tenant.name,
                corpus_version=tenant.corpus_version,
                created_at=tenant.created_at.isoformat(),
                updated_at=tenant.updated_at.isoformat(),
                user_count=user_count,
            ))
        
        return TenantListResponse(
            items=tenant_details,
            total=len(tenant_details),
        )


@admin_router.post("/tenants", response_model=TenantDetailResponse)
async def create_tenant(
    payload: TenantCreateRequest,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
) -> TenantDetailResponse:
    """
    Create a new tenant (admin function).
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # Create new tenant
        tenant = RagTenant(
            name=payload.name,
            corpus_version=1,
        )
        session.add(tenant)
        session.commit()
        session.refresh(tenant)
        
        # Get user count (will be 0 for new tenant)
        return TenantDetailResponse(
            id=tenant.id,
            public_id=str(tenant.public_id),
            name=tenant.name,
            corpus_version=tenant.corpus_version,
            created_at=tenant.created_at.isoformat(),
            updated_at=tenant.updated_at.isoformat(),
            user_count=0,
        )


@admin_router.put("/tenants/{tenant_id}", response_model=TenantDetailResponse)
async def update_tenant(
    tenant_id: int,
    payload: TenantUpdateRequest,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
) -> TenantDetailResponse:
    """
    Update a tenant (admin function).
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        tenant = session.get(RagTenant, tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        # Update fields
        if payload.name is not None:
            tenant.name = payload.name
        
        tenant.updated_at = datetime.utcnow()
        session.add(tenant)
        session.commit()
        session.refresh(tenant)
        
        # Get user count
        user_count_stmt = select(RagUserTenant).where(
            RagUserTenant.tenant_id == tenant.id
        )
        user_count = len(session.exec(user_count_stmt).all())
        
        return TenantDetailResponse(
            id=tenant.id,
            public_id=str(tenant.public_id),
            name=tenant.name,
            corpus_version=tenant.corpus_version,
            created_at=tenant.created_at.isoformat(),
            updated_at=tenant.updated_at.isoformat(),
            user_count=user_count,
        )


@admin_router.delete("/tenants/{tenant_id}")
async def delete_tenant(
    tenant_id: int,
    request: Request,
    auth_phone: str = Depends(require_auth_phone),
):
    """
    Delete a tenant (admin function).
    
    Note: This will fail if there are associated documents or users.
    Consider implementing cascade delete or soft delete in production.
    """
    settings = _require_settings(request)
    engine = get_engine(settings)
    
    with Session(engine) as session:
        tenant = session.get(RagTenant, tenant_id)
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        # Check for associated users
        user_stmt = select(RagUserTenant).where(RagUserTenant.tenant_id == tenant_id)
        users = session.exec(user_stmt).all()
        
        if users:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot delete tenant with {len(users)} associated users. Remove users first."
            )
        
        # TODO: Check for associated documents
        
        session.delete(tenant)
        session.commit()
        
        return {"message": "Tenant deleted successfully"}
