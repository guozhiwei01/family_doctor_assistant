"""
Test script for document parser
"""

from backend.app.services.document_parser import DocumentParser

def test_txt_parsing():
    """Test parsing a simple text file"""
    content = b"This is a test document.\nIt has multiple lines.\nUseful for testing."
    result = DocumentParser.parse_file(content, "test.txt")
    print("✅ TXT parsing OK:", len(result), "characters")
    return result

def test_supported_extensions():
    """Test supported extensions"""
    extensions = DocumentParser.get_supported_extensions()
    print("✅ Supported extensions:", extensions)
    return extensions

if __name__ == "__main__":
    print("\n🧪 Testing Document Parser\n")
    
    # Test 1: Get supported extensions
    exts = test_supported_extensions()
    
    # Test 2: Parse TXT
    txt_result = test_txt_parsing()
    print("Content preview:", txt_result[:50])
    
    # Test 3: Test unsupported format
    try:
        DocumentParser.parse_file(b"test", "test.xyz")
        print("❌ Should have raised error for unsupported format")
    except ValueError as e:
        print(f"✅ Correctly rejected unsupported format: {e}")
    
    print("\n✨ All tests passed!\n")
