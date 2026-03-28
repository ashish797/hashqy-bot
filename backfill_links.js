const https = require('https');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const key = '69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31';
const [keyId, keySecret] = key.split(':');

function getToken() {
  const iat = Math.floor(Date.now()/1000);
  const h = Buffer.from(JSON.stringify({alg:'HS256',typ:'JWT',kid:keyId})).toString('base64url');
  const p = Buffer.from(JSON.stringify({iat,exp:iat+300,aud:'/v4/admin/'})).toString('base64url');
  const s = crypto.createHmac('sha256',Buffer.from(keySecret,'hex')).update(h+'.'+p).digest('base64url');
  return h+'.'+p+'.'+s;
}

function httpsGet(url) {
  return new Promise((resolve, reject) => {
    https.get(url, {headers:{Authorization:'Ghost '+getToken()}}, r => {
      let d=''; r.on('data',c=>d+=c); r.on('end',()=>{try{resolve(JSON.parse(d))}catch(e){reject(e)}});
    }).on('error', reject);
  });
}

function httpsDelete(postId) {
  return new Promise((resolve, reject) => {
    const req = https.request({
      hostname:'hashqy.com',
      path:`/ghost/api/v4/admin/posts/${postId}/`,
      method:'DELETE',
      headers:{Authorization:'Ghost '+getToken()}
    }, r => {
      let d=''; r.on('data',c=>d+=c); r.on('end',()=>resolve(r.statusCode));
    });
    req.on('error', reject);
    req.end();
  });
}

function extractTextFromLexical(lexicalStr) {
  try {
    const lexical = JSON.parse(lexicalStr);
    const texts = [];
    function walk(node) {
      if (node.text) texts.push(node.text);
      if (node.children) node.children.forEach(walk);
    }
    if (lexical.root && lexical.root.children) {
      lexical.root.children.forEach(walk);
    }
    return texts.join('\n\n');
  } catch(e) {
    return '';
  }
}

function extractExcerptFromLexical(lexicalStr) {
  try {
    const lexical = JSON.parse(lexicalStr);
    // Get first few text nodes for excerpt
    const texts = [];
    function walk(node) {
      if (texts.join(' ').length > 200) return;
      if (node.text) texts.push(node.text);
      if (node.children) node.children.forEach(walk);
    }
    if (lexical.root && lexical.root.children) {
      lexical.root.children.forEach(walk);
    }
    const full = texts.join(' ');
    return full.substring(0, 200).trim();
  } catch(e) {
    return '';
  }
}

function textToHtml(text) {
  // Split by double newlines into paragraphs
  const paragraphs = text.split(/\n\n+/).filter(p => p.trim());
  return paragraphs.map(p => {
    const trimmed = p.trim();
    // Check if it looks like a heading (short, no period at end)
    if (trimmed.length < 80 && !trimmed.endsWith('.') && !trimmed.endsWith(',')) {
      // Could be a heading - but let's just make paragraphs
    }
    return `<p>${trimmed.replace(/</g,'&lt;').replace(/>/g,'&gt;')}</p>`;
  }).join('\n');
}

async function main() {
  const postsDir = '/data/.openclaw/workspace/hashqy.bot/posts';
  if (!fs.existsSync(postsDir)) fs.mkdirSync(postsDir, {recursive:true});
  
  // These are the 26 post IDs we need to fix
  const postIds = [
    "69c189a146db206234a62aa9",
    "69c189a046db206234a62aa1",
    "69c1899f46db206234a62a98",
    "69c1899e46db206234a62a8f",
    "69c1899d46db206234a62a86",
    "69c1899c46db206234a62a80",
    "69c1899b46db206234a62a78",
    "69c1899946db206234a62a6f",
    "69c1899846db206234a62a66",
    "69c1899746db206234a62a5d",
    "69c1899646db206234a62a55",
    "69c1899546db206234a62a4c",
    "69c1899446db206234a62a43",
    "69c1899346db206234a62a3b",
    "69c1899246db206234a62a32",
    "69c1899146db206234a62a29",
    "69c1898f46db206234a62a20",
    "69c1898e46db206234a62a17",
    "69c1898d46db206234a62a0e",
    "69c1898c46db206234a62a05",
    "69c1898b46db206234a629fc",
    "69c1898a46db206234a629f5",
    "69c1898946db206234a629ec",
    "69c1898846db206234a629e3",
    "69c1898746db206234a629da",
    "69c1898646db206234a629d2"
  ];

  // Fetch full post data for each
  console.log(`Fetching ${postIds.length} posts...`);
  const posts = [];
  for (const id of postIds) {
    try {
      const data = await httpsGet(`https://hashqy.com/ghost/api/v4/admin/posts/${id}/?fields=id,title,slug,lexical,custom_excerpt,feature_image`);
      posts.push(data.posts[0]);
    } catch(e) {
      console.error(`Failed to fetch ${id}: ${e.message}`);
    }
  }
  console.log(`Fetched ${posts.length} posts`);

  // Process each post
  let fixed = 0, failed = 0;
  const failures = [];

  for (const post of posts) {
    try {
      console.log(`\nProcessing: ${post.title}`);
      
      // Extract text from Lexical
      const text = extractTextFromLexical(post.lexical);
      if (!text || text.length < 50) {
        console.log(`  SKIP: Too little text content (${text.length} chars)`);
        failures.push({title: post.title, slug: post.slug, reason: 'Too little text'});
        failed++;
        continue;
      }
      
      // Build HTML
      const excerpt = post.custom_excerpt || extractExcerptFromLexical(post.lexical);
      const htmlBody = textToHtml(text);
      
      const html = `<!DOCTYPE html>
<html>
<head>
<title>${post.title}</title>
<meta name="description" content="${excerpt.replace(/"/g, '&quot;')}">
</head>
<body>
<h1>${post.title}</h1>
${htmlBody}
</body>
</html>`;

      // Save HTML file
      const htmlPath = path.join(postsDir, `post-${post.slug}.html`);
      fs.writeFileSync(htmlPath, html);
      console.log(`  Saved: ${htmlPath}`);

      // Store post info for later deletion/publishing
      post._htmlPath = htmlPath;
      post._excerpt = excerpt;
      fixed++;
    } catch(e) {
      console.error(`  ERROR: ${e.message}`);
      failures.push({title: post.title, slug: post.slug, reason: e.message});
      failed++;
    }
  }

  // Output the list of posts ready for deletion + publishing
  const readyPosts = posts.filter(p => p._htmlPath);
  console.log(`\n\n=== SUMMARY ===`);
  console.log(`HTML files created: ${fixed}`);
  console.log(`Failed: ${failed}`);
  if (failures.length) {
    console.log(`Failures:`);
    failures.forEach(f => console.log(`  - ${f.title} (${f.slug}): ${f.reason}`));
  }
  
  // Write the ready posts list for the publish script
  fs.writeFileSync('/tmp/backfill_ready.json', JSON.stringify(readyPosts.map(p => ({
    id: p.id, title: p.title, slug: p.slug, htmlPath: p._htmlPath, excerpt: p._excerpt
  })), null, 2));
  console.log(`\nReady posts list saved to /tmp/backfill_ready.json`);
}

main().catch(e => console.error(e));
