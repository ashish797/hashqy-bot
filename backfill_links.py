#!/usr/bin/env python3
"""Backfill internal links on old posts that have none.
Strategy: DELETE + RECREATE since Ghost 6.x rejects Lexical PUT updates.
ghost_publish.py's publish_post() auto-adds internal links.
"""
import json, time, requests, re, sys, os, random
sys.path.insert(0, '/data/.openclaw/workspace/hashqy.bot')

from ghost_publish import (
    get_headers, API_URL, html_to_lexical, strip_title,
    add_internal_links, detect_tags, fetch_recent_posts, HEADER_IMAGES
)

ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')

import jwt
def get_token():
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)

def api_get(path):
    r = requests.get(f'https://hashqy.com{path}', headers=get_headers(), timeout=15)
    return r.json()

def api_delete(post_id):
    r = requests.delete(f'{API_URL}/posts/{post_id}/', headers=get_headers(), timeout=15)
    return r.status_code

def extract_html_from_lexical(lexical_str):
    """Convert Lexical JSON back to HTML."""
    try:
        lex = json.loads(lexical_str)
    except:
        return ''
    
    root = lex.get('root', {})
    children = root.get('children', [])
    
    def node_to_html(node):
        t = node.get('type', '')
        
        if t == 'text':
            text = node.get('text', '')
            if not text.strip():
                return ''
            fmt = node.get('format', 0)
            if fmt & 1: text = f'<strong>{text}</strong>'
            if fmt & 2: text = f'<em>{text}</em>'
            if fmt & 8: text = f'<code>{text}</code>'
            return text
        
        if t == 'link':
            url = node.get('url', '#')
            inner = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<a href="{url}">{inner}</a>'
        
        if t == 'paragraph':
            inner = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<p>{inner}</p>' if inner.strip() else ''
        
        if t == 'heading':
            tag = node.get('tag', 'h2')
            inner = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<{tag}>{inner}</{tag}>'
        
        if t == 'list':
            tag = 'ol' if node.get('listType') == 'number' else 'ul'
            items = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<{tag}>{items}</{tag}>'
        
        if t == 'listitem':
            inner = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<li>{inner}</li>'
        
        if t == 'quote':
            inner = ''.join(node_to_html(c) for c in node.get('children', []))
            return f'<blockquote>{inner}</blockquote>'
        
        if t == 'code':
            text = ''.join(c.get('text', '') for c in node.get('children', []))
            return f'<pre><code>{text}</code></pre>'
        
        if t == 'root':
            return '\n'.join(node_to_html(c) for c in node.get('children', []))
        
        # Fallback
        if 'children' in node:
            return ''.join(node_to_html(c) for c in node['children'])
        return ''
    
    return node_to_html(root)


def publish_replacement(title, html_content, custom_excerpt='', feature_image=None):
    """Publish a post with internal links, preserving metadata."""
    html_clean = strip_title(html_content)
    # add_internal_links will add related links automatically
    html_with_links = add_internal_links(title, html_clean)
    lexical = html_to_lexical(html_with_links)
    tags = detect_tags(title, html_content)
    
    post_data = {
        'title': title,
        'lexical': lexical,
        'status': 'published',
    }
    
    if feature_image:
        post_data['feature_image'] = feature_image
    else:
        post_data['feature_image'] = random.choice(HEADER_IMAGES)
    
    if custom_excerpt:
        post_data['custom_excerpt'] = custom_excerpt[:300]
    if tags:
        post_data['tags'] = tags
    
    try:
        resp = requests.post(
            f'{API_URL}/posts/',
            headers=get_headers(),
            json={'posts': [post_data]},
            timeout=30
        )
        if resp.status_code == 201:
            p = resp.json()['posts'][0]
            return True, p['slug'], p['id']
        else:
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}", None
    except Exception as e:
        return False, str(e), None


def main():
    print("Fetching 50 most recent posts...")
    data = api_get('/ghost/api/v4/admin/posts/?limit=50&order=published_at%20desc&fields=id,title,slug,lexical,custom_excerpt,feature_image')
    posts = data.get('posts', [])
    print(f"Got {len(posts)} posts")
    
    # Filter no-links
    no_links = [p for p in posts if 'hashqy.com/' not in (p.get('lexical') or '')]
    print(f"Posts without internal links: {len(no_links)}")
    
    # Pre-fetch for linking
    print("Fetching recent posts for linking...")
    fetch_recent_posts()
    
    to_process = no_links[:20]
    print(f"Processing {len(to_process)} posts\n")
    
    fixed = 0
    skipped = 0
    failed_posts = []
    
    for i, post in enumerate(to_process):
        title = post['title']
        short = title[:60]
        print(f"[{i+1}/{len(to_process)}] {short}...")
        
        # Extract HTML from Lexical
        html = extract_html_from_lexical(post.get('lexical', ''))
        
        if not html or len(html.strip()) < 50:
            print(f"  SKIP: content too short ({len(html)} chars)")
            skipped += 1
            continue
        
        # Delete old post
        print(f"  Deleting {post['id']}...")
        del_status = api_delete(post['id'])
        if del_status not in (200, 204):
            print(f"  WARN: delete returned {del_status}")
        time.sleep(0.5)
        
        # Republish
        ok, result, new_id = publish_replacement(
            title, html,
            custom_excerpt=post.get('custom_excerpt', ''),
            feature_image=post.get('feature_image')
        )
        
        if ok:
            print(f"  ✅ https://hashqy.com/{result}/")
            fixed += 1
        else:
            print(f"  ❌ {result}")
            failed_posts.append({'title': short, 'error': result})
            skipped += 1
        
        time.sleep(1.5)
    
    print(f"\n{'='*50}")
    print(f"DONE: {fixed} fixed, {skipped} skipped/failed out of {len(to_process)}")
    print(f"{'='*50}")
    
    if failed_posts:
        print("\nFailed posts:")
        for fp in failed_posts:
            print(f"  - {fp['title']}: {fp['error']}")


if __name__ == '__main__':
    main()
