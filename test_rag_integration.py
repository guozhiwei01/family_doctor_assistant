"""
测试 RAG 集成到聊天流程的功能
"""
import asyncio
from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from backend.app.services.chat_service import _retrieve_rag_context
from sqlmodel import Session

async def test_rag_retrieval():
    """测试 RAG 检索功能"""
    print("=" * 60)
    print("测试 RAG 检索集成")
    print("=" * 60)
    
    # 加载配置
    settings = Settings()
    print(f"\n✓ 配置加载成功")
    print(f"  - ENABLE_RAG: {settings.enable_rag}")
    print(f"  - EMBEDDING_MODEL: {settings.EMBEDDING_MODEL}")
    print(f"  - TOP_K: {settings.TOP_K}")
    print(f"  - MIN_SCORE: {settings.MIN_SCORE}")
    
    # 获取数据库连接
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # 测试查询
        test_queries = [
            "肾病指南",
            "肾病饮食",
            "蛋白质摄入",
            "低盐饮食",
        ]
        
        tenant_id = 1
        
        for query in test_queries:
            print(f"\n{'=' * 60}")
            print(f"查询: {query}")
            print(f"{'=' * 60}")
            
            try:
                contexts, count = _retrieve_rag_context(
                    settings=settings,
                    session=session,
                    tenant_id=tenant_id,
                    question=query,
                )
                
                print(f"✓ 检索成功！找到 {count} 个相关分块")
                
                if contexts:
                    for i, ctx in enumerate(contexts[:2], 1):  # 只显示前2个
                        preview = ctx[:100].replace('\n', ' ')
                        print(f"\n  [{i}] {preview}...")
                else:
                    print("  ⚠ 未找到相关内容")
                    
            except Exception as e:
                print(f"✗ 检索失败: {e}")
                import traceback
                traceback.print_exc()
    
    print(f"\n{'=' * 60}")
    print("测试完成！")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    asyncio.run(test_rag_retrieval())
