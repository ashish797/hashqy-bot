#!/usr/bin/env python3
"""
hashqy.com Traffic Generator
Auto-generates social media posts and directory submissions
"""
import sqlite3
import json
import os
from datetime import datetime, timedelta

DB_PATH = '/data/hashqy.com/content/data/ghost-production.db'
OUTPUT_DIR = '/data/.openclaw/workspace/hashqy.bot/traffic-boost'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================
# 1. SOCIAL MEDIA POST GENERATOR
# ============================================

def get_recent_posts(hours=2, limit=5):
    """Get the latest published posts"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
    cursor.execute("""
        SELECT p.title, p.slug, p.plaintext, p.published_at, p.custom_excerpt
        FROM posts p
        WHERE p.status = 'published'
        AND p.published_at > ?
        ORDER BY p.published_at DESC
        LIMIT ?
    """, (cutoff, limit))
    posts = cursor.fetchall()
    conn.close()
    return posts

def generate_reddit_posts(title, slug, excerpt, plaintext):
    """Generate posts for multiple subreddits"""
    url = f"https://hashqy.com/{slug}/"
    intro = (plaintext or excerpt or title)[:300]
    
    # Target subreddits for AI content
    subreddits = {
        'r/artificial': {'max_title': 300, 'flair': 'News'},
        'r/MachineLearning': {'max_title': 300, 'flair': '[N] News'},
        'r/ChatGPT': {'max_title': 300, 'flair': 'News'},
        'r/LocalLLaMA': {'max_title': 300, 'flair': 'News'},
        'r/technology': {'max_title': 300, 'flair': None},
    }
    
    posts = []
    for sub, rules in subreddits.items():
        reddit_title = f"{title}"[:rules['max_title']]
        reddit_body = f"""**{title}**

{intro}

🔗 [Read full article]({url})

---

