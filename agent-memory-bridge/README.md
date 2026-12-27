# Agent Memory Bridge

A bridge system that connects OpenClaw agents with persistent memory using Cognee, supporting both local Ollama embeddings and cloud LLM services.

## Features

- **Persistent Memory**: Store and retrieve agent memories using Cognee
- **Embedding Support**: Local Ollama embeddings (`nomic-embed-text`) for privacy
- **LLM Integration**: Cloud LLM services (XKiro API) for advanced reasoning
- **MCP Server**: Memory access tools for OpenClaw agents
- **Dataset Management**: Organized memory storage with dataset separation

## Architecture

```
OpenClaw Agent ↔ MCP Server ↔ Cognee Memory System
                      ↓
                Ollama Embeddings (local)
                      ↓
                XKiro LLM API (cloud)
```

## Setup

### 1. Install Dependencies

```bash
pip install cognee
pip install mcp
pip install requests
```

### 2. Configure Environment

Copy `.env.example` to `.env` and configure:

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

### 3. Start Ollama

Ensure Ollama is running with the embedding model:

```bash
ollama pull nomic-embed-text:latest
```

## Usage

### Memory Server (MCP)

Start the memory server:

```bash
python memory_server.py
```

The server provides two tools:

1. **search_memory**: Search for information in memory
   ```json
   {
     "query": "What is the agent's name?",
     "limit": 5,
     "dataset": "optional_dataset_name"
   }
   ```

2. **add_memory**: Add new information to memory
   ```json
   {
     "content": "The agent's name is Command",
     "metadata": {"source": "user_input"},
     "dataset": "optional_dataset_name"
   }
   ```

### Session Ingestion

Ingest session files into memory:

```bash
python ingest_final.py
```

This will:
- Process all session files in the `sessions_clean` directory
- Generate embeddings using Ollama
- Store memories in Cognee
- Create searchable datasets

## Configuration

### LLM Provider

The system supports custom LLM providers. Configure your endpoint and API key in `.env`:

- **Provider**: `custom`
- **Model**: OpenAI-compatible model name
- **Endpoint**: Your API endpoint
- **API Key**: Your authentication token

### Embedding Provider

Local embeddings using Ollama:

- **Provider**: `ollama`
- **Model**: `nomic-embed-text:latest`
- **Endpoint**: `http://localhost:11434/api/embed`
- **Dimensions**: `768`

## Testing

### Test LLM Connection

```bash
python test_llm_key.py
```

### Test Embedding Endpoint

```bash
python test_embedding.py
```

## Memory Management

### Datasets

Memories are organized into datasets:
- **Default**: General memories
- **Session-specific**: Memories from individual sessions
- **Custom**: User-defined datasets

### Search

Search across all datasets or specific datasets:
- Global search: `search_memory("query")`
- Dataset search: `search_memory("query", dataset="dataset_name")`

### Adding Memories

Add memories with optional metadata:
- Simple: `add_memory("content")`
- With metadata: `add_memory("content", metadata={"key": "value"})`
- To specific dataset: `add_memory("content", dataset="dataset_name")`

## Troubleshooting

### Common Issues

1. **Ollama Timeout**: Ensure Ollama is running and accessible
2. **LLM API Errors**: Check API key and endpoint configuration
3. **Memory Ingestion Failed**: Verify session files are properly formatted
4. **MCP Server Issues**: Check dependencies and environment setup

### Logs

Check logs in:
- Cognee logs: `~/.cognee/logs/`
- Application logs: Console output

## API Reference

### Cognee Integration

The system uses Cognee for memory management:
- `cognee.reset()`: Initialize memory system
- `cognee.add()`: Add content to memory
- `cognee.cognify()`: Process and index memories
- `cognee.search()`: Search memories semantically

### MCP Server

Memory server implements MCP protocol:
- **stdio_server**: Communication channel
- **search_memory**: Semantic search tool
- **add_memory**: Memory addition tool

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is part of the OpenClaw ecosystem.