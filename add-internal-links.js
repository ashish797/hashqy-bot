#!/usr/bin/env node
/**
 * Add internal links between related blog posts on hashqy.com
 * Builds topic authority through cross-linking similar content.
 * 
 * Run: node add-internal-links.js
 * 
 * Requires: hashqy.com Ghost server to be running
 */

const https = require('https');
const crypto = require('crypto');

const ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31';
const [keyId, keySecret] = ADMIN_KEY.split(':');
const API_BASE = 'https://hashqy.com/ghost/api/v4/admin';

function generateJWT() {
  const iat = Math.floor(Date.now() / 1000);
  const header = { alg: 'HS256', kid: keyId, typ: 'JWT' };
  const payload = { iat, exp: iat + 300, aud: '/v4/admin/' };
  const encode = (obj) => Buffer.from(JSON.stringify(obj)).toString('base64url');
  const unsigned = `${encode(header)}.${encode(payload)}`;
  const signature = crypto.createHmac('sha256', Buffer.from(keySecret, 'hex')).update(unsigned).digest('base64url');
  return `${unsigned}.${signature}`;
}

function apiRequest(method, path, body = null) {
  return new Promise((resolve, reject) => {
    const token = generateJWT();
    const fullUrl = new URL(API_BASE + path);
    const options = {
      hostname: fullUrl.hostname,
      path: fullUrl.pathname + fullUrl.search,
      method,
      headers: {
        'Authorization': `Ghost ${token}`,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      }
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        if (res.statusCode >= 400) {
          reject(new Error(`HTTP ${res.statusCode}: ${data.substring(0, 500)}`));
        } else {
          try { resolve(JSON.parse(data)); } catch (e) { reject(new Error('JSON parse failed')); }
        }
      });
    });
    req.on('error', reject);
    if (body) req.write(JSON.stringify(body));
    req.end();
  });
}

async function fetchAllPosts() {
  let allPosts = [];
  let page = 1;
  while (true) {
    console.log(`Fetching page ${page}...`);
    const res = await apiRequest('GET', `/posts/?limit=15&page=${page}&fields=id,title,lexical,slug,updated_at`);
    const posts = res.posts || [];
    allPosts = allPosts.concat(posts);
    console.log(`  Got ${posts.length} posts (total: ${allPosts.length})`);
    if (posts.length < 15) break;
    page++;
    await new Promise(r => setTimeout(r, 500));
  }
  console.log(`\nTotal posts fetched: ${allPosts.length}`);
  return allPosts;
}

function categorize(posts) {
  const categories = {
    openai: [], google: [], anthropic: [], meta: [], nvidia: [],
    regulation: [], startups: [], other: []
  };

  for (const post of posts) {
    const text = ((post.title || '') + ' ' + (post.lexical || '')).toLowerCase();

    if (/openai|chatgpt|gpt-[3-5]|gpt-4o|sora|o1|o3|dall-?e/.test(text)) categories.openai.push(post);
    else if (/google|gemini|bard|deepmind|alphabet/.test(text)) categories.google.push(post);
    else if (/anthropic|claude|sonnet|opus|haiku/.test(text)) categories.anthropic.push(post);
    else if (/\bmeta\b|llama|facebook ai/.test(text)) categories.meta.push(post);
    else if (/\bnvidia\b|\bgpu\b|cuda|jensen/.test(text)) categories.nvidia.push(post);
    else if (/regulat|eu ai act|policy|governance|legislation|compliance|safety act/.test(text)) categories.regulation.push(post);
    else if (/startup|funding|series [abc]|venture|raised? \$\d/i.test(text)) categories.startups.push(post);
    else categories.other.push(post);
  }

  console.log('\n=== Category Summary ===');
  for (const [k, v] of Object.entries(categories)) {
    console.log(`  ${k}: ${v.length} posts`);
  }
  return categories;
}

function addRelatedLinks(post, relatedPosts) {
  if (!post.lexical) return null;

  let lexical;
  try { lexical = JSON.parse(post.lexical); } catch (e) {
    console.log(`  ⚠ Skipping ${post.slug}: invalid JSON`);
    return null;
  }

  if (!lexical.root || !lexical.root.children) return null;

  // Skip if already has related links
  if (JSON.stringify(lexical).includes('Related reading:')) {
    console.log(`  ⏭ Skipping ${post.slug}: already has related links`);
    return null;
  }

  // Pick up to 3 related posts (exclude self)
  const picks = relatedPosts.filter(p => p.id !== post.id).slice(0, 3);
  if (picks.length === 0) return null;

  // Build "Related reading:" paragraph with links
  const children = [
    { detail: 0, format: 0, mode: "normal", style: "", text: "Related reading: ", type: "text", version: 1 }
  ];

  picks.forEach((p, i) => {
    children.push({
      children: [
        { detail: 0, format: 0, mode: "normal", style: "", text: p.title, type: "text", version: 1 }
      ],
      direction: "ltr", format: "", indent: 0, rel: null, target: null, title: null,
      type: "link", url: `https://hashqy.com/${p.slug}/`, version: 1
    });
    if (i < picks.length - 1) {
      children.push({ detail: 0, format: 0, mode: "normal", style: "", text: " · ", type: "text", version: 1 });
    }
  });

  // Add horizontal rule + related paragraph at end
  lexical.root.children.push({ type: "horizontalrule", version: 1 });
  lexical.root.children.push({
    children, direction: "ltr", format: "", indent: 0, type: "paragraph", version: 1
  });

  return JSON.stringify(lexical);
}

async function main() {
  console.log('=== HashQy Internal Links Builder ===\n');

  // Check server is up first
  try {
    await apiRequest('GET', '/posts/?limit=1&fields=id');
  } catch (e) {
    console.error('❌ Ghost API is not reachable:', e.message);
    console.error('   Make sure hashqy.com is running and try again.');
    process.exit(1);
  }

  const posts = await fetchAllPosts();
  const categories = categorize(posts);

  let updated = 0, skipped = 0, errors = 0;

  for (const [catName, catPosts] of Object.entries(categories)) {
    if (catName === 'other' || catPosts.length < 2) continue;

    console.log(`\n📂 Processing: ${catName} (${catPosts.length} posts)`);

    for (const post of catPosts) {
      const newLexical = addRelatedLinks(post, catPosts);
      if (!newLexical) { skipped++; continue; }

      try {
        console.log(`  ✏️  Updating: ${post.title}`);
        await apiRequest('PUT', `/posts/${post.id}/`, {
          posts: [{ id: post.id, lexical: newLexical, updated_at: post.updated_at }]
        });
        updated++;
        // Rate limit: 500ms between writes
        await new Promise(r => setTimeout(r, 500));
      } catch (e) {
        console.log(`  ❌ ERROR updating ${post.slug}: ${e.message}`);
        errors++;
      }
    }
  }

  console.log(`\n=== RESULTS ===`);
  console.log(`✅ Updated: ${updated}`);
  console.log(`⏭  Skipped: ${skipped}`);
  console.log(`❌ Errors: ${errors}`);
}

main().catch(e => { console.error('Fatal:', e.message); process.exit(1); });
