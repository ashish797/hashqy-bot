#!/usr/bin/env python3
"""
Ghost Blog Publisher for hashqy.com
Publishes SEO-optimized blog posts to Ghost via Admin API.
Ghost 6.x uses Lexical JSON internally — this script converts HTML to Lexical.
"""

import jwt
import time
import requests
import json
import re
import random

# Pool of header images for feature_image
HEADER_IMAGES = [f"https://hashqy.com/content/images/post-headers/header-{i:02d}.png" for i in range(1, 21)]
import sys
import os
import glob

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')
CONTENT_API_URL = 'https://hashqy.com/ghost/api/content'
CONTENT_API_KEY = 'd0f0a0c030f2f83e4906f0452e'

# Cache of recent posts for internal linking
_recent_posts_cache = None
_cache_time = 0

# Tags to auto-assign for SEO categorization
SEO_TAGS = {
    'openai': 'OpenAI',
    'chatgpt': 'ChatGPT',
    'google': 'Google',
    'gemini': 'Gemini',
    'anthropic': 'Anthropic',
    'claude': 'Claude',
    'meta': 'Meta AI',
    'llama': 'Llama',
    'mistral': 'Mistral',
    'deepseek': 'DeepSeek',
    'copilot': 'Microsoft Copilot',
    'midjourney': 'Midjourney',
    'stable diffusion': 'Stable Diffusion',
    'nvidia': 'NVIDIA',
    'apple': 'Apple Intelligence',
    'amazon': 'Amazon AI',
    'grok': 'Grok',
    'perplexity': 'Perplexity',
    'mcp': 'Model Context Protocol',
    'agent': 'AI Agents',
    'robot': 'Robotics',
    'self-driving': 'Autonomous Vehicles',
    'healthcare': 'AI in Healthcare',
    'regulation': 'AI Regulation',
    'ethics': 'AI Ethics',
    'open source': 'Open Source AI',
    'llm': 'Large Language Models',
    'gpt': 'GPT',
    'image': 'AI Image Generation',
    'video': 'AI Video',
    'coding': 'AI Coding',
    'startup': 'AI Startups',
    'funding': 'AI Funding',
    # Global News keywords
    'geopolitic': 'Global News',
    'trade war': 'Global News',
    'tariff': 'Global News',
    'iran': 'Global News',
    'israel': 'Global News',
    'strait of hormuz': 'Global News',
    'oil price': 'Global News',
    'opec': 'Global News',
    'federal reserve': 'Global News',
    'sanctions': 'Global News',
    'nato': 'Global News',
    'ukraine': 'Global News',
    'russia': 'Global News',
    'china trade': 'Global News',
    'trump': 'Global News',
    'hormuz': 'Global News',
    'gulf': 'Global News',
    'missile': 'Global News',
    'drone': 'Global News',
    'currency': 'Global News',
    'supply chain': 'Global News',
    'shutdown': 'Global News',
    'modi': 'Global News',
    'zelensky': 'Global News',
    'saudi': 'Global News',
    'africa': 'Global News',
    'philippines': 'Global News',
    'aviation': 'Global News',
    'fuel': 'Global News',
    'stock market': 'Global News',
    'trump': 'Global News',
    'ceasefire': 'Global News',
    'missile': 'Global News',
    'middle east': 'Global News',
    'mortgage': 'Global News',
    'recession': 'Global News',
    'nuclear': 'Global News',
    'rubio': 'Global News',
    'cuba': 'Global News',
    'nepal': 'Global News',
    'oil price': 'Global News',
    'e-waste': 'Global News',
    'humanitarian': 'Global News',
    'blackout': 'Global News',
    'war': 'Global News',
    'escalat': 'Global News',
    'inflation': 'Global News',
    'military': 'Global News',
    'troops': 'Global News',
    'hezbollah': 'Global News',
    'houthi': 'Global News',
    'nuclear site': 'Global News',
    'hack': 'Global News',
    'kpmg': 'Global News',
    'tsa': 'Global News',
    'approval rating': 'Global News',
    'insurgency': 'Global News',
    'handala': 'Global News',
    'pipeline': 'Global News',
    'somalia': 'Global News',
    'belarus': 'Global News',
    'north korea': 'Global News',
    'kim jong': 'Global News',
    'lukashenko': 'Global News',
    'germany army': 'Global News',
    'bundeswehr': 'Global News',
    'pipeline': 'Global News',
    'hunger': 'Global News',
    'global market': 'Global News',
    'recession': 'Global News',
    'oil price': 'Global News',
    'crude oil': 'Global News',
    'recession': 'Global News',
    'inflation': 'Global News',
    'currency war': 'Global News',
    'conflict': 'Global News',
    'military': 'Global News',
    'war': 'Global News',
    'crash': 'Global News',
    'energy crisis': 'Global News',
    'fuel': 'Global News',
    'blockade': 'Global News',
    'displaced': 'Global News',
    'humanitarian': 'Global News',
    'refugee': 'Global News',
    'lebanon': 'Global News',
    'hezbollah': 'Global News',
    'denmark': 'Global News',
    'greenland': 'Global News',
    'trade deal': 'Global News',
    'starlink': 'Global News',
    'strait': 'Global News',
    'crude': 'Global News',
    'drones': 'Global News',
    'buffer zone': 'Global News',
}


