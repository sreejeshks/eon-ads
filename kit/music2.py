"""Original genre beats for Majlis Live reels. Usage: music2.py <genre> <duration> <out.wav>"""
import numpy as np, wave, sys
from scipy.signal import lfilter, butter
SR = 44100
rng = np.random.default_rng(1)

def T(n): return np.arange(n) / SR
def nf(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, fc):
    b, a = butter(2, min(fc, SR/2*0.95) / (SR / 2)); return lfilter(b, a, x)
def hp(x, fc):
    b, a = butter(2, fc / (SR / 2), "high"); return lfilter(b, a, x)

# ---------- instruments ----------
def kick(dur=0.4, f0=150, f1=48, k=30, d=6, click=0.3):
    n = int(dur*SR); t = T(n)
    f = f1 + (f0 - f1) * np.exp(-t*k)
    x = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*d)
    x[:200] += click * rng.standard_normal(200) * np.linspace(1, 0, 200)
    return x
def snare(dur=0.25, tone=190, d=18, mixn=0.7):
    n = int(dur*SR); t = T(n)
    return (mixn*hp(rng.standard_normal(n), 1200) + (1-mixn)*np.sin(2*np.pi*tone*t)) * np.exp(-t*d) * 0.6
def clap(dur=0.3):
    n = int(dur*SR); t = T(n); x = hp(rng.standard_normal(n), 900)
    e = np.exp(-t*20)
    for o in (0.008, 0.016): i = int(o*SR); e[:i] = np.maximum(e[:i], 0)
    burst = np.zeros(n)
    for o in (0, 0.009, 0.018): i = int(o*SR); burst[i:i+300] = 1
    return x * np.maximum(e, burst*0.8) * 0.5
def hat(dur=0.06, open_=False):
    n = int((0.3 if open_ else dur)*SR); t = T(n)
    return hp(rng.standard_normal(n), 7000) * np.exp(-t*(10 if open_ else 70)) * 0.35
def shaker(dur=0.09):
    n = int(dur*SR); t = T(n)
    return hp(rng.standard_normal(n), 5000) * np.sin(np.pi*np.minimum(1, t/dur))**2 * 0.22
def tom(freq=180, dur=0.35, d=9, drop=0.4):
    n = int(dur*SR); t = T(n)
    f = freq * (1 + drop*np.exp(-t*25))
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*d) * 0.6
def cowbell(freq=560, dur=0.35):
    n = int(dur*SR); t = T(n)
    x = np.sign(np.sin(2*np.pi*freq*t)) + np.sign(np.sin(2*np.pi*freq*1.48*t))
    return lp(hp(x, 400), 3500) * np.exp(-t*9) * 0.18
def bass808(freq, dur=0.6, glide=None):
    n = int(dur*SR); t = T(n)
    f = np.full(n, freq) if glide is None else freq + (glide-freq)*np.minimum(1, t/0.08)
    x = np.sin(2*np.pi*np.cumsum(f)/SR) * np.minimum(1, t/0.004) * np.exp(-t*1.8)
    return np.tanh(x*2.2) * 0.6
def logdrum(freq, dur=0.45):
    n = int(dur*SR); t = T(n)
    f = freq * (1 + 0.9*np.exp(-t*40))
    x = np.sin(2*np.pi*np.cumsum(f)/SR) + 0.35*np.sin(4*np.pi*np.cumsum(f)/SR)
    return np.tanh(2.5 * x * np.exp(-t*5)) * 0.5
def subbass(freq, dur):
    n = int(dur*SR); t = T(n)
    x = np.sin(2*np.pi*freq*t) + 0.25*np.sin(4*np.pi*freq*t)
    return x * np.minimum(1, t/0.005) * np.minimum(1, (dur - t)/0.02) * 0.45
def sawbass(freq, dur, fc=500):
    n = int(dur*SR); t = T(n); ph = (t*freq) % 1
    return lp(2*ph-1, fc) * np.minimum(1, t/0.003) * np.exp(-t*4) * 0.5
