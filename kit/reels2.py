"""Majlis Live — 10 concept reels. Usage: reels2.py <n> <out.mp4> | reels2.py <n> stills t1,t2"""
import sys, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
WHITE = (249, 249, 249); BLUE = (0, 78, 114); NAVY = (9, 38, 52); ORANGE = (255, 110, 66)
CREAM = (244, 240, 232); INK = (16, 22, 28); GREY = (150, 160, 166)
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_fc = {}
def F(w, s):
    k = (w, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(f"{FD}/Manrope-{w}.ttf", s)
    return _fc[k]

def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return x * x * (3 - 2 * x)
def back(x, c=1.6): x = cl(x); return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def mix(a, b, t): t = cl(t); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def win(t, a, b): return a <= t < b

# ---------------- brand mark (from the live site's SVG) ----------------
M_POLY = [(6, 94), (6, 6), (28, 6), (50, 42), (72, 6), (94, 6), (94, 94), (74, 94), (74, 44), (58, 70), (42, 70), (26, 44), (26, 94)]
SPARK = [(50, 74), (64, 94), (36, 94)]
def mark(d, x, y, size, fg, spark=ORANGE, spark_k=1.0, spark_dy=0.0):
    s = size / 100.0
    d.polygon([(x + px * s, y + py * s) for px, py in M_POLY], fill=fg)
    if spark_k > 0:
        cx, cy = 50, 87
        pts = [(x + (cx + (px - cx) * spark_k) * s, y + (cy + (py - cy) * spark_k + spark_dy) * s) for px, py in SPARK]
        d.polygon(pts, fill=spark)

def spaced(d, x, y, text, font, fill, track, anchor="l"):
    """Draw text with letter-spacing; anchor l/m/r on the x axis, y is the vertical middle."""
    widths = [font.getlength(c) for c in text]
    total = sum(widths) + track * (len(text) - 1)
    if anchor == "m": x -= total / 2
    elif anchor == "r": x -= total
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill, anchor="lm"); x += w + track
    return total

def wordmark_w(h):
    b = F(800, int(h * 0.42)); l = F(300, int(h * 0.26))
    w1 = sum(b.getlength(c) for c in "MAJLIS") + b.size * 0.05 * 5
    w2 = sum(l.getlength(c) for c in "LIVE") + l.size * 0.55 * 3
    return max(w1, w2)

def lockup(d, cx, cy, h, fg, a=1.0, bg=None):
    """Horizontal lockup exactly like the site header: mark | divider | MAJLIS / L I V E."""
    col = fg if bg is None else mix(bg, fg, a)
    spk = ORANGE if bg is None else mix(bg, ORANGE, a)
    gap = h * 0.3; ww = wordmark_w(h)
    total = h + gap * 2 + 2 + ww
    x0 = cx - total / 2
    mark(d, x0, cy - h / 2, h, col, spk)
    dx = x0 + h + gap
    dcol = mix(bg if bg else NAVY, col, 0.3)
    d.rectangle([dx, cy - h * 0.4, dx + 2, cy + h * 0.4], fill=dcol)
    tx = dx + 2 + gap
    b = F(800, int(h * 0.42)); l = F(300, int(h * 0.26))
    spaced(d, tx, cy - h * 0.17, "MAJLIS", b, col, b.size * 0.05)
    spaced(d, tx, cy + h * 0.25, "LIVE", l, col, l.size * 0.55)

def end_card(d, t, bg, fg, tagline, cta="Link in bio", cta_bg=ORANGE, cta_fg=WHITE):
    """Logo build: M lands, spark drops in like a spotlight, wordmark + CTA follow."""
    d.rectangle([0, 0, W, H], fill=bg)
    size = 300
    k = back(t / 0.5)
    sz = size * (0.7 + 0.3 * k)
    x, y = W / 2 - sz / 2, 640 - sz / 2
    drop = eo((t - 0.35) / 0.45)
    if t > 0.35:
        mark(d, x, y, sz, mix(bg, fg, eo(t / 0.3)), ORANGE, 1.0, spark_dy=-70 * (1 - drop))
    else:
        mark(d, x, y, sz, mix(bg, fg, eo(t / 0.3)), ORANGE, 0)
    a = eo((t - 0.6) / 0.5)
    b = F(800, 104); l = F(300, 54)
    spaced(d, W / 2, 900 + 25 * (1 - a), "MAJLIS", b, mix(bg, fg, a), b.size * 0.05, "m")
    spaced(d, W / 2, 990 + 25 * (1 - a), "LIVE", l, mix(bg, fg, a), l.size * 0.55, "m")
    a2 = eo((t - 1.0) / 0.5)
    d.text((W / 2, 1150 + 20 * (1 - a2)), tagline, font=F(700, 50), fill=mix(bg, fg, a2), anchor="mm")
    a3 = eo((t - 1.35) / 0.5)
    if a3 > 0:
        bw, bh, yy = 380, 100, 1290 + 20 * (1 - a3)
        d.rounded_rectangle([W / 2 - bw / 2, yy - bh / 2, W / 2 + bw / 2, yy + bh / 2], radius=50, fill=mix(bg, cta_bg, a3))
        d.text((W / 2, yy), cta, font=F(800, 38), fill=mix(cta_bg if a3 < 1 else cta_bg, cta_fg, a3), anchor="mm")

