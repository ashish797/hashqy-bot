#!/usr/bin/env node
const https = require('https');
const crypto = require('crypto');

const GHOST_URL = 'https://hashqy.com';
const ADMIN_API = '/ghost/api/v4/admin';
const ADMIN_KEY = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31';

const [keyId, secret] = ADMIN_KEY.split(':');

function generateToken() {
  const iat = Math.floor(Date.now() / 1000);
  const header = { alg: 'HS256', kid: keyId, typ: 'JWT' };
  const payload = { iat, exp: iat + 300, aud: '/v4/admin/' };

  const base64Header = Buffer.from(JSON.stringify(header)).toString('base64url');
  const base64Payload = Buffer.from(JSON.stringify(payload)).toString('base64url');
  const signature = crypto
    .createHmac('sha256', Buffer.from(secret, 'hex'))
    .update(`${base64Header}.${base64Payload}`)
    .digest('base64url');

  return `${base64Header}.${base64Payload}.${signature}`;
}

function apiRequest(method, path, body = null) {
  return new Promise((resolve, reject) => {
    const token = generateToken();
    const url = new URL(path, GHOST_URL);
    const options = {
      hostname: url.hostname,
      path: url.pathname + url.search,
      method,
      headers: {
        'Authorization': `Ghost ${token}`,
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          try { resolve(JSON.parse(data)); } catch (e) { resolve(data); }
        } else {
          reject(new Error(`HTTP ${res.statusCode}: ${data.slice(0, 500)}`));
        }
      });
    });
    req.on('error', reject);
    if (body) req.write(JSON.stringify(body));
    req.end();
  });
}

function extractTextFromLexical(lexical) {
  if (!lexical) return '';
  try {
    const doc = JSON.parse(lexical);
    const texts = [];
    function walk(node) {
      if (!node) return;
      if (node.type === 'text' && node.text) {
        texts.push(node.text);
      }
      if (node.children) {
        node.children.forEach(walk);
      }
    }
    if (doc.root) walk(doc.root);
    return texts.join(' ').replace(/\s+/g, ' ').trim();
  } catch (e) {
    return '';
  }
}

function generateMetaDescription(title, text) {
  const clean = text.replace(/\s+/g, ' ').trim();
  
  // Extract key info from title and content
  const titleLower = title.toLowerCase();
  const contentPreview = clean.slice(0, 800);
  
  // Generate descriptions based on content patterns
  let desc = '';
  
  // Extract the main topic from title
  const topic = title.replace(/\s*[-–|:].*/, '').trim();
  
  // Try to find a good opening sentence from content
  const sentences = contentPreview.split(/[.!?]+/).map(s => s.trim()).filter(s => s.length > 20);
  
  if (sentences.length > 0) {
    // Use title-based approach with keyword
    desc = `Discover ${title.toLowerCase()}. ${sentences[0].slice(0, 100)}`;
  } else {
    desc = `Learn about ${title.toLowerCase()}. Find out everything you need to know.`;
  }
  
  // Clean up and truncate to 160 chars
  desc = desc.replace(/\s+/g, ' ').trim();
  if (desc.length > 160) {
    desc = desc.slice(0, 157) + '...';
  }
  
  return desc;
}

async function main() {
  // Fetch all posts
  let allPosts = [];
  let page = 1;
  let hasMore = true;

  while (hasMore) {
    console.log(`Fetching page ${page}...`);
    const res = await apiRequest('GET', `${ADMIN_API}/posts/?limit=15&page=${page}&fields=id,title,lexical,meta_description,updated_at`);
    const posts = res.posts || [];
    allPosts = allPosts.concat(posts);
    hasMore = posts.length === 15;
    page++;
  }

  console.log(`\nTotal posts found: ${allPosts.length}`);

  // Filter posts without meta_description
  const needsMeta = allPosts.filter(p => !p.meta_description || p.meta_description.trim() === '');
  console.log(`Posts needing meta descriptions: ${needsMeta.length}`);

  if (needsMeta.length === 0) {
    console.log('All posts already have meta descriptions!');
    return;
  }

  // Generate meta descriptions for each post
  let updated = 0;
  let failed = 0;
  const results = [];

  for (const post of needsMeta) {
    const text = extractTextFromLexical(post.lexical);
    const metaDesc = generateMetaDescription(post.title, text);
    
    console.log(`\n[${updated + failed + 1}/${needsMeta.length}] "${post.title}"`);
    console.log(`  Generated: "${metaDesc}" (${metaDesc.length} chars)`);

    try {
      await apiRequest('PUT', `${ADMIN_API}/posts/${post.id}/`, {
        posts: [{
          id: post.id,
          meta_description: metaDesc,
          updated_at: post.updated_at,
        }]
      });
      console.log('  ✓ Updated');
      updated++;
      results.push({ id: post.id, title: post.title, meta_description: metaDesc, status: 'ok' });
    } catch (err) {
      console.error(`  ✗ Failed: ${err.message}`);
      failed++;
      results.push({ id: post.id, title: post.title, meta_description: metaDesc, status: 'error', error: err.message });
    }

    // Small delay to avoid rate limiting
    await new Promise(r => setTimeout(r, 500));
  }

  console.log(`\n=== SUMMARY ===`);
  console.log(`Total posts: ${allPosts.length}`);
  console.log(`Needed meta: ${needsMeta.length}`);
  console.log(`Updated: ${updated}`);
  console.log(`Failed: ${failed}`);

  // Save results
  const fs = require('fs');
  fs.writeFileSync('/data/.openclaw/workspace/hashqy.bot/meta-results.json', JSON.stringify(results, null, 2));
}

main().catch(err => {
  console.error('Error:', err.message);
  process.exit(1);
});
