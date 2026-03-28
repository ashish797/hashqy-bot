# Backup & Restore Guide

## What's Backed Up

### 1. Gateway Config (`openclaw-config.json`)
Full OpenClaw gateway configuration including:
- Agent definitions (9 agents)
- Channel configs (Telegram, WhatsApp, Discord, etc.)
- Plugin config (cache-stability-engine, agent-memory)
- Model settings
- Secrets are REDACTED — fill them in before restoring

### 2. Cron Jobs (`cron-jobs.json`)
Schedule definitions for hashqy-bot's automated jobs:
| Job | Interval | Purpose |
|-----|----------|---------|
| blog-batch | 2h | Generate 5 blog posts |
| blog-review | 1h | QA + format check recent posts |
| seo-optimizer | 1h | Fix metadata, add internal links |
| world-news-batch | 2h | Generate 10 world news articles |
| hashqy-uptime | 30min | Site health check |
| 404-monitor | 24h | Check for broken links |

### 3. Agent Workspace (entire repo)
- `SOUL.md` — Agent personality
- `AGENTS.md` — Agent identity
- `USER.md` — Owner info
- `TOOLS.md` — Ghost API config, local setup notes
- `HEARTBEAT.md` — Health check procedures
- All scripts (`ghost_publish.py`, `fix_all_posts.py`, etc.)
- Skills (`ai-humanizer`, `seo-optimizer`)

## How to Restore

### Step 1: Reinstall OpenClaw
```bash
npm install -g openclaw
```

### Step 2: Restore Gateway Config
```bash
cp backup/openclaw-config.json /data/.openclaw/openclaw.json
# Edit and fill in REDACTED tokens:
# - OPENROUTER_API_KEY
# - Telegram botToken
# - hooks.token
# - gateway.auth.token
# - gateway.remote.token
```

### Step 3: Restore Cron Jobs
After gateway is running, recreate each cron job via OpenClaw CLI or agent commands.
See `cron-jobs.json` for the schedule definitions. Full payloads are in the
gateway state (not backed up here since they contain API keys).

### Step 4: Clone Agent Workspace
```bash
cd /data/.openclaw/workspace/
git clone https://github.com/ashish797/hashqy-bot.git hashqy.bot
```

### Step 5: Install Ghost
```bash
# Ghost was at /data/hashqy.com/
# Restore Ghost database from backup
# Update config.development.json url to https://hashqy.com
```

### Step 6: Start Everything
```bash
openclaw gateway start
# Ghost: cd /data/hashqy.com && node current/index.js &
```

## Secrets You Need
- OpenRouter API key(s)
- Telegram bot token
- Ghost Admin API key
- Ghost Content API key
- GitHub API token
- Tavily API key (if used)
