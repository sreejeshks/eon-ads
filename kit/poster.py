"""Majlis Live event poster (1080x1350, Instagram 4:5).
Template: logo top-right, category chip top-left, photo background, date block, title, venue, price, CTA, footer with email.
Usage: python3 poster.py events.json outdir   (events.json = list of dicts: title, cat, date_day, date_mon, date_line, venue, city, price, bg)"""
import sys, json, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.environ.get("ML_FONTS", os.path.join(HERE, "fonts"))
W, H = 1080, 1350
WHITE = (249, 249, 249); BLUE = (0, 78, 114); NAVY = (9, 38, 52); ORANGE = (255, 110, 66)
EMAIL = "booknow@majlislive.online"
DOMAIN = "majlislive.online"
_fc = {}
def F(w, s):
    k = (w, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(f"{FD}/Manrope-{w}.ttf", s)
    return _fc[k]
M_POLY = [(6, 94), (6, 6), (28, 6), (50, 42), (72, 6), (94, 6), (94, 94), (74, 94), (74, 44), (58, 70), (42, 70), (26, 44), (26, 94)]
SPARK = [(50, 74), (64, 94), (36, 94)]
def mark(d, x, y, size, fg):
    s = size / 100
    d.polygon([(x + a * s, y + b * s) for a, b in M_POLY], fill=fg)
    d.polygon([(x + a * s, y + b * s) for a, b in SPARK], fill=ORANGE)
def spaced(d, x, y, text, font, fill, track):
    for c in text:
        d.text((x, y), c, font=font, fill=fill, anchor="lm"); x += font.getlength(c) + track
def text_w(text, font, track): return sum(font.getlength(c) for c in text) + track * (len(text) - 1)
def logo_lockup_right(d, right, cy, h, fg):
    b = F(800, int(h * 0.42)); l = F(300, int(h * 0.26))
    ww = max(text_w("MAJLIS", b, b.size * 0.05), text_w("LIVE", l, l.size * 0.55))
    gap = h * 0.3
    x0 = right - (h + gap * 2 + 2 + ww)
    mark(d, x0, cy - h / 2, h, fg)
    dx = x0 + h + gap
    d.rectangle([dx, cy - h * 0.4, dx + 2, cy + h * 0.4], fill=(fg[0], fg[1], fg[2]))
    tx = dx + 2 + gap
    spaced(d, tx, cy - h * 0.17, "MAJLIS", b, fg, b.size * 0.05)
    spaced(d, tx, cy + h * 0.25, "LIVE", l, fg, l.size * 0.55)
def wrap(text, font, maxw):
    words = text.split(); lines = []; cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def pin(d, x, y, s, col):
    d.ellipse([x - 11 * s, y - 26 * s, x + 11 * s, y - 4 * s], fill=col)
    d.polygon([(x - 9 * s, y - 12 * s), (x + 9 * s, y - 12 * s), (x, y + 4 * s)], fill=col)
    d.ellipse([x - 4 * s, y - 19 * s, x + 4 * s, y - 11 * s], fill=NAVY)
def envelope(d, x, y, w, h, col):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, outline=col, width=3)
    d.line([(x + 2, y + 3), (x + w / 2, y + h * 0.6), (x + w - 2, y + 3)], fill=col, width=3)

