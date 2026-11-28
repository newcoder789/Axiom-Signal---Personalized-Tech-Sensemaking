// Dev helper: start Next.js dev server and probe auth providers, 401 API routes, and 307 page redirects.
const { spawn, execSync } = require('child_process');
const path = require('path');

const frontendDir = path.resolve(__dirname, '../../frontend');
const isWin = process.platform === 'win32';

const srv = spawn(isWin ? 'npx.cmd' : 'npx', ['next', 'dev', '--webpack', '-p', '3000'], {
  cwd: frontendDir,
  shell: isWin,
  stdio: ['ignore', 'pipe', 'pipe'],
});

async function waitForReady() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch('http://localhost:3000/api/auth/providers');
      if (r.ok) return;
    } catch {}
    await new Promise(r => setTimeout(r, 1000));
  }
  throw new Error('Server did not become ready in 60s');
}

(async () => {
  await waitForReady();
  const provRes = await fetch('http://localhost:3000/api/auth/providers');
  const provJson = await provRes.json();
  console.log('PROVIDERS_STATUS:', provRes.status, 'KEYS:', Object.keys(provJson));

  for (const page of ['/', '/journal', '/focus', '/decide']) {
    const res = await fetch('http://localhost:3000' + page, { redirect: 'manual' });
    console.log(`PAGE GET ${page} -> ${res.status} location=${res.headers.get('location') || 'none'}`);
  }
})()
  .catch(err => {
    console.error('PROBE_ERROR:', err.message);
    process.exitCode = 1;
  })
  .finally(() => {
    try {
      if (isWin && srv.pid) execSync(`taskkill /F /T /PID ${srv.pid}`, { stdio: 'ignore' });
      else srv.kill('SIGKILL');
    } catch {}
    process.exit(process.exitCode || 0);
  });
