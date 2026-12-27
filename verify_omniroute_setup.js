const fs = require('fs');
const http = require('http');

console.log('🔍 Verifying OmniRoute Integration with OpenClaw...\n');

// Check if config files exist
console.log('📁 Checking Configuration Files...');

const openclawConfig = 'C:\\Users\\farha\\.openclaw\\openclaw.json';
const omnirouteConfig = 'C:\\Users\\farha\\.omniroute\\config.json';

if (!fs.existsSync(openclawConfig)) {
  console.log('❌ OpenClaw config not found!');
  process.exit(1);
}

if (!fs.existsSync(omnirouteConfig)) {
  console.log('❌ OmniRoute config not found!');
  process.exit(1);
}

console.log('✅ Configuration files found');

// Verify OpenClaw configuration
const openclawCfg = JSON.parse(fs.readFileSync(openclawConfig, 'utf8'));
const primaryModel = openclawCfg.agents.defaults.model.primary;

console.log(`\n🎯 OpenClaw Primary Model: ${primaryModel}`);

if (primaryModel === 'omniroute') {
  console.log('✅ OmniRoute is set as primary model');
} else {
  console.log(`⚠️  OmniRoute is not primary. Current: ${primaryModel}`);
}

// Check for omniroute provider
const hasOmnirouteProvider = openclawCfg.models.providers.omniroute;
if (hasOmnirouteProvider) {
  console.log('✅ OmniRoute provider configured');
} else {
  console.log('❌ OmniRoute provider not found in models.providers');
}

// Verify OmniRoute configuration
const omnirouteCfg = JSON.parse(fs.readFileSync(omnirouteConfig, 'utf8'));
console.log(`\n📍 OmniRoute Port: ${omnirouteCfg.port}`);
console.log(`🌐 OmniRoute Host: ${omnirouteCfg.host}`);
console.log(`🎯 Routing Strategy: ${omnirouteCfg.routing.strategy}`);

// Check providers
console.log(`\n📦 Configured Providers: ${Object.keys(omnirouteCfg.providers).length}`);
Object.entries(omnirouteCfg.providers).forEach(([name, provider]) => {
  console.log(`  • ${name} (Priority: ${provider.priority})`);
  console.log(`    Models: ${provider.models.join(', ')}`);
});

// Test OmniRoute connection
console.log('\n🔌 Testing OmniRoute Connection...');

function testOmniRouteConnection() {
  return new Promise((resolve) => {
    const startTime = Date.now();
    const options = {
      hostname: 'localhost',
      port: 20128,
      path: '/health',
      method: 'GET',
      timeout: 5000
    };

    const req = http.request(options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        const duration = Date.now() - startTime;
        try {
          const data = JSON.parse(body);
          console.log(`✅ OmniRoute is running (${duration}ms)`);
          console.log(`   Health status: ${data.status || 'OK'}`);
          resolve(true);
        } catch (e) {
          console.log(`✅ OmniRoute is running (${duration}ms)`);
          resolve(true);
        }
      });
    });

    req.on('timeout', () => {
      console.log('⚠️  OmniRoute timeout (5s)');
      console.log('   Make sure to start OmniRoute with: start_omniroute.bat');
      resolve(false);
    });

    req.on('error', (err) => {
      console.log('❌ Cannot connect to OmniRoute');
      console.log('   Make sure to start OmniRoute with: start_omniroute.bat');
      resolve(false);
    });

    req.setTimeout(5000);
    req.end();
  });
}

// Test OpenAI-compatible endpoint
async function testOpenAIEndpoint() {
  console.log('\n🧪 Testing OpenAI-Compatible Endpoint...');

  const options = {
    hostname: 'localhost',
    port: 20128,
    path: '/v1/chat/completions',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer omniroute'
    },
    timeout: 10000
  };

  const postData = JSON.stringify({
    model: 'omniroute',
    messages: [{ role: 'user', content: 'Say "OK"' }],
    max_tokens: 10
  });

  return new Promise((resolve) => {
    const startTime = Date.now();
    const req = http.request(options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        const duration = Date.now() - startTime;
        if (res.statusCode >= 200 && res.statusCode < 300) {
          console.log(`✅ OpenAI endpoint working (${duration}ms)`);
          try {
            const data = JSON.parse(body);
            const reply = data.choices?.[0]?.message?.content || 'No content';
            console.log(`   Sample response: "${reply.slice(0, 50)}..."`);
          } catch (e) {
            console.log(`   Response received: ${body.slice(0, 100)}...`);
          }
          resolve(true);
        } else {
          console.log(`⚠️  Endpoint returned status ${res.statusCode}`);
          console.log(`   Response: ${body.slice(0, 100)}...`);
          resolve(false);
        }
      });
    });

    req.on('timeout', () => {
      console.log('⚠️  Endpoint timeout (10s)');
      resolve(false);
    });

    req.on('error', (err) => {
      console.log('❌ Cannot reach OmniRoute endpoint');
      resolve(false);
    });

    req.setTimeout(10000);
    req.write(postData);
    req.end();
  });
}

// Run tests
(async () => {
  const omnirouteRunning = await testOmniRouteConnection();
  const endpointWorking = await testOpenAIEndpoint();

  console.log('\n' + '='.repeat(50));
  console.log('📊 VERIFICATION SUMMARY');
  console.log('='.repeat(50));

  if (omnirouteRunning && endpointWorking) {
    console.log('✅ OmniRoute is fully operational');
    console.log('\n🎯 Next Steps:');
    console.log('1. Start OmniRoute: start_omniroute.bat');
    console.log('2. OpenClaw will now use OmniRoute as primary model');
    console.log('3. OmniRoute will automatically route to working providers');
    console.log('\n📍 OmniRoute Dashboard: http://localhost:20128');
    console.log('🔌 OpenAI Endpoint: http://localhost:20128/v1/chat/completions');
  } else {
    console.log('⚠️  OmniRoute needs to be started');
    console.log('\n🎯 Start OmniRoute:');
    console.log('   Run: start_omniroute.bat');
    console.log('\n📖 Or manually:');
    console.log('   cd C:\\Users\\farha\\.omniroute');
    console.log('   npx omniroute --config config.json');
  }

  console.log('='.repeat(50));
  console.log('✨ Setup Complete!');
  console.log('='.repeat(50));
})();