def poster(ev, bg_path):
    bg = Image.open(bg_path).convert("RGB").resize((W, H))
    bg = ImageEnhance.Contrast(bg).enhance(1.08)
    img = bg.copy()
    # brand grade: navy wash + strong bottom gradient for legibility
    wash = Image.new("RGB", (W, H), NAVY)
    img = Image.blend(img, wash, 0.28)
    grad = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = max(0.0, (y - H * 0.28) / (H * 0.62)); gd.line([(0, y), (W, y)], fill=int(255 * min(1, t) ** 1.15 * 0.96))
    img = Image.composite(Image.new("RGB", (W, H), NAVY), img, grad)
    top = Image.new("L", (W, H), 0); td = ImageDraw.Draw(top)
    for y in range(260): td.line([(0, y), (W, y)], fill=int(150 * (1 - y / 260) ** 1.5))
    img = Image.composite(Image.new("RGB", (W, H), NAVY), img, top)
    d = ImageDraw.Draw(img)
    # top-left category chip, top-right logo
    cat = ev["cat"].upper()
    cf = F(800, 26); cw = cf.getlength(cat) + 44
    d.rounded_rectangle([56, 64, 56 + cw, 112], radius=24, fill=ORANGE)
    d.text((56 + cw / 2, 88), cat, font=cf, fill=WHITE, anchor="mm")
    logo_lockup_right(d, W - 56, 90, 78, WHITE)
    # ---- layout bottom-up so nothing ever hits the footer ----
    fy = H - 92
    tf_size = 84
    while True:
        tf = F(800, tf_size); lines = wrap(ev["title"], tf, W - 112)
        if len(lines) <= 2 or tf_size <= 60: break
        tf_size -= 6
    lines = lines[:3]
    vtxt = ev["venue"] + (", " + ev["city"] if ev.get("city") and ev["city"] not in ev["venue"] else "")
    vf = F(400, 34); vl = wrap(vtxt, vf, W - 170)[:2]
    cta_y = fy - 48 - 64
    ven_y = cta_y - 34 - 42 * (len(vl) - 1) - 20
    lh = int(tf_size * 1.08)
    title_base_last = ven_y - 50
    title_base_first = title_base_last - lh * (len(lines) - 1)
    y0 = title_base_first - tf_size - 40 - 180
    # date block
    d.rounded_rectangle([56, y0, 236, y0 + 180], radius=22, fill=ORANGE)
    d.text((146, y0 + 78), ev["date_day"], font=F(800, 92 if len(ev["date_day"]) <= 2 else 64), fill=WHITE, anchor="mm")
    d.text((146, y0 + 150), ev["date_mon"].upper(), font=F(800, 32), fill=WHITE, anchor="mm")
    d.text((270, y0 + 52), "UPCOMING EVENT", font=F(700, 26), fill=(255, 190, 168), anchor="lm")
    d.text((270, y0 + 100), ev["date_line"], font=F(700, 36), fill=WHITE, anchor="lm")
    if ev.get("time"):
        d.text((270, y0 + 146), ev["time"], font=F(400, 32), fill=(200, 215, 222), anchor="lm")
    y = title_base_first
    for ln in lines:
        d.text((56, y), ln, font=tf, fill=WHITE, anchor="ls"); y += lh
    pin(d, 70, ven_y + 12, 1.15, ORANGE)
    for k, ln in enumerate(vl):
        d.text((100, ven_y + k * 42), ln, font=vf, fill=(215, 228, 234), anchor="lm")
    y = cta_y
    cx = 56
    if ev.get("price"):
        pf = F(800, 32); pw = pf.getlength(ev["price"]) + 48
        d.rounded_rectangle([cx, y, cx + pw, y + 64], radius=32, outline=WHITE, width=3)
        d.text((cx + pw / 2, y + 32), ev["price"], font=pf, fill=WHITE, anchor="mm"); cx += pw + 18
    cta = "Book tickets · link in bio"
    cf2 = F(800, 32); cw2 = cf2.getlength(cta) + 56
    d.rounded_rectangle([cx, y, cx + cw2, y + 64], radius=32, fill=ORANGE)
    d.text((cx + cw2 / 2, y + 32), cta, font=cf2, fill=WHITE, anchor="mm")
    # footer
    d.rectangle([0, fy, W, H], fill=NAVY)
    d.rectangle([0, fy, W, fy + 4], fill=ORANGE)
    envelope(d, 56, fy + 32, 40, 28, ORANGE)
    d.text((112, fy + 47), EMAIL, font=F(700, 30), fill=WHITE, anchor="lm")
    # globe icon + domain on the right
    gf = F(800, 30); gw = gf.getlength(DOMAIN)
    gx = W - 56 - gw - 44; gy = fy + 47
    d.ellipse([gx, gy - 15, gx + 30, gy + 15], outline=ORANGE, width=3)
    d.ellipse([gx + 9, gy - 15, gx + 21, gy + 15], outline=ORANGE, width=2)
    d.line([(gx + 1, gy), (gx + 29, gy)], fill=ORANGE, width=2)
    d.text((W - 56, gy), DOMAIN, font=gf, fill=WHITE, anchor="rm")
    return img

if __name__ == "__main__":
    evs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for i, ev in enumerate(evs, 1):
        p = os.path.join(out, f"poster_{i:02d}_{ev['slug']}.jpg")
        poster(ev, ev["bg"]).save(p, quality=92); print(p)