def wrap(text, font, maxw):
    words = text.split(); lines = []; cur = ""
    for w in words:
        tst = (cur + " " + w).strip()
        if font.getlength(tst) <= maxw: cur = tst
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def new(bg): img = Image.new("RGB", (W, H), bg); return img, ImageDraw.Draw(img)

# ================= R1 — group chat =================
R1_D = 12.6
def r1(t):
    img, d = new((236, 238, 240))
    if t >= 9.2:
        end_card(d, t - 9.2, WHITE, NAVY, "Plans, sorted.")
        return img
    # header
    d.rectangle([0, 0, W, 230], fill=NAVY)
    for i, (c, ch) in enumerate([(ORANGE, "A"), (BLUE, "O"), ((90, 140, 120), "R")]):
        cx = 110 + i * 46
        d.ellipse([cx - 40, 135 - 40, cx + 40, 135 + 40], fill=c, outline=NAVY, width=5)
        d.text((cx, 135), ch, font=F(800, 34), fill=WHITE, anchor="mm")
    d.text((260, 118), "Weekend crew", font=F(800, 44), fill=WHITE, anchor="lm")
    d.text((260, 168), "Aisha, Omar, Rahul, You", font=F(400, 28), fill=(170, 195, 205), anchor="lm")
    msgs = [  # (time, side, name, text, kind)
        (0.3, "l", "Aisha", "ok what's the plan this weekend?", "msg"),
        (1.2, "l", "Rahul", "mall again?", "msg"),
        (1.9, "l", "Omar", "we ALWAYS end up at the mall", "msg"),
        (2.8, "l", "Aisha", "someone find something actually fun", "msg"),
        (3.9, "r", "", "", "typing"),
        (5.0, "r", "", "Found it. Concerts, comedy, desert nights, all in one place", "msg"),
        (5.8, "r", "", "", "card"),
        (7.0, "l", "Aisha", "wait WHAT", "msg"),
        (7.7, "l", "Omar", "booking now", "msg"),
    ]
    fnt = F(500 if False else 400, 40); nfnt = F(800, 26)
    items = []
    for (st, side, name, text, kind) in msgs:
        if t < st: continue
        if kind == "typing" and t >= 5.0: continue
        if kind == "msg":
            lines = wrap(text, fnt, 640); h = 40 + len(lines) * 52 + (34 if name else 0)
        elif kind == "typing": lines = []; h = 90
        else: lines = []; h = 300
        items.append((st, side, name, lines, kind, h))
    total = sum(h + 22 for *_, h in items)
    y = 270 - max(0, total - 1550)
    for (st, side, name, lines, kind, h) in items:
        a = eo((t - st) / 0.25); s = 0.9 + 0.1 * back((t - st) / 0.3)
        if kind == "msg":
            bw = max(fnt.getlength(l) for l in lines) + 60
            if name: bw = max(bw, nfnt.getlength(name) + 60)
        elif kind == "typing": bw = 170
        else: bw = 700
        bw *= s
        x0 = 50 if side == "l" else W - 50 - bw
        yy = y + 30 * (1 - a)
        fill = WHITE if side == "l" else ORANGE
        txt = INK if side == "l" else WHITE
        if kind == "card": fill = NAVY
        d.rounded_rectangle([x0, yy, x0 + bw, yy + h], radius=36, fill=mix((236, 238, 240), fill, a))
        if kind == "msg":
            ty = yy + 30
            if name:
                d.text((x0 + 30, ty + 6), name, font=nfnt, fill=mix(fill, ORANGE if side == "l" else WHITE, a), anchor="lm"); ty += 34
            for l in lines:
                d.text((x0 + 30, ty + 22), l, font=fnt, fill=mix(fill, txt, a), anchor="lm"); ty += 52
        elif kind == "typing":
            for k in range(3):
                bob = math.sin(t * 9 - k * 0.8) * 8
                cx = x0 + 50 + k * 36
                d.ellipse([cx - 11, yy + 45 + bob - 11, cx + 11, yy + 45 + bob + 11], fill=WHITE)
        else:
            lockup(d, x0 + bw / 2, yy + 100, 96, WHITE, a, NAVY)
            d.text((x0 + 40, yy + 205), "350+ live events across the GCC", font=F(700, 34), fill=mix(NAVY, WHITE, a), anchor="lm")
            d.text((x0 + 40, yy + 252), "Concerts · Comedy · Family · Sports", font=F(400, 28), fill=mix(NAVY, (160, 190, 205), a), anchor="lm")
        y += h + 22
    if t > 8.6:
        k = eio((t - 8.6) / 0.6); d.rectangle([0, 0, W, H * k], fill=WHITE)
    return img

