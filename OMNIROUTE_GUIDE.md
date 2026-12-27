# 🚀 OmniRoute Standalone - Complete Setup Guide

## 📋 Overview

This is a **standalone smart model router** that you can use independently when your other OpenClaw models get exhausted. It automatically routes requests to available providers with intelligent fallback.

## ✨ Features

- **🎯 Smart Provider Selection** - Automatically chooses the best available model
- **🔄 Auto-Fallback** - Instantly switches to next provider if one fails
- **📊 Real-time Monitoring** - Tracks provider health and success rates
- **⚡ Fast Response** - No waiting on exhausted models
- **🔌 OpenAI-Compatible** - Works with any OpenAI-compatible client

## 🚀 Quick Start

### Start OmniRoute:
```bash
start_omniroute_standalone.bat
```

### Access Points:
- 🌐 **Dashboard:** http://localhost:20128
- 🔌 **API:** http://localhost:20128/v1/chat/completions
- 📊 **Health:** http://localhost:20128/health

## 🔧 Configuration

### Providers (Priority Order):

1. **Google Gemini (Priority 1)**
   - Model: `gemini-3.7-flash`
   - Context: 1M tokens
   - Status: ✅ Working

2. **ZAI GLM (Priority 2)**
   - Model: `glm-4.5-flash`
   - Context: 131K tokens
   - Status: ✅ Working

3. **LLM7 GLM (Priority 3)**
   - Model: `GLM-5.3-Flash`
   - Context: 131K tokens
   - Status: ✅ Working

4. **OpenRouter Nemotron (Priority 4)**
   - Model: `nvidia/nemotron-3-ultra-550b-a55b:free`
   - Context: 1M tokens
   - Status: ✅ Working

## 📊 Health Monitoring

Visit http://localhost:20128/health to see:
- Overall system status
- Number of providers configured
- Total requests processed
- Uptime information

## 💡 Usage Scenarios

### Scenario 1: Normal OpenClaw Usage
Use your regular OpenClaw models normally. OmniRoute runs in the background.

### Scenario 2: When Models Get Exhausted
When your primary models hit rate limits or quotas:
1. Start OmniRoute: `start_omniroute_standalone.bat`
2. OmniRoute takes over automatically
3. All requests route through smart fallback system

### Scenario 3: Independent API Access
Use the OmniRoute API directly in your applications:
```bash
curl -X POST http://localhost:20128/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ***" \
  -d '{
    "model": "omniroute",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

## 🔍 Monitoring Provider Health

The OmniRoute logs real-time performance:
- ✅ Success counts per provider
- ❌ Failure counts per provider
- 📈 Last request timestamps
- ⏱️ Response times

Example log output:
```
📤 Request #1: Routing to best provider
🎯 Selected provider: Google Gemini (Priority: 1)
✅ Success in 2345ms (1 successes, 0 failures)
```

## ⚙️ Advanced Features

### Automatic Provider Rotation
- Tracks success/failure rates
- Skips providers with 3+ consecutive failures
- Resets failure counter after successful requests

### Timeout Protection
- 30-second timeout per request
- Automatically tries next provider on timeout
- Prevents hanging on failed models

### Smart Priority
- Tries providers in priority order
- Considers recent performance
- Adapts to provider availability

## 🛠️ Maintenance

### Stop OmniRoute:
Simply close the terminal window or press `Ctrl+C`

### Restart OmniRoute:
Run: `start_omniroute_standalone.bat`

### View Logs:
Check the terminal where OmniRoute is running for real-time logs

## 📈 Performance Metrics

### Expected Performance:
- **Google Gemini:** ~2-5 seconds
- **ZAI GLM:** ~2-4 seconds
- **LLM7 GLM:** ~4-6 seconds
- **Nemotron:** ~1-2 seconds

### Success Rate:
- **Expected:** 90%+ success rate
- **Fallback:** Instant switching (<100ms) on failures

## 🔒 Security

### API Key Protection:
- All API keys stored in OpenClaw config
- Never exposed in logs
- Protected by OpenClaw's security system

### CORS Enabled:
- Allows requests from any origin
- Safe for local development
- Can be restricted if needed

## 🚦 Troubleshooting

### Server Won't Start:
- Check if port 20128 is in use
- Close any other services on that port
- Try restarting the batch file

### No Responses:
- Check health endpoint: http://localhost:20128/health
- Verify all providers have valid API keys
- Review logs for specific errors

### Slow Performance:
- Check provider status in logs
- Some providers may be experiencing delays
- OmniRoute will automatically try faster providers

## 🎯 Best Practices

1. **Start OmniRoute Early:**
   - Don't wait for models to exhaust
   - Keep it running as a backup system

2. **Monitor Regularly:**
   - Check health endpoint periodically
   - Review logs for provider performance

3. **Adjust Priority:**
   - Reorder providers based on your needs
   - Move faster/cheaper providers higher

4. **Combine with OpenClaw:**
   - Use OpenClaw as primary
   - Use OmniRoute as intelligent fallback

## 📞 Support

For issues or questions:
1. Check the logs in the terminal
2. Visit the health endpoint
3. Review this guide

## 🎉 Benefits

- ✅ **Never stuck** on exhausted models
- ✅ **Automatic** fallback to working providers
- ✅ **Real-time** monitoring and logging
- ✅ **Fast** response times
- ✅ **Simple** to use and maintain
- ✅ **Independent** - works standalone or with OpenClaw

## 🚀 Ready to Use!

Simply run: `start_omniroute_standalone.bat`

Your smart model routing system is now active! 🎯