def pluck(freq, dur=0.7, bright=0.5, decay=0.996):
    """Karplus-Strong string (oud / guitar / tumbi feel)."""
    n = int(dur*SR); N = max(2, int(SR/freq))
    buf = lp(rng.uniform(-1, 1, N), 1500 + 6000*bright)
    out = np.zeros(n); out[:N] = buf
    for s in range(N, n, N):
        prev = out[s-N:s]
        nxt = decay * 0.5 * (prev + np.roll(prev, 1))
        m = min(N, n - s); out[s:s+m] = nxt[:m]
    return out * 0.5
def keys(freqs, dur, kind="rhodes", d=2.5):
    n = int(dur*SR); t = T(n); x = np.zeros(n)
    for f in freqs:
        if kind == "rhodes":
            x += (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)*np.exp(-t*6)) * (1+0.15*np.sin(2*np.pi*5*t))
        else:  # piano-ish
            for h, a in ((1, 1), (2, .45), (3, .2), (4, .1)):
                x += a*np.sin(2*np.pi*f*h*t) * np.exp(-t*(d*h*0.6))
    return x * np.minimum(1, t/0.004) * np.exp(-t*d) / max(1, len(freqs)) * 0.35
def pad(freqs, dur, fc=1800):
    n = int(dur*SR); t = T(n); x = np.zeros(n)
    for f in freqs:
        for dt in (-0.12, 0.12):
            x += 2*((t*f*(1+dt/100)) % 1) - 1
    x = lp(x, fc) / (2*len(freqs))
    return x * np.minimum(1, t/0.25) * np.minimum(1, (dur-t)/0.3) * 0.3
def stab(freqs, dur=0.18, fc=2200):
    n = int(dur*SR); t = T(n); x = np.zeros(n)
    for f in freqs: x += 2*((t*f) % 1) - 1
    return lp(x/len(freqs), fc) * np.exp(-t*14) * 0.35
