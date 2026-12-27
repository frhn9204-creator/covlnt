"""
Test Cognee functionality within the virtual environment.
"""
import asyncio
import cognee
from cognee.modules.search.types import SearchType

async def test_cognee_basic():
    try:
        print("Cognee version:", cognee.__version__)
        
        # Test basic search functionality
        results = await cognee.search("test", query_type=SearchType.CHUNKS)
        print(f"Search results found: {len(results)}")
        
        # Test memory operations
        remember_result = cognee.remember("test_session", "This is a test content", "test_metadata")
        print(f"Remember result: {remember_result}")
        
        recalled_data = cognee.recall("test_session")
        print(f"Recalled data: {recalled_data}")
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_cognee_basic())