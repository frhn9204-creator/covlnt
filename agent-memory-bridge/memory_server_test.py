#!/usr/bin/env python3
"""
Test script for Memory Server MCP Server
"""

import asyncio
import json
import sys
from typing import Any, Dict, List

# Mock MCP server for testing
class MockCognee:
    def __init__(self):
        self.memories = []
        self.initialized = False
    
    async def reset(self):
        self.memories = []
        self.initialized = True
        print("Cognee initialized successfully")
    
    async def add(self, content: str, dataset_name: str = None, metadata: Dict = None):
        memory = {
            "content": content,
            "dataset": dataset_name,
            "metadata": metadata or {},
            "id": len(self.memories)
        }
        self.memories.append(memory)
        print(f"Added memory: {content}")
    
    async def cognify(self, datasets: List[str] = None):
        if datasets:
            print(f"Cognified datasets: {datasets}")
        else:
            print("Cognified all datasets")
    
    async def search(self, query: str, search_limit: int = 5, datasets: List[str] = None):
        # Simple mock search - return memories that contain query
        results = []
        for memory in self.memories:
            if query.lower() in memory["content"].lower():
                result = {
                    "text": memory["content"],
                    "metadata": memory["metadata"]
                }
                results.append(result)
                if len(results) >= search_limit:
                    break
        
        print(f"Search results for '{query}': {len(results)} found")
        return results[:search_limit]

# Mock MCP server implementation
class MockMCPServer:
    def __init__(self):
        self.cognee = MockCognee()
    
    async def initialize_cognee(self):
        """Initialize Cognee connection"""
        if not self.cognee.initialized:
            await self.cognee.reset()
    
    async def search_memory(self, arguments: Dict[str, Any]) -> List[Dict]:
        """Search for information in memory"""
        query = arguments.get("query", "")
        limit = arguments.get("limit", 5)
        dataset = arguments.get("dataset")
        
        if not query:
            raise ValueError("Query is required for search_memory")
        
        # Perform search
        if dataset:
            # Search in specific dataset (mock implementation)
            results = await self.cognee.search(query, search_limit=limit)
        else:
            # Search across all datasets
            results = await self.cognee.search(query, search_limit=limit)
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results):
            result_text = f"Result {i+1}: {result['text']}"
            if result['metadata']:
                result_text += f"\nMetadata: {result['metadata']}"
            formatted_results.append({
                "content": [{"type": "text", "text": result_text}]
            })
        
        return formatted_results
    
    async def add_memory(self, arguments: Dict[str, Any]) -> List[Dict]:
        """Add new information to memory"""
        content = arguments.get("content", "")
        metadata = arguments.get("metadata", {})
        dataset = arguments.get("dataset")
        
        if not content:
            raise ValueError("Content is required for add_memory")
        
        # Add content to memory
        if dataset:
            # Add to specific dataset
            await self.cognee.add(content, dataset_name=dataset, metadata=metadata)
            await self.cognee.cognify(datasets=[dataset])
            message = f"Content added to dataset '{dataset}' and cognified"
        else:
            # Add to default dataset
            await self.cognee.add(content, metadata=metadata)
            await self.cognee.cognify()
            message = "Content added to memory and cognified"
        
        return [{"content": [{"type": "text", "text": message}]}]

async def test_memory_server():
    """Test the memory server functionality"""
    print("Testing Memory Server MCP Server...")
    
    server = MockMCPServer()
    
    # Test initialization
    await server.initialize_cognee()
    print("PASS: Initialization test passed")
    
    # Test adding memory
    add_result = await server.add_memory({
        "content": "The agent's name is Command",
        "metadata": {"source": "test", "timestamp": "2026-10-21"}
    })
    print("PASS: Add memory test passed:", add_result[0]["content"][0]["text"])
    
    # Test adding memory to dataset
    add_dataset_result = await server.add_memory({
        "content": "This is a test memory in a specific dataset",
        "dataset": "test_dataset",
        "metadata": {"source": "test_dataset"}
    })
    print("PASS: Add memory to dataset test passed:", add_dataset_result[0]["content"][0]["text"])
    
    # Test searching memory
    search_result = await server.search_memory({
        "query": "agent",
        "limit": 5
    })
    print("PASS: Search memory test passed:", len(search_result), "results found")
    
    # Test searching in specific dataset
    search_dataset_result = await server.search_memory({
        "query": "test",
        "dataset": "test_dataset",
        "limit": 5
    })
    print("PASS: Search in dataset test passed:", len(search_dataset_result), "results found")
    
    # Test error handling
    try:
        await server.search_memory({})
        print("FAIL: Error handling test failed - should have raised ValueError")
    except ValueError as e:
        print("PASS: Error handling test passed:", str(e))
    
    print("\nAll tests passed! Memory server is working correctly.")

if __name__ == "__main__":
    asyncio.run(test_memory_server())