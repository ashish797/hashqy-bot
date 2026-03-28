# n8n Social Autoposter — Setup Guide

## Pipeline Flow

```
[Schedule: Every 15 min] → [Ghost JWT] → [Fetch Latest 3 Posts] → [Filter New] → [Format] → [X + LinkedIn + Reddit]
```

## How It Works

1. **Every 15 minutes**, checks Ghost for the 3 latest published posts
2. **Tracks** which posts were already shared (uses n8n static data)
3. **Formats** each new post for each platform:
   - **X/Twitter**: Title + link (280 char limit)
   - **LinkedIn**: Title + excerpt + link + hashtags
   - **Reddit**: Link post to chosen subreddit
4. **Posts** to all 3 platforms in parallel

## Setup Steps

### 1. Import the Workflow

1. Open your n8n instance
2. Go to **Workflows → Import from File**
3. Select `n8n-social-autoposter.json`

### 2. Configure Credentials

#### Ghost API (already baked in)
The Ghost JWT is generated automatically in the workflow. The Admin Key is hardcoded in the "Generate Ghost JWT" node. 

> ⚠️ **Security**: For production, move the Admin Key to n8n credentials or environment variables.

#### X/Twitter API v2
1. Go to [developer.twitter.com](https://developer.twitter.com)
2. Create an app with **Read and Write** permissions
3. Generate a **Bearer Token**
4. In n8n, create an **HTTP Header Auth** credential:
   - Name: `Authorization`
   - Value: `Bearer YOUR_TWITTER_BEARER_TOKEN`
5. Assign to the "Post to X (Twitter)" node

#### LinkedIn API
1. Go to [linkedin.com/developers](https://www.linkedin.com/developers/)
2. Create an app → Request **w_member_social** permission
3. Get your **Access Token** and **Person URN**:
   - Person URN: `urn:li:person:XXXXX` (get from `https://api.linkedin.com/v2/userinfo`)
4. In n8n, create an **HTTP Header Auth** credential:
   - Name: `Authorization`
   - Value: `Bearer YOUR_LINKEDIN_ACCESS_TOKEN`
5. Update the JSON body in "Post to LinkedIn" node — replace `YOUR_PERSON_URN`

#### Reddit API
1. Go to [reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Create a **script** app
3. Get Client ID + Secret
4. Use OAuth2 flow to get a Bearer token (or use n8n's Reddit node)
5. In n8n, create an **HTTP Header Auth** credential:
   - Name: `Authorization`
   - Value: `Bearer YOUR_REDDIT_ACCESS_TOKEN`
6. Update the subreddit in "Post to Reddit" node (default: `artificial`)

### 3. Customize

**Target Subreddits** — Edit the `sr` parameter in the Reddit node:
- `artificial` — general AI discussion
- `MachineLearning` — ML-focused (strict rules, use with caution)
- `technology` — broad tech audience
- `singularity` — AI futurism
- `ChatGPT` — ChatGPT-specific posts

**Post Frequency** — Change the trigger interval:
- 15 min = near real-time
- 1 hour = less spammy
- Or switch to a **Webhook** trigger (call from your batch publish script)

**LinkedIn Hashtags** — Edit in the "Format for Social" node Code block.

### 4. Webhook Alternative (Recommended)

Instead of polling every 15 min, you can trigger from your blog batch script. Replace the Schedule trigger with a **Webhook** node:

```
POST https://your-n8n.com/webhook/hashqy-social
```

Then call it from your batch publish script:
```bash
curl -X POST https://your-n8n.com/webhook/hashqy-social
```

### 5. First Run

On first run, the workflow won't share old posts (static data is empty). To share the latest 3 immediately:

1. Open the "Filter New Posts" Code node
2. Temporarily comment out the `lastSharedId` filter logic
3. Run manually
4. Restore the filter

## File Location

```
/data/.openclaw/workspace/hashqy.bot/n8n-social-autoposter.json
```
