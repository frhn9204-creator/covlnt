const fs = require('fs');

const cfg = JSON.parse(fs.readFileSync('C:\\Users\\farha\\.openclaw\\openclaw.json', 'utf8'));

const keys = {
  zai: cfg.models.providers['zai-free'].apiKey,
  llm7: cfg.models.providers.llm7.apiKey,
  google: cfg.models.providers['google-direct'].apiKey,
  openrouter: cfg.models.providers['openrouter-free'].apiKey
};

console.log(JSON.stringify(keys, null, 2));