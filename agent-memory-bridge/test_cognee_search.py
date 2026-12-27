"""Test Cognee search with CHUNKS (no LLM completion) to avoid timeout."""
import asyncio
import cognee
from cognee.modules.search.types import SearchType

async def test_search():
    print("Testing Cognee search with CHUNKS (no LLM completion)...")

    # Use CHUNKS search which doesn't require LLM completion
    query_type = SearchType.CHUNKS

    queries = ["session", "Agent Memory Bridge", "clear-lobster"]

    for q in queries:
        print(f"\nSearching for '{q}'...")
        try:
            results = await cognee.search(q, query_type=query_type)
            print(f"  Found {len(results)} results")
            for i, result in enumerate(results[:3]):  # Show top 3 results
                print(f"  [{i+1}] Result ID: {getattr(result, 'dataset_id', 'N/A')}")
                print(f"    Dataset: {getattr(result, 'dataset_name', 'N/A')}")
                
                # Try to access the search_result field
                if hasattr(result, 'search_result') and result.search_result:
                    search_result = result.search_result
                    if isinstance(search_result, list) and len(search_result) > 0:
                        # Print the first chunk's content if available
                        if hasattr(search_result[0], 'text') and search_result[0].text:
                            text = search_result[0].text[:200]
                            print(f"    Content: {text}")
                        else:
                            print(f"    Content: {str(search_result[0])[:200]}")
                    else:
                        print(f"    Content: {str(search_result)[:200]}")
                else:
                    print(f"    Content: {str(result)[:200]}")
        except Exception as e:
            print(f"  Error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

    print("\n=== Done ===")

if __name__ == "__main__":
    asyncio.run(test_search())