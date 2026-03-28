# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## Ghost CMS — hashqy.com

- **API:** `https://hashqy.com/ghost/api/v4/admin`
- **Admin Key:** `69bee5af67fcb025804cad77:853c29be08f9b8ef5f1af4e85006b06dc9b66b3596ddc198599d4b6b28c7dd31`
- **Ghost 6.x uses Lexical JSON** — the `html` field is SILENTLY DROPPED on create/update
- **Always use `lexical` field** when creating posts
- **PUT updates to `lexical` field are silently rejected** — if you need to fix content, DELETE + CREATE
- **Publishing script:** `python3 ghost_publish.py publish <file.html> --status published`
- **Batch publishing:** `python3 ghost_publish.py batch <directory> --status published`
- **Fix broken posts:** `python3 fix_all_posts.py` (extracts text from broken Lexical, reconverts)
- **Ghost runs on port 2368**, nginx on 8080
- **Site:** https://hashqy.com

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Examples

```markdown
### Cameras

- living-room → Main area, 180° wide angle
- front-door → Entrance, motion-triggered

### SSH

- home-server → 192.168.1.100, user: admin

### TTS

- Preferred voice: "Nova" (warm, slightly British)
- Default speaker: Kitchen HomePod
```

## Why Separate?

Skills are shared. Your setup is yours. Keeping them apart means you can update skills without losing your notes, and share skills without leaking your infrastructure.

---

Add whatever helps you do your job. This is your cheat sheet.
