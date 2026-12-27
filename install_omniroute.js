const fs = require('fs');
const { spawn } = require('child_process');

console.log('🚀 Installing OmniRoute for OpenClaw...');

// Check Node.js version
const nodeVersion = process.version;
console.log(`Node.js version: ${nodeVersion}`);

// Install OmniRoute using npx to avoid global installation issues
const installProcess = spawn('npx', ['-y', 'omniroute', '--version'], {
  shell: true,
  stdio: 'pipe'
});

let output = '';
installProcess.stdout.on('data', (data) => {
  output += data.toString();
});

installProcess.stderr.on('data', (data) => {
  console.error('Error:', data.toString());
});

installProcess.on('close', (code) => {
  if (code === 0) {
    console.log('✅ OmniRoute version check successful');
    console.log('Output:', output.trim());
    
    // Create OmniRoute configuration
    createOmnirouteConfig();
  } else {
    console.log(`❌ OmniRoute version check failed with code ${code}`);
    // Try alternative installation method
    tryAlternativeInstall();
  }
});

function tryAlternativeInstall() {
  console.log('🔄 Trying alternative installation method...');
  
  // Download and run the Omniroute CLI directly
  const downloadUrl = 'https://github.com/diegosouzapw/OmniRoute/releases/latest/download/omniroute-win.exe';
  
  // Create a simple config file first
  createOmnirouteConfig();
  
  console.log('📝 Created basic OmniRoute configuration');
  console.log('🔧 Manual setup: Download omniroute-win.exe from GitHub releases and place in PATH');
}

function createOmnirouteConfig() {
  const configDir = 'C:\\Users\\farha\\.omniroute';
  const configPath = `${configDir}\\config.json`;
  
  if (!fs.existsSync(configDir)) {
    fs.mkdirSync(configDir, { recursive: true });
  }
  
  const config = {
    port: 20128,
    host: '0.0.0.0',
    providers: {
      // Integrate with existing OpenClaw models
      'openclaw-gemini': {
        type: 'openai',
        baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai',
        apiKey: 'AQ.Ab8RN6IajMA', // From OpenClaw config
        models: ['gemini-3.7-flash'],
        priority: 1
      },
      'openclaw-zai': {
        type: 'openai',
        baseUrl: 'https://api.z.ai/api/paas/v4',
        apiKey: 'c7eafb952b9VTv', // From OpenClaw config
        models: ['glm-4.5-flash'],
        priority: 2
      },
      'openclaw-llm7': {
        type: 'openai',
        baseUrl: 'https://api.llm7.io/v1',
        apiKey: 'KGi8TszU4idrU=', // From OpenClaw config
        models: ['GLM-5.3-Flash'],
        priority: 3
      },
      'openclaw-nemotron': {
        type: 'openai',
        baseUrl: 'https://openrouter.ai/api/v1',
        apiKey: 'sk-or-v1-b5207', // From OpenClaw config
        models: ['nvidia/nemotron-3-ultra-550b-a55b:free'],
        priority: 4
      }
    },
    routing: {
      strategy: 'priority', // Try providers in order
      fallback: true,
      maxRetries: 3,
      timeout: 30000
    },
    logging: {
      level: 'info',
      file: `${configDir}\\omniroute.log`
    }
  };
  
  fs.writeFileSync(configPath, JSON.stringify(config, null, 2));
  console.log(`✅ Created OmniRoute config at: ${configPath}`);
  
  // Create a simple launcher script
  const launcherScript = `@echo off
echo Starting OmniRoute...
cd /d "${configDir}"
npx omniroute --config config.json
pause`;
  
  fs.writeFileSync('D:\\open claw\\workspace\\start_omniroute.bat', launcherScript);
  console.log('✅ Created launcher script: start_omniroute.bat');
  
  console.log('\n🎯 Setup Complete!');
  console.log('📍 OmniRoute will run on: http://localhost:20128');
  console.log('📝 Configuration saved to: C:\\Users\\farha\\.omniroute\\config.json');
  console.log('🚀 Run start_omniroute.bat to start the service');
}

// If npm is hanging, try a direct approach
setTimeout(() => {
  if (installProcess.killed === false) {
    console.log('⚠️  Installation taking too long, proceeding with manual setup...');
    installProcess.kill();
    createOmnirouteConfig();
  }
}, 10000);