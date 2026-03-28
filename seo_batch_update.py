#!/usr/bin/env python3
"""Batch SEO meta field updater for Ghost CMS posts."""

import jwt, time, requests, json, re, sys

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'

def get_token():
    key_id, key_secret = ADMIN_KEY.split(':')
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)

def get_headers():
    return {'Authorization': f'Ghost {get_token()}', 'Content-Type': 'application/json'}

def fetch_all_posts():
    """Fetch all posts that need meta fields."""
    posts = []
    page = 1
    while True:
        url = f'{API_URL}/posts/?limit=15&page={page}&fields=id,title,slug,excerpt,meta_title,meta_description,updated_at'
        resp = requests.get(url, headers=get_headers(), timeout=15)
        data = resp.json()
        batch = data.get('posts', [])
        if not batch:
            break
        for p in batch:
            if not p.get('meta_title') or not p.get('meta_description'):
                posts.append(p)
        total_pages = data.get('meta', {}).get('pagination', {}).get('pages', 1)
        if page >= total_pages:
            break
        page += 1
        time.sleep(0.1)
    return posts

def clean_meta_title(title):
    """Clean title for meta_title, max 70 chars."""
    # Remove trailing ellipsis that Ghost sometimes adds
    title = re.sub(r'\.\.\.$', '', title).strip()
    if len(title) > 70:
        title = title[:67].rsplit(' ', 1)[0] + '...'
    return title

def clean_meta_description(excerpt):
    """Clean excerpt for meta_description, max 155 chars."""
    if not excerpt:
        return None
    excerpt = excerpt.strip()
    if len(excerpt) > 155:
        excerpt = excerpt[:152].rsplit(' ', 1)[0] + '...'
    return excerpt

def update_post(post_id, meta_title, meta_description, updated_at):
    """Update a post's meta fields."""
    update = {
        'posts': [{
            'updated_at': updated_at,
            'meta_title': meta_title,
        }]
    }
    if meta_description:
        update['posts'][0]['meta_description'] = meta_description
    
    resp = requests.put(f'{API_URL}/posts/{post_id}/', json=update, headers=get_headers(), timeout=10)
    return resp.status_code == 200

def main():
    print("Fetching posts that need SEO meta fields...")
    posts = fetch_all_posts()
    print(f"Found {len(posts)} posts needing meta fields.")
    
    if not posts:
        print("All posts already have meta fields. Done!")
        return
    
    success = 0
    fail = 0
    
    for i, post in enumerate(posts):
        meta_title = clean_meta_title(post['title'])
        meta_description = clean_meta_description(post.get('excerpt'))
        
        if not meta_title:
            print(f"  SKIP (no title): {post['id']}")
            continue
        
        ok = update_post(post['id'], meta_title, meta_description, post['updated_at'])
        if ok:
            success += 1
        else:
            fail += 1
        
        if (i + 1) % 50 == 0:
            print(f"  Progress: {i+1}/{len(posts)} (ok={success}, fail={fail})")
        
        # Rate limit: ~5 req/sec to be safe
        time.sleep(0.2)
    
    print(f"\nDone! Updated: {success}, Failed: {fail}, Total: {len(posts)}")

if __name__ == '__main__':
    main()
