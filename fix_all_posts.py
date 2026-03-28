#!/usr/bin/env python3
"""
Fix ALL published posts on hashqy.com:
1. Extract text from broken Lexical (raw HTML inside text nodes)
2. Strip duplicate titles from content body
3. Convert properly to Lexical JSON
4. Update via Ghost API
"""

import jwt
import time
import requests
import json
import re
import sys

API_URL = 'https://hashqy.com/ghost/api/v4/admin'
ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31'
key_id, key_secret = ADMIN_KEY.split(':')

def get_headers():
    iat = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT', 'kid': key_id}
    payload = {'iat': iat, 'exp': iat + 600, 'aud': '/v4/admin/'}
    token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers=header)
    return {
        'Authorization': f'Ghost {token}',
        'Content-Type': 'application/json',
        'Accept': 'application/json',
    }


def extract_text_from_lexical(lexical_str):
    """Extract all text from broken Lexical JSON (which has raw HTML in text nodes)."""
    try:
        data = json.loads(lexical_str)
    except:
        return ""

    # Navigate to root node
    root = data.get('root', data)

    def walk(node):
        parts = []
        if isinstance(node, dict):
            if node.get('type') == 'text' and 'text' in node:
                parts.append(node['text'])
            for child in node.get('children', []):
                parts.extend(walk(child))
        elif isinstance(node, list):
            for item in node:
                parts.extend(walk(item))
        return parts

    parts = walk(root)
    return '\n'.join(parts)


