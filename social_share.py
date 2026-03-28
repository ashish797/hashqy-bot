#!/usr/bin/env python3
"""
hashqy.com Traffic Generator
Shares latest posts to Reddit, Twitter/X, Hacker News, LinkedIn, Dev.to
"""
import sqlite3
import json
import os
from datetime import datetime, timedelta

DB = '/data/hashqy.com/content/data/ghost-production.db'
OUT = '/data/.openclaw/workspace/hashqy.bot/social-posts'
os.makedirs(OUT, exist_ok=True)

def get_recent_posts(hours=2):
    """Get posts from last N hours"""
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
    c.execute("""
        SELECT p.title, p.slug, p.plaintext, p.published_at
        FROM posts p 
        WHERE p.status='published' AND p.published_at > ?
        ORDER BY p.published_at DESC
    """, (cutoff,))
    posts = c.fetchall()
    conn.close()
    return posts

def generate_reddit(title, slug, plaintext):
    """Generate Reddit post for r/artificial or r/MachineLearning"""
    url = f"https://hashqy.com/{slug}/"
    intro = (plaintext or "")[:300]
    
    post = f"""**{title}**

{intro}...

[Read the full article →]({url})

What do you think about this? Is this a big deal for the AI industry?"""
    
    return {
        "platform": "reddit",
        "subreddits": ["r/artificial", "r/MachineLearning", "r/ChatGPT", "r/technology"],
        "title": title,
        "body": post,
        "url": url
    }

def generate_twitter(title, slug):
    """Generate Twitter/X post"""
    url = f"https://hashqy.com/{slug}/"
    tweet = f"🔥 {title[:200]}\n\n{url}\n\n#AI #MachineLearning #TechNews #ArtificialIntelligence"
    return {
        "platform": "twitter",
        "text": tweet,
        "url": url
    }

def generate_linkedin(title, slug, plaintext):
    """Generate LinkedIn post"""
    url = f"https://hashqy.com/{slug}/"
    intro = (plaintext or "")[:400]
    
    post = f"""📢 {title}

{intro}...

👉 Read the full analysis: {url}

What's your take on this development?

#AI #MachineLearning #TechNews #Innovation"""
    
    return {
        "platform": "linkedin",
        "text": post,
        "url": url
    }

def generate_hackernews(title, slug):
    """Generate Hacker News post"""
    url = f"https://hashqy.com/{slug}/"
    return {
        "platform": "hackernews",
        "title": title,
        "url": url
    }

def generate_devto(title, slug, plaintext):
    """Generate Dev.to article (syndicated)"""
    url = f"https://hashqy.com/{slug}/"
    intro = (plaintext or "")[:500]
    
    post = f"""---
title: {title}
published: true
tags: ai, machinelearning, technology, programming
canonical_url: {url}
---

{intro}

---

[Read the full article on hashqy.com]({url})

---
*This article was originally published on [hashqy.com]({url})*"""
    
    return {
        "platform": "devto",
        "content": post,
        "url": url
    }

def generate_newsletter(title, slug, plaintext):
    """Generate newsletter item"""
    url = f"https://hashqy.com/{slug}/"
    intro = (plaintext or "")[:200]
    
    return f"""## {title}

{intro}...

[Read more →]({url})"""

def main():
    posts = get_recent_posts(hours=4)
    
    if not posts:
        print("No recent posts found")
        return
    
    print(f"Found {len(posts)} recent posts. Generating social posts...\n")
    
    for i, (title, slug, plaintext, pub) in enumerate(posts, 1):
        print(f"--- Post {i}: {title[:60]} ---")
        
        # Generate all platform versions
        reddit = generate_reddit(title, slug, plaintext)
        twitter = generate_twitter(title, slug)
        linkedin = generate_linkedin(title, slug, plaintext)
        hn = generate_hackernews(title, slug)
        devto = generate_devto(title, slug, plaintext)
        newsletter = generate_newsletter(title, slug, plaintext)
        
        # Save to files
        post_dir = os.path.join(OUT, slug[:50])
        os.makedirs(post_dir, exist_ok=True)
        
        with open(f"{post_dir}/reddit.md", "w") as f:
            f.write(f"Subreddits: {', '.join(reddit['subreddits'])}\n\n{reddit['body']}")
        
        with open(f"{post_dir}/twitter.txt", "w") as f:
            f.write(twitter['text'])
        
        with open(f"{post_dir}/linkedin.md", "w") as f:
            f.write(linkedin['text'])
        
        with open(f"{post_dir}/hackernews.txt", "w") as f:
            f.write(f"Title: {hn['title']}\nURL: {hn['url']}")
        
        with open(f"{post_dir}/devto.md", "w") as f:
            f.write(devto['content'])
        
        with open(f"{post_dir}/newsletter.md", "w") as f:
            f.write(newsletter)
        
        print(f"  ✅ Reddit: {', '.join(reddit['subreddits'])}")
        print(f"  ✅ Twitter: {len(twitter['text'])} chars")
        print(f"  ✅ LinkedIn: ready")
        print(f"  ✅ Hacker News: ready")
        print(f"  ✅ Dev.to: syndicated")
        print(f"  ✅ Newsletter: ready")
        print()
    
    # Summary
    total = len(posts) * 6  # 6 platforms per post
    print(f"📊 Generated {total} social posts for {len(posts)} articles")
    print(f"📁 Saved to: {OUT}/")
    print(f"\n🎯 Next steps:")
    print(f"  1. Post to Reddit (r/artificial, r/MachineLearning)")
    print(f"  2. Tweet with #AI #MachineLearning")
    print(f"  3. Submit to Hacker News")
    print(f"  4. Share on LinkedIn")
    print(f"  5. Cross-post to Dev.to")

if __name__ == "__main__":
    main()
