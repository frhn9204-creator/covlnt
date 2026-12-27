#!/usr/bin/env python3
"""
Test script to verify the Agent Memory Bridge system is working
"""

import asyncio
import cognee
import os

async def test_system():
    """Test the complete system functionality"""
    print("🧪 Testing Agent Memory Bridge System")
    print("=" * 50)
    
    # Test 1: Basic Cognee functionality
    print("\n1. Testing basic Cognee functionality...")
    try:
        await cognee.reset()
        print("   ✓ Cognee reset successful")
    except Exception as e:
        print(f"   ✗ Cognee reset failed: {e}")
        return False
    
    # Test 2: Add and cognify simple content
    print("\n2. Testing add and cognify...")
    try:
        test_content = "This is a test memory for the agent memory bridge system."
        await cognee.add(test_content, metadata={"test": True, "type": "system_test"})
        await cognee.cognify()
        print("   ✓ Add and cognify successful")
    except Exception as e:
        print(f"   ✗ Add and cognify failed: {e}")
        return False
    
    # Test 3: Search functionality
    print("\n3. Testing search functionality...")
    try:
        results = await cognee.search("test memory", search_limit=3)
        print(f"   ✓ Search successful: {len(results)} results found")
        for i, result in enumerate(results):
            print(f"     Result {i+1}: {result.text[:100]}...")
    except Exception as e:
        print(f"   ✗ Search failed: {e}")
        return False
    
    # Test 4: Check datasets
    print("\n4. Checking datasets...")
    try:
        # Try to get datasets (this might fail depending on Cognee version)
        datasets = await cognee.api.v1.datasets.get_datasets()
        print(f"   ✓ Found {len(datasets)} datasets")
        for dataset in datasets[:3]:  # Show first 3
            print(f"     - {dataset.name}")
    except Exception as e:
        print(f"   ⚠ Dataset check failed (might be version specific): {e}")
    
    # Test 5: Check session files
    print("\n5. Checking session files...")
    sessions_dir = "sessions_clean"
    if os.path.exists(sessions_dir):
        session_files = [f for f in os.listdir(sessions_dir) if f.endswith(".md")]
        print(f"   ✓ Found {len(session_files)} session files")
        for f in session_files[:3]:  # Show first 3
            print(f"     - {f}")
    else:
        print("   ⚠ No sessions_clean directory found")
    
    print("\n🎉 System test completed successfully!")
    return True

if __name__ == "__main__":
    success = asyncio.run(test_system())
    if not success:
        exit(1)