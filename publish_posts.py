#!/usr/bin/env python3
import jwt, time, requests, json, os, re, glob

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')

def get_token():
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)

def get_headers():
    return {
        'Authorization': f'Ghost {get_token()}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }

def extract_title(html):
    # Try to find h1 or h2 title
    match = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.DOTALL)
    if not match:
        match = re.search(r'<h2[^>]*>(.*?)</h2>', html, re.DOTALL)
    if match:
        return re.sub(r'<[^>]+>', '', match.group(1)).strip()
    return "Untitled Post"

def extract_meta_desc(html):
    match = re.search(r'<!--\s*meta[_\s-]?description[:\s]+(.*?)\s*-->', html, re.IGNORECASE)
    if match:
        return match.group(1).strip().strip('"').strip("'")
    return ""

def clean_html(html):
    # Remove HTML comments (meta tags etc)
    html = re.sub(r'<!--[\s\S]*?-->', '', html)
    # Remove h1 if present (Ghost uses its own title field)
    html = re.sub(r'<h1[^>]*>.*?</h1>', '', html, count=1, flags=re.DOTALL)
    return html.strip()

def publish_post(title, html_content, meta_description=""):
    data = {
        'title': title,
        'html': html_content,
        'status': 'draft',
    }
    if meta_description:
        data['custom_excerpt'] = meta_description[:300]
    
    resp = requests.post(f'{API_URL}/posts/', headers=get_headers(), json={'posts': [data]})
    return resp.status_code, resp.json()

# Blog files
base = '/data/.openclaw/workspace/hashqy.bot'
files = [
    f'{base}/blog-openai-hiring-enterprise.html',
    f'{base}/jensen-huang-ai-token-budget.html',
    f'{base}/wordpress-ai-agents-mcp-blog-post.html',
    f'{base}/meta-ai-content-moderation.html',
    f'{base}/signal-meta-ai-encrypted-confer.html',
    f'{base}/blog-microsoft-mai-image-2.html',
    f'{base}/uk-students-ai-education-2025.html',
    f'{base}/blog-europe-ai-paradox.html',
    f'{base}/posts/openai-desktop-super-app.md',
    f'{base}/blog-posts/google-gemini-macos-apple-intelligence-competition.html',
]

results = []
for f in files:
    if not os.path.exists(f):
        print(f"MISSING: {f}")
        continue
    
    with open(f, 'r') as fh:
        content = fh.read()
    
    title = extract_title(content)
    meta = extract_meta_desc(content)
    html = clean_html(content)
    
    status, resp = publish_post(title, html, meta)
    
    if status == 201:
        post_id = resp['posts'][0]['id']
        slug = resp['posts'][0]['slug']
        print(f"✅ {title}")
        print(f"   → https://hashqy.com/{slug}/")
        results.append({'title': title, 'slug': slug, 'id': post_id})
    else:
        print(f"❌ {title}: {status}")
        print(f"   {json.dumps(resp)[:200]}")

print(f"\n{'='*50}")
print(f"Published {len(results)}/{len(files)} posts as drafts")
print(f"{'='*50}")
