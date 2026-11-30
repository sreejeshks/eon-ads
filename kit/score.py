"""Scores each reel to its own timeline: tempo locked so the logo lands on a downbeat, plus SFX on every on-screen event.
Usage: score.py <reel> <out.wav>"""
import sys, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
import music2 as M
SR = M.SR
rng = np.random.default_rng(11)
T = M.T

# ---------------- SFX ----------------
def env_ad(n, a, d): t = T(n); return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def pop(f0=620, f1=980, dur=0.09):
    n = int(dur * SR); t = T(n); f = f0 + (f1 - f0) * np.minimum(1, t / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.002, 0.03) * 0.8
def recv(): return pop(420, 700, 0.1)
def send(): return np.concatenate([pop(700, 1100, 0.07), np.zeros(200)]) + 0
def click(g=1.0):
    n = int(0.018 * SR); return M.hp(rng.standard_normal(n), 2500) * env_ad(n, 0.0005, 0.004) * 0.6 * g
def key():
    n = int(0.04 * SR); t = T(n)
    x = M.hp(rng.standard_normal(n), 1800) * env_ad(n, 0.0005, 0.006) * 0.5
    x += np.sin(2 * np.pi * rng.uniform(1800, 2600) * t) * env_ad(n, 0.0005, 0.004) * 0.15
    return x
def whoosh(dur=0.55, lo=500, hi=5000):
    n = int(dur * SR); t = T(n); x = rng.standard_normal(n)
    e = np.sin(np.pi * np.minimum(1, t / dur)) ** 2
    out = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        p = i / n; fc = lo + (hi - lo) * np.sin(np.pi * p)
        out[i:i + seg] = M.lp(x[i:i + seg], fc)
    return out * e * 0.9
def riser(dur=1.0):
    n = int(dur * SR); t = T(n); x = rng.standard_normal(n); out = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        out[i:i + seg] = M.hp(x[i:i + seg], 300 + 6000 * (i / n) ** 2)
    f = 180 + 900 * (t / dur) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return (out * 0.5 + tone) * (t / dur) ** 2
def impact():
    n = int(1.6 * SR); t = T(n)
    f = 45 + 80 * np.exp(-t * 18)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6)
    nz = M.lp(rng.standard_normal(n), 3000) * np.exp(-t * 9) * 0.6
    crash = M.hp(rng.standard_normal(n), 5000) * np.exp(-t * 2.2) * 0.25
    return np.tanh((boom + nz + crash) * 1.5) * 0.9
def hit():  # smaller impact for text slams
    n = int(0.5 * SR); t = T(n); f = 60 + 120 * np.exp(-t * 30)
    return np.tanh((np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + M.hp(rng.standard_normal(n), 2000) * np.exp(-t * 30) * 0.5) * 1.4) * 0.8
def thud():
    n = int(0.3 * SR); t = T(n); return np.sin(2 * np.pi * 85 * t) * np.exp(-t * 14) * 0.9
def ding(f=1320):
    n = int(0.9 * SR); t = T(n)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t) + 0.25 * np.sin(2 * np.pi * f * 2.01 * t)) * env_ad(n, 0.002, 0.25) * 0.35
def sparkle():
    out = np.zeros(int(0.8 * SR))
    for k, f in enumerate([1568, 2093, 2637, 3136]):
        d = ding(f) * 0.5; i = int(k * 0.05 * SR); m = min(len(d), len(out) - i); out[i:i + m] += d[:m]
    return out
def tick(): return pop(1500, 1500, 0.03) * 0.6
def tap():
    n = int(0.12 * SR); t = T(n); return np.sin(2 * np.pi * 160 * t) * np.exp(-t * 35) + click(0.6)[:n] if False else np.sin(2 * np.pi * 160 * t) * np.exp(-t * 35)