# ================= R2 — next weekend picks =================
R2_D = 12.8
PICKS = [("SPORTS", "Formula 1 Abu Dhabi Grand Prix", "Yas Marina Circuit", "3–6 DEC", ORANGE, NAVY),
         ("CONCERT", "Rashed Al-Majed Live", "Coca-Cola Arena, Dubai", "4 DEC", WHITE, NAVY),
         ("THEATRE", "Bolshoi Ballet: The Nutcracker", "Dubai Opera", "4–6 DEC", BLUE, WHITE),
         ("FAMILY", "Cinderella: A Holiday Pantomime", "Dubai", "FROM 4 DEC", ORANGE, NAVY)]
def r2(t):
    img, d = new(NAVY)
    if t >= 8.8:
        end_card(d, t - 8.8, NAVY, WHITE, "Get tickets for next weekend")
        return img
    if t < 1.8:
        a = eo(t / 0.4); a2 = eo((t - 0.3) / 0.4)
        d.text((80, 820 + 40 * (1 - a)), "Next weekend", font=F(800, 130), fill=mix(NAVY, WHITE, a), anchor="ls")
        d.text((80, 960 + 40 * (1 - a2)), "in the UAE", font=F(800, 130), fill=mix(NAVY, ORANGE, a2), anchor="ls")
        a3 = eo((t - 0.7) / 0.4)
        d.rounded_rectangle([80, 1030, 80 + 360 * a3, 1110], radius=40, fill=WHITE)
        if a3 > 0.6: d.text((120, 1070), "4–6 DECEMBER", font=F(800, 36), fill=NAVY, anchor="lm")
        if t > 1.4:
            k = eio((t - 1.4) / 0.4); d.rectangle([W * (1 - k), 0, W, H], fill=PICKS[0][4])
        return img
    seg = 1.75; i = min(3, int((t - 1.8) // seg)); lt = t - 1.8 - i * seg
    cat, title, venue, date, bg, fg = PICKS[i]
    d.rectangle([0, 0, W, H], fill=bg)
    a = eo(lt / 0.35)
    d.text((80, 400), f"0{i+1}", font=F(800, 300), fill=mix(bg, mix(bg, fg, 0.18), 1), anchor="ls")
    d.text((80 + 60 * (1 - a), 560), cat, font=F(800, 40), fill=mix(bg, ORANGE if bg != ORANGE else NAVY, a), anchor="ls")
    lines = wrap(title, F(800, 104), 920)
    y = 700
    for j, l in enumerate(lines):
        aj = eo((lt - 0.08 * j) / 0.35)
        d.text((80 + 80 * (1 - aj), y), l, font=F(800, 104), fill=mix(bg, fg, aj), anchor="ls"); y += 118
    a4 = eo((lt - 0.35) / 0.4)
    d.text((80, y + 40), venue, font=F(400, 46), fill=mix(bg, fg, a4 * 0.85), anchor="ls")
    d.rectangle([80, y + 90, 80 + 920 * a4, y + 93], fill=mix(bg, fg, 0.3))
    d.text((80, y + 170), date, font=F(800, 70), fill=mix(bg, fg, a4), anchor="ls")
    # progress dots
    for k in range(4):
        d.rounded_rectangle([80 + k * 70, 1700, 80 + k * 70 + (50 if k == i else 20), 1716], radius=8, fill=fg if k == i else mix(bg, fg, 0.35))
    if lt > seg - 0.3:
        k = eio((lt - (seg - 0.3)) / 0.3)
        nb = PICKS[i + 1][4] if i < 3 else NAVY
        d.rectangle([W * (1 - k), 0, W, H], fill=nb)
    return img

# ================= R3 — ticket tear =================
R3_D = 11.4
def ticket_img(a):
    tw, th = 860, 1240
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, tw, th], radius=40, fill=WHITE + (255,))
    for cx in (0, tw):  # side notches at perforation
        d.ellipse([cx - 40, 900 - 40, cx + 40, 900 + 40], fill=(0, 0, 0, 0))
    for x in range(60, tw - 50, 34): d.rectangle([x, 898, x + 16, 902], fill=(200, 200, 200, 255))
    mark(d, 60, 70, 90, NAVY)
    d.text((tw - 60, 115), "ADMIT ONE", font=F(800, 34), fill=ORANGE, anchor="rm")
    d.text((60, 300), "YOUR NEXT", font=F(800, 96), fill=NAVY, anchor="ls")
    d.text((60, 410), "NIGHT OUT", font=F(800, 96), fill=NAVY, anchor="ls")
    rows = [("EVENT", "Your pick"), ("DATE", "This weekend"), ("SEAT", "Front row energy"), ("WHERE", "Anywhere in the GCC")]
    for j, (k, v) in enumerate(rows):
        y = 510 + j * 90
        d.text((60, y), k, font=F(700, 26), fill=GREY, anchor="lm")
        d.text((250, y), v, font=F(700, 42), fill=INK, anchor="lm")
    # barcode stub
    rng = np.random.default_rng(3); x = 60
    while x < tw - 60:
        w = int(rng.integers(3, 12)); d.rectangle([x, 970, x + w, 1140], fill=INK + (255,)); x += w + int(rng.integers(4, 12))
    d.text((tw / 2, 1190), "MAJLIS LIVE  ·  ML-2026-1206", font=F(400, 24), fill=GREY, anchor="mm")
    return im
