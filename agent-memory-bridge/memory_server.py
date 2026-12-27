#!/usr/bin/env python3
"""
Memory Server - MCP Server for Agent Memory Bridge
Provides search_memory and add_memory tools for accessing Cognee memory
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
import cognee

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("memory-server")

# Create MCP server
server = Server("memory-server")

# Global variable to track initialization
initialized = False

async def initialize_cognee():
    """Initialize Cognee connection"""
    global initialized
    if not initialized:
        try:
            await cognee.reset()
            logger.info("Cognee initialized successfully")
            initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize Cognee: {e}")
            raise

@server.list_tools()
async def list_tools() -> List[Dict]:
    """List available tools"""
    return [
        {
            "name": "search_memory",
            "description": "Search for information in the agent's memory using semantic search",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to find relevant information"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 5)",
                        "default": 5
                    },
                    "dataset": {
                        "type": "string",
                        "description": "Specific dataset to search in (optional)"
                    }
                },
                "required": ["query"]
            }
        },
        {
            "name": "add_memory",
            "description": "Add new information to the agent's memory",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The content to add to memory"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Optional metadata associated with the memory",
                        "default": {}
                    },
                    "dataset": {
                        "type": "string",
                        "description": "Dataset name to add the memory to (optional)"
                    }
                },
                "required": ["content"]
            }
        }
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[Dict]:
    """Handle tool calls"""
    try:
        # Initialize Cognee if needed
        await initialize_cognee()
        
        if name == "search_memory":
            return await search_memory(arguments)
        elif name == "add_memory":
            return await add_memory(arguments)
        else:
            raise ValueError(f"Unknown tool: {name}")
            
    except Exception as e:
        logger.error(f"Error in tool call {name}: {e}")
        return [{"content": [{"type": "text", "text": f"Error: {str(e)}"}]}]

async def search_memory(arguments: Dict[str, Any]) -> List[Dict]:
    """Search for information in memory"""
    query = arguments.get("query", "")
    limit = arguments.get("limit", 5)
    dataset = arguments.get("dataset")
    
    if not query:
        raise ValueError("Query is required for search_memory")
    
    try:
        # Perform search
        if dataset:
            # Search in specific dataset
            results = await cognee.search(query, datasets=[dataset], search_limit=limit)
        else:
            # Search across all datasets
            results = await cognee.search(query, search_limit=limit)
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results):
            result_text = f"Result {i+1}: {result.text}"
            if hasattr(result, 'metadata') and result.metadata:
                result_text += f"\nMetadata: {result.metadata}"
            formatted_results.append({
                "content": [{"type": "text", "text": result_text}]
            })
        
        return formatted_results
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise

async def add_memory(arguments: Dict[str, Any]) -> List[Dict]:
    """Add new information to memory"""
    content = arguments.get("content", "")
    metadata = arguments.get("metadata", {})
    dataset = arguments.get("dataset")
    
    if not content:
        raise ValueError("Content is required for add_memory")
    
    try:
        # Add content to memory
        if dataset:
            # Add to specific dataset
            await cognee.add(content, dataset_name=dataset, metadata=metadata)
            await cognee.cognify(datasets=[dataset])
            message = f"Content added to dataset '{dataset}' and cognified"
        else:
            # Add to default dataset
            await cognee.add(content, metadata=metadata)
            await cognee.cognify()
            message = "Content added to memory and cognified"
        
        return [{"content": [{"type": "text", "text": message}]}]
        
    except Exception as e:
        logger.error(f"Add memory error: {e}")
        raise

async def main():
    """Run the memory server"""
    await server.run(stdio_server())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Memory server stopped")
    except Exception as e:
        logger.error(f"Memory server error: {e}")
        raise