*What do you think? Is this a significant development?*"""
        
        posts.append({
            'subreddit': sub,
            'title': reddit_title,
            'body': reddit_body,
            'url': url,
            'flair': rules.get('flair')
        })
    
    return posts

def generate_twitter_posts(title, slug, excerpt):
    """Generate multiple tweet variations"""
    url = f"https://hashqy.com/{slug}/"
    
    tweets = [
        f"🔥 {title}\n\n{excerpt[:120]}...\n\n👉 {url}\n\n#AI #MachineLearning #TechNews",
        f"Big news in AI: {title}\n\nMore details → {url}\n\n#ArtificialIntelligence #Innovation",
        f"📊 AI Update: {title[:200]}\n\nFull analysis: {url}\n\n#TechTrends #AI"
    ]
    
    # Keep under 280 chars
    return [t[:280] for t in tweets]

def generate_hackernews(title, slug):
    """Generate Hacker News submission"""
    url = f"https://hashqy.com/{slug}/"
    return {
        'title': title,
        'url': url,
        'text': f"{title} ({url})"
    }

def generate_linkedin(title, slug, excerpt):
    """Generate LinkedIn post"""
    url = f"https://hashqy.com/{slug}/"
    return {
        'text': f"📊 {title}\n\n{excerpt[:200]}...\n\nRead the full analysis: {url}\n\n#AI #MachineLearning #Innovation #TechTrends",
        'url': url
    }

def generate_devto(title, slug, excerpt, plaintext):
    """Generate Dev.to article (canonical link back to hashqy.com)"""
    url = f"https://hashqy.com/{slug}/"
    body = (plaintext or excerpt or "")[:1500]
    
    return {
        'title': title,
        'canonical_url': url,
        'tags': ['ai', 'machinelearning', 'technology', 'programming'],
        'body': f"# {title}\n\n{body}...\n\n[Read the full article on hashqy.com]({url})\n\n---\n*Originally published on [hashqy.com]({url})*"
    }

def generate_medium(title, slug, excerpt, plaintext):
    """Generate Medium article"""
    url = f"https://hashqy.com/{slug}/"
    body = (plaintext or excerpt or "")[:2000]
    
    return {
        'title': title,
        'canonical_url': url,
        'tags': ['ai', 'machinelearning', 'technology'],
        'content': f"# {title}\n\n{body}...\n\n[Continue reading on hashqy.com]({url})"
    }

# ============================================
# 2. DIRECTORY SUBMISSIONS
# ============================================

AI_DIRECTORIES = [
    {'name': 'AI Tool Directory', 'url': 'https://aitoolsdirectory.com/submit', 'type': 'blog'},
    {'name': 'Futurepedia', 'url': 'https://www.futurepedia.io/submit-tool', 'type': 'blog'},
    {'name': 'There\'s An AI For That', 'url': 'https://theresanaiforthat.com/submit/', 'type': 'blog'},
    {'name': 'AI Scout', 'url': 'https://aiscout.net/submit', 'type': 'blog'},
    {'name': 'TopAI.tools', 'url': 'https://topai.tools/submit', 'type': 'blog'},
    {'name': 'AIcyclopedia', 'url': 'https://aicyclopedia.com/submit', 'type': 'blog'},
    {'name': 'Feedly AI', 'url': 'https://feedly.com/i/discover/sources', 'type': 'rss'},
    {'name': 'Blogarama', 'url': 'https://www.blogarama.com/submit-your-blog/', 'type': 'blog'},
    {'name': 'Blogflux', 'url': 'http://www.blogflux.com/submit', 'type': 'blog'},
    {'name': 'Indie Hackers', 'url': 'https://www.indiehackers.com/', 'type': 'community'},
]

def generate_directory_submissions():
    """Generate submission data for AI directories"""
    submissions = []
    for d in AI_DIRECTORIES:
        submissions.append({
            'directory': d['name'],
            'submit_url': d['url'],
            'site_url': 'https://hashqy.com',
            'title': 'hashqy.com — Daily AI News & Analysis',
            'description': 'Comprehensive AI blog covering the latest developments in artificial intelligence, machine learning, LLMs, AI startups, and industry applications. Updated every 2 hours with breaking AI news.',
            'tags': ['ai', 'artificial intelligence', 'machine learning', 'tech news', 'llm', 'ai blog'],
            'rss_url': 'https://hashqy.com/rss/',
            'contact': 'ashish@hashqy.com'
        })
    return submissions

# ============================================
# 3. MAIN EXECUTION
# ============================================

def main():
    print("🚀 hashqy.com Traffic Generator")
    print("=" * 50)
    
    # Get recent posts
    posts = get_recent_posts(hours=4, limit=5)
    
    if not posts:
        print("⚠️ No recent posts found. Run blog-batch first.")
        return
    
    print(f"\n📰 Found {len(posts)} recent posts to promote:\n")
    
    all_content = {}
    
    for title, slug, plaintext, pub_at, excerpt in posts:
        post_data = {
            'title': title,
            'slug': slug,
            'url': f'https://hashqy.com/{slug}/',
            'published': pub_at,
            'reddit': generate_reddit_posts(title, slug, excerpt, plaintext),
            'twitter': generate_twitter_posts(title, slug, excerpt),
            'hackernews': generate_hackernews(title, slug),
            'linkedin': generate_linkedin(title, slug, excerpt),
            'devto': generate_devto(title, slug, excerpt, plaintext),
            'medium': generate_medium(title, slug, excerpt, plaintext),
        }
        
        all_content[slug] = post_data
        
        # Save individual post
        filename = f"{OUTPUT_DIR}/{slug[:60]}.json"
        with open(filename, 'w') as f:
            json.dump(post_data, f, indent=2, ensure_ascii=False)
        
        print(f"  ✅ {title[:60]}")
        print(f"     Reddit: 5 subreddits")
        print(f"     Twitter: 3 variations")
        print(f"     HN, LinkedIn, Dev.to, Medium: ready")
        print()
    
    # Save all content
    with open(f"{OUTPUT_DIR}/all-posts.json", 'w') as f:
        json.dump(all_content, f, indent=2, ensure_ascii=False)
    
    # Generate directory submissions
    directories = generate_directory_submissions()
    with open(f"{OUTPUT_DIR}/directory-submissions.json", 'w') as f:
        json.dump(directories, f, indent=2, ensure_ascii=False)
    
    print(f"\n📁 Content saved to: {OUTPUT_DIR}/")
    print(f"📊 Total social posts generated: {len(posts)} × ~10 platforms = ~{len(posts)*10} posts")
    print(f"📋 Directory submissions: {len(directories)} AI directories")
    
    # Summary
    summary = f"""
    ╔══════════════════════════════════════════════╗
    ║         TRAFFIC GENERATOR SUMMARY            ║
    ╠══════════════════════════════════════════════╣
    ║  Posts processed:     {len(posts):<22} ║
    ║  Reddit posts:        {len(posts)*5:<22} ║
    ║  Twitter posts:       {len(posts)*3:<22} ║
    ║  HN submissions:      {len(posts):<22} ║
    ║  LinkedIn posts:      {len(posts):<22} ║
    ║  Dev.to articles:     {len(posts):<22} ║
    ║  Medium articles:     {len(posts):<22} ║
    ║  Directory submits:   {len(directories):<22} ║
    ╠══════════════════════════════════════════════╣
    ║  Total reach potential: ~{len(posts)*10 + len(directories)} touchpoints   ║
    ╚══════════════════════════════════════════════╝
    """
    print(summary)

if __name__ == "__main__":
    main()
