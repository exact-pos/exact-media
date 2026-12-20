# Reel maker (POV comedy chat style)

`python3 tools/pov.py cfg.json` renders a 1080x1920 reel: hook card → chat bubbles → a real EXACT screen with a slow push-in → end card, with heavy cinematic hits for sound. Needs Python 3 with Pillow (raqm), numpy, opencv-python, and ffmpeg.

Config (see `examples/`):
- `image`: a screen from `screens/` (pos, orders, owner, rep, market, pharmacy, clinic, phone, phone-owner)
- `bg0`/`bg1`: background colours (warm brown for restaurants/cafes, dark blue for clinics, dark green for market/pharmacy)
- `hook`: lines `[text, size, colour]` (colour `g` gold, `w` white, `c` cream); start with `POV:`
- `chat`: `[seconds, name, line, side]`, side `R` (gold, the staff/owner) or `L` (white); 5–6 lines ~1.6s apart from 2.8s
- `reveal`: "مع EXACT" + what solves it; `end`: punchline, "EXACT POS لـ…", "تجربة مجانية · تواصل معنا"
- `out`: output path (`out/igNN-name.mp4`)

Style rules from the owner: premium and clean, big white bold text with room to read, Egyptian dialect, real situations; no sparkles/stars, no chimes or toy sounds; never put prices or a phone number in a reel; call to action is "تجربة مجانية · تواصل معنا".

`used.md` lists situations already used so new reels don't repeat them.
