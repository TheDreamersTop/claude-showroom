"""Soundtrack: narration + endless (Shepard-Risset) glissando + small score + sfx. Keyed to film cues."""
import os, sys, math, numpy as np, soundfile as sf
from scipy.signal import fftconvolve, butter, sosfilt, lfilter
import timeline as TL, film
from timeline import T, E
OUTD = os.environ.get('AUDIO_OUT', os.path.join(film.HERE, '..', 'audio')); os.makedirs(OUTD, exist_ok=True)
SR = 48000; N = int((TL.DUR + 1.0) * SR)
rng = np.random.default_rng(7)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def put(bus, t, s, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    s = s[:N - i]; l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
    bus[i:i + len(s), 0] += s * g * l * 1.414; bus[i:i + len(s), 1] += s * g * r * 1.414
def envseg(pts):
    ts = np.array([p[0] for p in pts]); vs = np.array([p[1] for p in pts])
    return np.interp(np.arange(N) / SR, ts, vs).astype(np.float32)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def keys(m, dur, vel=1.0, bright=None):
    """felt-piano-ish tone: two slightly detuned copies, random phases, soft hammer noise, two-stage decay"""
    f = mtof(m); n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    br = (0.6 + 0.6 * vel) if bright is None else bright
    for det in (2 ** (-3 / 1200), 2 ** (3 / 1200)):
        for h, a in enumerate((1, 0.42, 0.2, 0.09, 0.05, 0.02), 1):
            if f * h > 9000: break
            rate = 1 + 0.35 * (h - 1)
            env = 0.5 * np.exp(-t * 8 * rate) + 0.5 * np.exp(-t * 0.29 * rate * (1 + max(m - 60, 0) / 24))
            s += 0.5 * a * br ** (h - 1) * np.sin(2 * np.pi * f * det * h * t * (1 + 0.0003 * h * h) + rng.uniform(0, 6.28)) * env
    ham = bp(rng.standard_normal(int(0.012 * SR)), 2000, 5000) * np.exp(-np.arange(int(0.012 * SR)) / (0.003 * SR)) * 0.06
    s[:len(ham)] += ham
    s *= np.minimum(1, t / 0.004) * np.minimum(1, (dur - t) / 0.12)
    return (s * vel * 0.3).astype(np.float32)
def chord(bus, t, notes, dur, vel, strum=0.02, g=1.0):
    for i, m in enumerate(sorted(notes)):
        put(bus, t + i * strum * rng.uniform(0.8, 1.25), keys(m, dur, vel * rng.uniform(0.9, 1.1)), g, pan=rng.uniform(-0.3, 0.3))
def pluck(m, dur=0.5, vel=1.0):
    f = mtof(m); n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for det in (0.9985, 1.0015):
        s += (np.sin(2 * np.pi * f * det * t + rng.uniform(0, 6.28)) + 0.3 * np.sin(4 * np.pi * f * det * t)) * 0.5
    s *= np.exp(-t * 9) * np.minimum(1, t / 0.003) * np.minimum(1, (dur - t) / 0.01)
    return (s * vel * 0.25).astype(np.float32)
def noise_hit(dur, lo, hi, decay):
    n = int(dur * SR); t = np.arange(n) / SR
    return (bp(rng.standard_normal(n), lo, hi) * np.exp(-t * decay) * np.minimum(1, (dur - t) / 0.005)).astype(np.float32)
def thud(f0=70, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    x = 2 * np.pi * (f0 * t + (1 - np.exp(-t * 30)))
    s = (np.sin(x) + 0.4 * np.sin(2 * x) + 0.25 * np.sin(3 * x)) * np.exp(-t * 14)
    tick = noise_hit(0.015, 800, 2500, 200) * 0.15; s[:len(tick)] += tick
    return (s * np.minimum(1, (dur - t) / 0.005)).astype(np.float32)
def low(m, dur, vel=1.0):
    f = mtof(m); n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * h * t + h) / h ** 0.5 for h in range(1, 11))
    s *= np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.6) * (1 + 0.25 * np.sin(2 * np.pi * 5.5 * t))
    return (s * vel * 0.05).astype(np.float32)

def glissando():
    """Octave-spaced partials rising one octave every GL_P seconds under a fixed bell-shaped loudness curve: the spectrum repeats exactly."""
    t = np.arange(N) / SR; out = np.zeros((N, 2), np.float32); K = film.GL_K
    for j in range(K):
        x = (j + t / film.GL_P) % K
        amp = np.sin(np.pi * x / K) ** 3
        for ch, det in ((0, 0.9995), (1, 1.0005)):
            f = 55.0 * det * 2.0 ** x
            ph = 2 * np.pi * np.cumsum(f) / SR
            out[:, ch] += (amp * np.sin(ph)).astype(np.float32)
    return out / np.abs(out).max()