def get_headers():
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v4/admin/'}
    token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)
    return {
        'Authorization': f'Ghost {token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }


def html_to_lexical(html):
    """Convert HTML content to Ghost 6.x Lexical JSON format."""
    # Clean HTML
    html = re.sub(r'<!--[\s\S]*?-->', '', html)
    html = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', html)
    html = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', html)
    html = html.strip()

    def text_node(text, bold=False, italic=False, code=False, href=None):
        fmt = 0
        if bold: fmt |= 1
        if italic: fmt |= 2
        if code: fmt |= 8
        if href:
            return {
                "children": [{
                    "detail": 0, "format": fmt, "mode": "normal", "style": "",
                    "text": text, "type": "text", "version": 1
                }],
                "direction": "ltr", "format": "", "indent": 0,
                "rel": "noopener", "target": None,
                "title": None, "type": "link",
                "url": href, "version": 1
            }
        return {
            "detail": 0, "format": fmt, "mode": "normal", "style": "",
            "text": text, "type": "text", "version": 1
        }

    def parse_inline(text):
        """Parse inline formatting: bold, italic, code, links."""
        result = []
        pos = 0

        patterns = [
            (r'\*\*(.+?)\*\*', 'bold'),
            (r'<strong>(.+?)</strong>', 'bold'),
            (r'<b>(.+?)</b>', 'bold'),
            (r'\*(.+?)\*', 'italic'),
            (r'<em>(.+?)</em>', 'italic'),
            (r'<i>(.+?)</i>', 'italic'),
            (r'`(.+?)`', 'code'),
            (r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.+?)</a>', 'link'),
            (r'<code>(.+?)</code>', 'code'),
        ]

        # Find all matches with positions
        matches = []
        for pat, kind in patterns:
            for m in re.finditer(pat, text, re.DOTALL):
                matches.append((m.start(), m.end(), m, kind))

        # Sort by position, filter overlaps
        matches.sort(key=lambda x: x[0])
        filtered = []
        last_end = 0
        for start, end, m, kind in matches:
            if start >= last_end:
                filtered.append((start, end, m, kind))
                last_end = end

        for start, end, m, kind in filtered:
            # Add plain text before this match
            if start > pos:
                plain = text[pos:start]
                if plain.strip():
                    result.append(text_node(plain))

            if kind == 'link':
                result.append(text_node(m.group(2), href=m.group(1)))
            elif kind == 'bold':
                result.append(text_node(m.group(1), bold=True))
            elif kind == 'italic':
                result.append(text_node(m.group(1), italic=True))
            elif kind == 'code':
                result.append(text_node(m.group(1), code=True))

            pos = end

        # Remaining text
        if pos < len(text):
            remaining = text[pos:]
            if remaining.strip():
                result.append(text_node(remaining))

        return result if result else [text_node(re.sub(r'<[^>]+>', '', text))]

    def make_paragraph(text):
        children = parse_inline(text)
        return {
            "children": children, "direction": "ltr", "format": "",
            "indent": 0, "type": "paragraph", "version": 1
        }

    def make_heading(tag, text):
        text_clean = re.sub(r'<[^>]+>', '', text).strip()
        return {
            "children": [text_node(text_clean)],
            "direction": "ltr", "format": "", "indent": 0,
            "tag": tag, "type": "heading", "version": 1
        }

    def make_list(tag, html_block):
        items = re.findall(r'<li[^>]*>([\s\S]*?)</li>', html_block, re.DOTALL)
        list_type = "bullet" if tag == "ul" else "number"
        children = []
        for item_text in items:
            item_clean = item_text.strip()
            children.append({
                "children": parse_inline(item_clean),
                "direction": "ltr", "format": "", "indent": 0,
                "type": "listitem", "version": 1,
                "value": 1 if list_type == "bullet" else len(children) + 1
            })
        return {
            "children": children, "direction": "ltr", "format": "",
            "indent": 0, "listType": list_type,
            "start": 1, "tag": tag,
            "type": "list", "version": 1
        }

    # Split into block elements
    block_pattern = r'(<(?:h[1-6]|p|ul|ol|blockquote|pre)[^>]*>[\s\S]*?</(?:h[1-6]|p|ul|ol|blockquote|pre)>)'
    parts = re.split(block_pattern, html, flags=re.DOTALL)

    children = []
    for part in parts:
        part = part.strip()
        if not part:
            continue

        # Heading
        hm = re.match(r'<(h[1-6])[^>]*>([\s\S]*?)</\1>', part, re.DOTALL)
        if hm:
            children.append(make_heading(hm.group(1), hm.group(2)))
            continue

        # Lists
        lm = re.match(r'<(ul|ol)[^>]*>([\s\S]*?)</\1>', part, re.DOTALL)
        if lm:
            children.append(make_list(lm.group(1), lm.group(2)))
            continue

        # Blockquote
        bm = re.match(r'<blockquote[^>]*>([\s\S]*?)</blockquote>', part, re.DOTALL)
        if bm:
            inner = make_paragraph(bm.group(1).strip())
            children.append({
                "children": [inner], "direction": "ltr", "format": "",
                "indent": 0, "type": "quote", "version": 1
            })
            continue

        # Pre/code
        cm = re.match(r'<pre[^>]*><code[^>]*>([\s\S]*?)</code></pre>', part, re.DOTALL)
        if not cm:
            cm = re.match(r'<pre[^>]*>([\s\S]*?)</pre>', part, re.DOTALL)
        if cm:
            code_text = re.sub(r'<[^>]+>', '', cm.group(1)).strip()
            children.append({
                "children": [{
                    "detail": 0, "format": 0, "mode": "normal", "style": "",
                    "text": code_text, "type": "text", "version": 1
                }],
                "direction": "ltr", "format": "", "indent": 0,
                "language": None, "type": "code", "version": 1
            })
            continue

        # Paragraph (default) — strip only wrapping <p> tags, keep inline formatting
        pm = re.match(r'<p[^>]*>([\s\S]*?)</p>', part, re.DOTALL)
        if pm:
            text = pm.group(1).strip()
        else:
            text = re.sub(r'<[^>]+>', ' ', part).strip()
        text = re.sub(r'\s+', ' ', text)
        if text:
            children.append(make_paragraph(text))

    if not children:
        children = [{
            "children": [], "direction": "ltr", "format": "",
            "indent": 0, "type": "paragraph", "version": 1
        }]

    return json.dumps({
        "root": {
            "children": children, "direction": "ltr", "format": "",
            "indent": 0, "type": "root", "version": 1
        }
    })


def extract_title(html):
    for tag in ['h1', 'h2']:
        m = re.search(f'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL)
        if m:
            return re.sub(r'<[^>]+>', '', m.group(1)).strip()
    return "Untitled"


def extract_meta(html):
    m = re.search(r'<!--\s*meta[_\s-]?description[:\s]+(.*?)\s*-->', html, re.IGNORECASE)
    return m.group(1).strip().strip('"').strip("'") if m else ""


def detect_tags(title, html):
    """Auto-detect relevant tags from content."""
    text = (title + " " + html).lower()
    tags = []
    for keyword, tag_name in SEO_TAGS.items():
        if keyword in text:
            tags.append({'name': tag_name})
    return tags[:5]  # Max 5 tags


def fetch_recent_posts():
    """Fetch recent posts from Ghost Content API for internal linking."""
    global _recent_posts_cache, _cache_time
    now = time.time()
    # Cache for 5 minutes
    if _recent_posts_cache and (now - _cache_time) < 300:
        return _recent_posts_cache
    try:
        url = f'{CONTENT_API_URL}/posts/?key={CONTENT_API_KEY}&limit=50&fields=title,slug'
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            _recent_posts_cache = resp.json().get('posts', [])
            _cache_time = now
            return _recent_posts_cache
    except Exception as e:
        print(f"Warning: Could not fetch recent posts: {e}")
    return []


def add_internal_links(title, html):
    """Add 2-3 internal links to related posts within the article content."""
    posts = fetch_recent_posts()
    if not posts or len(posts) < 3:
        return html  # Not enough posts to link to

    title_lower = title.lower()
    text_lower = html.lower()

    # Find related posts by keyword overlap
    related = []
    for post in posts:
        slug = post['slug']
        post_title = post['title']
        post_lower = post_title.lower()
        # Skip self (by title similarity)
        if post_lower == title_lower:
            continue
        # Score by keyword overlap
        title_words = set(title_lower.split())
        post_words = set(post_lower.split())
        overlap = len(title_words & post_words)
        if overlap >= 2:
            related.append((overlap, post_title, slug))

    # Sort by relevance, take top 3
    related.sort(reverse=True)
    links_to_add = related[:3]

    # If not enough by keyword overlap, add generic related posts
    if len(links_to_add) < 2:
        for post in posts:
            if post['title'].lower() != title_lower and post['slug'] not in [l[2] for l in links_to_add]:
                links_to_add.append((0, post['title'], post['slug']))
            if len(links_to_add) >= 3:
                break

    if not links_to_add:
        return html

    # Inject links into the HTML — add them before the last </p> or at the end
    link_html = '\n<p><strong>Related reading:</strong> '
    link_parts = []
    for _, link_title, slug in links_to_add[:3]:
        short_title = link_title[:50] + ('...' if len(link_title) > 50 else '')
        link_parts.append(f'<a href="https://hashqy.com/{slug}/">{short_title}</a>')
    link_html += ' | '.join(link_parts)
    link_html += '</p>\n'

    # Insert before the last closing tag or at the end
    html += link_html
    return html


def strip_title(html):
    """Remove the first h1/h2 from content (Ghost uses its own title field)."""
    for tag in ['h1', 'h2']:
        html = re.sub(f'<{tag}[^>]*>.*?</{tag}>', '', html, count=1, flags=re.DOTALL)
    return html.strip()


_existing_slugs_cache = None
_existing_slugs_cache_time = 0

def get_existing_slugs():
    """Fetch existing post slugs for deduplication."""
    global _existing_slugs_cache, _existing_slugs_cache_time
    if _existing_slugs_cache and (time.time() - _existing_slugs_cache_time < 300):
        return _existing_slugs_cache
    try:
        resp = requests.get(
            f'{CONTENT_API_URL}/posts/?key={CONTENT_API_KEY}&limit=100&fields=title,slug',
            timeout=15
        )
        if resp.status_code == 200:
            _existing_slugs_cache = set()
            for p in resp.json().get('posts', []):
                _existing_slugs_cache.add(p['slug'])
                # Also add base slug without -N suffix
                base = re.sub(r'-\d+$', '', p['slug'])
                _existing_slugs_cache.add(base)
            _existing_slugs_cache_time = time.time()
            return _existing_slugs_cache
    except:
        pass
    return set()

def is_duplicate_title(title):
    """Check if a similar title already exists."""
    existing = get_existing_slugs()
    # Generate the slug Ghost would create
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:80]
    base = re.sub(r'-\d+$', '', slug)
    # Check against first 3 words of slug
    slug_words = set(slug.split('-')[:4])
    for existing_slug in existing:
        existing_words = set(existing_slug.split('-')[:4])
        # If 3+ of the first 4 words match, it's a duplicate
        if len(slug_words & existing_words) >= 3 and len(slug_words) >= 3:
            return True
    return False

def publish_post(title, html_content, meta_description="", status="draft"):
    """Publish a single post to Ghost."""
    # Deduplication check
    if is_duplicate_title(title):
        return False, f"DUPLICATE: Similar post already exists", None
    html_clean = strip_title(html_content)
    html_with_links = add_internal_links(title, html_clean)
    lexical = html_to_lexical(html_with_links)
    tags = detect_tags(title, html_content)

    post_data = {
        'title': title,
        'lexical': lexical,
        'status': status,
        'feature_image': random.choice(HEADER_IMAGES),
    }
    if meta_description:
        post_data['custom_excerpt'] = meta_description[:300]
    if tags:
        # Ensure 'Global News' tag is present for all global news articles
        tag_names = [t['name'] for t in tags]
        if 'Global News' not in tag_names:
            # Check if content matches global news patterns
            global_patterns = ['geopolitic', 'trade war', 'tariff', 'iran', 'israel', 'strait of hormuz',
                             'oil price', 'opec', 'federal reserve', 'sanctions', 'nato', 'ukraine', 'russia',
                             'stock market', 'recession', 'inflation', 'war', 'crash', 'energy crisis',
                             'blockade', 'crude', 'military', 'conflict', 'fuel']
            text_lower = (title + " " + html_content).lower()
            if any(p in text_lower for p in global_patterns):
                tags.append({'name': 'Global News'})
        post_data['tags'] = tags[:5]

    try:
        resp = requests.post(
            f'{API_URL}/posts/',
            headers=get_headers(),
            json={'posts': [post_data]},
            timeout=30
        )
        if resp.status_code == 201:
            post = resp.json()['posts'][0]
            return True, post['slug'], post['id']
        else:
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}", None
    except Exception as e:
        return False, str(e), None


