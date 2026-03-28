#!/usr/bin/env python3
"""YouTube Transcript Fetcher — uses YouTube Data API v3 with API key."""

import os
import sys
import json
import re
import html
import httpx


def get_api_key():
    key = os.environ.get("YT_API_KEY", "")
    if not key:
        print("Error: YT_API_KEY environment variable not set")
        sys.exit(1)
    return key


def extract_video_id(url_or_id: str) -> str:
    """Extract video ID from various YouTube URL formats or raw ID."""
    # Already a video ID
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id

    patterns = [
        r'(?:v=|/v/|youtu\.be/)([a-zA-Z0-9_-]{11})',
        r'(?:embed/)([a-zA-Z0-9_-]{11})',
        r'(?:watch\?.*v=)([a-zA-Z0-9_-]{11})',
    ]
    for p in patterns:
        match = re.search(p, url_or_id)
        if match:
            return match.group(1)

    return url_or_id


def list_captions(video_id: str, api_key: str) -> list:
    """List available caption tracks for a video."""
    url = "https://www.googleapis.com/youtube/v3/captions"
    params = {
        "part": "snippet",
        "videoId": video_id,
        "key": api_key,
    }
    resp = httpx.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data.get("items", [])


def fetch_caption(caption_id: str, api_key: str, fmt: str = "srt") -> str:
    """Fetch a specific caption track by ID."""
    url = f"https://www.googleapis.com/youtube/v3/captions/{caption_id}"
    params = {
        "key": api_key,
        "tfmt": fmt,
    }
    resp = httpx.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.text


def clean_srt(srt_text: str) -> str:
    """Convert SRT subtitle format to clean plain text."""
    # Remove SRT numbering and timestamps
    lines = srt_text.strip().split('\n')
    text_lines = []
    for line in lines:
        line = line.strip()
        # Skip empty lines, sequence numbers, and timestamps
        if not line or re.match(r'^\d+$', line) or '-->' in line:
            continue
        # Clean HTML entities
        line = html.unescape(line)
        # Remove SRT formatting tags
        line = re.sub(r'<[^>]+>', '', line)
        text_lines.append(line)

    # Deduplicate consecutive identical lines (common in auto-captions)
    cleaned = []
    for line in text_lines:
        if not cleaned or line != cleaned[-1]:
            cleaned.append(line)

    return ' '.join(cleaned)


def get_transcript(url_or_id: str, lang: str = "en") -> dict:
    """
    Fetch YouTube transcript.
    
    Args:
        url_or_id: YouTube URL or video ID
        lang: Preferred language (default: en)
    
    Returns:
        dict with keys: video_id, title, language, transcript, length
    """
    api_key = get_api_key()
    video_id = extract_video_id(url_or_id)

    # List available captions
    captions = list_captions(video_id, api_key)

    if not captions:
        return {
            "video_id": video_id,
            "error": "No captions available for this video",
            "transcript": None,
        }

    # Find best caption track (prefer requested language, then auto-generated)
    best = None
    for c in captions:
        lang_code = c["snippet"]["language"]
        track_kind = c["snippet"].get("trackKind", "")
        if lang_code == lang:
            best = c
            if track_kind == "ASR":  # auto-generated, still fine
                best = c
            break

    if not best:
        # Fall back to first available
        best = captions[0]

    caption_id = best["id"]
    lang_code = best["snippet"]["language"]
    track_kind = best["snippet"].get("trackKind", "standard")

    # Fetch the caption
    srt_text = fetch_caption(caption_id, api_key, fmt="srt")
    transcript = clean_srt(srt_text)

    return {
        "video_id": video_id,
        "language": lang_code,
        "type": "auto-generated" if track_kind == "ASR" else "manual",
        "transcript": transcript,
        "length": len(transcript),
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 yt_transcript.py <youtube_url_or_video_id> [lang]")
        sys.exit(1)

    url = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"

    result = get_transcript(url, lang)

    if result.get("error"):
        print(f"Error: {result['error']}")
        sys.exit(1)

    print(f"Video: {result['video_id']}")
    print(f"Language: {result['language']} ({result['type']})")
    print(f"Length: {result['length']} chars")
    print("---")
    print(result["transcript"])
