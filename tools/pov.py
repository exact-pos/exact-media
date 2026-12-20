"""POV chat reel: hook card -> chat bubbles -> real EXACT screen -> end card.  usage: python3 pov.py cfg.json"""
import json, os, subprocess, sys, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
GOLD = (212, 175, 55)
def font(size, var="Black"):
    f = ImageFont.truetype(os.path.join(HERE, "Cairo.ttf"), size, layout_engine=ImageFont.Layout.RAQM)
    f.set_variation_by_name(var); return f

C = json.load(open(sys.argv[1]))
W, H, FPS, CX = 1080, 1920, 30, 500
WHITE, CREAM = (255, 255, 255), (235, 220, 190)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
g = np.clip(1 - np.sqrt(((xx - W * .5) / W) ** 2 + ((yy - H * .35) / H) ** 2) * 1.4, 0, 1)[..., None]
BG = np.array(C.get("bg0", [34, 26, 20]), np.float32) + g * np.array(C.get("bg1", [58, 40, 22]), np.float32)

def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def arr(L): a = np.array(L); return a[..., :3].astype(np.float32), a[..., 3:4].astype(np.float32) / 255
def txt(d, y, t, size, col, w="Black"):
    d.text((CX, y), t, font=font(size, w), fill=col, anchor="ms", **({} if t.isascii() else {"direction": "rtl"}))

def lines_layer(lines, y0):
    L = layer(); d = ImageDraw.Draw(L); y = y0
    for t, s, c in lines:
        y += s; txt(d, y, t, s, GOLD if c == "g" else CREAM if c == "c" else WHITE, "Black" if s >= 70 else "Bold"); y += int(s * .42)
    return arr(L)

