import sys, subprocess, os
import numpy as np
import reels2 as R

W, H, FPS = R.W, R.H, R.FPS
LIGHT = {(236, 238, 240), R.WHITE, R.CREAM}
DARK_T = np.array(R.NAVY, np.float32)

def keys_for(n, t):
    if n == 1: return [(236, 238, 240)] + ([R.WHITE] if t >= 8.6 else [])
    if n == 2: return [R.NAVY, R.ORANGE, R.BLUE] + ([R.WHITE] if 3.55 <= t < 5.6 else [])
    return {3: [R.ORANGE, R.NAVY], 4: [R.WHITE], 5: [R.INK, (40, 34, 30)], 6: [R.BLUE], 7: [R.NAVY, R.ORANGE],
            8: [R.CREAM], 9: [R.NAVY], 10: [R.INK]}[n]

def tint(key, vid, lum):
    k = np.array(key, np.float32)
    if key in LIGHT:      # soft duotone: shadows of the footage pull toward navy
        return k - (k - DARK_T) * (0.30 * (1 - lum))[..., None]
    if key == R.ORANGE:   # orange duotone
        return np.minimum(255, k * (0.72 + 0.4 * lum)[..., None])
    return k * 0.35 + vid * 0.68   # dark brand colours: footage clearly visible

def comp(n, t, frame, vid):
    g = frame.astype(np.float32); v = vid.astype(np.float32)
    lum = (0.299 * v[..., 0] + 0.587 * v[..., 1] + 0.114 * v[..., 2]) / 255.0
    out = g.copy(); best = np.full(g.shape[:2], 1e9, np.float32); bk = np.full(g.shape[:2], -1, np.int16)
    ks = keys_for(n, t)
    for i, k in enumerate(ks):
        dist = np.sqrt(((g - np.array(k, np.float32)) ** 2).sum(-1))
        m = dist < best; best[m] = dist[m]; bk[m] = i
    alpha = np.clip((best - 6) / 14, 0, 1)
    for i, k in enumerate(ks):
        m = (bk == i) & (alpha < 1)
        if not m.any(): continue
        tv = tint(k, v, lum)
        a = alpha[m][:, None]
        out[m] = tv[m] * (1 - a) + g[m] * a
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    n = int(sys.argv[1]); out = sys.argv[2]
    fn, dur, _ = R.REELS[n]
    nfr = int(round(dur * FPS))
    if len(sys.argv) > 3:  # stills mode: comma list of times
        from PIL import Image
        for tt in [float(x) for x in sys.argv[3].split(",")]:
            vf = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(tt), "-i", f"bg/bg{n}.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
            vid = np.frombuffer(vf, np.uint8).reshape(H, W, 3)
            Image.fromarray(comp(n, tt, np.asarray(fn(tt)), vid)).save(f"stills/c{n}_{tt:.1f}.jpg", quality=85)
        sys.exit()
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"bg/bg{n}.mp4", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    tmp = out[:-4] + ".tmp.mp4"
    wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-an", tmp], stdin=subprocess.PIPE)
    last = None
    for f in range(nfr):
        b = rd.stdout.read(W * H * 3)
        if len(b) == W * H * 3: last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        t = f / FPS
        wr.stdin.write(comp(n, t, np.asarray(fn(t)), last).tobytes())
    wr.stdin.close(); rd.kill()
    if wr.wait() == 0: os.replace(tmp, out)
    else: sys.exit(1)
