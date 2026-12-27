# Agent Memory Bridge Setup Guide

## Quick Start

This guide will help you set up the Agent Memory Bridge system for OpenClaw agents.

## Prerequisites

### 1. Python Environment
- Python 3.8 or higher
- pip package manager

### 2. Ollama
- Install Ollama from https://ollama.ai/
- Ensure Ollama service is running

### 3. API Keys
- XKiro API key for LLM services

## Installation Steps

### Step 1: Clone Repository
```bash
cd "D:\open claw\workspace"
git clone <repository-url>
cd agent-memory-bridge
```

### Step 2: Create Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
# or
source .venv/bin/activate  # On Unix/Linux
```

### Step 3: Install Dependencies
```bash
pip install cognee
pip install mcp
pip install requests
```

### Step 4: Configure Environment
Create a `.env` file in the project root:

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

### Step 5: Pull Ollama Model
```bash
ollama pull nomic-embed-text:latest
```

## Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `LLM_PROVIDER` | LLM provider type | Yes | - |
| `LLM_MODEL` | Model name | Yes | - |
| `LLM_ENDPOINT` | API endpoint | Yes | - |
| `LLM_API_KEY` | API key | Yes | - |
| `EMBEDDING_PROVIDER` | Embedding provider | Yes | - |
| `EMBEDDING_MODEL` | Embedding model | Yes | - |
| `EMBEDDING_ENDPOINT` | Embedding endpoint | Yes | - |
| `EMBEDDING_DIMENSIONS` | Embedding dimensions | Yes | 768 |

### Ollama Setup

1. Start Ollama service:
```bash
ollama serve
```

2. Verify installation:
```bash
ollama list
```

3. Pull the embedding model:
```bash
ollama pull nomic-embed-text:latest
```

## Testing the Setup

### Step 1: Test LLM Connection
```bash
python test_llm_key.py
```

Expected output:
```
LLM API Test: PASSED
- Status Code: 200
- Models Available: 108
- Response: OK
```

### Step 2: Test Embedding Endpoint
```bash
python test_embedding.py
```

Expected output:
```
Embedding Test: PASSED
- Status Code: 200
- Vector Dimensions: 768
- Vector Length: 768
```

### Step 3: Test Memory Server
```bash
python memory_server_test.py
```

Expected output:
```
Testing Memory Server MCP Server...
PASS: Initialization test passed
PASS: Add memory test passed
PASS: Search memory test passed
PASS: Error handling test passed

All tests passed! Memory server is working correctly.
```

## Usage

### Starting the Memory Server
```bash
python memory_server.py
```

### Ingesting Session Files
```bash
python ingest_final.py
```

### Using Memory Tools

#### Search Memory
```json
{
  "method": "tools/call",
  "params": {
    "name": "search_memory",
    "arguments": {
      "query": "What is the agent's name?",
      "limit": 5
    }
  }
}
```

#### Add Memory
```json
{
  "method": "tools/call",
  "params": {
    "name": "add_memory",
    "arguments": {
      "content": "The agent's name is Command",
      "metadata": {
        "source": "user_input",
        "timestamp": "2026-10-21"
      }
    }
  }
}
```

## Troubleshooting

### Common Issues

#### 1. Ollama Not Running
**Error**: `Connection refused` when accessing embedding endpoint

**Solution**:
```bash
# Start Ollama service
ollama serve

# Check if running
ollama list
```

#### 2. API Key Issues
**Error**: `401 Unauthorized` when testing LLM connection

**Solution**:
- Verify API key is correct
- Check API endpoint URL
- Ensure API key has proper permissions

#### 3. Memory Server Issues
**Error**: `ModuleNotFoundError` when running memory server

**Solution**:
```bash
# Install required dependencies
pip install cognee
pip install mcp
```

#### 4. Virtual Environment Issues
**Error**: `ModuleNotFoundError` even after installing dependencies

**Solution**:
```bash
# Activate virtual environment
.venv\Scripts\activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Debug Mode

Enable debug logging for troubleshooting:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Log Files

- Cognee logs: `~/.cognee/logs/`
- Application logs: Console output

## Architecture Overview

```
OpenClaw Agent ↔ MCP Server ↔ Cognee Memory System
                      ↓
                Ollama Embeddings (local)
                      ↓
                XKiro LLM API (cloud)
```

## File Structure

```
agent-memory-bridge/
├── .env                    # Environment configuration
├── .venv/                  # Virtual environment
├── memory_server.py        # MCP server implementation
├── memory_server_test.py   # Test suite
├── ingest_final.py         # Session ingestion script
├── test_llm_key.py        # LLM connection test
├── test_embedding.py       # Embedding endpoint test
├── README.md              # Main documentation
├── setup_guide.md         # This setup guide
├── memory_server_documentation.md  # Detailed documentation
└── sessions_clean/        # Cleaned session files
```

## Next Steps

1. **Complete Setup**: Follow the steps above to set up the system
2. **Test Components**: Run all test scripts to verify functionality
3. **Ingest Data**: Run the ingestion process to populate memory
4. **Integrate with OpenClaw**: Connect the MCP server to your OpenClaw agents

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the documentation
3. Check the logs for error messages
4. Ensure all prerequisites are met

## Updates

The system may require updates as dependencies evolve. Check for:
- New versions of Cognee
- Updates to Ollama models
- Changes in API endpoints

## Security Considerations

- API keys should be kept secure
- Use environment variables for sensitive information
- Regularly update dependencies to patch security vulnerabilities
- Monitor memory usage and performance