def crackle(n):
    x = np.zeros(n); idx = rng.integers(0, n, n//900); x[idx] = rng.uniform(-1, 1, len(idx))
    return lp(x, 4000)*0.25 + lp(rng.standard_normal(n), 900)*0.008

# ---------- sequencer ----------
class Mix:
    def __init__(s, dur, bpm):
        s.n = int(dur*SR); s.L = np.zeros(s.n); s.R = np.zeros(s.n); s.bpm = bpm; s.s16 = 60/bpm/4; s.dur = dur
    def add(s, x, t, g=1.0, pan=0.0):
        i = int(t*SR)
        if i >= s.n or i < 0: return
        m = min(len(x), s.n - i)
        s.L[i:i+m] += x[:m]*g*(1-max(0, pan)); s.R[i:i+m] += x[:m]*g*(1+min(0, pan))
    def steps(s): return int(s.dur/s.s16) + 1
    def at(s, step, swing=0.0): return step*s.s16 + (swing*s.s16 if step % 2 else 0)
    def pat(s, p, fn, g=1.0, pan=0.0, swing=0.0, start=0, every=None):
        P = p.replace(" ", ""); L = len(P)
        for st in range(start, s.steps()):
            if P[st % L] in "xX":
                s.add(fn(), s.at(st, swing), g*(1.0 if P[st % L] == "X" else 0.6), pan)
    def finish(s, pump=0.0, intro_beats=0):
        t = T(s.n); beat = 60/s.bpm
        if pump:
            pmp = 1 - pump*np.exp(-(t % beat)*9)
            s.L *= pmp; s.R *= pmp
        fi = int(0.03*SR); fo = int(1.3*SR)
        for B in (s.L, s.R):
            B[:fi] *= np.linspace(0, 1, fi); B[-fo:] *= np.linspace(1, 0, fo)
        st = np.stack([s.L, s.R], 1)
        st = st / (np.max(np.abs(st)) + 1e-9)
        st = np.tanh(st*1.6)/np.tanh(1.6)
        return st * 0.84 / np.max(np.abs(st))

def chord(root, ivs, octv=0): return [nf(root + i + 12*octv) for i in ivs]

# ---------- genres ----------
def g_afrohouse(D):
    m = Mix(D, 122); prog = [(57, [0, 3, 7, 10]), (53, [0, 4, 7, 11]), (55, [0, 4, 7, 10]), (52, [0, 3, 7, 10])]
    m.pat("x...x...x...x...", kick, 1.0, start=8)
    m.pat("....x.......x...", clap, 0.55, start=8)
    m.pat("xxxxxxxxxxxxxxxx", shaker, 0.9, swing=0.12, pan=0.3)
    m.pat("..x...x..x....x.", lambda: tom(210), 0.7, pan=-0.4, swing=0.1)
    m.pat("......x.....x.x.", lambda: tom(140), 0.6, pan=0.4)
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p in (3, 6, 11, 14): m.add(sawbass(nf(r-24+iv[0]), m.s16*1.5, 380), m.at(st), 1.0)
        if p in (0, 10): m.add(pad(chord(r, iv), m.s16*5, 1400), m.at(st), 0.8)
        if bar % 2 and p in (0, 3, 6, 8, 12): m.add(pluck(nf(r+12+iv[(p//3) % 4]), 0.6, 0.7), m.at(st), 0.45, 0.2)
    return m.finish(0.3)

def g_amapiano(D):
    m = Mix(D, 112); prog = [(53, [0, 4, 7, 11, 14]), (50, [0, 3, 7, 10, 14]), (55, [0, 4, 7, 10, 14]), (48, [0, 4, 7, 11, 14])]
    m.pat("x.......x.......", kick, 0.9, start=4)
    m.pat("xxxxxxxxxxxxxxxx", shaker, 1.0, swing=0.18, pan=0.25)
    m.pat("....x.......x...", lambda: snare(0.2, 220, 25, 0.5), 0.35, start=4)
    m.pat("...x.......x..x.", lambda: hat(open_=True), 0.4, pan=-0.3)
    lg = [0, 3, 6, 10, 12, 14]
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p in lg and st >= 4: m.add(logdrum(nf(r-24+(7 if p == 12 else 0))), m.at(st, 0.18), 1.0)
        if p in (0, 7): m.add(keys(chord(r, iv), m.s16*6, "piano", 1.4), m.at(st), 1.1, -0.1)
    return m.finish(0.15)

def g_phonk(D):
    m = Mix(D, 130); root = 41
    m.pat("x.....x...x.....", lambda: kick(0.5, 170, 45, 25, 4, 0.5), 1.0, start=8)
    m.pat("........X.......", lambda: snare(0.3, 180, 12, 0.75), 0.9, start=8)
    m.pat("x.x.x.x.x.xxx.x.", hat, 0.7, pan=0.2)
    mel = [0, 3, 0, 7, 6, 3, 0, -2, 0, 3, 5, 3, 0, 3, 7, 10]
    for st in range(m.steps()):
        p = st % 16
        if p % 2 == 0 or p in (7, 13): m.add(cowbell(nf(root+24+mel[p]), 0.3), m.at(st), 1.0, -0.15)
        if p in (0, 6, 10) and st >= 8: m.add(bass808(nf(root-12 + (0 if p != 10 else -2)), 0.55), m.at(st), 1.0)
    return m.finish(0.0)

HIJAZ = [0, 1, 4, 5, 7, 8, 10, 12]
def g_arabicpop(D):
    m = Mix(D, 100); root = 50
    # maqsum: D T . T D . T .
    m.pat("x.....x.....x...", lambda: tom(95, 0.4, 7, 0.3), 1.0)          # doum
    m.pat("...x.x.....x.x..", lambda: tom(420, 0.15, 25, 0.2), 0.6, 0.3)  # tek
    m.pat("....x.......x...", clap, 0.5, start=4)
    m.pat("xxxxxxxxxxxxxxxx", shaker, 0.6, -0.3, swing=0.08)
    m.pat("x...x...x...x...", lambda: kick(0.35, 120, 50, 30, 7, 0.1), 0.7, start=16)
    phrase = [7, 8, 7, 5, 4, 5, 4, 1, 0, 1, 4, 5, 7, 5, 4, 1]
    for st in range(m.steps()):
        p = st % 16; bar = st//16
        if p % 2 == 0 or p in (5, 11):
            deg = phrase[(p + bar*4) % 16]
            m.add(pluck(nf(root+12+deg), 0.5, 0.6, 0.994), m.at(st), 0.6, 0.15)
        if p in (0, 6, 12): m.add(subbass(nf(root-12 + (0 if bar % 2 == 0 else 1)), m.s16*3), m.at(st), 1.0)
        if p == 0 and bar % 2 == 0: m.add(pad(chord(root, [0, 4, 7]), m.s16*30, 1200), m.at(st), 0.7)
    return m.finish(0.1)

def g_ukg(D):
    m = Mix(D, 132); prog = [(56, [0, 3, 7, 10, 14]), (51, [0, 3, 7, 10, 14]), (53, [0, 3, 7, 10]), (51, [0, 4, 7, 11])]
    m.pat("x.........x.....", kick, 1.0, start=8)       # 2-step
    m.pat("....x.......x...", lambda: snare(0.22, 200, 20, 0.8), 0.7, start=8)
    m.pat("..x...x...x...x.", lambda: hat(open_=True), 0.35, 0.2, swing=0.22)
    m.pat(".x.x.x.x.x.x.x.x", hat, 0.6, -0.2, swing=0.22)
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p in (0, 3, 7, 10, 13): m.add(stab(chord(r, iv), 0.16, 2600), m.at(st, 0.22), 0.9, 0.1)
        if p in (0, 6, 11): m.add(subbass(nf(r-24), m.s16*2.5), m.at(st, 0.22), 1.0)
    return m.finish(0.2)

def g_jersey(D):
    m = Mix(D, 140); prog = [(52, [0, 3, 7]), (48, [0, 4, 7]), (55, [0, 4, 7]), (50, [0, 3, 7])]
    m.pat("x..x..x...x.x.x.", lambda: kick(0.3, 160, 55, 35, 9, 0.4), 1.0, start=4)  # club bounce
    m.pat("....x.......x...", clap, 0.8, start=4)
    m.pat("x.x.x.x.x.x.x.x.", hat, 0.5, 0.2)
    m.pat("......x.......xx", lambda: tom(600, 0.08, 40, 1.2), 0.35, -0.4)   # squeak-like blip
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p in (0, 3, 6): m.add(stab(chord(r, iv, 1), 0.2, 3500), m.at(st), 0.8)
        if p in (0, 10): m.add(bass808(nf(r-24), 0.4), m.at(st), 0.9)
    return m.finish(0.15)

def g_techhouse(D):
    m = Mix(D, 126); root = 45
    m.pat("x...x...x...x...", kick, 1.0, start=4)
    m.pat("....x.......x...", clap, 0.6, start=4)
    m.pat("..x...x...x...x.", lambda: hat(open_=True), 0.45, 0.2)
    m.pat("xxxxxxxxxxxxxxxx", hat, 0.35, -0.2)
    m.pat("...x.....x...x..", lambda: tom(330, 0.12, 30, 0.3), 0.45, 0.4)
    bl = [0, 0, 12, 0, 0, 10, 0, 7, 0, 0, 12, 0, 3, 0, 10, 7]
    for st in range(m.steps()):
        p = st % 16
        if p % 4 != 0 and st >= 4: m.add(sawbass(nf(root-12+bl[p]), m.s16*0.9, 700), m.at(st), 1.0)
        if p in (2, 10) and (st//16) % 2: m.add(stab(chord(root, [0, 3, 7, 10], 1), 0.15, 1800), m.at(st), 0.7)
    return m.finish(0.35)

def g_lofi(D):
    m = Mix(D, 84); prog = [(53, [0, 4, 7, 11, 14]), (50, [0, 3, 7, 10, 14]), (55, [0, 4, 7, 10, 14]), (52, [0, 3, 7, 10])]
    sw = 0.28
    m.pat("x.....x...x.....", lambda: kick(0.35, 120, 50, 30, 8, 0.1), 0.9, swing=sw)
    m.pat("....x.......x...", lambda: lp(snare(0.25, 180, 15, 0.6), 4000), 0.7, swing=sw)
    m.pat("x.x.x.x.x.x.x.x.", lambda: lp(hat(), 6000), 0.55, 0.2, swing=sw)
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p == 0: m.add(keys(chord(r, iv), m.s16*16, "rhodes", 0.4), m.at(st), 1.2)
        if p in (0, 10): m.add(subbass(nf(r-24), m.s16*4), m.at(st, sw), 0.8)
    m.add(crackle(m.n), 0, 1.0)
    return m.finish(0.0)

def g_khaleeji(D):
    m = Mix(D, 104); root = 50
    # khaleeji clap groove (handclaps with doum/tek)
    m.pat("x.....x.x.......", lambda: tom(90, 0.45, 6, 0.3), 1.0)
    m.pat("...x.x.....x..x.", lambda: tom(400, 0.14, 25, 0.2), 0.55, 0.35)
    m.pat("..x.x..x..x.x..x", clap, 0.6, -0.15)
    m.pat("x...x...x...x...", lambda: kick(0.35, 130, 50, 30, 7, 0.1), 0.6, start=16)
    scale = [0, 2, 3, 5, 7, 8, 10, 12, 14]
    mel = [4, 3, 2, 3, 4, 5, 4, 2, 1, 2, 3, 2, 1, 0, 1, 2]
    for st in range(m.steps()):
        p = st % 16; bar = st//16
        if p % 2 == 0: m.add(pluck(nf(root+12+scale[mel[(p//2 + bar*3) % 16]]), 0.45, 0.8, 0.993), m.at(st), 0.55, 0.2)
        if p == 0: m.add(pad(chord(root + (0 if bar % 2 == 0 else -2), [0, 3, 7], 1), m.s16*16, 2200), m.at(st), 0.75)
        if p in (0, 6, 8): m.add(subbass(nf(root-12 + (0 if bar % 2 == 0 else -2)), m.s16*2), m.at(st), 1.0)
    return m.finish(0.1)

def g_dembow(D):
    m = Mix(D, 96); prog = [(57, [0, 3, 7]), (53, [0, 4, 7]), (48, [0, 4, 7]), (55, [0, 4, 7])]
    m.pat("x...x...x...x...", lambda: kick(0.35, 140, 50, 30, 8, 0.2), 1.0, start=4)
    m.pat("...x..x....x..x.", lambda: snare(0.18, 230, 22, 0.6), 0.75, start=4)  # dembow
    m.pat("x.x.x.x.x.x.x.x.", hat, 0.45, 0.2)
    m.pat("..x...x...x...x.", lambda: tom(260, 0.15, 20, 0.2), 0.3, -0.4)
    for st in range(m.steps()):
        bar = st//16; r, iv = prog[bar % 4]; p = st % 16
        if p in (0, 3, 8, 11): m.add(pluck(nf(r+iv[[0, 1, 2, 1][p//4]]+12), 0.4, 0.7), m.at(st), 0.5, 0.15)
        if p in (0, 8): m.add(bass808(nf(r-24), 0.5), m.at(st), 0.8)
        if p == 0: m.add(pad(chord(r, iv), m.s16*16, 1600), m.at(st), 0.5)
    return m.finish(0.15)

G = {"afrohouse": g_afrohouse, "amapiano": g_amapiano, "phonk": g_phonk, "arabicpop": g_arabicpop, "ukg": g_ukg,
     "jersey": g_jersey, "techhouse": g_techhouse, "lofi": g_lofi, "khaleeji": g_khaleeji, "dembow": g_dembow}

if __name__ == "__main__":
    g, D, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    rng = np.random.default_rng(abs(hash(g)) % 1000)
    st = G[g](D)
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype("<i2").tobytes())