def bubble(name, line, side):
    f, fn = font(50, "Bold"), font(34, "Bold")
    tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(line, font=f, direction="rtl") + 70
    bw, bh = int(min(760, max(200, tw))), 108
    img = Image.new("RGBA", (bw, bh + 46), (0, 0, 0, 0)); dd = ImageDraw.Draw(img)
    dd.rounded_rectangle([0, 46, bw - 1, 46 + bh - 1], 40, fill=(212, 175, 55, 255) if side == "R" else (250, 247, 240, 255))
    dd.text((bw - 24 if side == "R" else 24, 34), name, font=fn, fill=CREAM, anchor="rs" if side == "R" else "ls", direction="rtl")
    dd.text((bw // 2, 46 + bh // 2 + 2), line, font=f, fill=(25, 20, 15), anchor="mm", direction="rtl")
    return img

HOOK = lines_layer(C["hook"], 560)
REV = lines_layer(C["reveal"], 330)
END = lines_layer(C["end"], 640)
CHAT = C["chat"]; BUB = [bubble(n, l, s) for _, n, l, s in CHAT]

# the real screen: a still screenshot with a slow push-in, landscape (tablet) or portrait (phone) frame
img = np.array(Image.open(C["image"] if os.path.isabs(C["image"]) else os.path.join(HERE, C["image"])).convert("RGB"))
bx, by, bw, bh = C.get("box") or (0, 0, img.shape[1], img.shape[0])
if bh > bw: FH = 780; FW = int(FH * bw / bh); FY = 700
else: FW = 960; FH = int(FW * bh / bw); FY = 640
FX = CX - FW // 2 if bh > bw else 60
mask = Image.new("L", (FW, FH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, FW - 1, FH - 1], 36 if bh > bw else 28, fill=255)
mask = np.array(mask, np.float32)[..., None] / 255
HL = C.get("highlight")  # [x,y,w,h] in source pixels

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def over(fr, L, a, dy=0):
    rgb, al = L
    if dy: rgb = np.roll(rgb, dy, 0); al = np.roll(al, dy, 0)
    return fr * (1 - al * a) + rgb * al * a

T_CHAT = C.get("t_chat", 2.6); T_REV = CHAT[-1][0] + 2.0; T_END = T_REV + C.get("t_screen", 6.4); DUR = T_END + 4.6
tmp = C["out"] + ".v.mp4"
out = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30",
                        "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
for i in range(int(DUR * FPS)):
    t = i / FPS; fr = BG.copy()
    if t < T_CHAT:
        a = min(ease(t / .35), 1 - ease((t - T_CHAT + .25) / .25)); fr = over(fr, HOOK, a, int((1 - ease(t / .35)) * 30))
    elif t < T_REV:
        shown = [k for k, c in enumerate(CHAT) if c[0] <= t]; fade = 1 - ease((t - T_REV + .3) / .3)
        y = 1380; im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for n, k in enumerate(reversed(shown)):
            b = BUB[k]; pop = ease((t - CHAT[k][0]) / .25)
            y -= int(b.height * (pop if n == 0 else 1)) + 26
            if y < 200: break
            if n == 0:
                b = b.resize((max(1, int(b.width * (.9 + .1 * pop))), max(1, int(b.height * (.9 + .1 * pop)))))
                b.putalpha(b.getchannel("A").point(lambda v, p=pop: int(v * p)))
            im.alpha_composite(b, (850 - b.width if CHAT[k][3] == "R" else 60, y))
        fr = over(fr, arr(im), fade)
    elif t < T_END:
        u = (t - T_REV) / (T_END - T_REV); a = min(ease((t - T_REV) / .4), 1 - ease((t - T_END + .3) / .3))
        z = 1.0 if HL else 1.0 + .06 * u
        cw, ch = int(bw / z), int(bh / z); x0, y0 = bx + (bw - cw) // 2, by + (bh - ch) // 2
        f = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (FW, FH), interpolation=cv2.INTER_AREA).astype(np.float32)
        if HL and u > .25:
            k = ease((u - .25) / .15); s = FW / bw; c = np.array(GOLD, np.float32); p = 6
            hx, hy, hw, hh = int((HL[0] - bx) * s), int((HL[1] - by) * s), int(HL[2] * s), int(HL[3] * s)
            for (ya, yb, xa, xb) in [(hy - p, hy - p + 5, hx - p, hx + hw + p), (hy + hh + p - 5, hy + hh + p, hx - p, hx + hw + p),
                                     (hy - p, hy + hh + p, hx - p, hx - p + 5), (hy - p, hy + hh + p, hx + hw + p - 5, hx + hw + p)]:
                f[max(0, ya):yb, max(0, xa):xb] = f[max(0, ya):yb, max(0, xa):xb] * (1 - k) + c * k
        reg = fr[FY:FY + FH, FX:FX + FW]; m = mask * a
        fr[FY:FY + FH, FX:FX + FW] = reg * (1 - m) + f * m
        fr = over(fr, REV, a)
    else:
        fr = over(fr, END, ease((t - T_END) / .4))
        if t > DUR - .6: fr *= (DUR - t) / .6
    out.stdin.write(fr.clip(0, 255).astype(np.uint8).tobytes())
out.stdin.close(); assert out.wait() == 0

sr = 44100; n = int(DUR * sr); a = np.zeros(n, np.float32); rng = np.random.default_rng(5)
def hit(at, gain, L=2.2, decay=2.2):
    tt = np.arange(int(L * sr)) / sr; fq = 30 + 55 * np.exp(-tt * 9)
    s = np.sin(2 * np.pi * np.cumsum(fq) / sr) * np.exp(-tt * decay)
    nz = np.convolve(rng.standard_normal(len(tt)), np.ones(40) / 40, "same") * np.exp(-tt * 14) * .9
    i0 = int(at * sr); i1 = min(n, i0 + len(tt)); a[i0:i1] += ((s + nz) * gain)[: i1 - i0]
hit(0, .75); hit(T_REV, .8); hit(T_END, .6)
for c in CHAT: hit(c[0], .22, .5, 9)
tt = np.arange(n) / sr; a += .05 * np.sin(2 * np.pi * 55 * tt); a *= np.clip(DUR - tt, 0, 1); a = np.tanh(a * 1.4) * .8
with wave.open(C["out"] + ".wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", C["out"] + ".wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", C["out"]], check=True)
for k, tt_ in enumerate([1.5, T_REV - 0.3, T_REV + 3.5, T_END + 2]):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(tt_), "-i", C["out"], "-frames:v", "1", "-vf", "scale=270:480", f"{C['out']}.{k}.png"])
print("ok", round(DUR, 1))
