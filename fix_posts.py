#!/usr/bin/env python3
"""Fix all posts by converting HTML content to Lexical format."""

import jwt, time, requests, json, re, os, glob

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')

def get_headers():
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)
    return {'Authorization': f'Ghost {token}', 'Content-Type': 'application/json', 'Accept': 'application/json'}

def html_to_lexical(html):
    """Convert simple HTML to Lexical JSON for Ghost 6.x."""
    children = []
    html = re.sub(r'<!--[\s\S]*?-->', '', html).strip()
    
    # Split into blocks by major tags
    blocks = re.split(r'(<h2[^>]*>.*?</h2>|<h3[^>]*>.*?</h3>|<p[^>]*>.*?</p>|<ul[^>]*>.*?</ul>|<ol[^>]*>.*?</ol>|<blockquote[^>]*>.*?</blockquote>)', html, flags=re.DOTALL)
    
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        
        # Extract text content
        text = re.sub(r'<[^>]+>', ' ', block).strip()
        text = re.sub(r'\s+', ' ', text)
        if not text:
            continue
        
        text_node = {
            "detail": 0, "format": 0, "mode": "normal", "style": "",
            "text": text, "type": "text", "version": 1
        }
        
        if re.match(r'<h2', block):
            children.append({
                "tag": "h2", "children": [text_node],
                "direction": "ltr", "format": "", "indent": 0,
                "type": "heading", "version": 1
            })
        elif re.match(r'<h3', block):
            children.append({
                "tag": "h3", "children": [text_node],
                "direction": "ltr", "format": "", "indent": 0,
                "type": "heading", "version": 1
            })
        elif re.match(r'<li', block):
            # Handle list items
            children.append({
                "children": [text_node],
                "direction": "ltr", "format": "", "indent": 0,
                "type": "listitem", "value": len([c for c in children if c.get("type") == "listitem"]) + 1,
                "version": 1
            })
        elif re.match(r'<blockquote', block):
            children.append({
                "children": [{
                    "children": [text_node],
                    "direction": "ltr", "format": "", "indent": 0,
                    "type": "paragraph", "version": 1
                }],
                "direction": "ltr", "format": "", "indent": 0,
                "type": "quote", "version": 1
            })
        else:
            children.append({
                "children": [text_node],
                "direction": "ltr", "format": "", "indent": 0,
                "type": "paragraph", "version": 1
            })
    
    if not children:
        children = [{"children": [], "direction": "ltr", "format": "", "indent": 0, "type": "paragraph", "version": 1}]
    
    return json.dumps({
        "root": {
            "children": children,
            "direction": "ltr", "format": "", "indent": 0,
            "type": "root", "version": 1
        }
    })

# Step 1: Delete all posts with empty content
print("Step 1: Finding posts with empty content...")
page = 1
empty_posts = []
while True:
    resp = requests.get(f'{API_URL}/posts/?limit=15&page={page}&fields=id,title,lexical,slug', headers=get_headers())
    data = resp.json()
    posts = data.get('posts', [])
    if not posts:
        break
    for p in posts:
        lexical = p.get('lexical', '')
        if not lexical or '"children":[]' in lexical or len(lexical) < 200:
            empty_posts.append(p)
    total_pages = data.get('meta', {}).get('pagination', {}).get('pages', 1)
    if page >= total_pages:
        break
    page += 1

print(f"Found {len(empty_posts)} posts with empty content")

# Step 2: Match empty posts to local HTML files
print("\nStep 2: Matching to local files...")
post_dir = '/data/.openclaw/workspace/hashqy.bot/posts'
local_files = {}
for f in glob.glob(f'{post_dir}/post-*.html'):
    with open(f) as fh:
        content = fh.read()
    # Extract title from h2
    title_match = re.search(r'<h2[^>]*>(.*?)</h2>', content, re.DOTALL)
    if title_match:
        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()
        local_files[title] = content

print(f"Found {len(local_files)} local HTML files")

# Step 3: Fix each empty post
print("\nStep 3: Fixing posts...")
fixed = 0
for p in empty_posts:
    title = p['title']
    slug = p['slug']
    
    # Find matching local file
    html_content = local_files.get(title)
    if not html_content:
        # Try fuzzy match
        for local_title, local_html in local_files.items():
            if title[:30] in local_title or local_title[:30] in title:
                html_content = local_html
                break
    
    if not html_content:
        print(f"  ⚠️ No local file for: {title[:50]}")
        continue
    
    # Convert to Lexical
    lexical = html_to_lexical(html_content)
    
    # Update the post
    resp = requests.put(f'{API_URL}/posts/{p["id"]}/', headers=get_headers(), json={
        'posts': [{
            'id': p['id'],
            'lexical': lexical,
            'updated_at': p.get('updated_at', time.strftime('%Y-%m-%dT%H:%M:%S.000Z')),
        }]
    })
    
    if resp.status_code == 200:
        fixed += 1
        if fixed % 20 == 0:
            print(f"  ✅ Fixed {fixed}/{len(empty_posts)}...")
    else:
        print(f"  ❌ {title[:40]}: {resp.status_code}")

print(f"\nDone! Fixed {fixed}/{len(empty_posts)} posts")