def reverb(x, rt=1.6, wet=0.3):
    n = int(rt * 1.6 * SR); t = np.arange(n) / SR
    out = x.copy()
    for ch in range(2):
        ir = bp(rng.standard_normal(n) * np.exp(-t * 6.9 / rt), 200, 5000); ir /= np.sqrt((ir ** 2).sum())
        out[:, ch] += wet * fftconvolve(x[:, ch], ir)[:N]
    return out

def follower(x, att=0.05, rel=0.4):
    a = np.abs(x); o = np.zeros_like(a); ca = math.exp(-1 / (att * SR)); cr = math.exp(-1 / (rel * SR)); y = 0.0
    blk = 48                                       # 1 ms blocks are plenty for a ducking curve
    ab = a[:len(a) // blk * blk].reshape(-1, blk).max(1); ob = np.zeros_like(ab); ca, cr = ca ** blk, cr ** blk
    for i, v in enumerate(ab):
        y = v + (y - v) * (ca if v > y else cr); ob[i] = y
    o[:len(ob) * blk] = np.repeat(ob, blk)
    return o / (o.max() + 1e-9)

def build():
    vo = TL.vo_track(SR)[:N]; vo = np.pad(vo, (0, N - len(vo)))
    vo = sosfilt(butter(2, 75, 'highpass', fs=SR, output='sos'), vo); vo = vo / np.abs(vo).max() * 0.7
    VO = reverb(np.stack([vo, vo], 1).astype(np.float32), rt=0.5, wet=0.06)
    duck = 1 - 0.4 * np.clip(follower(vo) * 2.5, 0, 1)
    stamps = [T['a7'] + 1.0, E['b5'] + 2.2, film.AOUT + 0.9, E['d5'] + 0.7, E['e4'] + 0.5]
    # --- glissando: a quiet bed from the first second, never silent until the pitch scene has featured it
    g = glissando()
    genv = envseg([(0, 0), (0.4, 0), (3.0, 0.05), (film.AD0, 0.05), (film.AD0 + 2, 0.035), (film.SW - 1.5, 0.035), (film.SW, 0.02), (film.AOUT, 0.02),
                   (film.AOUT + 2, 0.05), (T['e1'], 0.05), (E['e1'] + 1.4, 0.20), (T['e2'] - 0.2, 0.20), (T['e2'] + 0.4, 0.085), (E['e4'], 0.085),
                   (E['e4'] + 0.6, 0.18), (film.S4_OUT + 2.4, 0.0), (TL.DUR + 1, 0)])
    for t0 in stamps:
        genv *= 1 - 0.5 * np.clip(1 - np.abs(np.arange(N) / SR - (t0 + 0.75)) / 0.95, 0, 1) ** 0.5
    G = reverb(g * (genv * duck)[:, None], rt=2.2, wet=0.35)
    M = np.zeros((N, 2), np.float32); X = np.zeros((N, 2), np.float32)       # music, sfx
    # --- S0 ticks on each held frame, and on each film-strip step
    u = film.SLOW_U
    for a, b in zip(u, u[1:]):
        if b - a > 0.07 and a < film.STRIP0: put(X, a, noise_hit(0.05, 1500, 6000, 90), 0.20)
    for j, dt in enumerate((0.0, 0.07, 0.14, 0.21, 0.28)): put(X, film.STRIP0 + 0.3 + dt, noise_hit(0.05, 1500, 6000, 90), 0.16, pan=(j - 2) * 0.35)
    for i, th in enumerate(film.HL_U):
        if th < film.STACK0: put(X, th, noise_hit(0.04, 1800, 7000, 110), 0.15, pan=((i % 5) - 2) * 0.35)
    # --- S1 colour notes
    for k_, m in (('b1r', 64), ('b1g', 67), ('b1b', 71)): put(M, T[k_] + 0.02, keys(m, 1.6, 0.4))
    put(M, T['b2'] + 0.9, keys(76, 2.4, 0.4)); put(M, T['b2'] + 0.92, keys(72, 2.4, 0.3))
    # --- stamps: a soft two-note tag
    for t0 in stamps + [E['i2'] + 0.3]:
        put(M, t0 + 0.1, keys(79, 1.6, 0.35)); put(M, t0 + 0.32, keys(84, 2.0, 0.35))
    # --- S2: one quiet tone when the real colours arrive
    chord(M, film.TRUE0 + 0.2, (60, 67, 76), 3.5, 0.3)
    # --- S3: one quiet tone when the squares touch
    chord(M, film.SL0 + 0.95, (55, 62), 2.8, 0.42)
    # --- S5 face
    put(M, T['f2'] + 0.05, keys(76, 1.2, 0.35), pan=-0.3); put(M, T['f2'] + 0.3, keys(76, 1.2, 0.35), pan=0.3)
    put(M, T['f3'] + 0.2, keys(72, 1.6, 0.6))
    chord(M, E['f4'] + 0.2, (60, 64, 67, 72, 76), 3.6, 0.3)
    for i, m in enumerate((79, 84, 79, 84, 88)): put(M, E['f5'] + 0.15 + i * 0.15, pluck(m, 0.4, 0.6))
    chord(M, T['f6'] - 0.4, (57, 60, 64, 71), 4.4, 0.38)
    chord(M, E['f6'] + 1.0, (60, 67, 76), 2.6, 0.36)
    # --- S6 story
    s0 = film.ST0; K = film.SK
    pat = [60, 64, 67, 72, 67, 64, 62, 65, 69, 74, 69, 65, 64, 67, 71, 76, 71, 67, 65, 69, 72, 77, 72, 69]
    i = 0; tau = K['play']
    while tau < 5.0:
        put(M, s0 + tau, pluck(pat[i % len(pat)] + 12, 0.45, 0.8), pan=0.4 * math.sin(i)); i += 1; tau += 0.2105
    put(M, s0 + K['enter'], low(38, 4.2, 0.8)); put(M, s0 + K['enter'] + 1.0, low(39, 3.2, 0.5))
    for i, m in enumerate((88, 84, 81)): put(M, s0 + K['hide'] + 0.02 + i * 0.07, pluck(m, 0.3, 0.6), pan=-0.3)
    put(M, s0 + K['lunge1'] - 1.2, low(33, 2.2, 0.7))
    for tl, hit in ((K['lunge1'], True), (K['lunge2'], True), (K['feint'], False), (K['lunge3'], True)):
        w = noise_hit(0.3, 300, 2500, 9)[::-1].copy()
        put(X, s0 + tl - 0.12, w, 0.25 if hit else 0.14)
        if hit:
            put(X, s0 + tl + 0.19, thud(62), 0.6); put(X, s0 + tl + 0.19, thud(150, 0.2), 0.35)
            chord(M, s0 + tl + 0.19, (49, 56, 61), 1.6, 0.7, strum=0.004)
            for j, m in enumerate((72, 75, 79)[:3 if tl < 10 else 2]): put(M, s0 + tl + 0.75 + j * 0.4, pluck(m, 0.5, 0.3), pan=-0.3)
        else: put(X, s0 + tl + 0.12, noise_hit(0.03, 800, 2500, 150), 0.2)
    put(M, s0 + K['lunge2'] - 1.0, low(34, 2.0, 0.6))
    put(M, s0 + K['loom0'], low(44, 3.3, 0.5)); put(M, s0 + K['loom0'] + 1.3, low(45, 2.0, 0.42)); put(M, s0 + K['loom0'] + 2.1, low(51, 1.1, 0.4))
    for p_ in film.PULSE: put(X, s0 + p_, thud(110, 0.25), 0.5); put(X, s0 + p_, noise_hit(0.06, 300, 1500, 60), 0.2)
    tt = K['loom0'] + 0.1; iv = 0.55; kb = 0
    while tt < K['loom1']:
        put(X, s0 + tt, thud(52, 0.3), 0.32 + 0.05 * kb); put(X, s0 + tt + 0.13, thud(48, 0.25), 0.2 + 0.04 * kb); put(X, s0 + tt, thud(208, 0.12), 0.10 + 0.02 * kb)
        tt += iv; iv = max(0.24, iv * 0.86); kb += 1
    chord(M, s0 + K['boo'], (72, 76, 79, 84), 1.8, 0.7, strum=0.004); put(X, s0 + K['boo'], thud(90, 0.2), 0.45)
    for i, m in enumerate((58, 56, 53, 51, 48)): put(M, s0 + K['turn'] + 0.1 + i * 0.28, keys(m, 1.0, 0.5 - 0.07 * i))
    put(M, s0 + K['peek'] + 0.2, pluck(79, 0.5, 0.35)); put(M, s0 + K['peek'] + 1.05, pluck(74, 0.3, 0.3)); put(M, s0 + K['peek'] + 1.6, pluck(84, 0.5, 0.4)); put(M, s0 + K['peek'] + 1.75, pluck(88, 0.5, 0.35))
    for i, m in enumerate((91, 86, 84)): put(M, s0 + 0.08 + i * 0.09, pluck(m, 0.35, 0.3), pan=0.5 - 0.3 * i)
    i = 0; tau = K['loop']
    while tau < K['nestle'] - 0.1:
        put(M, s0 + tau, pluck(pat[i % len(pat)] + 12, 0.45, 0.6), pan=0.4 * math.sin(i)); i += 1; tau += 0.2105
    for tt, m in ((K['nestle'] - 0.3, 67), (K['nestle'] + 0.2, 69), (K['nestle'] + 0.7, 72)): put(M, s0 + tt, keys(m, 2.2, 0.4))
    chord(M, s0 + K['rest'] - 0.9, (53, 60, 64, 69, 76), 6.0, 0.3, strum=0.05)
    chord(M, s0 + K['rest'] + 5.2, (48, 55, 64, 67), 6.5, 0.32, strum=0.05)
    chord(M, s0 + K['rest'] + 10.2, (45, 52, 60, 64), 5.0, 0.28, strum=0.05)
    # --- blind spot: almost nothing, so the eye stays put; one small sound when the little one comes home
    chord(M, T['m2'] - 0.3, (50, 57, 65, 69), 6.0, 0.26, strum=0.05)
    for i in range(9): put(M, film.BSD0 + i * (film.BSD1 - film.BSD0) / 9, pluck(86 - (i % 3) * 5, 0.5, 0.16), pan=-0.5 + i * 0.12)
    chord(M, film.BSD0 + 8.5, (46, 53, 62, 65), 7.0, 0.22, strum=0.05)
    for i, m in enumerate((79, 84, 88)): put(M, T['m6'] + 0.25 + i * 0.12, pluck(m, 0.5, 0.4), pan=-0.4)
    # --- last face: slow chords under the confession, held on the dominant, then one high note on the empty screen
    prog = [(48, 55, 64, 67), (45, 52, 60, 64), (41, 53, 60, 69), (43, 55, 62, 71)]
    tt = T['h1'] - 0.3; i = 0
    while tt < film.SW2 - 2.0:
        chord(M, tt, prog[i % 4], 5.2, 0.34, strum=0.04); i += 1; tt += 4.0
    put(M, film.SW2 + 0.05, keys(91, 3.0, 0.3)); put(M, film.SW2 + 0.07, keys(84, 3.0, 0.22))
    # --- title, credits tune, PS gag, final chord
    t1 = film.TI0 + 1.0
    chord(M, t1, (36, 48, 55, 64, 67, 74, 79), 9.5, 0.42, strum=0.045)
    for i, m in enumerate((84, 88, 91, 96)): put(M, t1 + 0.6 + i * 0.16, pluck(m, 0.6, 0.4), pan=0.5 - 0.3 * i)
    chord(M, t1 + 4.2, (48, 55, 64, 72), 5.0, 0.26, strum=0.05)
    tune = [76, 79, 84, 83, 79, 76, 77, 74, 72, 76]
    for i, _ in enumerate(film.CRED):
        tc = film.CR0 + i * 0.42
        put(M, tc, pluck(tune[i], 0.6, 0.5)); put(M, tc, keys(tune[i] - 12, 1.4, 0.25))
    chord(M, film.CR0, prog[0], 3.2, 0.3); chord(M, film.CR0 + 2.9, prog[1], 2.6, 0.3); chord(M, film.CR0 + 5.4, (41, 53, 60, 65, 69), 5.0, 0.3)
    put(M, film.PS_W, keys(66, 1.6, 0.3)); put(M, film.PS_W + 0.01, keys(72, 1.6, 0.25))
    chord(M, E['i2'] + 0.9, (36, 48, 55, 64, 72, 76), 7.5, 0.5, strum=0.05)
    M = reverb(M, rt=1.9, wet=0.34); X = reverb(X, rt=0.6, wet=0.12)
    # faint room tone so the track is never digital black
    room = lfilter([1], [1, -0.985], rng.standard_normal((N, 2)), axis=0).astype(np.float32); room *= 0.0022 / room.std()
    mix = VO * 1.0 + G + M * 0.66 + X * 0.6 + room
    mix = sosfilt(butter(2, 35, 'highpass', fs=SR, output='sos'), mix, axis=0)
    fade = envseg([(0, 0), (0.25, 1), (film.END0 + 0.2, 1), (TL.DUR - 0.05, 0), (TL.DUR + 1, 0)])
    mix *= fade[:, None]
    print('peak', np.abs(mix).max())
    mix = (mix * 0.8).astype(np.float32)
    sf.write(os.path.join(OUTD, 'mix.wav'), mix[:int(TL.DUR * SR)], SR, subtype='PCM_24')
    for nm, b in (('vo', VO), ('gl', G), ('mu', M * 0.66), ('fx', X * 0.6)):
        sf.write(os.path.join(OUTD, f'stem_{nm}.wav'), b[:int(TL.DUR * SR)], SR, subtype='PCM_16')
if __name__ == '__main__': build()
