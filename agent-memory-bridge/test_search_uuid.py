"""Test Cognee search using dataset UUID."""
import asyncio
import cognee
from cognee.modules.search.types import SearchType

async def test_search():
    print("Testing search with dataset UUID...")
    try:
        results = await cognee.search(
            query_text="session", 
            query_type=SearchType.CHUNKS
        )
        print(f"Found {len(results)} results")
        for i, result in enumerate(results[:3]):  # Show top 3 results
            print(f"[{i+1}] Result ID: {getattr(result, 'dataset_id', 'N/A')}")
            print(f"    Dataset: {getattr(result, 'dataset_name', 'N/A')}")
            if hasattr(result, 'search_result') and result.search_result:
                search_result = result.search_result
                if isinstance(search_result, list) and len(search_result) > 0:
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
        print(f"Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_search())