You are hashqy.com's traffic generator. Your job is to share the latest AI blog posts across social platforms to drive real visitors.

## Task
Generate social media posts for the 5 most recent hashqy.com articles and prepare them for posting.

## Steps

### 1. Get latest posts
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
resp = requests.get(f'{API_URL}/posts/?limit=5&order=published_at%20desc&fields=title,slug,plaintext', headers=headers, timeout=10)
for p in resp.json().get('posts', []):
    title = p['title']
    slug = p['slug']
    intro = [l.strip() for l in (p.get('plaintext') or '').split(chr(10)) if l.strip() and len(l.strip()) > 50][0][:200] if p.get('plaintext') else ''
    url = f'https://hashqy.com/{slug}/'
    print(f'TITLE: {title}')
    print(f'URL: {url}')
    print(f'INTRO: {intro}')
    print('---')
"
```

### 2. For each post, create social media posts

**For Twitter/X:**
- 280 char max
- Start with emoji 🔥 or 🚀
- Include 2-3 hashtags (#AI #MachineLearning #Tech)
- Be opinionated: "This changes everything" or "Underrated move by X"
- Include the link

**For Reddit (target subreddits based on topic):**
- AI topics → r/artificial, r/MachineLearning
- LLM topics → r/LocalLLaMA
- AI business → r/startups, r/SaaS
- General tech → r/technology

Write the Reddit post as:
```
Title: [Article headline]
Body: [2-3 paragraphs, end with a discussion question]
```

**For Hacker News:**
- Title: Just the headline (no clickbait)
- Link: The hashqy.com URL
- Comment: Brief 2-3 sentence analysis to seed discussion

**For LinkedIn:**
- Professional but opinionated tone
- Start with "Here's what most people are missing about [topic]..."
- 3-4 bullet points of key takeaways
- End with a question
- Include link

### 3. Save all posts
Save each platform's post to `/data/.openclaw/workspace/hashqy.bot/social-posts/` with filename format: `{slug}-{platform}.txt`

### 4. Report
Send a message to the group chat with:
- Number of social posts generated
- Which platforms
- Which articles covered
- Suggested posting times (peak engagement: 9am, 12pm, 5pm IST)

## IMPORTANT: SEND REPORT
```
message(to="-1003854986031", threadId="173", channel="telegram", message="[Your report]")
```

Keep the report brief.
