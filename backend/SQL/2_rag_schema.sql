-- backend/SQL/2_rag_schema.sql
-- RAG 模块表结构（整合现有 users 表）

-- 租户表
CREATE TABLE IF NOT EXISTS rag_tenants (
    id BIGSERIAL PRIMARY KEY,
    public_id UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    corpus_version BIGINT NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 用户-租户映射表
CREATE TABLE IF NOT EXISTS rag_user_tenants (
    id BIGSERIAL PRIMARY KEY,
    phone VARCHAR NOT NULL REFERENCES users(phone) ON DELETE CASCADE,
    tenant_id BIGINT NOT NULL REFERENCES rag_tenants(id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'member',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (phone, tenant_id),
    CONSTRAINT chk_rag_user_role CHECK (role IN ('member', 'admin'))
);

-- 文档表
CREATE TABLE IF NOT EXISTS rag_documents (
    id BIGSERIAL PRIMARY KEY,
    public_id UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    tenant_id BIGINT NOT NULL REFERENCES rag_tenants(id) ON DELETE CASCADE,
    owner_phone VARCHAR NOT NULL REFERENCES users(phone) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    visibility TEXT NOT NULL DEFAULT 'tenant',
    status TEXT NOT NULL DEFAULT 'uploaded',
    error_message TEXT,
    file_path TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_rag_doc_visibility CHECK (visibility IN ('private', 'tenant')),
    CONSTRAINT chk_rag_doc_status CHECK (status IN ('uploaded', 'processing', 'ready', 'failed'))
);

-- 分块表
CREATE TABLE IF NOT EXISTS rag_chunks (
    id BIGSERIAL PRIMARY KEY,
    public_id UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    tenant_id BIGINT NOT NULL REFERENCES rag_tenants(id) ON DELETE CASCADE,
    document_id BIGINT NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (document_id, chunk_index)
);

-- FAISS 映射表
CREATE TABLE IF NOT EXISTS rag_faiss_mappings (
    tenant_id BIGINT NOT NULL REFERENCES rag_tenants(id) ON DELETE CASCADE,
    faiss_index BIGINT NOT NULL,
    chunk_id BIGINT NOT NULL REFERENCES rag_chunks(id) ON DELETE CASCADE,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (tenant_id, faiss_index)
);

-- 审计日志表
CREATE TABLE IF NOT EXISTS rag_query_logs (
    id BIGSERIAL PRIMARY KEY,
    public_id UUID UNIQUE NOT NULL DEFAULT gen_random_uuid(),
    tenant_id BIGINT NOT NULL REFERENCES rag_tenants(id) ON DELETE CASCADE,
    user_phone VARCHAR REFERENCES users(phone) ON DELETE SET NULL,
    question TEXT NOT NULL,
    normalized_query TEXT,
    retrieved_chunk_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    retrieved_doc_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    usage_tokens INT,
    latency_ms INT,
    cache_hit BOOLEAN NOT NULL DEFAULT FALSE,
    error_code TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_rag_tenants_public_id ON rag_tenants(public_id);
CREATE INDEX idx_rag_user_tenants_phone ON rag_user_tenants(phone);
CREATE INDEX idx_rag_user_tenants_tenant ON rag_user_tenants(tenant_id);
CREATE INDEX idx_rag_documents_tenant_status ON rag_documents(tenant_id, status);
CREATE INDEX idx_rag_documents_public_id ON rag_documents(public_id);
CREATE INDEX idx_rag_chunks_tenant_doc ON rag_chunks(tenant_id, document_id);
CREATE INDEX idx_rag_chunks_public_id ON rag_chunks(public_id);
CREATE INDEX idx_rag_faiss_mappings_chunk ON rag_faiss_mappings(chunk_id);
CREATE INDEX idx_rag_query_logs_tenant_time ON rag_query_logs(tenant_id, created_at DESC);

-- 触发器
CREATE OR REPLACE FUNCTION update_rag_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_rag_tenants_updated_at BEFORE UPDATE ON rag_tenants
    FOR EACH ROW EXECUTE FUNCTION update_rag_updated_at();

CREATE TRIGGER update_rag_documents_updated_at BEFORE UPDATE ON rag_documents
    FOR EACH ROW EXECUTE FUNCTION update_rag_updated_at();