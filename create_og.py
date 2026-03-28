#!/usr/bin/env python3
"""Create a branded OG image for hashqy.com and upload via Ghost Admin API."""

import math
import time
import json
import jwt
import requests
from PIL import Image, ImageDraw, ImageFont

# --- Config ---
GHOST_URL = "https://hashqy.com"
API_URL = f"{GHOST_URL}/ghost/api/v4/admin"
ADMIN_KEY = "69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31"
OUTPUT_PATH = "/data/.openclaw/workspace/hashqy.bot/og-image.png"

WIDTH, HEIGHT = 1200, 630
BG_TOP = (7, 7, 20)      # #070714
BG_BOTTOM = (26, 26, 62)  # #1a1a3e

# --- Create image with gradient ---
img = Image.new("RGB", (WIDTH, HEIGHT))
draw = ImageDraw.Draw(img)

# Vertical gradient
for y in range(HEIGHT):
    ratio = y / HEIGHT
    r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * ratio)
    g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * ratio)
    b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * ratio)
    draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))

# --- Subtle geometric shapes (AI-themed) ---
overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
odraw = ImageDraw.Draw(overlay)

# Grid lines (subtle)
for i in range(0, WIDTH, 100):
    odraw.line([(i, 0), (i, HEIGHT)], fill=(100, 120, 255, 12), width=1)
for i in range(0, HEIGHT, 100):
    odraw.line([(0, i), (WIDTH, i)], fill=(100, 120, 255, 12), width=1)

# Concentric circles (neural network vibe)
cx, cy = 950, 315
for r in range(50, 250, 40):
    odraw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(100, 140, 255, 30), width=1)

# Dots on circles (nodes)
for r in range(50, 250, 40):
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        x = cx + int(r * math.cos(rad))
        y = cy + int(r * math.sin(rad))
        odraw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(140, 160, 255, 60))

# Connection lines between nodes
nodes = []
for r in range(50, 250, 40):
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        nodes.append((cx + int(r * math.cos(rad)), cy + int(r * math.sin(rad))))

for i in range(0, len(nodes), 3):
    for j in range(i + 1, min(i + 6, len(nodes)), 2):
        odraw.line([nodes[i], nodes[j]], fill=(100, 140, 255, 18), width=1)

# Left side abstract shapes
odraw.polygon([(80, 150), (140, 100), (200, 150), (170, 220), (110, 220)],
              outline=(100, 140, 255, 25), width=1)

# Small floating squares
for sx, sy in [(150, 450), (1050, 120), (80, 500), (1100, 480)]:
    odraw.rectangle([sx, sy, sx + 15, sy + 15], outline=(120, 150, 255, 35), width=1)

img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
draw = ImageDraw.Draw(img)

# --- Text ---
# Try to find a bold font
font_paths = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]

title_font = None
subtitle_font = None
for fp in font_paths:
    try:
        title_font = ImageFont.truetype(fp, 72)
        subtitle_font = ImageFont.truetype(fp, 32)
        break
    except (OSError, IOError):
        continue

if title_font is None:
    # Fallback
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
        subtitle_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 32)
    except:
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()

# Title: "hashqy.com"
title = "hashqy.com"
bbox = draw.textbbox((0, 0), title, font=title_font)
tw = bbox[2] - bbox[0]
th = bbox[3] - bbox[1]
tx = (WIDTH - tw) // 2
ty = 220

# Subtle glow behind title
for offset in range(6, 0, -1):
    alpha = int(20 * (6 - offset) / 6)
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.text((tx, ty), title, font=title_font, fill=(100, 160, 255, alpha))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    draw = ImageDraw.Draw(img)

draw.text((tx, ty), title, fill=(255, 255, 255), font=title_font)

# Subtitle
subtitle = "AI News  •  Tools  •  Insights"
bbox2 = draw.textbbox((0, 0), subtitle, font=subtitle_font)
sw = bbox2[2] - bbox2[0]
sx = (WIDTH - sw) // 2
sy = ty + th + 30

draw.text((sx, sy), subtitle, fill=(160, 180, 255), font=subtitle_font)

# Accent line under title
line_y = ty + th + 10
line_half = 80
draw.line([(WIDTH // 2 - line_half, line_y), (WIDTH // 2 + line_half, line_y)],
          fill=(100, 160, 255), width=2)

# Save
img.save(OUTPUT_PATH, "PNG")
print(f"✅ OG image saved to {OUTPUT_PATH}")
print(f"   Size: {img.size}")

# --- Ghost API: Generate JWT ---
key_id, key_secret = ADMIN_KEY.split(":")
key_secret_bytes = bytes.fromhex(key_secret)
iat = int(time.time())
exp = iat + 300
payload = {"iat": iat, "exp": exp, "aud": "/v4/admin/"}
headers = {"alg": "HS256", "typ": "JWT", "kid": key_id}
token = jwt.encode(payload, key_secret_bytes, algorithm="HS256", headers=headers)

# --- Upload image ---
print("\n📤 Uploading image to Ghost...")
upload_url = f"{API_URL}/images/upload/"
with open(OUTPUT_PATH, "rb") as f:
    files = {"file": ("og-image.png", f, "image/png")}
    resp = requests.post(
        upload_url,
        headers={"Authorization": f"Ghost {token}"},
        files=files,
    )

print(f"   Upload status: {resp.status_code}")
if resp.status_code not in (200, 201):
    print(f"   Response: {resp.text}")
    exit(1)

upload_data = resp.json()
image_url = upload_data["images"][0]["url"]
print(f"   Image URL: {image_url}")

# --- Update settings ---
print("\n⚙️  Updating site OG image setting...")
settings_url = f"{API_URL}/settings/"
settings_payload = {"settings": [{"key": "og_image", "value": image_url}]}
resp = requests.put(
    settings_url,
    headers={
        "Authorization": f"Ghost {token}",
        "Content-Type": "application/json",
    },
    json=settings_payload,
)

print(f"   Settings update status: {resp.status_code}")
if resp.status_code in (200, 201):
    print("✅ OG image set successfully!")
else:
    print(f"   Response: {resp.text}")
    # Ghost v4 might use a different format - try array directly
    print("   Trying alternative format...")
    resp2 = requests.put(
        settings_url,
        headers={
            "Authorization": f"Ghost {token}",
            "Content-Type": "application/json",
        },
        json={"og_image": image_url},
    )
    print(f"   Alt status: {resp2.status_code}")
    if resp2.status_code in (200, 201):
        print("✅ OG image set successfully (alt format)!")
    else:
        print(f"   Alt response: {resp2.text}")
