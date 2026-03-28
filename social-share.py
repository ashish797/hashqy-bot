#!/usr/bin/env python3
"""
hashqy.com Traffic Generator
1. Submit to AI directories for backlinks
2. Generate social media posts for latest articles
3. Create email capture config
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta

DB_PATH = '/data/hashqy.com/content/data/ghost-production.db'
OUTPUT_DIR = '/data/.openclaw/workspace/hashqy.bot/traffic-posts'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# AI directories and aggregators to submit to
AI_DIRECTORIES = [
    {"name": "There's An AI For That", "url": "https://theresanaiforthat.com/submit/", "type": "directory"},
    {"name": "Futurepedia", "url": "https://www.futurepedia.io/submit-tool", "type": "directory"},
    {"name": "AI Tool Directory", "url": "https://aitool.directory/submit", "type": "directory"},
    {"name": "AIcyclopedia", "url": "https://www.aicyclopedia.com/submit", "type": "directory"},
    {"name": "TopAI.tools", "url": "https://topai.tools/submit", "type": "directory"},
    {"name": "AI Scout", "url": "https://aiscout.net/submit", "type": "directory"},
    {"name": "Product Hunt", "url": "https://www.producthunt.com/posts/new", "type": "launcher"},
    {"name": "Indie Hackers", "url": "https://www.indiehackers.com/", "type": "community"},
    {"name": "Hacker News", "url": "https://news.ycombinator.com/submit", "type": "news"},
    {"name": "Reddit r/artificial", "url": "https://www.reddit.com/r/artificial/submit", "type": "community"},
    {"name": "Reddit r/MachineLearning", "url": "https://www.reddit.com/r/MachineLearning/submit", "type": "community"},
    {"name": "Dev.to", "url": "https://dev.to/new", "type": "blog"},
    {"name": "Medium", "url": "https://medium.com/new-story", "type": "blog"},
    {"name": "Hashnode", "url": "https://hashnode.com/new", "type": "blog"},
    {"name": "Feedly", "url": "https://feedly.com/i/discover/sources", "type": "rss"},
]

def get_recent_posts(hours=24):
    """Get recent posts from the last N hours"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cutoff = datetime.now() - timedelta(hours=hours)
    cursor.execute("""
        SELECT title, slug, plaintext, published_at, custom_excerpt
        FROM posts
        WHERE status = 'published'
        AND published_at > ?
        ORDER BY published_at DESC
        LIMIT 20
    """, (cutoff.isoformat(),))
    posts = cursor.fetchall()
    conn.close()
    return posts

def generate_social_post(title, slug, plaintext, excerpt):
    """Generate social media post for a given article"""
    url = f"https://hashqy.com/{slug}/"
    summary = (excerpt or (plaintext[:200] + "..." if plaintext and len(plaintext) > 200 else plaintext or "")).strip()
    
    # Reddit post (r/artificial, r/MachineLearning, etc.)
    reddit = {
        "platform": "reddit",
        "subreddit_options": ["r/artificial", "r/MachineLearning", "r/ChatGPT", "r/technology", "r/futurology"],
        "title": title,
        "url": url,
        "body": f"**{title}**\n\n{summary}\n\n[Read the full article]({url})\n\nWhat do you think? Is this a significant development in the AI space?",
        "flairs_to_use": ["News", "Discussion", "Research"]
    }
    
    # Twitter/X post
    tweet_text = f"🔥 {title}\n\n{summary[:150]}\n\n👉 {url}\n\n#AI #MachineLearning #TechNews"
    twitter = {
        "platform": "twitter",
        "text": tweet_text[:280],
        "url": url
    }
    
    # Hacker News post
    hn = {
        "platform": "hackernews",
        "title": title,
        "url": url,
        "text": f"{title} — {summary[:100]}"
    }
    
    # LinkedIn post
    linkedin = {
        "platform": "linkedin",
        "text": f"📢 {title}\n\n{summary}\n\nRead the full analysis: {url}\n\n#AI #MachineLearning #Innovation #TechTrends",
        "url": url
    }
    
    return {
        "title": title,
        "url": url,
        "summary": summary,
        "reddit": reddit,
        "twitter": twitter,
        "hackernews": hn,
        "linkedin": linkedin
    }

def generate_directory_submission():
    """Generate submission data for AI directories"""
    return {
        "site_name": "hashqy.com",
        "site_url": "https://hashqy.com",
        "description": "hashqy.com — Your daily source for AI news, analysis, and insights. Covering everything from LLMs to AI startups, machine learning breakthroughs to industry applications.",
        "tags": ["ai", "artificial intelligence", "machine learning", "llm", "tech news", "ai blog"],
        "rss_feed": "https://hashqy.com/rss/",
        "contact_email": "ashish@hashqy.com",
        "social_links": {
            "twitter": "https://twitter.com/ashish_1107",
            "linkedin": "https://linkedin.com/in/ashishkumar"
        }
    }

def main():
    posts = get_recent_posts(hours=24)
    
    if not posts:
        print("No recent posts found in the last 24 hours.")
        return
    
    print(f"Found {len(posts)} recent posts. Generating traffic content...\n")
    
    # Generate social posts for each article
    for title, slug, plaintext, pub_at, excerpt in posts:
        social = generate_social_post(title, slug, plaintext, excerpt)
        
        # Save individual post
        filename = f"{OUTPUT_DIR}/{slug[:50]}.json"
        with open(filename, 'w') as f:
            json.dump(social, f, indent=2, ensure_ascii=False)
        
        print(f"✅ {title[:60]}")
        print(f"   Reddit: {', '.join(social['reddit']['subreddit_options'])}")
        print(f"   Twitter: ready")
        print(f"   Hacker News: ready")
        print(f"   LinkedIn: ready")
        print()
    
    # Generate directory submission
    submission = generate_directory_submission()
    with open(f"{OUTPUT_DIR}/directory-submissions.json", 'w') as f:
        json.dump({"directories": AI_DIRECTORIES, "submission_data": submission}, f, indent=2)
    
    print(f"📁 All content saved to {OUTPUT_DIR}/")
    print(f"📊 Generated {len(posts)} social posts + {len(AI_DIRECTORIES)} directory submissions")
    print(f"\n🎯 Next steps:")
    print(f"   1. Post to Reddit (r/artificial, r/MachineLearning)")
    print(f"   2. Tweet with #AI hashtags")
    print(f"   3. Submit to Hacker News")
    print(f"   4. Share on LinkedIn")
    print(f"   5. Submit to AI directories for backlinks")

if __name__ == "__main__":
    main()
