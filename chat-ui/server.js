// OpenClaw Chat UI — local server
// Serves a clean chat interface and proxies messages to the OpenClaw gateway.
// Binds to 127.0.0.1 ONLY — not exposed to the network.

const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { execFile } = require('child_process');

const HOST = '127.0.0.1';
const PORT = parseInt(process.env.PORT || '8733', 10);
const SESSION = process.env.CHAT_SESSION || 'agent:main:chatui';
const MAX_BODY = 4 * 1024 * 1024; // 4 MiB

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
  '.ico': 'image/x-icon',
};

// ---- locate the openclaw binary once at startup ---------------------------
let OPENCLAW_BIN = null;

// On Windows the openclaw CLI ships as a .cmd shim; spawning it needs a shell.
const SHELL = process.platform === 'win32';

function tryBinary(bin) {
  return new Promise((resolve) => {
    execFile(bin, ['--version'], { shell: SHELL, windowsHide: true, timeout: 20000 }, (err) => {
      resolve(err ? null : bin);
    });
  });
}

async function locateOpenclaw() {
  const candidates = [];
  if (process.env.OPENCLAW_BIN) candidates.push(process.env.OPENCLAW_BIN);
  candidates.push('openclaw');
  for (const c of candidates) {
    const found = await tryBinary(c);
    if (found) return found;
  }
  return null;
}

// ---- agent runner ----------------------------------------------------------
let queue = Promise.resolve();

function runAgent(message) {
  const tmp = path.join(os.tmpdir(), `ocui-${crypto.randomBytes(8).toString('hex')}.txt`);
  fs.writeFileSync(tmp, message, 'utf8');

  return new Promise((resolve, reject) => {
    const args = [
      'agent', '--session-key', SESSION,
      '--message-file', tmp,
      '--json', '--timeout', '300',
    ];
    execFile(OPENCLAW_BIN, args, { shell: SHELL, windowsHide: true, maxBuffer: 64 * 1024 * 1024 }, (err, stdout, stderr) => {
      fs.unlink(tmp, () => {});
      if (err) {
        let detail = String(stderr || '').trim();
        try {
          const j = JSON.parse(stdout);
          detail = j.error || j.message || detail;
        } catch { /* keep stderr detail */ }
        reject(new Error(detail || err.message || 'Agent failed'));
        return;
      }
      try {
        const j = JSON.parse(stdout);
        const payloads = (j.result && j.result.payloads) || [];
        const text = payloads.map((p) => (p && p.text) || '').filter(Boolean).join('\n\n')
          || (j.result && (j.result.finalAssistantVisibleText || j.result.finalAssistantRawText))
          || '';
        resolve({ reply: String(text), runId: j.runId || null, status: j.status || 'ok' });
      } catch {
        reject(new Error('Agent returned unparseable output'));
      }
    });
  });
}

function enqueue(message) {
  const task = queue.then(() => runAgent(message));
  queue = task.catch(() => {}); // keep the chain alive after errors
  return task;
}

// ---- static files ----------------------------------------------------------
const ROOT = __dirname;

function serveStatic(req, res, urlPath) {
  let filePath = path.normalize(path.join(ROOT, urlPath === '/' ? 'index.html' : urlPath));
  if (!filePath.startsWith(ROOT)) {
    res.writeHead(403); res.end('Forbidden'); return;
  }
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found');
      return;
    }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(filePath)] || 'application/octet-stream' });
    res.end(data);
  });
}

// ---- http server -----------------------------------------------------------
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);

  if (req.method === 'POST' && url.pathname === '/api/chat') {
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > MAX_BODY) req.destroy();
    });
    req.on('end', async () => {
      let message = '';
      try {
        message = String(JSON.parse(body || '{}').message || '').trim();
      } catch { /* handled below */ }
      if (!message) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Empty message' }));
        return;
      }
      try {
        const result = await enqueue(message);
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(result));
      } catch (e) {
        res.writeHead(502, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: String(e.message || e) }));
      }
    });
    return;
  }

  if (req.method === 'GET' && url.pathname === '/api/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true, bin: OPENCLAW_BIN, session: SESSION }));
    return;
  }

  if (req.method === 'GET') {
    serveStatic(req, res, url.pathname);
    return;
  }

  res.writeHead(405); res.end('Method not allowed');
});

locateOpenclaw().then((bin) => {
  if (!bin) {
    console.error('FATAL: could not locate the openclaw binary. Set OPENCLAW_BIN.');
    process.exit(1);
  }
  OPENCLAW_BIN = bin;
  server.listen(PORT, HOST, () => {
    console.log(`OpenClaw Chat UI running at http://${HOST}:${PORT}  (agent bin: ${bin})`);
    console.log(`Chat session key: ${SESSION}`);
  });
});

process.on('SIGTERM', () => server.close(() => process.exit(0)));
process.on('SIGINT', () => server.close(() => process.exit(0)));