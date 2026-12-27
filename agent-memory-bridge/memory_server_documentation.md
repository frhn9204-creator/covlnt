# Memory Server Documentation

## Overview

The Memory Server is an MCP (Model Context Protocol) server that provides OpenClaw agents with persistent memory capabilities using Cognee. It enables agents to store, search, and retrieve information across sessions.

## Architecture

```
OpenClaw Agent ↔ MCP Server ↔ Cognee Memory System
                      ↓
                Ollama Embeddings (local)
                      ↓
                XKiro LLM API (cloud)
```

## Key Components

### 1. Memory Server (`memory_server.py`)
- **Purpose**: MCP server implementation for memory access
- **Communication**: stdio_server for MCP protocol
- **Tools**: `search_memory`, `add_memory`
- **Initialization**: Lazy initialization with Cognee connection tracking

### 2. Cognee Integration
- **Memory Storage**: Persistent storage using Cognee
- **Embeddings**: Local Ollama embeddings for privacy
- **Search**: Semantic search across memories
- **Datasets**: Organized memory storage

### 3. Configuration
- **Environment Variables**: `.env` file for configuration
- **LLM Provider**: Custom XKiro API integration
- **Embedding Provider**: Local Ollama service

## MCP Server Implementation

### Server Structure

```python
from mcp.server import Server
from mcp.server.stdio import stdio_server
import cognee

server = Server("memory-server")
```

### Initialization Pattern

```python
# Global initialization tracking
initialized = False

async def initialize_cognee():
    global initialized
    if not initialized:
        await cognee.reset()
        initialized = True
```

### Tool Registration

```python
@server.list_tools()
async def list_tools() -> List[Dict]:
    return [
        {
            "name": "search_memory",
            "description": "Search for information in memory",
            "inputSchema": {...}
        },
        {
            "name": "add_memory",
            "description": "Add new information to memory",
            "inputSchema": {...}
        }
    ]
```

## Memory Operations

### Search Memory

**Purpose**: Find information using semantic search

**Parameters**:
- `query` (required): Search query string
- `limit` (optional): Maximum results (default: 5)
- `dataset` (optional): Specific dataset to search

**Example**:
```json
{
  "query": "What is the agent's name?",
  "limit": 3,
  "dataset": "sessions"
}
```

**Implementation**:
```python
async def search_memory(arguments: Dict[str, Any]) -> List[Dict]:
    query = arguments.get("query", "")
    limit = arguments.get("limit", 5)
    dataset = arguments.get("dataset")
    
    if dataset:
        results = await cognee.search(query, datasets=[dataset], search_limit=limit)
    else:
        results = await cognee.search(query, search_limit=limit)
    
    # Format results for MCP response
    formatted_results = []
    for i, result in enumerate(results):
        result_text = f"Result {i+1}: {result.text}"
        if hasattr(result, 'metadata') and result.metadata:
            result_text += f"\nMetadata: {result.metadata}"
        formatted_results.append({
            "content": [{"type": "text", "text": result_text}]
        })
    
    return formatted_results
```

### Add Memory

**Purpose**: Store new information in memory

**Parameters**:
- `content` (required): Content to store
- `metadata` (optional): Associated metadata
- `dataset` (optional): Dataset to store in

**Example**:
```json
{
  "content": "The agent's name is Command",
  "metadata": {"source": "user_input", "timestamp": "2026-10-21"},
  "dataset": "user_profile"
}
```

**Implementation**:
```python
async def add_memory(arguments: Dict[str, Any]) -> List[Dict]:
    content = arguments.get("content", "")
    metadata = arguments.get("metadata", {})
    dataset = arguments.get("dataset")
    
    if dataset:
        await cognee.add(content, dataset_name=dataset, metadata=metadata)
        await cognee.cognify(datasets=[dataset])
        message = f"Content added to dataset '{dataset}' and cognified"
    else:
        await cognee.add(content, metadata=metadata)
        await cognee.cognify()
        message = "Content added to memory and cognified"
    
    return [{"content": [{"type": "text", "text": message}]}]
```

## Error Handling

### Initialization Errors

