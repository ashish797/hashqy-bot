#!/usr/bin/env python3
"""Generate branded header images for hashqy.com blog posts."""
from PIL import Image, ImageDraw, ImageFont
import random
import os

OUTPUT_DIR = "/data/hashqy.com/content/images/post-headers"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Color palettes for different AI topics
PALETTES = [
    {"bg": (7, 7, 20), "accent1": (99, 102, 241), "accent2": (168, 85, 247)},      # Indigo/Purple
    {"bg": (7, 7, 20), "accent1": (236, 72, 153), "accent2": (244, 114, 182)},      # Pink
    {"bg": (7, 7, 20), "accent1": (34, 211, 238), "accent2": (59, 130, 246)},       # Cyan/Blue
    {"bg": (7, 7, 20), "accent1": (16, 185, 129), "accent2": (52, 211, 153)},       # Emerald
    {"bg": (7, 7, 20), "accent1": (245, 158, 11), "accent2": (251, 191, 36)},       # Amber
    {"bg": (7, 7, 20), "accent1": (239, 68, 68), "accent2": (248, 113, 113)},       # Red
]

def generate_image(title, filename, palette=None):
    """Generate a 1200x630 header image with gradient and title."""
    if palette is None:
        palette = random.choice(PALETTES)
    
    W, H = 1200, 630
    img = Image.new('RGB', (W, H), palette["bg"])
    draw = ImageDraw.Draw(img)
    
    # Draw gradient circles (abstract AI feel)
    for i in range(5):
        cx = random.randint(0, W)
        cy = random.randint(0, H)
        r = random.randint(100, 400)
        color = palette["accent1"] if i % 2 == 0 else palette["accent2"]
        # Draw filled circle with alpha-like effect (layered)
        for radius in range(r, 0, -3):
            alpha = int(20 * (radius / r))
            c = tuple(max(0, min(255, c + alpha)) for c in color)
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=c)
    
    # Draw grid lines (techy feel)
    for x in range(0, W, 60):
        draw.line([(x, 0), (x, H)], fill=(*palette["accent1"], 30), width=1)
    for y in range(0, H, 60):
        draw.line([(0, y), (W, y)], fill=(*palette["accent1"], 30), width=1)
    
    # Draw horizontal accent line
    draw.rectangle([60, H - 180, 120, H - 175], fill=palette["accent2"])
    
    # Add title text
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
    except:
        font = ImageFont.load_default()
    
    # Wrap text to fit
    words = title.split()
    lines = []
    current_line = ""
    for word in words:
        test = f"{current_line} {word}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] > W - 140:
            if current_line:
                lines.append(current_line)
            current_line = word
        else:
            current_line = test
    if current_line:
        lines.append(current_line)
    
    # Draw text with shadow
    y_pos = H - 160
    for line in lines[:3]:  # Max 3 lines
        # Shadow
        draw.text((62, y_pos + 2), line, fill=(0, 0, 0), font=font)
        # Text
        draw.text((60, y_pos), line, fill=(255, 255, 255), font=font)
        y_pos += 45
    
    # Add hashqy.com branding at bottom
    try:
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except:
        small_font = font
    
    draw.text((60, H - 40), "hashqy.com", fill=(*palette["accent2"], 180), font=small_font)
    
    # Save
    filepath = os.path.join(OUTPUT_DIR, filename)
    img.save(filepath, "PNG", quality=95)
    return filepath

# Generate 20 header images
titles = [
    "AI Agents 2026",
    "LLM Comparison Guide", 
    "MCP Protocol Explained",
    "DeepSeek vs GPT-4o",
    "Agentic AI Workflows",
    "AI Coding Tools",
    "Open Source LLMs",
    "AI Safety & Regulation",
    "Prompt Engineering",
    "AI Image Generation",
    "ChatGPT Tips & Tricks",
    "Claude vs Gemini",
    "AI Automation Tools",
    "Machine Learning Basics",
    "AI Startup Funding",
    "Neural Networks Guide",
    "AI Ethics Framework",
    "RAG Architecture",
    "Fine-Tuning LLMs",
    "AI Agent Frameworks"
]

generated = []
for i, title in enumerate(titles):
    fname = f"header-{i+1:02d}.png"
    path = generate_image(title, fname)
    generated.append(fname)
    print(f"Generated: {fname}")

print(f"\nTotal: {len(generated)} images in {OUTPUT_DIR}")
