"""
调试 RAG 在聊天流程中的执行情况
"""
import asyncio
from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from sqlmodel import Session, select
from backend.app.models.orm.rag import RagUserTenant

def check_rag_config():
    """检查 RAG 配置"""
    print("=" * 60)
    print("检查 RAG 配置")
    print("=" * 60)
    
    settings = Settings()
    
    print(f"\n配置项:")
    print(f"  ENABLE_RAG: {settings.enable_rag}")
    print(f"  DATABASE_URL: {settings.database_url}")
    print(f"  EMBEDDING_MODEL: {settings.EMBEDDING_MODEL}")
    print(f"  TOP_K: {settings.TOP_K}")
    print(f"  MIN_SCORE: {settings.MIN_SCORE}")
    
    if not settings.enable_rag:
        print("\n❌ ENABLE_RAG 为 False，RAG 功能未启用！")
        return False
    
    print("\n✓ ENABLE_RAG 已启用")
    return True

def check_user_tenant():
    """检查用户租户关系"""
    print("\n" + "=" * 60)
    print("检查用户租户关系")
    print("=" * 60)
    
    settings = Settings()
    engine = get_engine(settings)
    
    test_phone = "13203803103"
    
    with Session(engine) as session:
        stmt = select(RagUserTenant).where(RagUserTenant.phone == test_phone)
        user_tenant = session.exec(stmt).first()
        
        if not user_tenant:
            print(f"\n❌ 用户 {test_phone} 没有关联任何租户！")
            return False
        
        print(f"\n✓ 用户 {test_phone} 关联到租户:")
        print(f"  tenant_id: {user_tenant.tenant_id}")
        print(f"  role: {user_tenant.role}")
        
        return True

def check_documents():
    """检查文档和分块"""
    print("\n" + "=" * 60)
    print("检查文档和分块")
    print("=" * 60)
    
    settings = Settings()
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # 检查文档
        from backend.app.models.orm.rag import RagDocument, RagChunk
        
        docs = session.exec(select(RagDocument)).all()
        print(f"\n文档数量: {len(docs)}")
        for doc in docs:
            print(f"  - ID {doc.id}: {doc.name} (status: {doc.status})")
        
        # 检查分块
        chunks = session.exec(select(RagChunk)).all()
        print(f"\n分块数量: {len(chunks)}")
        
        if len(docs) == 0 or len(chunks) == 0:
            print("\n❌ 没有文档或分块！")
            return False
        
        print("\n✓ 文档和分块存在")
        return True

def check_vector_store():
    """检查向量存储"""
    print("\n" + "=" * 60)
    print("检查向量存储")
    print("=" * 60)
    
    settings = Settings()
    engine = get_engine(settings)
    
    with Session(engine) as session:
        from backend.app.models.orm.rag import RagFaissMapping
        
        mappings = session.exec(select(RagFaissMapping)).all()
        print(f"\nFAISS 映射数量: {len(mappings)}")
        
        if len(mappings) == 0:
            print("\n❌ 没有 FAISS 向量映射！")
            return False
        
        print("\n✓ FAISS 向量映射存在")
        
        # 检查 FAISS 索引文件
        import os
        faiss_dir = settings.FAISS_BASE_DIR / "tenant_1"
        if faiss_dir.exists():
            files = list(faiss_dir.glob("*"))
            print(f"\nFAISS 索引文件:")
            for f in files:
                print(f"  - {f.name}")
        else:
            print(f"\n⚠ FAISS 目录不存在: {faiss_dir}")
        
        return True

async def test_chat_with_rag():
    """测试聊天时 RAG 是否被调用"""
    print("\n" + "=" * 60)
    print("测试聊天流程中的 RAG")
    print("=" * 60)
    
    from backend.app.services.chat_service import _retrieve_rag_context
    from backend.app.core.config import Settings
    from backend.app.core.database import get_engine
    from sqlmodel import Session
    
    settings = Settings()
    
    if not settings.enable_rag:
        print("\n❌ ENABLE_RAG=False，跳过测试")
        return
    
    engine = get_engine(settings)
    
    with Session(engine) as session:
        test_question = "肾病指南"
        tenant_id = 1
        
        print(f"\n测试问题: {test_question}")
        print(f"租户 ID: {tenant_id}")
        
        try:
            contexts, count = _retrieve_rag_context(
                settings=settings,
                session=session,
                tenant_id=tenant_id,
                question=test_question,
            )
            
            print(f"\n✓ RAG 检索成功！")
            print(f"  检索到 {count} 个分块")
            
            if contexts:
                print(f"\n前 2 个分块预览:")
                for i, ctx in enumerate(contexts[:2], 1):
                    preview = ctx[:100].replace('\n', ' ')
                    print(f"  [{i}] {preview}...")
            
        except Exception as e:
            print(f"\n❌ RAG 检索失败: {e}")
            import traceback
            traceback.print_exc()

def main():
    print("\n" + "=" * 60)
    print("RAG 聊天集成诊断工具")
    print("=" * 60)
    
    # 检查各个组件
    checks = [
        ("配置", check_rag_config),
        ("用户租户", check_user_tenant),
        ("文档分块", check_documents),
        ("向量存储", check_vector_store),
    ]
    
    all_passed = True
    for name, check_func in checks:
        try:
            if not check_func():
                all_passed = False
        except Exception as e:
            print(f"\n❌ {name}检查失败: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    # 测试 RAG 检索
    asyncio.run(test_chat_with_rag())
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有检查通过！")
        print("\n如果聊天时仍未触发 RAG，请检查:")
        print("1. 后端服务是否真的重启了（查看启动时间）")
        print("2. 前端是否连接到正确的后端地址")
        print("3. 查看后端日志中是否有 'Retrieved X chunks' 的输出")
    else:
        print("❌ 部分检查未通过，请修复上述问题")
    print("=" * 60)

if __name__ == "__main__":
    main()