_TK = None
def r3(t):
    global _TK
    if _TK is None: _TK = ticket_img(1)
    img, d = new(ORANGE)
    if t >= 7.6:
        end_card(d, t - 7.6, NAVY, WHITE, "Your seat is waiting")
        return img
    # headline above
    a = eo(t / 0.4)
    d.text((W / 2, 200 + 30 * (1 - a)), "Got plans?", font=F(800, 90), fill=mix(ORANGE, NAVY, a), anchor="mm")
    k = back((t - 0.3) / 0.7, 1.2)
    tx, ty = (W - 860) // 2, int(330 + (H - 330) * (1 - k))
    top = _TK.crop((0, 0, 860, 900)); stub = _TK.crop((0, 900, 860, 1240))
    shake = math.sin(t * 60) * 6 if 2.8 < t < 3.4 else 0
    img.paste(top, (int(tx + shake), ty), top)
    if t < 3.4:
        img.paste(stub, (int(tx + shake), ty + 900), stub)
    else:
        lt = t - 3.4
        ang = -25 * eo(lt / 0.8) - 40 * lt
        r = stub.rotate(ang, resample=Image.BICUBIC, expand=True)
        sx = tx - (r.width - 860) / 2 + 220 * lt
        sy = ty + 900 - (r.height - 340) / 2 + 60 * lt + 900 * lt * lt
        img.paste(r, (int(sx), int(sy)), r)
    if 2.8 < t < 3.4:
        d.text((W / 2, 1620), "*rrrip*", font=F(700, 44), fill=NAVY, anchor="mm")
    if t > 4.2:
        a = eo((t - 4.2) / 0.4)
        d.rectangle([0, 1380, W, H], fill=ORANGE)
        d.text((W / 2, 1500 + 30 * (1 - a)), "Don't just scroll.", font=F(800, 84), fill=mix(ORANGE, NAVY, a), anchor="mm")
        a2 = eo((t - 4.8) / 0.4)
        d.text((W / 2, 1610 + 30 * (1 - a2)), "Go.", font=F(800, 120), fill=mix(ORANGE, WHITE, a2), anchor="mm")
    if t > 7.0:
        k = eio((t - 7.0) / 0.6); d.ellipse([W / 2 - 1400 * k, H / 2 - 1400 * k, W / 2 + 1400 * k, H / 2 + 1400 * k], fill=NAVY)
    return img

# ================= R4 — calendar week =================
R4_D = 12.2
DAYS = [("MON", "Work", 0), ("TUE", "Work", 0), ("WED", "Gym (maybe)", 0), ("THU", "Work", 0),
        ("FRI", "Comedy night", 1), ("SAT", "Live concert", 1), ("SUN", "Desert camp", 1)]
def r4(t):
    img, d = new(WHITE)
    if t >= 8.4:
        end_card(d, t - 8.4, WHITE, NAVY, "Plan the fun part of your week")
        return img
    a = eo(t / 0.4)
    d.text((80, 230), "Your week,", font=F(800, 96), fill=mix(WHITE, NAVY, a), anchor="ls")
    d.text((80, 340), "rated.", font=F(800, 96), fill=mix(WHITE, ORANGE, a), anchor="ls")
    for i, (day, what, good) in enumerate(DAYS):
        st = 0.5 + i * (0.35 if not good else 0.6) + (0.9 if good else 0) + (i - 4) * 0.25 * good
        if t < st: continue
        k = eo((t - st) / 0.35)
        y = 440 + i * 165
        bg = mix(WHITE, (232, 234, 236) if not good else ORANGE, k)
        if good and i == 5: bg = mix(WHITE, NAVY, k)
        d.rounded_rectangle([80 - 40 * (1 - k), y, W - 80, y + 140], radius=28, fill=bg)
        fg = GREY if not good else WHITE
        d.text((130, y + 70), day, font=F(800, 40), fill=mix(bg, (120, 128, 134) if not good else WHITE, k), anchor="lm")
        d.text((290, y + 70), what, font=F(700 if good else 400, 52), fill=mix(bg, (110, 118, 124) if not good else WHITE, k), anchor="lm")
        if good:
            sp = back((t - st - 0.2) / 0.4)
            if sp > 0:
                cx, cy = W - 160, y + 70
                d.ellipse([cx - 32 * sp, cy - 32 * sp, cx + 32 * sp, cy + 32 * sp], fill=WHITE)
                d.line([(cx - 14, cy), (cx - 3, cy + 12), (cx + 16, cy - 12)], fill=ORANGE if i != 5 else NAVY, width=8)
    if t > 5.3:
        a = eo((t - 5.3) / 0.4)
        d.text((W / 2, 1680 + 20 * (1 - a)), "Make the weekend count.", font=F(800, 64), fill=mix(WHITE, NAVY, a), anchor="mm")
    if t > 7.8:
        k = eio((t - 7.8) / 0.6); d.rectangle([0, H * (1 - k), W, H], fill=WHITE)
    return img

