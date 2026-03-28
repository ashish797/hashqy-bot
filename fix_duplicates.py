#!/usr/bin/env python3
"""Fix duplicate posts by setting canonical_url on duplicates."""

import jwt, time, requests, re, sys

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
SITE_URL = 'https://hashqy.com'

def get_token():
    key_id, key_secret = ADMIN_KEY.split(':')
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)

def get_headers():
    return {'Authorization': f'Ghost {get_token()}', 'Content-Type': 'application/json'}

def fetch_all_posts():
    all_posts = {}
    page = 1
    while True:
        resp = requests.get(
            f'{API_URL}/posts/?limit=15&page={page}&fields=id,slug,title,published_at,canonical_url,updated_at',
            headers=get_headers(), timeout=15
        )
        data = resp.json()
        posts = data.get('posts', [])
        if not posts:
            break
        for p in posts:
            all_posts[p['slug']] = p
        pages = data['meta']['pagination']['pages']
        if page >= pages:
            break
        page += 1
        time.sleep(0.05)
    return all_posts

def find_duplicates(all_posts):
    """Find duplicate groups. Returns list of (dupe_post, canonical_slug) tuples."""
    dupes = []
    for slug, post in all_posts.items():
        m = re.match(r'^(.+)-(\d+)$', slug)
        if m:
            base = m.group(1)
            num = int(m.group(2))
            if base in all_posts and num >= 2:
                # Base slug exists — this numbered version is a duplicate
                dupes.append((post, base))
    return dupes

def set_canonical(post_id, canonical_url, updated_at):
    """Set canonical_url on a post."""
    update = {
        'posts': [{
            'updated_at': updated_at,
            'canonical_url': canonical_url
        }]
    }
    resp = requests.put(f'{API_URL}/posts/{post_id}/', json=update, headers=get_headers(), timeout=10)
    return resp.status_code == 200

def main():
    print("Fetching all posts...")
    all_posts = fetch_all_posts()
    print(f"Total posts: {len(all_posts)}")
    
    dupes = find_duplicates(all_posts)
    print(f"Duplicate posts to fix: {len(dupes)}")
    
    if not dupes:
        print("No duplicates found. Done!")
        return
    
    success = 0
    fail = 0
    skipped = 0
    
    for i, (post, canonical_slug) in enumerate(dupes):
        # Skip if already has correct canonical
        expected_url = f"{SITE_URL}/{canonical_slug}/"
        if post.get('canonical_url') == expected_url:
            skipped += 1
            continue
        
        canonical_url = f"{SITE_URL}/{canonical_slug}/"
        ok = set_canonical(post['id'], canonical_url, post['updated_at'])
        if ok:
            success += 1
        else:
            fail += 1
            print(f"  FAIL: {post['slug'][:50]}")
        
        if (i + 1) % 50 == 0:
            print(f"  Progress: {i+1}/{len(dupes)} (ok={success}, fail={fail}, skip={skipped})")
        
        time.sleep(0.2)
    
    print(f"\nDone! Updated: {success}, Failed: {fail}, Skipped (already set): {skipped}")

if __name__ == '__main__':
    main()
