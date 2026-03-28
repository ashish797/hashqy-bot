const express = require('express');
const Database = require('better-sqlite3');
const path = require('path');
const crypto = require('crypto');

const app = express();
const PORT = 48765;
const DB_PATH = path.join(__dirname, 'analytics.db');

// Initialize DB
const db = new Database(DB_PATH);
db.pragma('journal_mode = WAL');

db.exec(`
  CREATE TABLE IF NOT EXISTS pageviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL,
    referrer TEXT,
    user_agent TEXT,
    ip_hash TEXT,
    created_at DATETIME DEFAULT (datetime('now'))
  );
  CREATE INDEX IF NOT EXISTS idx_created ON pageviews(created_at);
  CREATE INDEX IF NOT EXISTS idx_path ON pageviews(path);
`);

// CORS for cross-origin tracking
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET,POST');
  res.header('Access-Control-Allow-Headers', 'Content-Type');
  if (req.method === 'OPTIONS') return res.sendStatus(200);
  next();
});

app.use(express.json());

// Tracking endpoint
app.get('/a.gif', (req, res) => {
  const { p, r } = req.query; // path, referrer
  const ua = req.headers['user-agent'] || '';
  const ip = req.headers['x-forwarded-for'] || req.socket.remoteAddress || '';

  // Hash IP for privacy
  const ipHash = crypto.createHash('sha256').update(ip + 'hashqy-salt-2026').digest('hex').slice(0, 16);

  try {
    db.prepare('INSERT INTO pageviews (path, referrer, user_agent, ip_hash) VALUES (?, ?, ?, ?)')
      .run(p || '/', r || '', ua, ipHash);
  } catch (e) { /* silent */ }

  // 1x1 transparent GIF
  const gif = Buffer.from('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7', 'base64');
  res.set({ 'Content-Type': 'image/gif', 'Cache-Control': 'no-store' });
  res.send(gif);
});

