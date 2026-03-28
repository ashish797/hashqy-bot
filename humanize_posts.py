#!/usr/bin/env python3
"""Humanize all blog posts - rewrite AI-sounding content to sound human-written."""

import jwt, time, json, httpx, re, sys, random

ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"
key_id, key_secret = ADMIN_KEY.split(':')

def get_token():
    iat = int(time.time())
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v5/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers={'alg': 'HS256', 'typ': 'JWT', 'kid': key_id})

headers = lambda: {"Authorization": f"Ghost {get_token()}", "Accept": "application/json", "Content-Type": "application/json"}

# AI patterns to detect and replace
AI_WORDS = {
    'delve': 'explore', 'tapestry': 'collection', 'vibrant': 'lively',
    'crucial': 'important', 'comprehensive': 'thorough', 'meticulous': 'careful',
    'embark': 'start', 'robust': 'strong', 'seamless': 'smooth',
    'groundbreaking': 'important', 'leverage': 'use', 'synergy': 'teamwork',
    'transformative': 'big', 'paramount': 'essential', 'multifaceted': 'complex',
    'myriad': 'many', 'cornerstone': 'foundation', 'reimagine': 'rethink',
    'empower': 'enable', 'catalyst': 'driver', 'invaluable': 'useful',
    'bustling': 'busy', 'realm': 'field', 'furthermore': 'also',
    'moreover': 'also', 'paradigm': 'model', 'holistic': 'complete',
    'utilize': 'use', 'facilitate': 'help', 'nuanced': 'detailed',
    'illuminate': 'explain', 'encompasses': 'covers', 'catalyze': 'drive',
    'proactive': 'forward-thinking', 'ubiquitous': 'everywhere',
    'quintessential': 'typical', 'landscape': 'space',
    'harness': 'use', 'spearhead': 'lead', 'unprecedented': 'unusual',
    'aforementioned': 'mentioned', 'plethora': 'lots', 'wield': 'use',
    'foster': 'build', 'navigate': 'figure out', 'elevate': 'improve',
    'fostering': 'building', 'bolster': 'support', 'underpins': 'supports',
    'exemplifies': 'shows', 'propel': 'push', 'underscores': 'highlights',
    'herald': 'signal', 'bolstering': 'strengthening', 'surge': 'jump',
    'escalation': 'increase', 'trajectory': 'path', 'momentum': 'progress',
    'exponential': 'fast', 'proliferation': 'spread', 'tenets': 'principles',
    'endeavor': 'effort', 'adoption': 'use', 'endeavors': 'efforts',
    'reverberations': 'impacts', 'ingenuity': 'creativity',
    'spearheading': 'leading', 'reinvent': 'change', 'pivotal': 'key',
    'paradigms': 'models', 'garnered': 'got', 'augment': 'add to',
    'intertwined': 'connected', 'exacerbated': 'made worse',
    'remains': 'is still', 'constitutes': 'is', 'pertaining': 'about',
    'commensurate': 'proportional', 'amalgamation': 'mix',
    'ubiquity': 'widespread use', 'predicated': 'based', 'proclivity': 'tendency',
}

AI_PHRASES = {
    "in today's digital age": "these days",
    "it is worth noting": "worth mentioning",
    "plays a crucial role": "matters a lot",
    "serves as a testament": "shows",
    "in the realm of": "in",
    "delve into": "dig into",
    "harness the power of": "use",
    "embark on a journey": "start",
    "without further ado": "",
    "it's not just": "it's more than",
    "marking a pivotal moment": "a big deal",
    "reshaping the landscape of": "changing",
    "demonstrating the potential": "showing what's possible",
    "underscoring the importance": "showing why this matters",
    "signaling a shift": "changing things",
    "highlighting the need": "pointing to why we need",
    "reflecting a broader trend": "part of a bigger change",
    "showcasing the potential": "showing what's possible",
    "illustrating the impact": "showing the effects",
    "exemplifying the shift": "showing the change",
    "at the forefront of": "leading",
    "in the wake of": "after",
    "set to redefine": "about to change",
    "poised to transform": "about to change",
    "stands at the intersection": "sits where",
    "as we navigate": "as we figure out",
    "in an increasingly": "in a more",
    "the implications of": "what this means for",
    "a testament to": "proof that",
    "on the cusp of": "close to",
    "to the forefront": "into focus",
    "a paradigm shift": "a big change",
    "game-changer": "big deal",
    "is poised to": "is ready to",
    "at scale": "on a large scale",
    "in this context": "here",
    "given the": "because of the",
    "the advent of": "when",
    "in light of": "because of",
    "with respect to": "about",
    "in terms of": "when it comes to",
    "the fact of the matter is": "honestly",
    "it goes without saying": "obviously",
    "needless to say": "",
    "at the end of the day": "",
    "when all is said and done": "",
    "the bottom line is": "",
    "what's more": "also",
    "moving forward": "going ahead",
    "in essence": "basically",
}

def extract_text_from_lexical(lexical_str):
    """Extract plain text from Lexical JSON, returning text per node."""
    lex = json.loads(lexical_str)
    nodes = lex.get("root", {}).get("children", [])
    texts = []
    for node in nodes:
        ntype = node.get("type", "")
        text = node_to_text(node)
        texts.append((ntype, text, node))
    return texts

