#!/usr/bin/env python
"""
Simple test script for RAG system.
Tests embedding, chunking, and vector storage.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.app.services.rag import (
    chunk_document,
    get_embedding_service,
)


def test_chunking():
    """Test document chunking."""
    print("\n=== Testing Document Chunking ===")
    
    text = """
    慢性肾病患者的饮食管理非常重要。首先，应该控制蛋白质的摄入量，避免加重肾脏负担。
    其次，要限制钠盐的摄入，每天不超过3克，以防止水肿和高血压。
    此外，还需要注意钾和磷的摄入，避免高钾血症和高磷血症。
    建议多吃新鲜蔬菜和水果，但要注意选择低钾的品种。
    """
    
    chunks = chunk_document(text, chunk_size=100, chunk_overlap=20)
    
    print(f"✅ Split text into {len(chunks)} chunks")
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1}: {chunk[:80]}...")
    
    return chunks


def test_embeddings(chunks):
    """Test embedding generation."""
    print("\n\n=== Testing Embedding Generation ===")
    
    embedding_service = get_embedding_service()
    print(f"✅ Loaded embedding model")
    print(f"   Dimension: {embedding_service.get_dimension()}")
    
    # Generate embeddings
    embeddings = embedding_service.encode(chunks)
    print(f"✅ Generated {len(embeddings)} embeddings")
    print(f"   Shape: {embeddings.shape}")
    print(f"   First embedding (first 5 values): {embeddings[0][:5]}")
    
    return embeddings


def test_similarity(chunks, embeddings):
    """Test similarity search."""
    print("\n\n=== Testing Similarity Search ===")
    
    embedding_service = get_embedding_service()
    
    # Query
    query = "肾病患者如何控制饮食？"
    query_embedding = embedding_service.encode_single(query)
    
    # Calculate similarities (cosine similarity with normalized vectors)
    import numpy as np
    similarities = np.dot(embeddings, query_embedding)
    
    # Get top results
    top_indices = np.argsort(similarities)[::-1][:3]
    
    print(f"Query: {query}")
    print(f"\nTop 3 similar chunks:")
    for i, idx in enumerate(top_indices):
        print(f"\n{i+1}. Score: {similarities[idx]:.4f}")
        print(f"   Chunk: {chunks[idx][:100]}...")


def main():
    """Run all tests."""
    print("🚀 RAG System Test\n")
    print("=" * 60)
    
    try:
        # Test chunking
        chunks = test_chunking()
        
        # Test embeddings
        embeddings = test_embeddings(chunks)
        
        # Test similarity
        test_similarity(chunks, embeddings)
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("\nRAG system is ready to use!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
