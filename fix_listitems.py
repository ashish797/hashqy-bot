#!/usr/bin/env python3
"""Fix orphaned listitem nodes by wrapping them in proper list nodes."""

import jwt, time, json, httpx

ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"
key_id, key_secret = ADMIN_KEY.split(':')
iat = int(time.time())
payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v5/admin/'}
token = jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers={'alg': 'HS256', 'typ': 'JWT', 'kid': key_id})
headers = {"Authorization": f"Ghost {token}", "Accept": "application/json", "Content-Type": "application/json"}

def fix_listitems(lexical_str):
    """Wrap orphaned listitem nodes in a list node."""
    lex = json.loads(lexical_str)
    root = lex["root"]
    children = root["children"]
    
    new_children = []
    i = 0
    changes = 0
    
    while i < len(children):
        node = children[i]
        
        if node.get("type") == "listitem":
            # Found orphaned listitem - collect all consecutive listitems
            list_items = []
            while i < len(children) and children[i].get("type") == "listitem":
                list_items.append(children[i])
                i += 1
            
            # Wrap in a list node
            list_node = {
                "type": "list",
                "listType": "bullet",
                "tag": "ul",
                "children": list_items
            }
            new_children.append(list_node)
            changes += len(list_items)
        else:
            new_children.append(node)
            i += 1
    
    if changes > 0:
        root["children"] = new_children
        return json.dumps(lex), changes
    return None, 0

# Fetch all posts
print("Fetching all posts...")
resp = httpx.get(
    "https://hashqy.com/ghost/api/admin/posts/",
    params={"formats": "lexical", "limit": 150},
    headers=headers, timeout=30
)
data = resp.json()
posts = data.get("posts", [])
print(f"Found {len(posts)} posts")

updated = 0
skipped = 0
errors = 0

for p in posts:
    if p["status"] != "published":
        continue
    
    lexical_str = p.get("lexical", "")
    if not lexical_str:
        continue
    
    fixed, changes = fix_listitems(lexical_str)
    
    if fixed is None:
        skipped += 1
        continue
    
    # Update the post
    try:
        update_resp = httpx.put(
            f"https://hashqy.com/ghost/api/admin/posts/{p['id']}/",
            json={"posts": [{"id": p["id"], "lexical": fixed, "updated_at": p["updated_at"]}]},
            headers=headers, timeout=15
        )
        if update_resp.status_code == 200:
            print(f"  ✅ {p['title'][:50]} — wrapped {changes} list items")
            updated += 1
        else:
            print(f"  ❌ {p['title'][:50]} — HTTP {update_resp.status_code}")
            errors += 1
    except Exception as e:
        print(f"  ❌ {p['title'][:50]} — {str(e)[:50]}")
        errors += 1
    
    import time
    time.sleep(0.3)

print(f"\nDone! Updated: {updated}, Skipped: {skipped}, Errors: {errors}")
