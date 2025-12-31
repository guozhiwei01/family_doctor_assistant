"""
快速检查 RAG 是否被触发
"""
from backend.app.core.config import Settings
from backend.app.core.database import get_engine
from sqlmodel import Session

def check_latest():
    settings = Settings()
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # 检查最新的聊天记录
        result = session.execute("""
            SELECT id, user_message, created_at 
            FROM chats 
            WHERE phone = '13203803103' 
            ORDER BY created_at DESC 
            LIMIT 3
        """)
        
        print("最新聊天记录:")
        for row in result:
            print(f"  ID {row[0]}: {row[1][:50]}... ({row[2]})")
        
        # 检查 RAG 查询日志
        result = session.execute("""
            SELECT id, question, created_at 
            FROM rag_query_logs 
            ORDER BY created_at DESC 
            LIMIT 3
        """)
        
        print("\nRAG 查询日志:")
        rows = list(result)
        if not rows:
            print("  ❌ 无记录")
        else:
            for row in rows:
                print(f"  ID {row[0]}: {row[1][:50]}... ({row[2]})")

if __name__ == "__main__":
    check_latest()
