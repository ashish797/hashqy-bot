#!/usr/bin/env python3
"""Batch publish all 100 blog posts to Ghost as drafts."""

import jwt
import time
import requests
import json
import os
import re
import glob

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
    html = re.sub(r'<!--[\s\S]*?-->', '', html)
    html = re.sub(r'<h2[^>]*>.*?</h2>', '', html, count=1, flags=re.DOTALL)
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

# Get all post files sorted numerically
post_dir = '/data/.openclaw/workspace/hashqy.bot/posts'
files = sorted(glob.glob(f'{post_dir}/post-*.html'), key=lambda x: int(re.search(r'-(\d+)', x).group(1)))

print(f"Found {len(files)} post files to publish")
print("=" * 50)

results = []
errors = []

for f in files:
    with open(f, 'r') as fh:
        content = fh.read()
    
    title = extract_title(content)
    meta = extract_meta_desc(content)
    html = clean_html(content)
    
    if not title or title == "Untitled Post":
        errors.append(f"SKIP {os.path.basename(f)}: No title found")
        continue
    
    status, resp = publish_post(title, html, meta)
    
    if status == 201:
        post_id = resp['posts'][0]['id']
        slug = resp['posts'][0]['slug']
        results.append({'title': title, 'slug': slug, 'id': post_id, 'file': os.path.basename(f)})
        print(f"✅ {os.path.basename(f)}: {title}")
    else:
        err_msg = json.dumps(resp)[:150] if isinstance(resp, dict) else str(resp)[:150]
        errors.append(f"❌ {os.path.basename(f)}: {status} - {err_msg}")
        print(f"❌ {os.path.basename(f)}: {status}")

print(f"\n{'=' * 50}")
print(f"Published: {len(results)}/{len(files)} posts as drafts")
if errors:
    print(f"Errors: {len(errors)}")
    for e in errors:
        print(f"  {e}")
print(f"{'=' * 50}")
