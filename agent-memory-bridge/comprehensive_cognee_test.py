"""
Comprehensive test script for Cognee integration with OpenClaw.
Tests memory operations and search functionality.
"""
import asyncio
import cognee
from cognee.api.v1 import remember, recall, forget
from cognee.modules.search.types import SearchType

async def test_memory_operations():
    """Test memory operations (remember, recall, forget)."""
    print("\n=== Testing Memory Operations ===")

    try:
        # Test remember
        print("\n1. Testing remember()...")
        remember_result = remember("test_session_1", "This is a test content for Cognee integration")
        print(f"   Remember result: {remember_result}")

        # Test recall
        print("\n2. Testing recall()...")
        recalled_data = recall("test_session_1")
        print(f"   Recalled data: {recalled_data}")

        # Test forget
        print("\n3. Testing forget()...")
        forget_result = forget("test_session_1")
        print(f"   Forget result: {forget_result}")

        # Test recall after forget
        print("\n4. Testing recall after forget()...")
        recalled_after_forget = recall("test_session_1")
        print(f"   Recalled after forget: {recalled_after_forget}")

        print("\n✓ Memory operations completed successfully")
        return True

    except Exception as e:
        print(f"\n✗ Error in memory operations: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_search_operations():
    """Test search operations."""
    print("\n=== Testing Search Operations ===")

    try:
        # Test CHUNKS search
        print("\n1. Testing CHUNKS search...")
        results = await cognee.search("test", query_type=SearchType.CHUNKS)
        print(f"   Found {len(results)} results")

        # Test GRAPH_COMPLETION search
        print("\n2. Testing GRAPH_COMPLETION search...")
        graph_results = await cognee.search("test", query_type=SearchType.GRAPH_COMPLETION)
        print(f"   Found {len(graph_results)} results")

        print("\n✓ Search operations completed successfully")
        return True

    except Exception as e:
        print(f"\n✗ Error in search operations: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_cognee_version():
    """Test Cognee version and basic information."""
    print("\n=== Testing Cognee Version ===")
    try:
        print(f"Cognee version: {cognee.__version__}")
        print(f"Database path: {cognee.__dict__.get('database_path', 'N/A')}")
        print("\n✓ Version check completed successfully")
        return True
    except Exception as e:
        print(f"\n✗ Error in version check: {e}")
        return False

async def main():
    """Run all tests."""
    print("=" * 60)
    print("COMPREHENSIVE COGNEE INTEGRATION TEST")
    print("=" * 60)

    results = {
        "version": False,
        "memory": False,
        "search": False
    }

    # Test version
    results["version"] = await test_cognee_version()

    # Test memory operations
    results["memory"] = await test_memory_operations()

    # Test search operations
    results["search"] = await test_search_operations()

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for test_name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name.upper()}: {status}")

    all_passed = all(results.values())
    if all_passed:
        print("\n✓ All tests passed! Cognee is successfully integrated with OpenClaw.")
    else:
        print("\n✗ Some tests failed. Please review the errors above.")

    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())