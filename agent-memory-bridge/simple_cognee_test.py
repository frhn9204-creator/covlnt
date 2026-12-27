"""
Simple test script for Cognee functionality.
"""
import asyncio
import cognee

async def simple_test():
    try:
        print("Cognee version:", cognee.__version__)
        
        # Test basic remember and recall using V2 API
        remember_result = cognee.remember("test_session", "This is a test content")
        print(f"Remember result: {remember_result}")
        
        recalled_data = cognee.recall("test_session")
        print(f"Recalled data: {recalled_data}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(simple_test())