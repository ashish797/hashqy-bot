#!/usr/bin/env python3
"""Humanize blog posts by deeply rewriting paragraphs to sound human-written.
Usage: python3 humanize_deep.py <start_index> <end_index>
Fetches posts, extracts text, runs LLM rewrite, updates posts.
"""

import jwt, time, json, httpx, sys, os, re

ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"
key_id, key_secret = ADMIN_KEY.split(':')

def get_token():
    iat = int(time.time())
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v5/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers={'alg': 'HS256', 'typ': 'JWT', 'kid': key_id})

def get_headers():
    return {"Authorization": f"Ghost {get_token()}", "Accept": "application/json", "Content-Type": "application/json"}

def extract_paragraphs(lexical_str):
    """Extract all paragraph text from Lexical JSON with positions."""
    lex = json.loads(lexical_str)
    nodes = lex["root"]["children"]
    paragraphs = []
    
    for i, node in enumerate(nodes):
        if node.get("type") == "paragraph":
            text_parts = []
            for child in node.get("children", []):
                if isinstance(child, dict) and child.get("text"):
                    text_parts.append(child["text"])
            if text_parts:
                paragraphs.append({"index": i, "text": " ".join(text_parts), "node": node})
    
    return paragraphs

def rewrite_paragraphs(paragraphs, title):
    """Rewrite paragraphs to sound more human-written. Returns mapping of index -> new text."""
    if not paragraphs:
        return {}
    
    # Build the text to rewrite
    full_text = "\n\n".join(f"[{p['index']}] {p['text']}" for p in paragraphs)
    
    return full_text  # Return for LLM processing

def apply_rewrites(lexical_str, rewrites):
    """Apply rewrites back to Lexical JSON."""
    lex = json.loads(lexical_str)
    nodes = lex["root"]["children"]
    
    for index, new_text in rewrites.items():
        if index < len(nodes):
            node = nodes[index]
            # Find first text child and update
            for child in node.get("children", []):
                if isinstance(child, dict) and child.get("type") == "text":
                    child["text"] = new_text
                    break
    
    return json.dumps(lex)

def update_post(post_id, lexical_str, updated_at):
    """Update a post via Ghost API."""
    try:
        resp = httpx.put(
            f"https://hashqy.com/ghost/api/admin/posts/{post_id}/",
            json={"posts": [{"id": post_id, "lexical": lexical_str, "updated_at": updated_at}]},
            headers=get_headers(), timeout=15
        )
        return resp.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    
    resp = httpx.get(
        "https://hashqy.com/ghost/api/admin/posts/",
        params={"formats": "lexical", "limit": 150},
        headers=get_headers(), timeout=30
    )
    posts = [p for p in resp.json().get("posts", []) if p["status"] == "published"]
    
    batch = posts[start:end]
    print(f"Processing posts {start}-{end} ({len(batch)} posts)")
    
    for i, p in enumerate(batch):
        paragraphs = extract_paragraphs(p.get("lexical", ""))
        print(f"\n--- {start+i}: {p['title'][:60]} ---")
        print(f"Paragraphs: {len(paragraphs)}")
        for pp in paragraphs[:3]:
            print(f"  [{pp['index']}] {pp['text'][:100]}...")