def rip():
    n = int(0.45 * SR); t = T(n); x = M.hp(rng.standard_normal(n), 1400)
    am = np.clip(rng.standard_normal(n // 220 + 1), 0, None).repeat(220)[:n]
    return x * am * np.exp(-t * 3) * 0.55
def rumble(dur=0.6):
    n = int(dur * SR); t = T(n); return M.lp(rng.standard_normal(n), 140) * np.sin(np.pi * t / dur) * 1.6
def swish():
    return whoosh(0.22, 2000, 8000) * 0.7
def firework():
    n1 = int(0.35 * SR); t = T(n1); f = 900 + 1600 * t / 0.35
    wh = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.12 * (t / 0.35)
    n2 = int(1.0 * SR); t2 = T(n2)
    bang = (M.lp(rng.standard_normal(n2), 2500) * np.exp(-t2 * 12) + 0.5 * np.sin(2 * np.pi * 70 * t2) * np.exp(-t2 * 9))
    cr = np.zeros(n2); idx = rng.integers(int(0.1 * SR), n2, 160); cr[idx] = rng.uniform(-1, 1, 160)
    cr = M.hp(cr, 3000) * np.exp(-t2 * 2) * 3
    return np.concatenate([wh, bang * 0.8 + cr])

# ---------------- reel timelines (seconds), from reels2.py ----------------
def tl(n):
    ev = []
    if n == 1:
        E = 9.2
        ev += [(0.3, recv), (1.2, recv), (1.9, recv), (2.8, recv), (5.0, send), (5.8, pop), (7.0, recv), (7.7, recv), (8.6, whoosh)]
        ev += [(3.9 + k * 0.33, lambda: click(0.35)) for k in range(3)]
    elif n == 2:
        E = 8.8
        ev += [(0.0, swish), (0.3, swish), (0.7, tick), (1.4, whoosh)]
        for i in range(4):
            s = 1.8 + i * 1.75; ev += [(s, hit), (s + 0.35, tick)]
            if i < 3: ev += [(s + 1.45, whoosh)]
        ev += [(8.5, whoosh)]
    elif n == 3:
        E = 7.6
        ev += [(0.0, swish), (0.3, lambda: whoosh(0.7, 300, 3000)), (2.8, rumble), (3.4, rip), (4.2, pop), (4.8, hit), (7.0, whoosh)]
    elif n == 4:
        E = 8.4
        ev += [(0.0, swish)] + [(0.5 + i * 0.35, lambda: click(0.8)) for i in range(4)]
        for st in (3.8, 4.65, 5.5): ev += [(st, pop), (st + 0.25, lambda: ding(1760))]
        ev += [(5.3, swish), (7.8, whoosh)]
    elif n == 5:
        E = 7.4
        for s in (0.0, 1.6, 3.2, 4.8): ev += [(s, hit), (s + 0.1, lambda: whoosh(1.3, 300, 2500))]
        ev += [(6.9, whoosh)]
    elif n == 6:
        E = 8.2
        ev += [(0.0, swish), (0.3, swish)] + [(1.2 + i * 0.62, pop) for i in range(8)] + [(1.2 + 7 * 0.62 + 0.3, swish)]
    elif n == 7:
        E = 8.4
        for i in range(4):
            s = i * 1.85; ev += [(s, whoosh), (s + 0.15, tick), (s + 0.85, tap), (s + 1.05, pop)]
        ev += [(7.8, whoosh)]
    elif n == 8:
        E = 8.8
        q1 = 34; ev += [(i * 1.8 / q1, key) for i in range(q1)]
        ev += [(2.0 + j * 0.4, pop) for j in range(4)] + [(3.8 + j * 0.08, swish) for j in range(4)] + [(4.3, thud)]
        ev += [(4.6 + i * 0.5 / 20, lambda: click(0.5)) for i in range(20)]
        ev += [(5.3 + i * 0.6 / 11, key) for i in range(11)]
        ev += [(6.0, pop)] + [(6.3 + j * 0.15, pop) for j in range(6)] + [(7.3, swish), (8.3, whoosh)]
    elif n == 9:
        E = 9.4
        ev += [(s - 0.35, firework) for s in (0.6, 1.1, 1.7, 2.4, 2.9)]
        ev += [(1.8 * (k / 14) ** 0.5, tick) for k in range(14)] + [(1.8, hit), (3.6, whoosh), (4.0, swish)]
        ev += [(4.5 + j * 0.7, pop) for j in range(4)] + [(8.9, whoosh)]
    elif n == 10:
        E = 7.6
        for s in (0.0, 2.4, 4.8):
            ev += [(s, hit)] + [(s + 1.0 * (k / 10) ** 0.6, tick) for k in range(10)]
        ev += [(2.1, whoosh), (4.5, whoosh), (7.0, whoosh)]
    # end card: logo slam, spark drop, CTA pop (shared)
    ev += [(E - 1.0, riser), (E, impact), (E + 0.75, sparkle), (E + 1.35, pop)]
    return E, ev

GENRE = {1: ("jersey", 140, 52), 2: ("afrohouse", 122, 57), 3: ("ukg", 132, 56), 4: ("techhouse", 126, 45), 5: ("phonk", 130, 41),
         6: ("arabicpop", 100, 50), 7: ("dembow", 96, 57), 8: ("lofi", 84, 53), 9: ("khaleeji", 104, 50), 10: ("amapiano", 112, 53)}
DUR = {1: 12.6, 2: 12.8, 3: 11.4, 4: 12.2, 5: 11.6, 6: 12.0, 7: 12.2, 8: 12.6, 9: 13.2, 10: 11.4}

def locked_bpm(target, E):
    best = None
    for k in range(1, 60):          # E = k half-bars (2 beats each)
        bpm = k * 2 * 60 / E
        if best is None or abs(bpm - target) < abs(best - target): best = bpm
    return best

def build(n):
    D = DUR[n]; E, ev = tl(n); g, target, root = GENRE[n]
    bpm = locked_bpm(target, E)
    # groove up to the logo: patch the genre's tempo and skip its fade
    orig_init = M.Mix.__init__
    def init(self, dur, _bpm): orig_init(self, dur, bpm)
    M.Mix.__init__ = init
    orig_finish = M.Mix.finish
    def finish(self, pump=0.0, intro_beats=0):
        st = orig_finish(self, pump, intro_beats); return st
    M.rng = np.random.default_rng(n)
    groove = M.G[g](E + 1.6)
    M.Mix.__init__ = orig_init
    N = int(D * SR); mus = np.zeros((N, 2))
    gl = min(len(groove), int(E * SR))
    g2 = groove[:gl].copy()
    # first bar filtered (intro), then open
    bar = int(4 * 60 / bpm * SR)
    for c in range(2):
        lpd = M.lp(g2[:bar, c], 900)
        mixk = np.linspace(0, 1, bar) ** 2
        g2[:bar, c] = lpd * (1 - mixk) + g2[:bar, c] * mixk
    # drop-out: last half beat before the logo goes quiet so the impact lands
    gap = int(0.5 * 60 / bpm * SR)
    g2[gl - gap:] *= np.linspace(1, 0.05, gap)[:, None]
    # continuous chord bed so the groove never drops to silence between hits
    bedf = M.chord(root, [0, 4, 7, 11] if n in (2, 6, 8, 9) else [0, 3, 7, 10])
    bed = M.pad(bedf, gl / SR, 1600) * 1.0 + M.subbass(M.nf(root - 24), gl / SR) * 0.35
    bed *= np.minimum(1, T(gl) / 0.6)
    bed[gl - gap:] *= np.linspace(1, 0.05, gap)
    gpk = np.abs(g2).max() + 1e-9
    mus[:gl] += g2 / gpk
    mus[:gl, 0] += bed * 0.9 / (np.abs(bed).max() + 1e-9) * 0.32
    mus[:gl, 1] += bed * 0.9 / (np.abs(bed).max() + 1e-9) * 0.32
    # outro on the end card: held chord + soft pulse, ringing out
    oN = N - int(E * SR); t = T(oN)
    chordf = M.chord(root, [0, 4, 7, 11] if n in (2, 6, 8, 9) else [0, 3, 7, 10])
    padx = M.pad(chordf, oN / SR, 2400) * 1.8
    keysx = M.keys(M.chord(root, [0, 7, 12, 16], 1), oN / SR, "piano", 1.0) * 1.6
    sub = M.subbass(M.nf(root - 24), min(oN / SR, 2.5)) * 1.2
    o = padx + keysx
    o[:len(sub)] += sub
    beat = 60 / bpm
    for k in range(1, int(oN / SR / beat)):
        h = M.hat(open_=(k % 2 == 0)); i = int(k * beat * SR)
        if i < oN: m = min(len(h), oN - i); o[i:i + m] += h[:m] * 0.5 * np.exp(-k * 0.25)
    o *= np.linspace(1, 0, oN) ** 0.8
    mus[int(E * SR):, 0] += o; mus[int(E * SR):, 1] += o
    mus /= (np.abs(mus).max() + 1e-9); mus *= 0.62
    # SFX bus with a short room reverb
    sfx = np.zeros((N, 2))
    for (s, fn) in ev:
        x = fn(); i = int(s * SR)
        if i >= N or i < 0: continue
        m = min(len(x), N - i); pan = rng.uniform(-0.35, 0.35)
        sfx[i:i + m, 0] += x[:m] * (1 - max(0, pan)); sfx[i:i + m, 1] += x[:m] * (1 + min(0, pan))
    ir = rng.standard_normal(int(0.7 * SR)) * np.exp(-T(int(0.7 * SR)) * 7); ir /= np.abs(ir).sum() / 6
    wet = np.stack([fftconvolve(sfx[:, c], ir)[:N] for c in range(2)], 1)
    sfx = sfx + wet * 0.18
    sfx /= (np.abs(sfx).max() + 1e-9); sfx *= 0.7
    out = mus + sfx
    out = np.tanh(out * 1.3) / np.tanh(1.3)
    fo = int(0.25 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return out * 0.9 / np.abs(out).max(), bpm

if __name__ == "__main__":
    n = int(sys.argv[1]); out, bpm = build(n)
    sf.write(sys.argv[2], out, SR); print(f"reel {n}: {GENRE[n][0]} locked at {bpm:.1f} BPM, logo on beat")
