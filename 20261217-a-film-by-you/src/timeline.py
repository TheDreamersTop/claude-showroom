"""Timeline from narration wav lengths. T[id]=start, E[id]=end (seconds)."""
import os, numpy as np, soundfile as sf
import script
HERE = os.path.dirname(os.path.abspath(__file__))
VO = os.path.join(HERE, '..', 'audio', 'vo')
FPS = 30
LEAD = 4.7
T, E = {}, {}
t = LEAD
for key, text, pause in script.LINES:
    d = sf.info(os.path.join(VO, key + '.wav')).duration
    T[key] = t; E[key] = t + d; t = E[key] + pause
DUR = t
NF = int(round(DUR * FPS))

def vo_track(sr=48000):
    """Mono narration track at sr, plus per-frame loudness envelope (0..1)."""
    from scipy.signal import resample_poly
    out = np.zeros(int(DUR * sr) + sr, np.float32)
    for key, _, _ in script.LINES:
        s, r = sf.read(os.path.join(VO, key + '.wav'), dtype='float32')
        s = resample_poly(s, sr, r).astype(np.float32)
        i = int(T[key] * sr); out[i:i + len(s)] += s
    return out

_env = None
def env(t):
    global _env
    if _env is None:
        p = os.path.join(VO, 'env.npy')
        _env = np.load(p)
    i = int(t * FPS)
    return float(_env[i]) if 0 <= i < len(_env) else 0.0

def build_env():
    v = vo_track(24000)
    n = 24000 // FPS
    r = np.sqrt(np.mean(v[:len(v) // n * n].reshape(-1, n) ** 2, axis=1))
    r = np.clip(r / (np.percentile(r[r > 1e-4], 90) + 1e-9), 0, 1.3)
    # smooth: fast attack, slow release
    o = np.zeros_like(r); a = 0
    for i, x in enumerate(r):
        a = x if x > a else a * 0.78 + x * 0.22
        o[i] = a
    np.save(os.path.join(VO, 'env.npy'), o)

if __name__ == '__main__':
    build_env()
    for k in T: print(f'{k:5s} {T[k]:7.2f} {E[k]:7.2f}')
    print('DUR', DUR)
