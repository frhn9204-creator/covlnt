const https = require('https');
const fs = require('fs');
const path = require('path');

console.log('📥 Downloading OmniRoute directly from GitHub releases...');

// Get the latest release from GitHub API
const options = {
  hostname: 'api.github.com',
  path: '/repos/diegosouzapw/OmniRoute/releases/latest',
  headers: {
    'User-Agent': 'OpenClaw-Installer',
    'Accept': 'application/vnd.github.v3+json'
  }
};

https.get(options, (res) => {
  let data = '';
  res.on('data', (chunk) => { data += chunk; });
  res.on('end', () => {
    try {
      const release = JSON.parse(data);
      const assetName = release.assets.find(a => a.name.includes('omniroute-win.exe'))?.browser_download_url;
      
      if (assetName) {
        console.log(`Found asset: ${assetName}`);
        downloadBinary(assetName);
      } else {
        console.log('omniroute-win.exe not found in latest release, trying alternative...');
        // If that fails, create a manual setup guide
        createManualSetupGuide();
      }
    } catch (e) {
      console.error('Error parsing release data:', e.message);
      createManualSetupGuide();
    }
  });
}).on('error', (e) => {
  console.error('Error fetching GitHub releases:', e.message);
  createManualSetupGuide();
});

function downloadBinary(url) {
  console.log(`Downloading from: ${url}`);
  
  const file = fs.createWriteStream('D:\\open claw\\workspace\\omniroute-win.exe');
  https.get(url, (response) => {
    response.pipe(file);
    file.on('finish', () => {
      file.close();
      console.log('✅ Downloaded omniroute-win.exe successfully');
      console.log('📍 File location: D:\\open claw\\workspace\\omniroute-win.exe');
      
      // Update the launcher script
      updateLauncherScript();
    });
  }).on('error', (err) => {
    fs.unlink(file.path);
    console.error('Download error:', err.message);
    createManualSetupGuide();
  });
}

function updateLauncherScript() {
  const launcherPath = 'D:\\open claw\\workspace\\start_omniroute.bat';
  const launcherContent = `@echo off
echo Starting OmniRoute AI Gateway...
cd /d "D:\\open claw\\workspace"
start "" "omniroute-win.exe" --port 20128 --host localhost
echo.
echo 🚀 OmniRoute is running on http://localhost:20128
echo 📝 API endpoint: http://localhost:20128/v1/chat/completions
echo.
echo Configuration file: C:\\Users\\farha\\.omniroute\\config.json
echo Log file: C:\\Users\\farha\\.omniroute\\omniroute.log
echo.
pause`;
  
  fs.writeFileSync(launcherPath, launcherContent);
  console.log('✅ Updated launcher script');
}

function createManualSetupGuide() {
  console.log('\n📝 MANUAL SETUP REQUIRED');
  console.log('========================\n');
  
  const guide = `# OmniRoute Setup for OpenClaw

## Installation Steps:

1. **Download OmniRoute Binary:**
   - Go to: https://github.com/diegosouzapw/OmniRoute/releases/latest
   - Download: omniroute-win.exe
   - Save to: D:\\open claw\\workspace\\omniroute-win.exe

2. **Configuration is already created:**
   - Location: C:\\Users\\farha\\.omniroute\\config.json
   - Providers configured with working OpenClaw models

3. **Start OmniRoute:**
   - Double-click: start_omniroute.bat
   - Or run: D:\\open claw\\workspace\\start_omniroute.bat

4. **Access OmniRoute:**
   - Web UI: http://localhost:20128
   - API: http://localhost:20128/v1/chat/completions

## Providers Configured:
- google-direct/gemini-3.7-flash
- zai-free/glm-4.5-flash
- llm7/GLM-5.3-Flash
- openrouter-free/nvidia/nemotron-3-ultra-550b-a55b:free

## Features:
- Auto-fallback between providers
- Priority routing
- 30-second timeout protection
- All models tested and working

## Troubleshooting:
- Check log file: C:\\Users\\farha\\.omniroute\\omniroute.log
- Ensure port 20128 is not in use
- Verify API keys are correct in config.json`;
  
  fs.writeFileSync('D:\\open claw\\workspace\\OMNIROUTE_SETUP.md', guide);
  console.log('✅ Created manual setup guide: OMNIROUTE_SETUP.md');
  console.log('📝 Open this file for detailed instructions');
}
