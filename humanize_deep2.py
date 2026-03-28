#!/usr/bin/env python3
"""Deep humanization of blog posts - sentence structure and tone changes."""

import jwt, time, json, httpx, re, random

ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"
key_id, key_secret = ADMIN_KEY.split(':')

def get_token():
    iat = int(time.time())
    payload = {'iat': iat, 'exp': iat + 300, 'aud': '/v5/admin/'}
    return jwt.encode(payload, bytes.fromhex(key_secret), algorithm='HS256', headers={'alg': 'HS256', 'typ': 'JWT', 'kid': key_id})

def get_headers():
    return {"Authorization": f"Ghost {get_token()}", "Accept": "application/json", "Content-Type": "application/json"}

# Sentence openers that feel human
HUMAN_OPENERS = [
    "Here's the thing.", "Look,", "Honestly,", "The real story here is", 
    "What's interesting is", "Here's what matters:", "Think about it —",
    "Let's be real.", "Here's what I think:", "The part nobody talks about:",
]

# Conversational connectors
CONNECTORS = {
    "Furthermore,": "And",
    "Moreover,": "Plus",
    "Additionally,": "Also,",
    "Consequently,": "So",
    "Therefore,": "Which means",
    "Nevertheless,": "But",
    "However,": "Though",
    "In addition,": "On top of that,",
    "As a result,": "Which is why",
    "In contrast,": "On the flip side,",
}

# Generic AI sentence patterns to remove/rewrite
GENERIC_PATTERNS = [
    (r"This (?:is |represents |marks )?(?:a |an )?(?:significant|major|important|notable) (?:step|move|development|milestone|shift|change|moment).?", 
     ["This changes things.", "That's a big deal.", "This matters."]),
    (r"It (?:is |remains )?(?:to be |still )?(?:seen|unclear|uncertain) (?:whether|how|if|what).+",
     ["We'll see how that plays out.", "Hard to say where this goes.", "Nobody knows yet."]),
    (r"The (?:implications|impact|effects|consequences) (?:of|for) .+ (?:are|could be) (?:significant|far-reaching|substantial|profound).?",
     ["The impact here is real.", "This has consequences.", "Things are changing."]),
    (r"(?:Moving forward|Going forward|As .+ (?:moves|progresses|evolves)),?\s*(?:the|this|it).+",
     ["Going ahead,", "From here,"]),
    (r"This (?:development|announcement|move|decision|initiative) (?:comes|arrives|comes at a time).+",
     ["This happened at an interesting time.", "The timing here is notable."]),
    (r"(?:In recent|Over the past) (?:months|weeks|years|time),?\s*",
     ["Lately, ", "Recently, "]),
    (r"(?:It's |It is )?worth (?:noting|mentioning|pointing out|emphasizing) (?:that )?",
     ["Worth mentioning: ", "Important: "]),
    (r"(?:What|This) (?:makes|sets .+ apart|distinguishes) .+ (?:is|from).+",
     ["The difference is", "What stands out:"]),
]

# Em dash replacements
EM_DASH_FIXES = [
    (r" — ", ". "),  # Period instead of em dash where possible
    (r" —", ","),    # Comma instead
    (r"— ", ","),
]

def add_contractions(text):
    """Add contractions to make text more conversational."""
    replacements = [
        (r"\bit is\b", "it's"),
        (r"\bthat is\b", "that's"),
        (r"\bwhat is\b", "what's"),
        (r"\bthere is\b", "there's"),
        (r"\bdo not\b", "don't"),
        (r"\bdoes not\b", "doesn't"),
        (r"\bcan not\b", "can't"),
        (r"\bcannot\b", "can't"),
        (r"\bwill not\b", "won't"),
        (r"\bwould not\b", "wouldn't"),
        (r"\bcould not\b", "couldn't"),
        (r"\bshould not\b", "shouldn't"),
        (r"\bhas not\b", "hasn't"),
        (r"\bhave not\b", "haven't"),
        (r"\bis not\b", "isn't"),
        (r"\bare not\b", "aren't"),
        (r"\bwas not\b", "wasn't"),
        (r"\bwere not\b", "weren't"),
        (r"\bthey are\b", "they're"),
        (r"\bwe are\b", "we're"),
        (r"\byou are\b", "you're"),
        (r"\bI am\b", "I'm"),
        (r"\bthey will\b", "they'll"),
        (r"\bwe will\b", "we'll"),
        (r"\byou will\b", "you'll"),
        (r"\bthey have\b", "they've"),
        (r"\bwe have\b", "we've"),
        (r"\byou have\b", "you've"),
        (r"\bwould have\b", "would've"),
        (r"\bcould have\b", "could've"),
        (r"\bshould have\b", "should've"),
    ]
    for pattern, replacement in replacements:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text

def shorten_sentences(text):
    """Break very long sentences into shorter ones."""
    # Split on semicolons into separate sentences
    text = re.sub(r';\s+', '. ', text)
    
    # Break sentences that start with "While" or "Although" after a comma
    text = re.sub(r', while ([a-z])', r'. Meanwhile, \1', text)
    text = re.sub(r', although ([a-z])', r'. But \1', text)
    
    return text

def fix_connectors(text):
    """Replace formal connectors with casual ones."""
    for formal, casual in CONNECTORS.items():
        text = text.replace(formal, casual)
        # Also handle lowercase after sentence
        text = text.replace(formal.lower(), casual)
    return text

def fix_generic_sentences(text):
    """Replace generic AI sentences with punchy alternatives."""
    for pattern, alternatives in GENERIC_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            replacement = random.choice(alternatives)
            text = text[:match.start()] + replacement + text[match.end():]
    return text

