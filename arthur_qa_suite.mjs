#!/usr/bin/env node
/**
 * A.R.T.H.U.R. Lightweight HTTP Asset & Link QA Regression Suite (Zero external dependency)
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const PORT = 8096;
const ROOT = process.cwd();

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const u = (req.url || '/').split('?')[0];
      let rel = u === '/' ? 'index.html' : u.replace(/^\/+/, '');
      let full = path.resolve(ROOT, rel);
      if (!fs.existsSync(full) && !path.extname(full)) {
        if (fs.existsSync(full + '.html')) full += '.html';
      }
      if (!full.startsWith(ROOT)) {
        res.writeHead(403);
        return res.end('Forbidden');
      }
      fs.readFile(full, (err, data) => {
        if (err) {
          res.writeHead(404);
          return res.end('Not found');
        }
        const ext = path.extname(full).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
        res.end(data);
      });
    });
    server.listen(PORT, '127.0.0.1', () => resolve(server));
  });
}

async function checkUrl(url) {
  return new Promise((resolve) => {
    http.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => resolve({ status: res.statusCode, body: data }));
    }).on('error', err => resolve({ status: 500, error: err.message }));
  });
}

async function runTests() {
  const server = await startServer();
  console.log(`[QA] Test server running on http://127.0.0.1:${PORT}`);

  const endpoints = [
    '/',
    '/index.html',
    '/projects.json',
    '/app.js',
    '/styles.css',
    '/cosmic-rays/index.html',
    '/tape-echo/index.html',
    '/phosphor-drift/index.html',
    '/one-ring/index.html'
  ];

  let failures = 0;
  for (const ep of endpoints) {
    const res = await checkUrl(`http://127.0.0.1:${PORT}${ep}`);
    if (res.status === 200) {
      console.log(`[+] ${ep} -> 200 OK (${res.body.length} bytes)`);
    } else {
      console.error(`[-] ${ep} -> Status ${res.status}`);
      failures++;
    }
  }

  // Check specific HTML files for Ko-fi links and assets
  const htmlFiles = [
    'index.html',
    'cosmic-rays/index.html',
    'tape-echo/index.html',
    'phosphor-drift/index.html',
    'one-ring/index.html'
  ];

  for (const file of htmlFiles) {
    const content = fs.readFileSync(path.resolve(ROOT, file), 'utf8');
    const hasKofi = content.includes('ko-fi.com/verygooddesigns');
    if (hasKofi) {
      console.log(`[+] ${file} has Ko-fi CTA link`);
    } else {
      console.warn(`[!] ${file} missing Ko-fi CTA link`);
    }
  }

  server.close();

  if (failures > 0) {
    console.error(`\n[FAIL] QA suite encountered ${failures} failure(s).`);
    process.exit(1);
  } else {
    console.log(`\n[PASS] All hub & product page HTTP & asset regression checks passed successfully.`);
    process.exit(0);
  }
}

runTests().catch(err => {
  console.error(err);
  process.exit(1);
});
