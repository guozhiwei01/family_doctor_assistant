import sys
from pathlib import Path

# Add parent directory to path so we can import backend modules
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlmodel import Session, select
from backend.app.core.config import get_settings
from backend.app.core.database import get_engine
from backend.app.models.orm.rag import RagTenant, RagUserTenant
from backend.app.models.orm.user import User
from backend.app.services.user_service import _hash_password
from datetime import datetime

def fix_user(phone, password):
    print(f"🔧 Checking user {phone}...")
    
    settings = get_settings()
    engine = get_engine(settings)
    
    with Session(engine) as session:
        # 1. Check User
        user = session.exec(select(User).where(User.phone == phone)).first()
        
        salt_hex, hash_hex = _hash_password(password)
        
        if not user:
            print(f"⚠️ User not found. Creating user {phone}...")
            user = User(
                phone=phone,
                salt_hex=salt_hex,
                password_hash_hex=hash_hex,
                created_at=datetime.now(datetime.UTC).isoformat()
            )
            session.add(user)
        else:
            print(f"✅ User exists. Updating password to '{password}'...")
            user.salt_hex = salt_hex
            user.password_hash_hex = hash_hex
            session.add(user)
        
        session.commit()
        session.refresh(user)
        
        # 2. Check Tenant Association
        # Get default tenant (assume ID 1 or first available)
        tenant = session.exec(select(RagTenant)).first()
        if not tenant:
             print("❌ No tenants found! Please run init_rag.py first.")
             return

        print(f"ℹ️  Using Tenant: {tenant.name} (ID: {tenant.id})")
        
        link = session.exec(select(RagUserTenant).where(
            RagUserTenant.phone == phone,
            RagUserTenant.tenant_id == tenant.id
        )).first()
        
        if not link:
            print(f"⚠️ User not linked to tenant. Linking now...")
            link = RagUserTenant(
                phone=phone,
                tenant_id=tenant.id,
                role="user" # or admin
            )
            session.add(link)
            session.commit()
            print("✅ User linked to tenant successfully.")
        else:
            print("✅ User is already linked to this tenant.")

if __name__ == "__main__":
    if len(sys.argv) > 2:
        fix_user(sys.argv[1], sys.argv[2])
    else:
        # Default for the requested user
        fix_user("13203803103", "123456")
