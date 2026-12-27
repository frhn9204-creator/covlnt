#!/usr/bin/env node

/**
 * Standalone OmniRoute for OpenClaw
 * A smart model router that works independently when other models are exhausted
 */

const fs = require('fs');
const https = require('https');
const http = require('http');

class OmniRoute {
  constructor() {
    this.port = 20128;
    this.host = 'localhost';
    this.providers = this.loadProviders();
    this.currentProviderIndex = 0;
    this.requestCount = 0;
    this.lastRequestTime = Date.now();
    
    console.log('🚀 Standalone OmniRoute Initialized');
    console.log(`📡 Server running on http://this.port}:${this.port}`);
    console.log(`📦 ${Object.keys(this.providers).length} providers configured`);
  }

  loadProviders() {
    // Load from OpenClaw config
    const openclawConfig = JSON.parse(fs.readFileSync('C:\\Users\\farha\\.openclaw\\openclaw.json', 'utf8'));
    
    const providers = {
      'google-gemini': {
        name: 'Google Gemini',
        baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai',
        apiKey: openclawConfig.models.providers['google-direct'].apiKey,
        models: ['gemini-3.7-flash'],
        priority: 1,
        contextWindow: 1048576,
        maxTokens: 65536,
        lastUsed: 0,
        successCount: 0,
        failureCount: 0
      },
      'zai-glm': {
        name: 'Zhipu AI GLM',
        baseUrl: 'https://api.z.ai/api/paas/v4',
        apiKey: openclawConfig.models.providers['zai-free'].apiKey,
        models: ['glm-4.5-flash'],
        priority: 2,
        contextWindow: 131072,
        maxTokens: 8192,
        lastUsed: 0,
        successCount: 0,
        failureCount: 0
      },
      'llm7-glm': {
        name: 'LLM7 GLM',
        baseUrl: 'https://api.llm7.io/v1',
        apiKey: openclawConfig.models.providers.llm7.apiKey,
        models: ['GLM-5.3-Flash'],
        priority: 3,
        contextWindow: 131072,
        maxTokens: 8192,
        lastUsed: 0,
        successCount: 0,
        failureCount: 0
      },
      'openrouter-nemotron': {
        name: 'OpenRouter Nemotron',
        baseUrl: 'https://openrouter.ai/api/v1',
        apiKey: openclawConfig.models.providers['openrouter-free'].apiKey,
        models: ['nvidia/nemotron-3-ultra-550b-a55b:free'],
        priority: 4,
        contextWindow: 1000000,
        maxTokens: 8192,
        lastUsed: 0,
        successCount: 0,
        failureCount: 0
      }
    };

    return providers;
  }

  async routeRequest(request) {
    this.requestCount++;
    const startTime = Date.now();

    console.log(`📤 Request #${this.requestCount}: Routing to best provider`);

    // Select best provider based on priority and health
    const provider = this.selectProvider();
    if (!provider) {
      throw new Error('No available providers');
    }

    console.log(`🎯 Selected provider: ${provider.name} (Priority: ${provider.priority})`);

    try {
      const response = await this.sendToProvider(provider, request);
      const duration = Date.now() - startTime;
      
      provider.successCount++;
      provider.lastUsed = Date.now();
      provider.failureCount = 0; // Reset failure count on success
      
      console.log(`✅ Success in ${duration}ms (${provider.successCount} successes, ${provider.failureCount} failures)`);
      
      return response;
    } catch (error) {
      const duration = Date.now() - startTime;
      provider.failureCount++;
      console.log(`❌ Failed in ${duration}ms: ${error.message}`);
      
      // Try next provider
      const nextProvider = this.selectNextProvider(provider);
      if (nextProvider) {
        console.log(`🔄 Trying next provider: ${nextProvider.name}`);
        return this.routeRequest(request); // Recursive retry
      } else {
        throw new Error(`All providers failed. Last error: ${error.message}`);
      }
    }
  }

  selectProvider() {
    // Sort by priority (lower = higher priority)
    const sortedProviders = Object.entries(this.providers)
      .sort(([,a], [,b]) => a.priority - b.priority);
    
    // Select provider with least recent failures
    for (const [key, provider] of sortedProviders) {
      if (provider.failureCount < 3) { // Max 3 failures before skipping
        return provider;
      }
    }
    
    // If all have failures, use the one with lowest priority (fallback)
    return sortedProviders[sortedProviders.length - 1][1];
  }