// Dashboard endpoint
app.get('/dashboard', (req, res) => {
  const totalViews = db.prepare('SELECT COUNT(*) as c FROM pageviews').get().c;
  const todayViews = db.prepare("SELECT COUNT(*) as c FROM pageviews WHERE created_at >= datetime('now', '-1 day')").get().c;
  const weekViews = db.prepare("SELECT COUNT(*) as c FROM pageviews WHERE created_at >= datetime('now', '-7 days')").get().c;
  const monthViews = db.prepare("SELECT COUNT(*) as c FROM pageviews WHERE created_at >= datetime('now', '-30 days')").get().c;

  const uniqueToday = db.prepare("SELECT COUNT(DISTINCT ip_hash) as c FROM pageviews WHERE created_at >= datetime('now', '-1 day')").get().c;
  const uniqueWeek = db.prepare("SELECT COUNT(DISTINCT ip_hash) as c FROM pageviews WHERE created_at >= datetime('now', '-7 days')").get().c;
  const uniqueMonth = db.prepare("SELECT COUNT(DISTINCT ip_hash) as c FROM pageviews WHERE created_at >= datetime('now', '-30 days')").get().c;

  const topPosts = db.prepare(`
    SELECT path, COUNT(*) as views
    FROM pageviews
    WHERE created_at >= datetime('now', '-7 days') AND path != '/'
    GROUP BY path ORDER BY views DESC LIMIT 20
  `).all();

  const topReferrers = db.prepare(`
    SELECT referrer, COUNT(*) as views
    FROM pageviews
    WHERE created_at >= datetime('now', '-7 days') AND referrer != '' AND referrer IS NOT NULL
    GROUP BY referrer ORDER BY views DESC LIMIT 10
  `).all();

  const hourlyToday = db.prepare(`
    SELECT strftime('%H', created_at) as hour, COUNT(*) as views
    FROM pageviews
    WHERE created_at >= datetime('now', '-1 day')
    GROUP BY hour ORDER BY hour
  `).all();

  res.send(`
<!DOCTYPE html>
<html><head><title>hashqy.com Analytics</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:-apple-system,system-ui,sans-serif;background:#0a0a0a;color:#e0e0e0;padding:20px}
  h1{font-size:1.5rem;margin-bottom:20px;color:#fff}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:30px}
  .card{background:#1a1a1a;border-radius:12px;padding:16px;text-align:center}
  .card .num{font-size:2rem;font-weight:700;color:#4ade80}
  .card .label{font-size:.75rem;color:#888;margin-top:4px}
  .section{background:#1a1a1a;border-radius:12px;padding:20px;margin-bottom:20px}
  .section h2{font-size:1.1rem;margin-bottom:12px;color:#fff}
  table{width:100%;border-collapse:collapse}
  td,th{padding:8px 12px;text-align:left;border-bottom:1px solid #222;font-size:.85rem}
  th{color:#888;font-weight:500}
  .bar{background:#4ade80;height:20px;border-radius:4px;opacity:.7;min-width:2px}
  .hourly{display:flex;align-items:flex-end;gap:4px;height:80px;margin-top:10px}
  .hourly .h{flex:1;background:#4ade80;border-radius:3px 3px 0 0;opacity:.7;min-height:2px;position:relative}
  .hourly .h span{position:absolute;bottom:-18px;left:50%;transform:translateX(-50%);font-size:.6rem;color:#666}
</style></head>
<body>
<h1>📊 hashqy.com Analytics</h1>
<div class="grid">
  <div class="card"><div class="num">${todayViews.toLocaleString()}</div><div class="label">Views Today</div></div>
  <div class="card"><div class="num">${weekViews.toLocaleString()}</div><div class="label">Views This Week</div></div>
  <div class="card"><div class="num">${monthViews.toLocaleString()}</div><div class="label">Views This Month</div></div>
  <div class="card"><div class="num">${totalViews.toLocaleString()}</div><div class="label">Total Views</div></div>
  <div class="card"><div class="num">${uniqueToday}</div><div class="label">Visitors Today</div></div>
  <div class="card"><div class="num">${uniqueWeek}</div><div class="label">Visitors This Week</div></div>
  <div class="card"><div class="num">${uniqueMonth}</div><div class="label">Visitors This Month</div></div>
</div>

<div class="section">
  <h2>⏰ Today by Hour</h2>
  <div class="hourly">
    ${Array.from({length:24}, (_,i) => {
      const h = String(i).padStart(2,'0');
      const v = hourlyToday.find(r => r.hour === h);
      const views = v ? v.views : 0;
      const max = Math.max(...hourlyToday.map(r=>r.views), 1);
      const pct = (views / max * 100) || 0;
      return `<div class="h" style="height:${Math.max(pct,2)}%"><span>${h}</span></div>`;
    }).join('')}
  </div>
</div>

<div class="section">
  <h2>🔥 Top Posts (Last 7 Days)</h2>
  <table>
    <tr><th>Path</th><th>Views</th><th></th></tr>
    ${topPosts.map(p => {
      const max = topPosts[0]?.views || 1;
      const pct = (p.views / max * 100);
      return `<tr><td>${p.path.slice(0,60)}</td><td>${p.views}</td><td><div class="bar" style="width:${pct}%"></div></td></tr>`;
    }).join('')}
  </table>
</div>

${topReferrers.length ? `<div class="section">
  <h2>🔗 Top Referrers</h2>
  <table>
    <tr><th>Source</th><th>Views</th></tr>
    ${topReferrers.map(r => `<tr><td>${r.referrer.slice(0,60)}</td><td>${r.views}</td></tr>`).join('')}
  </table>
</div>` : ''}

<p style="text-align:center;color:#444;margin-top:30px;font-size:.75rem">hashqy analytics · last updated: ${new Date().toISOString()}</p>
</body></html>
  `);
});

app.listen(PORT, '127.0.0.1', () => {
  console.log(`Analytics running on http://127.0.0.1:${PORT}/dashboard`);
});
