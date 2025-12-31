"""
测试 RAG 查询日志记录功能
"""
from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from backend.app.services.rag_service import RAGService
from sqlmodel import Session

def test_log_query():
    settings = Settings()
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # 先执行一次检索
        rag_service = RAGService(settings, session)
        
        print("执行 RAG 检索...")
        retrieved = rag_service.retrieve(
            tenant_id=1,
            query="肾病指南",
            top_k=settings.TOP_K,
            min_score=settings.MIN_SCORE,
        )
        
        print(f"检索到 {len(retrieved)} 个分块")
        
        if retrieved:
            print("\n尝试记录查询日志...")
            try:
                log = rag_service.log_query(
                    tenant_id=1,
                    user_phone="13203803103",
                    question="肾病指南测试",
                    retrieved_chunks=retrieved,
                    model="deepseek-chat",
                    prompt_version="v1.0",
                )
                print(f"✓ 日志记录成功！Log ID: {log.id}")
                
                # 验证日志
                from backend.app.models.orm.rag import RagQueryLog
                from sqlmodel import select
                
                stmt = select(RagQueryLog).where(RagQueryLog.id == log.id)
                saved_log = session.exec(stmt).first()
                
                if saved_log:
                    print(f"\n验证日志记录:")
                    print(f"  ID: {saved_log.id}")
                    print(f"  问题: {saved_log.question}")
                    print(f"  检索分块数: {len(retrieved)}")
                    print(f"  创建时间: {saved_log.created_at}")
                else:
                    print("❌ 日志记录未找到")
                    
            except Exception as e:
                print(f"❌ 日志记录失败: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("❌ 没有检索到分块")

if __name__ == "__main__":
    test_log_query()
