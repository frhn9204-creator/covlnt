const https = require('https');

async function researchFreellmapi() {
  console.log('🔍 Researching Freellmapi platform...\n');

  const endpoints = [
    { url: 'https://freellmapi.com', path: '/api/models' },
    { url: 'https://api.freellmapi.com', path: '/models' },
    { url: 'https://api.freellmapi.com', path: '/v1/models' },
    { url: 'https://freellmapi.com/api', path: '/models' },
    { url: 'https://www.freellmapi.com', path: '/api/models' },
    { url: 'https://freellmapi.com', path: '/v1/models' }
  ];

  for (const endpoint of endpoints) {
    await testEndpoint(endpoint.url, endpoint.path);
    console.log('\n---\n');
  }

  // Check freellmapi website
  console.log('🌐 Checking freellmapi.com website...\n');
  const webOptions = {
    hostname: 'freellmapi.com',
    path: '/',
    method: 'GET',
    timeout: 15000
  };

  https.get(webOptions, (res) => {
    let data = '';
    res.on('data', chunk => data += chunk);
    res.on('end', () => {
      console.log('Website content (first 500 chars):');
      console.log(data.slice(0, 500));
      console.log('\n---\n');
    });
  }).on('error', (e) => {
    console.log('Error connecting to website:', e.message);
  });
}

function testEndpoint(url, path) {
  return new Promise((resolve) => {
    const options = {
      hostname: new URL(url).hostname,
      port: new URL(url).port || 443,
      path: path,
      method: 'GET',
      timeout: 10000
    };

    https.get(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          console.log(`✅ ${url}${path}`);
          console.log(JSON.stringify(json, null, 2));
          resolve({ success: true, data: json });
        } catch (e) {
          console.log(`⚠️  ${url}${path} - Not JSON: ${data.slice(0, 100)}`);
          resolve({ success: false, data: data.slice(0, 100) });
        }
      });
    }).on('error', (e) => {
      console.log(`❌ ${url}${path} - ${e.message}`);
      resolve({ success: false, error: e.message });
    });
  });
}

researchFreellmapi();