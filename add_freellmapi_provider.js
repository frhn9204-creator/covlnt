const fs = require('fs');

// Read the current configuration
const cfg = JSON.parse(fs.readFileSync('C:\\Users\\farha\\.openclaw\\openclaw.json', 'utf8'));

// Add freellmapi provider
cfg.models.providers.freellmapi = {
  baseUrl: 'http://localhost:20129',
  api: 'openai-completions',
  apiKey: '***',
  models: [
    {
      id: 'freellmapi-gemini',
      name: 'Freellmapi Gemini',
      api: 'openai-completions',
      contextWindow: 1048576,
      maxTokens: 65536
    },
    {
      id: 'freellmapi-gpt',
      name: 'Freellmapi GPT',
      api: 'openai-completions',
      contextWindow: 8192,
      maxTokens: 4096
    },
    {
      id: 'freellmapi-mistral',
      name: 'Freellmapi Mistral',
      api: 'openai-completions',
      contextWindow: 32768,
      maxTokens: 8192
    },
    {
      id: 'freellmapi-llama',
      name: 'Freellmapi Llama',
      api: 'openai-completions',
      contextWindow: 8192,
      maxTokens: 4096
    }
  ]
};

// Write the updated configuration
fs.writeFileSync('C:\\Users\\farha\\.openclaw\\openclaw.json', JSON.stringify(cfg, null, 2));

console.log('✅ Freellmapi provider added to OpenClaw configuration');
console.log('📍 Location: cfg.models.providers.freellmapi');
console.log('🌐 Port: http://localhost:20129');
console.log('🎯 Models:');
console.log('  - freellmapi-gemini');
console.log('  - freellmapi-gpt');
console.log('  - freellmapi-mistral');
console.log('  - freellmapi-llama');