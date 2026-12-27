"""
Test basic Cognee functionality.
"""
import sys
import os

# Add user site-packages to the path
user_site_packages = os.path.expanduser('~\AppData\Roaming\Python\Python312\site-packages')
sys.path.insert(0, user_site_packages)

try:
    import cognee
    print("Cognee imported successfully!")
    
    # Test basic Cognee functionality
    from cognee.modules.search.types import SearchType
    import asyncio
    
    async def test_search():
        try:
            # Test search with a simple query
            results = await cognee.search("test", query_type=SearchType.CHUNKS)
            print(f"Search results: {len(results)} found")
        except Exception as e:
            print(f"Error during search: {e}")
    
    asyncio.run(test_search())
    
except ImportError as e:
    print(f"Failed to import Cognee: {e}")
    
except Exception as e:
    print(f"An error occurred: {e}")