// Dev helper: inspect Neon Postgres tables using DATABASE_URL from env or frontend/.env.local.
// Never prints connection strings or secrets.
const fs = require('fs');
const path = require('path');

function getDatabaseUrl() {
  if (process.env.DATABASE_URL) return process.env.DATABASE_URL;
  const envPath = path.resolve(__dirname, '../../frontend/.env.local');
  if (fs.existsSync(envPath)) {
    for (const line of fs.readFileSync(envPath, 'utf8').split(/\r?\n/)) {
      if (!line || line.startsWith('#') || !line.includes('=')) continue;
      const i = line.indexOf('=');
      if (line.slice(0, i).trim() === 'DATABASE_URL') {
        return line.slice(i + 1).trim().replace(/^['"]|['"]$/g, '');
      }
    }
  }
  throw new Error('DATABASE_URL not set in environment or frontend/.env.local');
}

const { neon } = require(path.resolve(__dirname, '../../frontend/node_modules/@neondatabase/serverless'));
const sql = neon(getDatabaseUrl());

(async () => {
  const ping = await sql`SELECT 1 AS ok`;
  console.log('PING:', JSON.stringify(ping));
  const tables = await sql`SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name`;
  console.log('TABLES:', JSON.stringify(tables.map(t => t.table_name)));
})().catch(e => {
  console.error('ERR:', e.message);
  process.exit(1);
});