# ================= R5 — spotlight sweep =================
R5_D = 11.6
SPOT_WORDS = [("LIVE", "MUSIC"), ("LIVE", "COMEDY"), ("LIVE", "SPORT"), ("LIVE", "EVERYTHING")]
_yy, _xx = np.mgrid[0:H, 0:W]
def r5(t):
    if t >= 7.4:
        img, d = new(INK); end_card(d, t - 7.4, INK, WHITE, "Step into the spotlight"); return img
    seg = 1.6; i = min(3, int(t // seg)); lt = t - i * seg
    dark = Image.new("RGB", (W, H), INK); lit = Image.new("RGB", (W, H), (40, 34, 30))
    dd = ImageDraw.Draw(dark); ld = ImageDraw.Draw(lit)
    w1, w2 = SPOT_WORDS[i]
    size = 170 if len(w2) < 8 else 140
    for dr, c1, c2 in ((dd, (30, 36, 42), (30, 36, 42)), (ld, WHITE, ORANGE)):
        dr.text((W / 2, 860), w1, font=F(800, 170), fill=c1, anchor="mm")
        dr.text((W / 2, 1040), w2, font=F(800, size), fill=c2, anchor="mm")
    # spotlight position sweeps across the word
    if i < 3:
        sx = W * (0.15 + 0.7 * eio(lt / seg)) if i % 2 == 0 else W * (0.85 - 0.7 * eio(lt / seg))
        sy = 950 + math.sin(lt * 3) * 40; rad = 330
    else:
        sx = W / 2; sy = 950; rad = 330 + 700 * eio((lt - 0.4) / 1.2)
    m = np.clip(1.4 - np.sqrt(((_xx - sx) / rad) ** 2 + ((_yy - sy) / (rad * 0.85)) ** 2) * 1.4, 0, 1) ** 1.3
    mask = Image.fromarray((m * 255).astype(np.uint8))
    img = Image.composite(lit, dark, mask)
    d = ImageDraw.Draw(img)
    # beam from the top
    beam = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(beam)
    bd.polygon([(W / 2 - 30, -10), (W / 2 + 30, -10), (sx + rad * 0.8, sy), (sx - rad * 0.8, sy)], fill=38)
    beam = beam.filter(ImageFilter.GaussianBlur(30))
    img = Image.composite(Image.new("RGB", (W, H), (255, 214, 190)), img, beam)
    d = ImageDraw.Draw(img)
    if t > 6.9:
        k = eio((t - 6.9) / 0.5); d.rectangle([0, 0, W, H], fill=mix((0, 0, 0), INK, 1)) if k >= 1 else None
        ov = Image.new("RGB", (W, H), INK); img = Image.blend(img, ov, k)
    return img

# ================= R6 — cities across the Gulf =================
R6_D = 12.0
CITIES = [("Dubai", "UAE"), ("Abu Dhabi", "UAE"), ("Sharjah", "UAE"), ("Ras Al Khaimah", "UAE"),
          ("Doha", "QATAR"), ("Muscat", "OMAN"), ("Riyadh", "SAUDI ARABIA"), ("Jeddah", "SAUDI ARABIA")]
def pin(d, cx, cy, s, col):
    d.ellipse([cx - 40 * s, cy - 100 * s, cx + 40 * s, cy - 20 * s], fill=col)
    d.polygon([(cx - 34 * s, cy - 48 * s), (cx + 34 * s, cy - 48 * s), (cx, cy)], fill=col)
    d.ellipse([cx - 15 * s, cy - 75 * s, cx + 15 * s, cy - 45 * s], fill=BLUE)
def r6(t):
    img, d = new(BLUE)
    if t >= 8.2:
        end_card(d, t - 8.2, BLUE, WHITE, "One majlis for the whole Gulf")
        return img
    if t < 1.2:
        a = eo(t / 0.4)
        d.text((W / 2, 900 + 30 * (1 - a)), "Where are you", font=F(800, 100), fill=mix(BLUE, WHITE, a), anchor="mm")
        a2 = eo((t - 0.3) / 0.4)
        d.text((W / 2, 1020 + 30 * (1 - a2)), "this weekend?", font=F(800, 100), fill=mix(BLUE, ORANGE, a2), anchor="mm")
        return img
    lt = t - 1.2
    seg = 0.62
    i = min(len(CITIES) - 1, int(lt // seg)); ct = lt - i * seg
    # faint list of passed cities stacking at top
    for j in range(i):
        d.text((W / 2, 260 + j * 58), CITIES[j][0].upper(), font=F(700, 34), fill=mix(BLUE, WHITE, 0.35), anchor="mm")
    name, country = CITIES[i]
    k = back(ct / 0.25)
    fs = 150 if len(name) < 9 else 112
    d.text((W / 2, 1060), name, font=F(800, int(fs * (0.85 + 0.15 * k))), fill=WHITE, anchor="mm")
    d.text((W / 2, 1170), country, font=F(700, 40), fill=ORANGE, anchor="mm")
    pk = eo(ct / 0.2)
    pin(d, W / 2, 920 - 120 * (1 - pk), 1.1, ORANGE)
    if i == len(CITIES) - 1 and ct > 0.3:
        a = eo((ct - 0.3) / 0.4)
        d.text((W / 2, 1500), "350+ live events. 4 countries.", font=F(700, 50), fill=mix(BLUE, WHITE, a), anchor="mm")
    return img

# ================= R7 — this or that =================
R7_D = 12.2
PAIRS = [("Concert", "Comedy", 0), ("Desert camp", "Beach club", 1), ("Opera", "Grand Prix", 1), ("Brunch", "Night market", 0)]
def r7(t):
    img, d = new(NAVY)
    if t >= 8.4:
        end_card(d, t - 8.4, ORANGE, NAVY, "Why choose? Book both.", cta_bg=NAVY, cta_fg=WHITE)
        return img
    seg = 1.85; i = min(3, int(t // seg)); lt = t - i * seg
    top, bot, pick = PAIRS[i]
    sp = eio(lt / 0.3)
    mid = H / 2
    d.rectangle([0, 0, W, mid], fill=NAVY); d.rectangle([0, mid, W, H], fill=ORANGE)
    a = eo(lt / 0.3)
    d.text((W / 2, mid / 2 + 40 + 60 * (1 - a)), top, font=F(800, 120 if len(top) < 9 else 100), fill=mix(NAVY, WHITE, a), anchor="mm")
    d.text((W / 2, mid + mid / 2 - 40 - 60 * (1 - a)), bot, font=F(800, 120 if len(bot) < 9 else 100), fill=mix(ORANGE, NAVY, a), anchor="mm")
    # VS badge
    vs = back((lt - 0.15) / 0.3)
    d.ellipse([W / 2 - 80 * vs, mid - 80 * vs, W / 2 + 80 * vs, mid + 80 * vs], fill=WHITE)
    if vs > 0.5: d.text((W / 2, mid), "OR", font=F(800, int(52 * vs)), fill=NAVY, anchor="mm")
    # tap on pick
    if lt > 0.85:
        tk = (lt - 0.85) / 0.5
        cy = mid / 2 + 40 if pick == 0 else mid + mid / 2 - 40
        cx = W - 130
        r = 30 + 70 * eo(tk)
        col = mix(WHITE, NAVY if pick == 0 else WHITE, 0)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE if pick == 0 else NAVY, width=max(2, int(10 * (1 - cl(tk)))))
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=WHITE if pick == 0 else NAVY)
        if lt > 1.05:
            bx = W / 2; by = cy + (110 if pick == 0 else -110)
            d.text((bx, by), "✓ PICKED" if False else "PICKED", font=F(800, 34), fill=ORANGE if pick == 0 else WHITE, anchor="mm")
    d.text((W / 2, 120), "THIS OR THAT", font=F(800, 38), fill=mix(NAVY, WHITE, 0.7), anchor="mm")
    d.text((W / 2, 170), "weekend edition", font=F(400, 30), fill=mix(NAVY, WHITE, 0.5), anchor="mm")
    if t > 7.8:
        k = eio((t - 7.8) / 0.6); d.rectangle([0, mid - mid * k, W, mid + mid * k], fill=ORANGE)
    return img

# ================= R8 — search =================
R8_D = 12.6
def r8(t):
    img, d = new(CREAM)
    if t >= 8.8:
        end_card(d, t - 8.8, CREAM, NAVY, "Stop searching. Start going.")
        return img
    q1 = "things to do in dubai this weekend"
    q2 = "majlis live"
    # search bar
    bx0, by0, bx1, by1 = 70, 300, W - 70, 420
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=60, fill=WHITE, outline=(220, 214, 204), width=3)
    d.ellipse([bx0 + 40, by0 + 38, bx0 + 80, by0 + 78], outline=GREY, width=6)
    d.line([(bx0 + 76, by0 + 74), (bx0 + 92, by0 + 90)], fill=GREY, width=7)
    if t < 4.6:
        n = int(cl(t / 1.8) * len(q1)); q = q1[:n]
    elif t < 5.2:
        n = int((1 - cl((t - 4.6) / 0.5)) * len(q1)); q = q1[:n]
    else:
        n = int(cl((t - 5.3) / 0.6) * len(q2)); q = q2[:n]
    qf = F(400, 40) if t < 5.2 else F(700, 44)
    d.text((bx0 + 120, (by0 + by1) / 2), q, font=qf, fill=INK, anchor="lm")
    if int(t * 2.5) % 2 == 0:
        cx = bx0 + 122 + qf.getlength(q); d.rectangle([cx, by0 + 35, cx + 4, by1 - 35], fill=ORANGE)
    if 1.9 < t < 5.2:
        res = [("Top 10 things to do in Dubai (2019)", "outdated"), ("Is this event still on? — forum", "no replies"),
               ("Events near you — page not found", "404"), ("37 tabs open", "help")]
        for j, (r, tag) in enumerate(res):
            st = 2.0 + j * 0.4
            if t < st: continue
            a = eo((t - st) / 0.3)
            y = 500 + j * 190
            d.rounded_rectangle([70, y + 20 * (1 - a), W - 70, y + 160 + 20 * (1 - a)], radius=24, fill=mix(CREAM, (233, 228, 218), a))
            d.text((110, y + 60), r, font=F(700, 36), fill=mix(CREAM, (120, 120, 120), a), anchor="lm")
            d.text((110, y + 115), tag, font=F(400, 30), fill=mix(CREAM, (180, 90, 70), a), anchor="lm")
            if t > 3.8:
                sk = eo((t - 3.8 - j * 0.08) / 0.3)
                d.line([(100, y + 85), (100 + (W - 270) * sk, y + 85)], fill=ORANGE, width=8)
        if t > 4.3:
            a = eo((t - 4.3) / 0.3)
            d.text((W / 2, 1400), "Ugh.", font=F(800, 110), fill=mix(CREAM, NAVY, a), anchor="mm")
    if t > 6.0:
        cats = [("Concerts", NAVY), ("Comedy", ORANGE), ("Family", BLUE), ("Sports", NAVY), ("Theatre", ORANGE), ("Festivals", BLUE)]
        lockup(d, W / 2, 560, 110, NAVY, eo((t - 6.0) / 0.4), CREAM)
        for j, (c, col) in enumerate(cats):
            st = 6.3 + j * 0.15
            if t < st: continue
            k = back((t - st) / 0.35)
            cx = 290 + (j % 2) * 500; cy = 790 + (j // 2) * 240
            w, h = 440 * k, 200 * k
            d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=30, fill=col)
            if k > 0.7: d.text((cx, cy), c, font=F(800, 54), fill=WHITE, anchor="mm")
        if t > 7.3:
            a = eo((t - 7.3) / 0.4)
            d.text((W / 2, 1600), "Everything on, in one place.", font=F(700, 52), fill=mix(CREAM, NAVY, a), anchor="mm")
    if t > 8.3:
        k = eio((t - 8.3) / 0.5); img = Image.blend(img, Image.new("RGB", (W, H), CREAM), k)
    return img

# ================= R9 — National Day =================
R9_D = 13.2
FG, FR, FK = (0, 115, 47), (226, 32, 40), (20, 20, 20)
ND = [("UAE National Day at Global Village", "Global Village, Dubai", "1–3 DEC"),
      ("National Day Drone Show", "Global Village, Dubai", "2–3 DEC"),
      ("Operetta Show: UAE Glory and Pride", "Global Village, Dubai", "1–3 DEC"),
      ("UAE National Day in Ras Al Khaimah", "Across RAK · Free", "2 DEC")]
def burst(d, cx, cy, t, col, n=22):
    if t <= 0 or t > 1.2: return
    r = 260 * eo(t / 0.9); a = 1 - cl((t - 0.5) / 0.7)
    for k in range(n):
        ang = 2 * math.pi * k / n
        x, y = cx + r * math.cos(ang), cy + r * math.sin(ang) + 60 * t * t
        s = 9 * a + 1
        d.ellipse([x - s, y - s, x + s, y + s], fill=mix(NAVY, col, a))
def r9(t):
    img, d = new(NAVY)
    if t >= 9.4:
        end_card(d, t - 9.4, NAVY, WHITE, "Celebrate 2 December with us")
        return img
    # flag stripe on the left
    sh = eo(t / 0.6)
    d.rectangle([0, 0, 40, H * sh], fill=FR)
    for j, c in enumerate((FG, WHITE, FK)):
        d.rectangle([40, j * H / 3, 70, j * H / 3 + H / 3 * sh], fill=c)
    if t < 4.0:
        for (st, cx, cy, col) in ((0.6, 300, 500, ORANGE), (1.1, 820, 420, (120, 200, 150)), (1.7, 560, 300, WHITE), (2.4, 250, 760, (240, 90, 90)), (2.9, 860, 700, ORANGE)):
            burst(d, cx, cy, t - st, col)
        n = int(1 + 54 * eo(t / 1.8))
        k = back((t - 1.8) / 0.4) if t > 1.8 else 1
        d.text((W / 2, 1010), str(n), font=F(800, int(380 * (0.9 + 0.1 * k))), fill=WHITE, anchor="mm")
        a = eo((t - 1.9) / 0.4)
        d.text((W / 2, 1260), "EID AL ETIHAD", font=F(800, 72), fill=mix(NAVY, ORANGE, a), anchor="mm")
        d.text((W / 2, 1340), "UAE National Day · 2 December", font=F(400, 42), fill=mix(NAVY, WHITE, a * 0.85), anchor="mm")
        if t > 3.6:
            k = eio((t - 3.6) / 0.4); d.rectangle([70, H * (1 - k), W, H], fill=NAVY)
        return img
    lt = t - 4.0
    a = eo(lt / 0.4)
    d.text((130, 300), "Where to celebrate", font=F(800, 78), fill=mix(NAVY, WHITE, a), anchor="ls")
    d.text((130, 390), "this National Day", font=F(800, 78), fill=mix(NAVY, ORANGE, a), anchor="ls")
    for j, (title, venue, date) in enumerate(ND):
        st = 0.5 + j * 0.7
        if lt < st: continue
        k = eo((lt - st) / 0.4)
        y = 470 + j * 300
        d.rounded_rectangle([130 + 80 * (1 - k), y, W - 60, y + 275], radius=30, fill=mix(NAVY, (18, 58, 78), k))
        d.text((175 + 80 * (1 - k), y + 60), date, font=F(800, 34), fill=mix(NAVY, ORANGE, k), anchor="lm")
        lines = wrap(title, F(800, 48), 760)
        yy = y + 115
        for l in lines[:2]:
            d.text((175 + 80 * (1 - k), yy), l, font=F(800, 48), fill=mix(NAVY, WHITE, k), anchor="lm"); yy += 56
        d.text((175 + 80 * (1 - k), yy + 4), venue, font=F(400, 32), fill=mix(NAVY, (160, 190, 205), k), anchor="lm")
    if t > 8.9:
        k = eio((t - 8.9) / 0.5); img = Image.blend(img, Image.new("RGB", (W, H), NAVY), k)
    return img

# ================= R10 — numbers =================
R10_D = 11.4
def r10(t):
    img, d = new(INK)
    if t >= 7.6:
        end_card(d, t - 7.6, INK, WHITE, "Every big night, one place")
        return img
    stats = [(0.0, 350, "+", "live events listed", ORANGE),
             (2.4, 4, "", "Gulf countries", WHITE),
             (4.8, 1, "", "place to book them all", ORANGE)]
    i = 0 if t < 2.4 else (1 if t < 4.8 else 2)
    st, val, suf, label, col = stats[i]
    lt = t - st
    n = int(round(val * eo(lt / 1.0)))
    k = back(lt / 0.35)
    txt = f"{n}{suf if lt > 0.9 else ''}"
    d.text((W / 2, 900), txt, font=F(800, int(400 * (0.85 + 0.15 * k))), fill=col, anchor="mm")
    a = eo((lt - 0.3) / 0.4)
    d.text((W / 2, 1180 + 30 * (1 - a)), label, font=F(700, 64), fill=mix(INK, WHITE, a), anchor="mm")
    if i == 1 and lt > 0.6:
        a2 = eo((lt - 0.6) / 0.4)
        d.text((W / 2, 1290), "UAE  ·  Saudi Arabia  ·  Qatar  ·  Oman", font=F(400, 40), fill=mix(INK, GREY, a2), anchor="mm")
    # bar ticks
    for j in range(3):
        d.rounded_rectangle([W / 2 - 110 + j * 80, 1640, W / 2 - 110 + j * 80 + 60, 1652], radius=6, fill=ORANGE if j == i else (60, 66, 72))
    if lt > 2.1 and i < 2:
        k2 = eio((lt - 2.1) / 0.3); d.rectangle([0, 0, W * k2, H], fill=INK)
    return img

REELS = {1: (r1, R1_D, "jersey"), 2: (r2, R2_D, "afrohouse"), 3: (r3, R3_D, "ukg"), 4: (r4, R4_D, "techhouse"),
         5: (r5, R5_D, "phonk"), 6: (r6, R6_D, "arabicpop"), 7: (r7, R7_D, "dembow"), 8: (r8, R8_D, "lofi"),
         9: (r9, R9_D, "khaleeji"), 10: (r10, R10_D, "amapiano")}

if __name__ == "__main__":
    n = int(sys.argv[1]); fn, dur, genre = REELS[n]
    if sys.argv[2] == "stills":
        for tt in [float(x) for x in sys.argv[3].split(",")]:
            fn(tt).save(f"stills/r{n}_{tt:.1f}.jpg", quality=85)
        sys.exit()
    out = sys.argv[2]; tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-an", tmp],
                         stdin=subprocess.PIPE)
    for f in range(int(round(dur * FPS))):
        p.stdin.write(fn(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)
    else: sys.exit(1)
