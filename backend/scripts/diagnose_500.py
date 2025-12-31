"""
Comprehensive diagnostic script for debugging 500 Internal Server Errors.
Tests database connection, model loading, FAISS initialization, and RAG service.
"""

import sys
import os
from pathlib import Path
import traceback
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add project root
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))

def test_imports():
    """Test if all required modules can be imported."""
    print("\n" + "="*60)
    print("🔍 TEST 1: Module Imports")
    print("="*60)
    
    try:
        from sqlmodel import Session, select
        print("✅ SQLModel imported successfully")
    except Exception as e:
        print(f"❌ SQLModel import failed: {e}")
        return False
    
    try:
        from backend.app.core.config import get_settings
        print("✅ Config imported successfully")
    except Exception as e:
        print(f"❌ Config import failed: {e}")
        return False
    
    try:
        from backend.app.core.database import get_engine
        print("✅ Database imported successfully")
    except Exception as e:
        print(f"❌ Database import failed: {e}")
        return False
    
    return True

def test_settings():
    """Test settings initialization."""
    print("\n" + "="*60)
    print("🔍 TEST 2: Settings")
    print("="*60)
    
    try:
        from backend.app.core.config import get_settings
        settings = get_settings()
        
        print(f"✅ Settings loaded successfully")
        print(f"   - Embedding Model: {settings.EMBEDDING_MODEL}")
        print(f"   - Chunk Size: {settings.CHUNK_SIZE}")
        print(f"   - Chunk Overlap: {settings.CHUNK_OVERLAP}")
        print(f"   - Top K: {settings.TOP_K}")
        print(f"   - FAISS Base Dir: {settings.FAISS_BASE_DIR}")
        
        # Check if FAISS directory exists
        faiss_dir = Path(settings.FAISS_BASE_DIR)
        if faiss_dir.exists():
            print(f"✅ FAISS directory exists: {faiss_dir}")
            print(f"   - Contents: {list(faiss_dir.iterdir())}")
        else:
            print(f"⚠️  FAISS directory does not exist: {faiss_dir}")
            print(f"   - Creating directory...")
            faiss_dir.mkdir(parents=True, exist_ok=True)
            print(f"✅ Directory created")
        
        return settings
        
    except Exception as e:
        print(f"❌ Settings failed: {e}")
        traceback.print_exc()
        return None

def test_database(settings):
    """Test database connection."""
    print("\n" + "="*60)
    print("🔍 TEST 3: Database Connection")
    print("="*60)
    
    try:
        from backend.app.core.database import get_engine
        from sqlmodel import Session, text
        
        engine = get_engine(settings)
        print("✅ Database engine created")
        
        with Session(engine) as session:
            # Try a simple query
            result = session.exec(text("SELECT 1")).first()
            print(f"✅ Database connection successful: {result}")
            
        return engine
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        traceback.print_exc()
        return None