def fix_em_dashes(text):
    """Reduce em dash usage."""
    count = text.count("—")
    if count > 2:
        # Replace em dashes with periods or commas
        text = re.sub(r' — ', '. ', text, count=count//2)
        text = re.sub(r' —', ',', text)
        text = re.sub(r'— ', ',', text)
    return text

def kill_ai_phrases(text):
    """Kill remaining AI phrases."""
    phrases = [
        ("in order to", "to"),
        ("due to the fact that", "because"),
        ("at this point in time", "now"),
        ("in the event that", "if"),
        ("it should be noted that", ""),
        ("as a matter of fact", ""),
        ("for the purpose of", "to"),
        ("in spite of the fact that", "despite"),
        ("with regard to", "about"),
        ("in relation to", "about"),
        ("a significant number of", "many"),
        ("the vast majority of", "most"),
        ("on a daily basis", "daily"),
        ("on a regular basis", "regularly"),
        ("in the near future", "soon"),
        ("at the end of the day", ""),
        ("when all is said and done", ""),
        ("needless to say", ""),
        ("it goes without saying", ""),
        ("the fact of the matter is", ""),
    ]
    for phrase, replacement in phrases:
        text = re.sub(re.escape(phrase), replacement, text, flags=re.IGNORECASE)
    return text

def vary_opening_sentences(text):
    """Make opening sentences less generic."""
    lines = text.split('\n')
    if lines:
        first = lines[0]
        # Generic AI openings
        generic_openings = [
            (r"In the (?:rapidly |ever-)?(?:evolving|changing) (?:world|landscape|space) of",
             "The"),
            (r"As (?:the |)(?:AI |tech |)industry (?:continues to |)(?:evolves|grows|expands|changes)",
             "Things are shifting"),
            (r"(?:The |A )?(?:recent|latest|new) (?:announcement|development|move) (?:from|by)",
             ""),
        ]
        for pattern, replacement in generic_openings:
            first = re.sub(pattern, replacement, first, flags=re.IGNORECASE)
        lines[0] = first
    return '\n'.join(lines)

def humanize_paragraph(text):
    """Apply all humanization rules to a paragraph."""
    if len(text) < 20:
        return text
    
    # Skip "Related reading" sections
    if text.strip().startswith("Related reading"):
        return text
    
    text = kill_ai_phrases(text)
    text = fix_connectors(text)
    text = fix_generic_sentences(text)
    text = add_contractions(text)
    text = shorten_sentences(text)
    text = fix_em_dashes(text)
    text = vary_opening_sentences(text)
    
    # Clean up double spaces
    text = re.sub(r'  +', ' ', text)
    
    return text.strip()

def process_lexical(lexical_str):
    """Process all text nodes in a Lexical JSON structure."""
    lex = json.loads(lexical_str)
    nodes = lex.get("root", {}).get("children", [])
    changes = 0
    
    for node in nodes:
        ntype = node.get("type", "")
        
        # Handle listitem nodes
        if ntype == "listitem":
            for child in node.get("children", []):
                if isinstance(child, dict) and child.get("type") == "paragraph":
                    for text_node in child.get("children", []):
                        if isinstance(text_node, dict) and text_node.get("text"):
                            original = text_node["text"]
                            rewritten = humanize_paragraph(original)
                            if rewritten != original:
                                text_node["text"] = rewritten
                                changes += 1
            continue
        
        # Skip non-text nodes
        if ntype not in ("paragraph", "heading", "quote"):
            continue
        
        # Don't change headings too much
        if ntype == "heading":
            continue
        
        # Handle regular text nodes
        for child in node.get("children", []):
            if isinstance(child, dict) and child.get("type") == "text":
                original = child["text"]
                rewritten = humanize_paragraph(original)
                if rewritten != original:
                    child["text"] = rewritten
                    changes += 1
            elif isinstance(child, dict) and child.get("children"):
                for sc in child.get("children", []):
                    if isinstance(sc, dict) and sc.get("type") == "text":
                        original = sc["text"]
                        rewritten = humanize_paragraph(original)
                        if rewritten != original:
                            sc["text"] = rewritten
                            changes += 1
    
    if changes > 0:
        return json.dumps(lex), changes
    return None, 0

# Main
print("Fetching posts...")
resp = httpx.get(
    "https://hashqy.com/ghost/api/admin/posts/",
    params={"formats": "lexical", "limit": 150},
    headers=get_headers(), timeout=30
)
posts = [p for p in resp.json().get("posts", []) if p["status"] == "published"]
print(f"Found {len(posts)} published posts")

updated = 0
skipped = 0
errors = 0

for i, p in enumerate(posts):
    lexical_str = p.get("lexical", "")
    if not lexical_str:
        skipped += 1
        continue
    
    fixed, changes = process_lexical(lexical_str)
    
    if fixed is None:
        skipped += 1
        continue
    
    try:
        update_resp = httpx.put(
            f"https://hashqy.com/ghost/api/admin/posts/{p['id']}/",
            json={"posts": [{"id": p["id"], "lexical": fixed, "updated_at": p["updated_at"]}]},
            headers=get_headers(), timeout=15
        )
        if update_resp.status_code == 200:
            print(f"  ✅ [{i+1}] {p['title'][:50]} — {changes} changes")
            updated += 1
        else:
            print(f"  ❌ [{i+1}] {p['title'][:50]} — HTTP {update_resp.status_code}")
            errors += 1
    except Exception as e:
        print(f"  ❌ [{i+1}] {p['title'][:50]} — {str(e)[:50]}")
        errors += 1
    
    time.sleep(0.3)

print(f"\nDone! Updated: {updated}, Skipped: {skipped}, Errors: {errors}")
