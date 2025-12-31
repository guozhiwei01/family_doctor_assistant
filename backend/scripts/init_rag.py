import sys
from pathlib import Path

# Add parent directory to path so we can import backend modules
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlmodel import Session, select
from backend.app.core.config import get_settings
from backend.app.core.database import get_engine
from backend.app.models.orm.rag import RagTenant, RagUserTenant
from backend.app.models.orm.user import User
from datetime import datetime
from backend.app.services.user_service import _hash_password

def init_rag_data():
    """初始化 RAG 测试数据"""
    
    settings = get_settings()
    engine = get_engine(settings)
    
    try:
        with Session(engine) as session:
            # 创建测试租户 - 检查是否已存在，防止重复
            tenant = session.exec(select(RagTenant).where(RagTenant.name == "测试公司")).first()
            if not tenant:
                tenant = RagTenant(name="测试公司")
                session.add(tenant)
                session.commit()
                session.refresh(tenant)
                print(f"✅ 创建租户:{tenant.name}, ID={tenant.id}, public_id={tenant.public_id}")
            else:
                 print(f"ℹ️  租户已存在: {tenant.name}, ID={tenant.id}")

            # 创建或获取测试用户
            test_phone = "13203803103"
            user = session.exec(select(User).where(User.phone == test_phone)).first()
            
            raw_password = "123456"
            
            if not user:
                # 创建测试用户
                salt_hex, hash_hex = _hash_password(raw_password)
                
                user = User(
                    phone=test_phone,
                    salt_hex=salt_hex,
                    password_hash_hex=hash_hex,
                    created_at=datetime.now(datetime.UTC).isoformat()
                )
                session.add(user)
                session.commit()
                print(f"✅ 创建测试用户: {test_phone} (密码: {raw_password})")
            else:
                # 即使存在也更新密码，确保开发环境可用
                salt_hex, hash_hex = _hash_password(raw_password)
                user.salt_hex = salt_hex
                user.password_hash_hex = hash_hex
                session.add(user)
                session.commit()
                print(f"✅ 更新用户 {test_phone} 密码为: {raw_password}")
            
            # 创建用户-租户关联 - Check existence
            user_tenant = session.exec(select(RagUserTenant).where(
                RagUserTenant.phone == test_phone,
                RagUserTenant.tenant_id == tenant.id
            )).first()
            
            if not user_tenant:
                user_tenant = RagUserTenant(
                    phone=test_phone,
                    tenant_id=tenant.id,
                    role="admin"
                )
                session.add(user_tenant)
                session.commit()
                print(f"✅ 用户 {test_phone} 已关联到租户 {tenant.id}")
            else:
                print(f"ℹ️  用户已关联到租户")

            print(f"\n🎉 初始化完成!可以用以下账号登录:")
            print(f"   手机号: {test_phone}")
            print(f"   密码:   {raw_password}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}")
        print(f"详细信息: {str(e)}")
        import traceback
        traceback.print_exc()
        raise

if __name__ == "__main__":
    init_rag_data()
