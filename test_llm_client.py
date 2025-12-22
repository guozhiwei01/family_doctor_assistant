#!/usr/bin/env python
"""
Test script to verify multi-provider LLM client configuration.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.config import get_settings
from app.services.llm_client import create_llm_client


async def test_client():
    """Test creating and using the LLM client."""
    print("Loading settings...")
    settings = get_settings()
    
    print(f"Provider: {settings.llm_provider}")
    print(f"Timeout: {settings.llm_timeout}s")
    print(f"Max Retries: {settings.llm_max_retries}")
    
    print("\nCreating LLM client...")
    try:
        client = create_llm_client(settings)
        print(f"✓ Successfully created {client.provider} client")
        print(f"✓ Model: {client.resolve_model(None)}")
        
        # Test a simple chat
        print("\nTesting chat completion...")
        messages = [{"role": "user", "content": "Say hello in one word"}]
        response = await client.chat(
            messages=messages,
            stream=False,
            model=None,
            temperature=0.3,
            request_id="test-001"
        )
        print(f"✓ Response: {response}")
        
        # Cleanup
        await client.aclose()
        print("\n✓ All tests passed!")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(test_client())