```python
async def initialize_cognee():
    global initialized
    if not initialized:
        try:
            await cognee.reset()
            logger.info("Cognee initialized successfully")
            initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize Cognee: {e}")
            raise
```

### Tool Call Errors

```python
@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[Dict]:
    try:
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
```

## Configuration

### Environment Variables

```env
# LLM Configuration
LLM_PROVIDER=custom
LLM_MODEL=openai/mistralai/mistral-small-2603
LLM_ENDPOINT=https://api.xkiro.com/v1
LLM_API_KEY=your-api-key-here

# Embedding Configuration
EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text:latest
EMBEDDING_ENDPOINT=http://localhost:11434/api/embed
EMBEDDING_DIMENSIONS=768
```

### Cognee Configuration

The system uses Cognee with the following configuration:
- **Database**: Local database storage
- **Embeddings**: Ollama nomic-embed-text model
- **LLM**: XKiro API for reasoning
- **Memory Structure**: Organized datasets

## Testing

### Test Suite (`memory_server_test.py`)

The test suite includes:
- **Initialization Test**: Verify Cognee connection
- **Add Memory Test**: Test memory addition functionality
- **Search Memory Test**: Test search functionality
- **Dataset Test**: Test dataset-specific operations
- **Error Handling Test**: Test error handling

### Running Tests

```bash
python memory_server_test.py
```

## Usage Examples

### Starting the Memory Server

```bash
python memory_server.py
```

### Example MCP Tool Calls

**Search Memory**:
```json
{
  "method": "tools/call",
  "params": {
    "name": "search_memory",
    "arguments": {
      "query": "agent configuration",
      "limit": 5
    }
  }
}
```

**Add Memory**:
```json
{
  "method": "tools/call",
  "params": {
    "name": "add_memory",
    "arguments": {
      "content": "Agent prefers concise communication",
      "metadata": {
        "source": "user_preference",
        "timestamp": "2026-10-21"
      },
      "dataset": "user_preferences"
    }
  }
}
```

## Performance Considerations

### Initialization
- Lazy initialization to avoid startup delays
- Global tracking to prevent multiple initializations

### Memory Operations
- Batch operations for better performance
- Dataset-specific operations for targeted searches
- Metadata indexing for efficient retrieval

### Error Recovery
- Graceful degradation on initialization failures
- Detailed error logging for debugging
- Safe fallbacks for memory operations

## Security

### API Key Management
- Environment variable storage
- No logging of sensitive information
- Secure transmission via MCP protocol

### Data Privacy
- Local embeddings for privacy
- Optional dataset separation
- Metadata control for sensitive information

## Monitoring

### Logging
- Comprehensive logging for all operations
- Error tracking and debugging information
- Performance metrics for memory operations

### Status Monitoring
- Cognee connection status tracking
- Memory usage monitoring
- Tool call success/failure rates

## Future Enhancements

### Planned Features
- **Memory Expiration**: Automatic cleanup of old memories
- **Memory Prioritization**: Priority-based memory retention
- **Advanced Search**: Full-text search with filters
- **Memory Analytics**: Memory usage and access patterns

### Integration Enhancements
- **Multiple LLM Providers**: Support for additional LLM services
- **Distributed Storage**: Support for cloud storage backends
- **Memory Sync**: Synchronization across multiple agents
- **Memory Sharing**: Secure memory sharing between agents

## Troubleshooting

### Common Issues

1. **Initialization Failures**
   - Check Cognee installation
   - Verify environment variables
   - Ensure Ollama is running

2. **Tool Call Errors**
   - Check MCP server logs
   - Verify argument format
   - Test Cognee connection separately

3. **Performance Issues**
   - Monitor memory usage
   - Check embedding performance
   - Optimize search queries

### Debug Mode

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

### Development Guidelines
- Follow MCP protocol specifications
- Implement proper error handling
- Write comprehensive tests
- Document all changes

### Code Style
- Use async/await patterns
- Implement proper type hints
- Follow PEP 8 guidelines
- Use meaningful variable names

## License

This project is part of the OpenClaw ecosystem and follows the same licensing terms.