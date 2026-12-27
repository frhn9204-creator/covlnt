# Omniroute Model Routing Skill

A free, custom model routing system for OpenClaw that intelligently routes requests between different AI models based on capabilities, cost, and performance.

## Features

- **Free Model Routing**: Routes between your existing free models (3.5-flash, qwen3.7-max, qwen3.8-max, glm-4.5-flash)
- **Intelligent Selection**: Automatically chooses the best model based on request characteristics
- **Cost Optimization**: Prioritizes free models and fallback handling
- **Performance Balancing**: Distributes load across available models

## Available Models

| Model | Type | Context | Cost | Features |
|-------|------|---------|------|----------|
| 3.5-flash | Free | 1000k tokens | Free | General purpose |
| qwen3.7-max | Free | 1000k tokens | Free | High quality |
| qwen3.8-max | Free | 1000k tokens | Free | Latest version |
| glm-4.5-flash | Free | 131k tokens | Free | Default fallback |

## Routing Logic

### Simple Routing (Default)
- Use 3.5-flash for general conversations
- Use qwen3.8-max for complex reasoning tasks
- Use qwen3.7-max for creative tasks
- Fall back to glm-4.5-flash for short requests

### Advanced Routing (Optional)
- Analyze request complexity and length
- Consider conversation context
- Balance load across available models
- Handle errors gracefully

## Usage

### Basic Usage
```bash
# Route a simple request
omniroute "Hello, how are you?"

# Route a complex request
omniroute "Explain quantum computing in simple terms"
```

### Integration with OpenClaw
Add this to your automations or use it as a skill in your workflow.

## Configuration

The system automatically detects your available models and configures routing based on their capabilities. No additional setup required.

## Free to Use

This routing system uses your existing OpenClaw models - no additional costs or subscriptions required.