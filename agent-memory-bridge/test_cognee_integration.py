"""
Comprehensive test for Cognee integration with OpenClaw.
Tests both search and memory functionality.
"""
import asyncio
import cognee
from cognee.modules.search.types import SearchType

async def test_search():
    print("\n=== Testing Search Functionality ===")
    queries = ["session", "Agent Memory Bridge", "clear-lobster"]

    for query in queries:
        print(f"\nSearching for '{query}'...")
        try:
            results = await cognee.search(query, query_type=SearchType.CHUNKS)
            print(f"  Found {len(results)} results")

            # Display top 3 results
            for i, result in enumerate(results[:3]):
                print(f"  [{i+1}] Result ID: {getattr(result, 'dataset_id', 'N/A')}")
                print(f"      Dataset: {getattr(result, 'dataset_name', 'N/A')}")

                # Try to access the search_result field
                if hasattr(result, 'search_result') and result.search_result:
                    search_result = result.search_result
                    if isinstance(search_result, list) and len(search_result) > 0:
                        if hasattr(search_result[0], 'text') and search_result[0].text:
                            text = search_result[0].text[:200]
                            print(f"      Content: {text}")
                        else:
                            print(f"      Content: {str(search_result[0])[:200]}")
                    else:
                        print(f"      Content: {str(search_result)[:200]}")
                else:
                    print(f"      Content: {str(result)[:200]}")
        except Exception as e:
            print(f"  Error: {type(e).__name__}: {e}")

async def test_memory():
    print("\n=== Testing Memory Functionality ===")

    # Test remember operation
    print("\n1. Testing 'remember' operation...")
    try:
        remember_result = cognee.remember("test_session", "This is a test memory for OpenClaw integration", {"source": "test"})
        print(f"  Remember result: {remember_result}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")

    # Test recall operation
    print("\n2. Testing 'recall' operation...")
    try:
        recalled_data = cognee.recall("test_session")
        print(f"  Recalled data: {recalled_data}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")

async def main():
    print("=== Cognee Integration Test for OpenClaw ===")

    # Test search
    await test_search()

    # Test memory
    await test_memory()

    print("\n=== All Tests Completed ===")

if __name__ == "__main__":
    asyncio.run(main())