def html_to_lexical_clean(html):
    """Properly convert HTML to Lexical JSON nodes."""
    # Clean the HTML first
    html = re.sub(r'<!--[\s\S]*?-->', '', html)
    html = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', html)
    html = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', html)
    html = html.strip()

    def text_node(text, bold=False, italic=False, code=False):
        fmt = 0
        if bold: fmt |= 1
        if italic: fmt |= 2
        if code: fmt |= 8
        return {
            "detail": 0, "format": fmt, "mode": "normal", "style": "",
            "text": text, "type": "text", "version": 1
        }

    def parse_inline(html_str):
        """Parse inline HTML to Lexical text nodes."""
        nodes = []
        pos = 0

        # Patterns for inline elements
        inline_pat = re.compile(
            r'<(strong|b)>(.*?)</\1>'
            r'|<em>(.*?)</em>'
            r'|<i>(.*?)</i>'
            r'|<code>(.*?)</code>'
            r'|<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
            re.DOTALL
        )

        for m in inline_pat.finditer(html_str):
            # Plain text before this match
            if m.start() > pos:
                plain = html_str[pos:m.start()]
                plain = re.sub(r'<[^>]+>', '', plain)
                if plain.strip():
                    nodes.append(text_node(plain))

            if m.group(1) in ('strong', 'b') and m.group(2):
                clean = re.sub(r'<[^>]+>', '', m.group(2))
                nodes.append(text_node(clean, bold=True))
            elif m.group(3):  # em
                clean = re.sub(r'<[^>]+>', '', m.group(3))
                nodes.append(text_node(clean, italic=True))
            elif m.group(4):  # i
                clean = re.sub(r'<[^>]+>', '', m.group(4))
                nodes.append(text_node(clean, italic=True))
            elif m.group(5):  # code
                nodes.append(text_node(m.group(5), code=True))
            elif m.group(6) and m.group(7):  # a
                clean = re.sub(r'<[^>]+>', '', m.group(7))
                nodes.append({
                    "children": [text_node(clean)],
                    "direction": "ltr", "format": "", "indent": 0,
                    "rel": "noopener", "target": None,
                    "title": None, "type": "link",
                    "url": m.group(6), "version": 1
                })

            pos = m.end()

        # Remaining text
        if pos < len(html_str):
            remaining = html_str[pos:]
            remaining = re.sub(r'<[^>]+>', '', remaining)
            if remaining.strip():
                nodes.append(text_node(remaining))

        if not nodes:
            clean = re.sub(r'<[^>]+>', '', html_str)
            if clean.strip():
                nodes.append(text_node(clean))

        return nodes

    def make_para(html_content):
        children = parse_inline(html_content)
        return {
            "children": children, "direction": "ltr", "format": "",
            "indent": 0, "type": "paragraph", "version": 1
        }

    # Split into block-level elements
    # Match block tags at the top level
    block_re = re.compile(
        r'<(h[1-6])\b[^>]*>([\s\S]*?)</\1>'
        r'|<(p)\b[^>]*>([\s\S]*?)</\3>'
        r'|<(ul|ol)\b[^>]*>([\s\S]*?)</\5>'
        r'|<(blockquote)\b[^>]*>([\s\S]*?)</\7>'
        r'|<(pre)\b[^>]*>([\s\S]*?)</\9>',
        re.DOTALL
    )

    children = []
    last_end = 0

    for m in block_re.finditer(html):
        # Any text between blocks - make paragraphs
        between = html[last_end:m.start()].strip()
        if between:
            # Split by <br> or double newlines
            paras = re.split(r'<br\s*/?>\s*<br\s*/?>|\n\n+', between)
            for p_text in paras:
                p_text = re.sub(r'<[^>]+>', '', p_text).strip()
                if p_text and len(p_text) > 5:
                    children.append(make_para(p_text))

        if m.group(1):  # heading
            tag = m.group(1)
            content = m.group(2)
            clean = re.sub(r'<[^>]+>', '', content).strip()
            if clean:
                children.append({
                    "children": [text_node(clean)],
                    "direction": "ltr", "format": "", "indent": 0,
                    "tag": tag, "type": "heading", "version": 1
                })
        elif m.group(3):  # paragraph
            content = m.group(4)
            if content.strip():
                children.append(make_para(content))
        elif m.group(5):  # list (ul/ol)
            tag = m.group(5)
            list_content = m.group(6)
            items = re.findall(r'<li\b[^>]*>([\s\S]*?)</li>', list_content, re.DOTALL)
            list_type = "bullet" if tag == "ul" else "number"
            list_children = []
            for item_text in items:
                item_clean = re.sub(r'<[^>]+>', '', item_text).strip()
                if item_clean:
                    list_children.append({
                        "children": parse_inline(item_text),
                        "direction": "ltr", "format": "", "indent": 0,
                        "type": "listitem", "version": 1, "value": 1
                    })
            if list_children:
                children.append({
                    "children": list_children, "direction": "ltr", "format": "",
                    "indent": 0, "listType": list_type,
                    "start": 1, "tag": tag,
                    "type": "list", "version": 1
                })
        elif m.group(7):  # blockquote
            content = m.group(8)
            para = make_para(content)
            children.append({
                "children": [para], "direction": "ltr", "format": "",
                "indent": 0, "type": "quote", "version": 1
            })
        elif m.group(9):  # pre
            content = m.group(10)
            code_text = re.sub(r'<[^>]+>', '', content).strip()
            children.append({
                "children": [text_node(code_text)],
                "direction": "ltr", "format": "", "indent": 0,
                "language": None, "type": "code", "version": 1
            })

        last_end = m.end()

    # Any remaining text after last block
    remaining = html[last_end:].strip()
    if remaining:
        remaining = re.sub(r'<[^>]+>', '', remaining)
        if remaining and len(remaining) > 5:
            children.append(make_para(remaining))

    # If no blocks found at all, treat entire thing as paragraphs
    if not children:
        plain = re.sub(r'<[^>]+>', ' ', html)
        plain = re.sub(r'\s+', ' ', plain).strip()
        if plain:
            # Split into paragraphs by sentences
            sentences = re.split(r'(?<=[.!?])\s+', plain)
            para_text = []
            for i, s in enumerate(sentences):
                para_text.append(s)
                if (i + 1) % 4 == 0 or i == len(sentences) - 1:
                    text = ' '.join(para_text)
                    if text.strip():
                        children.append(make_para(text))
                    para_text = []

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