def publish_from_directory(directory, status="draft", max_posts=None):
    """Publish all HTML files from a directory."""
    files = sorted(glob.glob(f'{directory}/*.html'))
    if max_posts:
        files = files[:max_posts]

    results = {'success': [], 'failed': []}

    for f in files:
        with open(f, 'r') as fh:
            content = fh.read()

        title = extract_title(content)
        meta = extract_meta(content)

        ok, result, post_id = publish_post(title, content, meta, status)

        if ok:
            results['success'].append({'title': title, 'slug': result, 'id': post_id})
            print(f"✅ {title} → https://hashqy.com/{result}/")
        else:
            results['failed'].append({'title': title, 'error': result})
            print(f"❌ {title}: {result}")

        # Rate limit: 1 second between requests
        time.sleep(1)

    return results


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 ghost_publish.py publish <file.html> [--status published]")
        print("  python3 ghost_publish.py batch <directory> [--status published] [--max 20]")
        sys.exit(1)

    action = sys.argv[1]

    if action == 'publish':
        filepath = sys.argv[2]
        status = 'published' if '--status' in sys.argv and 'published' in sys.argv else 'draft'
        if '--status' in sys.argv:
            idx = sys.argv.index('--status')
            status = sys.argv[idx + 1]

        with open(filepath, 'r') as f:
            content = f.read()
        title = extract_title(content)
        meta = extract_meta(content)
        ok, result, post_id = publish_post(title, content, meta, status)
        if ok:
            print(f"✅ Published: https://hashqy.com/{result}/")
        else:
            print(f"❌ Failed: {result}")
            sys.exit(1)

    elif action == 'batch':
        directory = sys.argv[2]
        status = 'draft'
        max_posts = None

        if '--status' in sys.argv:
            idx = sys.argv.index('--status')
            status = sys.argv[idx + 1]
        if '--max' in sys.argv:
            idx = sys.argv.index('--max')
            max_posts = int(sys.argv[idx + 1])

        results = publish_from_directory(directory, status, max_posts)
        total = len(results['success']) + len(results['failed'])
        print(f"\n{'='*50}")
        print(f"Published {len(results['success'])}/{total} posts")
        print(f"{'='*50}")

    else:
        print(f"Unknown action: {action}")
        sys.exit(1)
