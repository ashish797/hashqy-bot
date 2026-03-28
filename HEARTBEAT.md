# HEARTBEAT.md — hashqy.com Content Monitor

## 1. Cron Jobs Health

Run `cron list` — verify ALL three jobs are enabled and healthy:

| Job | Purpose | Expected |
|-----|---------|----------|
| `blog-batch` | Generate + publish 2 posts every 3 min | Enabled, consecutive errors = 0 |
| `blog-review` | Verify posts are visible on site every 15 min | Enabled, consecutive errors = 0 |
| `hashqy-uptime` | Keep site alive every 30 min | Enabled, consecutive errors = 0 |

If ANY job is disabled, has consecutive errors, or last run failed → **alert immediately**.

## 2. Post Volume Check

Run this Ghost API check:
```bash
python3 -c "
import jwt, time, requests, json
API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')
iat = int(time.time())
header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)
headers = {'Authorization': f'Ghost {token}', 'Content-Type': 'application/json'}
resp = requests.get(f'{API_URL}/posts/?limit=50&order=published_at%20desc&fields=title,published_at,status,lexical', headers=headers, timeout=10)
data = resp.json()
posts = data.get('posts', [])
now = time.time()
hour_ago = now - 3600
recent = [p for p in posts if p.get('published_at') and time.mktime(time.strptime(p['published_at'][:19], '%Y-%m-%dT%H:%M:%S')) > hour_ago]
empty = [p for p in recent if not (p.get('lexical') and len(p.get('lexical','')) > 200)]
print(f'Posts in last hour: {len(recent)}')
print(f'Empty body posts: {len(empty)}')
if recent:
    print(f'Latest: {recent[0][\"title\"][:60]} at {recent[0][\"published_at\"][:16]}')
if empty:
    print(f'EMPTY POSTS (need fix): {[p[\"title\"][:40] for p in empty]}')
"
```

- If 0 posts in last hour → **alert**: pipeline is stalled
- If fewer than 10 posts in last hour → **warning**: output below target
- If any posts have empty Lexical body → **alert**: the Ghost Lexical bug is back

## 3. Site Alive Check

Quick ping: `curl -s -o /dev/null -w '%{http_code}' https://hashqy.com/`
- If not 200 → **alert** site is down

## Summary Rules

- All 3 cron jobs healthy + 10+ posts/hour + no empty bodies + site 200 → HEARTBEAT_OK
- Anything wrong → report the specific issue, don't just say "something's wrong"