  selectNextProvider(currentProvider) {
    const sortedProviders = Object.entries(this.providers)
      .sort(([,a], [,b]) => a.priority - b.priority);
    
    const currentIndex = sortedProviders.findIndex(([key]) => 
      this.providers[key] === currentProvider);
    
    if (currentIndex < sortedProviders.length - 1) {
      const nextKey = sortedProviders[currentIndex + 1][0];
      const nextProvider = this.providers[nextKey];
      
      if (nextProvider.failureCount < 3) {
        return nextProvider;
      }
    }
    
    return null;
  }

  async sendToProvider(provider, request) {
    const postData = JSON.stringify({
      model: provider.models[0],
      messages: request.messages,
      max_tokens: Math.min(request.max_tokens || 1000, provider.maxTokens),
      temperature: request.temperature || 0.7,
      stream: request.stream || false
    });

    const options = {
      hostname: new URL(provider.baseUrl).hostname,
      port: new URL(provider.baseUrl).port || 443,
      path: '/chat/completions',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${provider.apiKey}`,
        'User-Agent': 'OpenClaw-OmniRoute/1.0'
      },
      timeout: 30000 // 30 second timeout
    };

    return new Promise((resolve, reject) => {
      const req = https.request(options, (res) => {
        let body = '';
        res.on('data', chunk => body += chunk);
        res.on('end', () => {
          if (res.statusCode >= 200 && res.statusCode < 300) {
            try {
              const data = JSON.parse(body);
              resolve(data);
            } catch (e) {
              reject(new Error(`Invalid JSON response: ${e.message}`));
            }
          } else {
            reject(new Error(`Provider returned ${res.statusCode}: ${body.slice(0, 200)}`));
          }
        });
      });

      req.on('timeout', () => {
        req.destroy();
        reject(new Error('Request timeout'));
      });

      req.on('error', (error) => {
        reject(new Error(`Network error: ${error.message}`));
      });

      req.write(postData);
      req.end();
    });
  }

  startServer() {
    const server = http.createServer(async (req, res) => {
      // Enable CORS
      res.setHeader('Access-Control-Allow-Origin', '*');
      res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
      res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

      if (req.method === 'OPTIONS') {
        res.writeHead(200);
        res.end();
        return;
      }

      if (req.method === 'POST' && req.url === '/v1/chat/completions') {
        try {
          let body = '';
          req.on('data', chunk => body += chunk);
          req.on('end', async () => {
            const request = JSON.parse(body);
            
            // Add model info if not present
            if (!request.model) {
              request.model = 'omniroute';
            }

            const response = await this.routeRequest(request);
            
            res.writeHead(200, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify(response));
          });
        } catch (error) {
          console.error('❌ Request error:', error.message);
          res.writeHead(500, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({
            error: {
              message: error.message,
              type: 'internal_error'
            }
          }));
        }
      } else if (req.url === '/health') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          status: 'ok',
          providers: Object.keys(this.providers).length,
          requests: this.requestCount,
          uptime: Date.now() - this.lastRequestTime
        }));
      } else {
        res.writeHead(404, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          error: {
            message: 'Not found',
            type: 'not_found'
          }
        }));
      }
    });

    server.listen(this.port, this.host, () => {
      console.log(`🚀 OmniRoute server started on http://${this.host}:${this.port}`);
      console.log(`📊 Health check: http://${this.host}:${this.port}/health`);
      console.log(`🔌 OpenAI endpoint: http://${this.host}:${this.port}/v1/chat/completions`);
    });

    server.on('error', (error) => {
      console.error('❌ Server error:', error.message);
    });

    return server;
  }
}

// Start the server
const omniroute = new OmniRoute();
const server = omniroute.startServer();

// Handle graceful shutdown
process.on('SIGINT', () => {
  console.log('\n🛑 Shutting down OmniRoute...');
  server.close(() => {
    console.log('✅ OmniRoute stopped');
    process.exit(0);
  });
});

console.log('🎯 Standalone OmniRoute is running!');
console.log('💡 Use this when your other models get exhausted');
console.log('📊 Monitor health: http://localhost:20128/health');