def node_to_text(node):
    """Extract text from a single Lexical node."""
    text_parts = []
    children = node.get("children", [])
    for child in children:
        if isinstance(child, dict):
            if child.get("text"):
                text_parts.append(child["text"])
            elif child.get("children"):
                for sc in child.get("children", []):
                    if isinstance(sc, dict) and sc.get("text"):
                        text_parts.append(sc["text"])
    return " ".join(text_parts)

def set_node_text(node, new_text):
    """Set the text of a Lexical node (first text child)."""
    children = node.get("children", [])
    for child in children:
        if isinstance(child, dict) and child.get("type") == "text":
            child["text"] = new_text
            return
        elif isinstance(child, dict) and child.get("children"):
            for sc in child.get("children", []):
                if isinstance(sc, dict) and sc.get("type") == "text":
                    sc["text"] = new_text
                    return

def count_ai_patterns(text):
    """Count AI patterns in text."""
    count = 0
    lower = text.lower()
    for word in AI_WORDS:
        if word in lower:
            count += 1
    for phrase in AI_PHRASES:
        if phrase in lower:
            count += 2  # phrases are bigger tells
    return count

def humanize_text(text):
    """Apply humanization replacements to text."""
    result = text
    lower = result.lower()
    
    # Replace AI words (case-sensitive-ish)
    for ai_word, human_word in AI_WORDS.items():
        # Replace lowercase
        result = re.sub(r'\b' + re.escape(ai_word) + r'\b', human_word, result, flags=re.IGNORECASE)
    
    # Replace AI phrases
    for ai_phrase, human_phrase in AI_PHRASES.items():
        result = re.sub(re.escape(ai_phrase), human_phrase, result, flags=re.IGNORECASE)
    
    return result

def process_post(post):
    """Process a single post - detect AI patterns and humanize."""
    lexical_str = post.get("lexical", "")
    if not lexical_str:
        return None, 0
    
    try:
        lex = json.loads(lexical_str)
    except:
        return None, 0
    
    nodes = lex.get("root", {}).get("children", [])
    total_ai_score = 0
    changes = 0
    
    for node in nodes:
        ntype = node.get("type", "")
        
        # Only process text-containing nodes
        if ntype not in ("paragraph", "heading", "listitem", "quote"):
            continue
        
        # Handle list items (which have nested children)
        if ntype == "listitem":
            for child in node.get("children", []):
                if isinstance(child, dict) and child.get("type") == "paragraph":
                    for text_node in child.get("children", []):
                        if isinstance(text_node, dict) and text_node.get("text"):
                            original = text_node["text"]
                            score = count_ai_patterns(original)
                            total_ai_score += score
                            if score > 0:
                                text_node["text"] = humanize_text(original)
                                changes += 1
            continue
        
        # Handle regular text nodes
        children = node.get("children", [])
        for child in children:
            if isinstance(child, dict) and child.get("type") == "text":
                original = child["text"]
                score = count_ai_patterns(original)
                total_ai_score += score
                if score > 0:
                    child["text"] = humanize_text(original)
                    changes += 1
            elif isinstance(child, dict) and child.get("children"):
                for sc in child.get("children", []):
                    if isinstance(sc, dict) and sc.get("type") == "text":
                        original = sc["text"]
                        score = count_ai_patterns(original)
                        total_ai_score += score
                        if score > 0:
                            sc["text"] = humanize_text(original)
                            changes += 1
    
    if changes > 0:
        return json.dumps(lex), changes
    return None, 0

# Main
print("Fetching posts...")
resp = httpx.get(
    "https://hashqy.com/ghost/api/admin/posts/",
    params={"formats": "lexical", "limit": 150},
    headers=headers(), timeout=30
)
data = resp.json()
posts = data.get("posts", [])
print(f"Total: {len(posts)} posts")

# First pass: score all posts
print("\n--- Scanning for AI patterns ---")
scored = []
for p in posts:
    if p["status"] != "published":
        continue
    lexical_str = p.get("lexical", "")
    if not lexical_str:
        continue
    try:
        lex = json.loads(lexical_str)
        nodes = lex.get("root", {}).get("children", [])
        total = 0
        for node in nodes:
            text = node_to_text(node)
            total += count_ai_patterns(text)
        scored.append((total, p))
    except:
        pass

scored.sort(key=lambda x: x[0], reverse=True)
print(f"\nTop 10 most AI-sounding posts:")
for score, p in scored[:10]:
    print(f"  {score:3} patterns: {p['title'][:60]}")
print(f"\nTotal AI score across all posts: {sum(s for s,_ in scored)}")

# Second pass: humanize all
print("\n--- Humanizing all posts ---")
updated = 0
skipped = 0
errors = 0

for p in posts:
    if p["status"] != "published":
        continue
    
    fixed, changes = process_post(p)
    
    if fixed is None:
        skipped += 1
        continue
    
    try:
        update_resp = httpx.put(
            f"https://hashqy.com/ghost/api/admin/posts/{p['id']}/",
            json={"posts": [{"id": p["id"], "lexical": fixed, "updated_at": p["updated_at"]}]},
            headers=headers(), timeout=15
        )
        if update_resp.status_code == 200:
            print(f"  ✅ {p['title'][:50]} — {changes} replacements")
            updated += 1
        else:
            print(f"  ❌ {p['title'][:50]} — HTTP {update_resp.status_code}")
            errors += 1
    except Exception as e:
        print(f"  ❌ {p['title'][:50]} — {str(e)[:50]}")
        errors += 1
    
    time.sleep(0.3)

print(f"\nDone! Updated: {updated}, Skipped: {skipped}, Errors: {errors}")