def remove_duplicate_titles(lexical_str, title):
    """Remove title text from the beginning of content if it matches the post title."""
    if not title or not lexical_str:
        return lexical_str

    try:
        data = json.loads(lexical_str)
    except:
        return lexical_str

    title_lower = title.lower().strip()

    def clean_node(node):
        if isinstance(node, dict):
            if node.get('type') == 'text':
                text = node.get('text', '')
                # Check if this text starts with the title
                if text.lower().startswith(title_lower[:30]):
                    remaining = text[len(title):].strip()
                    if remaining:
                        node['text'] = remaining
                    else:
                        return None  # Remove this node entirely
            # Also check heading nodes
            if node.get('type') == 'heading':
                head_text = ''
                for child in node.get('children', []):
                    if child.get('type') == 'text':
                        head_text += child.get('text', '')
                if head_text.lower().strip() == title_lower:
                    return None  # Remove duplicate heading

            # Clean children
            if 'children' in node:
                node['children'] = [c for c in (clean_node(ch) for ch in node['children']) if c is not None]

        return node

    data = clean_node(data)
    return json.dumps(data)


def is_broken_lexical(lexical_str):
    """Check if Lexical has raw HTML tags in text nodes (our bug)."""
    if not lexical_str or len(lexical_str) < 100:
        return True
    # Check for raw HTML tags inside text content
    if '<p>' in lexical_str or '<h2>' in lexical_str or '<h1>' in lexical_str or '<ul>' in lexical_str:
        return True
    # Check if it's proper Lexical (has "type":"heading" etc.)
    if '"type":"text"' not in lexical_str and '"type":"paragraph"' not in lexical_str:
        return True
    return False


def main():
    print("🔍 Fetching all posts...")
    all_posts = []
    page = 1
    while True:
        resp = requests.get(
            f'{API_URL}/posts/?limit=15&page={page}&fields=id,title,slug,lexical,status,updated_at',
            headers=get_headers(), timeout=15
        )
        data = resp.json()
        posts = data.get('posts', [])
        if not posts:
            break
        all_posts.extend(posts)
        total_pages = data.get('meta', {}).get('pagination', {}).get('pages', 1)
        if page >= total_pages:
            break
        page += 1

    print(f"Found {len(all_posts)} total posts")

    broken = [p for p in all_posts if is_broken_lexical(p.get('lexical', ''))]
    print(f"Found {len(broken)} posts with broken/incomplete Lexical content")

    if not broken:
        print("✅ All posts look good!")
        return

    fixed = 0
    failed = 0

    for i, post in enumerate(broken):
        title = post['title']
        post_id = post['id']
        slug = post['slug']
        lexical_raw = post.get('lexical', '')

        # Extract the HTML text from broken Lexical
        html_content = extract_text_from_lexical(lexical_raw)

        if not html_content or len(html_content) < 100:
            print(f"  ⚠️ Skipping {title[:40]} — no extractable content")
            failed += 1
            continue

        # Remove duplicate title from content
        html_content = re.sub(r'^<h1[^>]*>.*?</h1>\s*', '', html_content, count=1, flags=re.DOTALL)
        html_content = re.sub(r'^<h2[^>]*>.*?</h2>\s*', '', html_content, count=1, flags=re.DOTALL)

        # Convert to proper Lexical
        new_lexical = html_to_lexical_clean(html_content)

        # Update the post
        try:
            resp = requests.put(
                f'{API_URL}/posts/{post_id}/',
                headers=get_headers(),
                json={'posts': [{
                    'id': post_id,
                    'lexical': new_lexical,
                    'updated_at': post.get('updated_at', time.strftime('%Y-%m-%dT%H:%M:%S.000Z')),
                }]},
                timeout=15
            )
            if resp.status_code == 200:
                fixed += 1
                if fixed % 10 == 0:
                    print(f"  ✅ Fixed {fixed}/{len(broken)}...")
            else:
                print(f"  ❌ {title[:40]}: HTTP {resp.status_code}")
                failed += 1
        except Exception as e:
            print(f"  ❌ {title[:40]}: {e}")
            failed += 1

        # Rate limit
        time.sleep(0.5)

    print(f"\n{'='*50}")
    print(f"Fixed: {fixed}/{len(broken)}")
    print(f"Failed: {failed}/{len(broken)}")
    print(f"{'='*50}")


if __name__ == '__main__':
    main()