def test_embedding_service(settings):
    """Test embedding service initialization."""
    print("\n" + "="*60)
    print("🔍 TEST 4: Embedding Service")
    print("="*60)
    
    try:
        from backend.app.services.rag import get_embedding_service
        
        print(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        print("⏳ This may take a while if downloading model for first time...")
        
        embedding_service = get_embedding_service(settings.EMBEDDING_MODEL)
        print(f"✅ Embedding service initialized")
        print(f"   - Dimension: {embedding_service.get_dimension()}")
        
        # Test encoding
        test_text = "This is a test sentence."
        embedding = embedding_service.encode_single(test_text)
        print(f"✅ Test encoding successful")
        print(f"   - Embedding shape: {len(embedding)}")
        
        return embedding_service
        
    except Exception as e:
        print(f"❌ Embedding service failed: {e}")
        traceback.print_exc()
        return None

def test_vector_store(settings, embedding_service):
    """Test vector store initialization."""
    print("\n" + "="*60)
    print("🔍 TEST 5: Vector Store (FAISS)")
    print("="*60)
    
    try:
        from backend.app.services.rag import VectorStoreManager
        
        dimension = embedding_service.get_dimension()
        print(f"Initializing FAISS with dimension: {dimension}")
        
        vector_store = VectorStoreManager(
            settings=settings,
            dimension=dimension,
        )
        print(f"✅ Vector store initialized")
        
        return vector_store
        
    except Exception as e:
        print(f"❌ Vector store initialization failed: {e}")
        traceback.print_exc()
        return None

def test_rag_service(settings, engine):
    """Test RAG service initialization."""
    print("\n" + "="*60)
    print("🔍 TEST 6: RAG Service")
    print("="*60)
    
    try:
        from backend.app.services.rag_service import RAGService
        from sqlmodel import Session
        
        print("Initializing RAG Service (This combines all previous tests)...")
        
        with Session(engine) as session:
            service = RAGService(settings, session)
            print("✅ RAG Service initialized successfully")
            
            # Test listing documents
            print("\nTesting document listing for tenant 1...")
            docs = service.list_documents(tenant_id=1)
            print(f"✅ List documents successful")
            print(f"   - Found {len(docs)} documents")
            
            for i, doc in enumerate(docs[:3], 1):  # Show first 3
                print(f"   {i}. {doc.name} ({doc.status})")
            
            return service
            
    except Exception as e:
        print(f"❌ RAG Service initialization failed: {e}")
        traceback.print_exc()
        return None

def test_api_simulation(settings, engine):
    """Simulate an API request to identify where 500 error occurs."""
    print("\n" + "="*60)
    print("🔍 TEST 7: API Request Simulation")
    print("="*60)
    
    try:
        from backend.app.services.rag_service import RAGService
        from sqlmodel import Session, select
        from backend.app.models.orm.rag import RagUserTenant
        
        test_phone = "13203802303"  # From your screenshot
        test_tenant_id = 1
        
        print(f"Simulating API request for phone: {test_phone}, tenant: {test_tenant_id}")
        
        with Session(engine) as session:
            # Check if user-tenant relationship exists
            stmt = select(RagUserTenant).where(
                RagUserTenant.phone == test_phone,
                RagUserTenant.tenant_id == test_tenant_id,
            )
            user_tenant = session.exec(stmt).first()
            
            if not user_tenant:
                print(f"⚠️  User-tenant relationship not found")
                print(f"   Creating test relationship...")
                # This might be the issue!
            else:
                print(f"✅ User-tenant relationship exists")
                print(f"   - Role: {user_tenant.role}")
            
            # Try to create RAG service (this is where 500 might occur)
            print("\nCreating RAG service instance...")
            service = RAGService(settings, session)
            print("✅ RAG service created in API context")
            
    except Exception as e:
        print(f"❌ API simulation failed: {e}")
        print("\n⚠️  THIS IS LIKELY WHERE THE 500 ERROR OCCURS!")
        traceback.print_exc()
        return False
    
    return True

def main():
    """Run all diagnostic tests."""
    print("\n" + "="*60)
    print("🚀 STARTING COMPREHENSIVE DIAGNOSTICS")
    print("="*60)
    print(f"Project root: {project_root}")
    print(f"Python: {sys.version}")
    print(f"Current directory: {os.getcwd()}")
    
    # Run tests in sequence
    if not test_imports():
        print("\n❌ Failed at imports. Please install dependencies.")
        return
    
    settings = test_settings()
    if not settings:
        print("\n❌ Failed at settings initialization.")
        return
    
    engine = test_database(settings)
    if not engine:
        print("\n❌ Failed at database connection.")
        return
    
    embedding_service = test_embedding_service(settings)
    if not embedding_service:
        print("\n❌ Failed at embedding service. This is likely the 500 error cause!")
        print("\n💡 SOLUTION:")
        print("   1. Check if model files are corrupted")
        print("   2. Try clearing cache and re-downloading:")
        print(f"      rm -rf ~/.cache/huggingface")
        print("   3. Check internet connection for model download")
        print("   4. Try a different embedding model in config")
        return
    
    vector_store = test_vector_store(settings, embedding_service)
    if not vector_store:
        print("\n❌ Failed at vector store initialization.")
        return
    
    service = test_rag_service(settings, engine)
    if not service:
        print("\n❌ Failed at RAG service initialization.")
        return
    
    # Final API simulation test
    test_api_simulation(settings, engine)
    
    print("\n" + "="*60)
    print("✅ ALL DIAGNOSTICS COMPLETED")
    print("="*60)
    print("\nIf you saw any failures above, those are the likely causes of the 500 error.")

if __name__ == "__main__":
    main()
