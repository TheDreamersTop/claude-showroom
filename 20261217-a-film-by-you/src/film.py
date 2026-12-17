"""A Film by You: frame(t) -> RGB uint8 (H, W, 3)."""
import os, math, numpy as np, skia, cv2
import timeline as TL
from timeline import T, E
W, H, FPS = 1920, 1080, 30
CX, CY = W / 2, H / 2
HERE = os.path.dirname(os.path.abspath(__file__))
F = '/mnt/c/Windows/Fonts/'
_tf = {}
def font(name, size):
    if name not in _tf: _tf[name] = skia.Typeface.MakeFromFile(F + name)
    return skia.Font(_tf[name], size)
ROM, ITA = 'GARA.TTF', 'GARAIT.TTF'

BG0 = np.array([12, 32, 78.0]); BG1 = np.array([82, 16, 36.0])
T_BG_END = T['i1']
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, k): return a + (b - a) * k
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ss((t - a) / (b - a)) if b > a else float(t >= b)
def bump(t, a, b, f=0.4): return ramp(t, a, a + f) * (1 - ramp(t, b - f, b))
def bg(t): return lerp(BG0, BG1, clamp(t / T_BG_END))
def col(rgb, a=1.0): return skia.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(255 * clamp(a)))
def paint(rgb=(255, 255, 255), a=1.0, **kw): return skia.Paint(AntiAlias=True, Color=col(rgb, a), **kw)
def blur(s): return skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s)

def dot(c, x, y, r=16, a=1.0, rgb=(255, 255, 255), glow=1.0):
    if a <= 0: return
    if glow > 0: c.drawCircle(x, y, r * 2.2, paint(rgb, 0.22 * a * glow, MaskFilter=blur(r * 1.1)))
    c.drawCircle(x, y, r, paint(rgb, a))

def text(c, s, x, y, fnt, rgb=(255, 255, 255), a=1.0, align='c', track=0.0):
    if a <= 0: return 0
    if track:
        ws = [fnt.measureText(ch) + track for ch in s]; w = sum(ws) - track
    else: w = fnt.measureText(s)
    x0 = x - w / 2 if align == 'c' else x - w if align == 'r' else x
    p = paint(rgb, a)
    if track:
        for ch, cw in zip(s, ws): c.drawString(ch, x0, y, fnt, p); x0 += cw
    else: c.drawString(s, x0, y, fnt, p)
    return w

def stamp(c, t, t0, label, who='you', dur=3.0, y=968):
    a = bump(t, t0, t0 + dur, 0.5)
    if a <= 0: return
    text(c, label.upper(), CX - 70, y, font(ROM, 54), a=a * 0.9, align='r', track=12)
    for i in range(3): c.drawCircle(CX - 24 + i * 24, y - 13, 2.6, paint(a=a * 0.6))
    text(c, who, CX + 70, y + 5, font(ITA, 84), a=a, align='l')

R0 = 22
def speak_r(t, base=R0): return base * (1 + 0.5 * TL.env(t))
def idle(t): return 7 * math.sin(t * 0.9), 5 * math.sin(t * 1.37 + 1)

# ---------------------------------------------------------------- S0 motion
S0_MOVE = T['a4'] - 0.15
def ball(tau):
    """Bouncing path; ball(0) = centre apex."""
    per = 1.05; ph = (tau / per + 0.5) % 1.0          # 0..1 between floor contacts; apex at 0.5
    y = 800 - 260 * 4 * ph * (1 - ph)
    tri = 2 * abs(((tau / 6.4 + 0.25) % 1.0) - 0.5)   # 0.5 at tau=0, triangle wave
    x = 330 + 1260 * (1 - tri) if True else 0
    return x, y
# frame-update times for the slow-down
SLOW0 = T['a5'] + 0.9
def _slow_updates():
    u = [SLOW0]; iv = 1 / 30
    while u[-1] < T['a6'] + 0.2:
        iv = min(0.55, iv * 1.14); u.append(u[-1] + iv)
    return np.array(u)
SLOW_U = _slow_updates()
STRIP0 = T['a6'] + 0.2          # strip layout begins
STACK0 = T['a7'] - 0.1          # frames stack back
RESUME = T['a7'] + 1.2          # full motion again
S0_END = T['b1'] - 0.2
def _hl_steps():
    u = [STRIP0 + 1.5]; iv = 0.42
    while u[-1] < STACK0:
        iv = max(1 / 30, iv * 0.88); u.append(u[-1] + iv)
    return np.array(u)
HL_U = _hl_steps()
def hl_index(t):
    if t < HL_U[0] or t >= STACK0: return None
    return int(np.searchsorted(HL_U, t, side='right') - 1) % 3 - 1
def shown_tau(t):
    if t < SLOW0: return t - S0_MOVE
    if t < RESUME:
        i = np.searchsorted(SLOW_U, t, side='right') - 1
        return SLOW_U[max(i, 0)] - S0_MOVE if t < STRIP0 else SLOW_U[np.searchsorted(SLOW_U, STRIP0, side='right') - 1] - S0_MOVE
    return FREEZE_TAU + (t - RESUME)
FREEZE_TAU = SLOW_U[np.searchsorted(SLOW_U, STRIP0, side='right') - 1] - S0_MOVE

def s0(c, t):
    if t < S0_MOVE:
        k = ramp(t, S0_MOVE - 0.6, S0_MOVE); ix, iy = idle(t)
        ca = bump(t, 0.3, 3.9, 0.5)
        if ca > 0: text(c, 'FULL SCREEN   ·   SOUND ON', CX, CY + 12, font(ROM, 78), a=0.95 * ca, track=16)
        dot(c, CX + ix * (1 - k), CY + iy * (1 - k), speak_r(t), a=ramp(t, 3.8, 4.5)); return
    back = ramp(t, S0_END - 1.3, S0_END - 0.2)
    if t < STRIP0 or t >= RESUME:
        x, y = ball(shown_tau(t))
        x, y = lerp(x, CX, back), lerp(y, CY, back)
        if SLOW0 < t < STRIP0:
            i = int(np.searchsorted(SLOW_U, t, side='right') - 1)
            gk = ramp(t, SLOW0 + 0.5, SLOW0 + 1.6)
            for j in range(1, 7):
                if i - j < 0: break
                gx, gy = ball(SLOW_U[i - j] - S0_MOVE)
                c.drawCircle(gx, gy, R0, paint(a=0.62 * gk * (1 - j / 7), Style=skia.Paint.kStroke_Style, StrokeWidth=3))
        dot(c, x, y, speak_r(t) if back > 0.99 else R0)
    else:
        k = ramp(t, STRIP0, STRIP0 + 0.9)            # 0 full screen -> 1 strip
        st = ramp(t, STACK0, STACK0 + 0.7)           # frames stack to centre
        ex = ramp(t, STACK0 + 0.75, RESUME)          # expand back to full
        fw = lerp(W, 600, k * (1 - ex)); fh = fw * 9 / 16
        for j in (-1, 1, 0):
            oa = 1.0 if j == 0 else k * (1 - st)
            if oa <= 0: continue
            cx = CX + j * 622 * k * (1 - st)
            tau = FREEZE_TAU + j * 0.2
            if j == 0 and st >= 1: tau = FREEZE_TAU
            bx, by = ball(tau); s = fw / W
            x0, y0 = cx - fw / 2, CY - fh / 2
            fa = k * (1 - ex)
            hl = hl_index(t); hl_a = 1.0 if (hl is None or hl == j) else 0.4
            c.drawRoundRect(skia.Rect.MakeXYWH(x0, y0, fw, fh), 6, 6, paint(tuple(bg(t) * 1.0), oa))
            c.drawRoundRect(skia.Rect.MakeXYWH(x0, y0, fw, fh), 6, 6,
                            paint(a=(1.0 if (hl == j) else 0.75 * hl_a) * oa * fa, Style=skia.Paint.kStroke_Style, StrokeWidth=4 if hl == j else 2.5))
            dot(c, x0 + bx * s, y0 + by * s, max(R0 * s, 15), a=oa * hl_a, glow=s)

# ---------------------------------------------------------------- S1 yellow
ZC = (CX + 176, CY - 176)        # zoom target (near the disc edge)
Z0, Z1 = E['b2'] - 0.9, T['b4'] - 0.4
ZOUT0, ZOUT1 = E['b5'] + 0.9, E['b5'] + 2.3
S1_END = T['c1'] - 0.1
ZMAX = 72.0
RL0, GL0 = T['b4'] + 0.38, T['b4'] + 1.18        # 'Red lights.' 'Green lights.' (measured against the voice)
CHDIM = (lambda t: bump(t, GL0, GL0 + 0.82, 0.14), lambda t: bump(t, RL0, RL0 + 0.78, 0.14), lambda t: 0.0)
def zoom(t):
    if t < ZOUT0: return ZMAX ** ss((t - Z0) / (Z1 - Z0))
    return ZMAX ** (1 - ss((t - ZOUT0) / (ZOUT1 - ZOUT0)))
def _cum(x, a, b):
    """integral over [0,x] of periodic indicator of [a,b] within each unit cell"""
    n = np.floor(x); f = x - n
    return n * (b - a) + np.clip(f - a, 0, b - a)
_gx = (np.arange(W, dtype=np.float64) + 0.5)[None, :]
_gy = (np.arange(H, dtype=np.float64) + 0.5)[:, None]
def pixel_view(t, z, R):
    """Virtual display seen at zoom z: disc radius R (yellow) on bg, with RGB sub-pixels."""
    drift = 0.0
    cx = lerp(CX, ZC[0], ss((z - 1) / 6)) + drift; cy = lerp(CY, ZC[1], ss((z - 1) / 6))
    u = cx + (_gx - CX) / z; v = cy + (_gy - CY) / z
    w = 1 / z
    pu = np.floor(u) + 0.5; pv = np.floor(v) + 0.5
    d = np.sqrt((pu - CX) ** 2 + (pv - CY) ** 2)
    cov = np.clip(R - d + 0.5, 0, 1)                       # (H, W) disc coverage per virtual pixel
    if z < 10:                                             # below ~10x show a smooth edge, then let the pixel blocks appear
        ds_ = np.sqrt((u - CX) ** 2 + (v - CY) ** 2)
        cov = lerp(np.clip((R - ds_) * z + 0.5, 0, 1), cov, ramp(z, 4, 10))
    b = bg(t)
    cv_ = (_cum(v + w / 2, 0.1, 0.9) - _cum(v - w / 2, 0.1, 0.9)) / w      # (H,1)
    out = np.empty((H, W, 3), np.float32)
    k = clamp((math.log(z) - math.log(20)) / (math.log(56) - math.log(20)))   # grid emerges late, once pixels are big and the zoom is slowing
    gain = 1.0
    yel = (255, 255, 0)
    for ch, (a0, a1) in enumerate(((0.05, 0.29), (0.38, 0.62), (0.71, 0.95))):
        cu = (_cum(u + w / 2, a0, a1) - _cum(u - w / 2, a0, a1)) / w           # (1,W)
        val = (b[ch] + (yel[ch] - b[ch]) * cov) * (1 - 0.88 * CHDIM[ch](t))
        out[:, :, ch] = val * (1 - k) + val * (cu * cv_) * k if k < 1 else val * (cu * cv_)
    if k > 0.3:
        g = cv2.GaussianBlur(out, (0, 0), 0.10 * z + 0.5)
        out += g * 0.35 * ((k - 0.3) / 0.7)
    if k <= 0: return np.broadcast_to(np.stack([b[c_] + (yel[c_] - b[c_]) * cov for c_ in range(3)], -1), (H, W, 3))
    return np.clip(out, 0, 255)

def s1(arr, c, t):
    tr, tg, tb = T['b1r'], T['b1g'], T['b1b']
    mix = ramp(t, T['b2'] - 0.1, T['b2'] + 1.3)
    grow = ramp(t, T['b2'] + 1.2, T['b2'] + 2.3)
    R = lerp(64, 250, grow)
    if t < Z0 or t >= ZOUT1:
        if t < Z0:
            dot(c, CX, CY, speak_r(t), a=1 - ramp(t, tr - 0.5, tr - 0.1))
            pop = lambda t0: (lambda k: k + 0.18 * math.sin(k * math.pi))(ramp(t, t0, t0 + 0.35))
            P = skia.BlendMode.kPlus; c.saveLayer()
            if t >= tr: c.drawCircle(lerp(CX - 210, CX, mix), CY, R * pop(tr), paint((255, 0, 0), BlendMode=P))
            if t >= tg: c.drawCircle(lerp(CX, CX, mix), CY, R * pop(tg), paint((0, 255, 0), BlendMode=P))
            if t >= tb: c.drawCircle(CX + 210, CY, 64 * pop(tb), paint((0, 0, 255), 1 - ramp(t, T['b2'], T['b2'] + 0.8), BlendMode=P))
            c.restore()
        else:
            k = ramp(t, ZOUT1, ZOUT1 + 1.2)
            dot(c, CX, CY, lerp(250, speak_r(t), k), rgb=(255, 255, lerp(0, 255, k)), glow=k)
    else:
        arr[:, :, :3] = pixel_view(t, zoom(t), R).astype(np.uint8)

# ---------------------------------------------------------------- S2 afterimage
AD0 = T['c3'] - 0.3; SW = E['c6'] + 1.3; TRUE0 = T['c9'] - 0.5; AOUT = E['c9'] + 0.8
S2_END = T['d1'] - 0.1
_ph = {}
def lab2lin(lab):
    """CIELAB (D65) to linear sRGB, not clipped, so out-of-gamut values can be detected."""
    fy = (lab[:, :, 0] + 16) / 116; fx = fy + lab[:, :, 1] / 500; fz = fy - lab[:, :, 2] / 200
    g = lambda f: np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29))
    X, Y, Z = 0.95047 * g(fx), g(fy), 1.08883 * g(fz)
    return np.dstack([3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z, -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z, 0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z])
def photos():
    if not _ph:
        im = cv2.imread(os.path.join(HERE, '..', 'assets', 'tulips_src.jpg'))[262:262 + 1080, :, :]
        lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
        L = lab[:, :, 0]
        L2 = 100 * (L / 100) ** 0.75                       # lifted: induced colour scales with test luminance
        gray = np.dstack([L2, np.zeros_like(L), np.zeros_like(L)])
        tru = lab.copy(); tru[:, :, 0] = L2
        ad = lab.copy(); ad[:, :, 0] = 68 + 0.1 * (L - L.mean())
        ab = cv2.GaussianBlur(lab[:, :, 1:], (0, 0), 10) * -2.6             # blurred chroma tolerates small eye movements
        lo = np.zeros_like(L); hi = np.ones_like(L)                          # per pixel: the largest chroma that still fits the screen
        for _ in range(12):
            mid = (lo + hi) / 2; ad[:, :, 1:] = ab * mid[:, :, None]
            rgb = lab2lin(ad); ok = (rgb.min(axis=2) >= 0.0005) & (rgb.max(axis=2) <= 0.9995)
            lo = np.where(ok, mid, lo); hi = np.where(ok, hi, mid)
        ad[:, :, 1:] = ab * (np.minimum(lo, cv2.GaussianBlur(lo, (0, 0), 3)) * 0.96)[:, :, None]
        cvt = lambda x: (np.clip(cv2.cvtColor(x, cv2.COLOR_Lab2RGB), 0, 1) * 255).astype(np.float32)
        _ph['gray'] = cvt(gray); _ph['adapt'] = cvt(ad); _ph['true'] = cvt(tru)
    return _ph
def fix_dot(c, a=1.0, r=8):
    c.drawCircle(CX, CY, r + 4, paint((0, 0, 0), 0.7 * a)); c.drawCircle(CX, CY, r, paint(a=a))
def s2(arr, c, t):
    b = bg(t)
    if t < AD0:
        r = speak_r(t)
        dot(c, CX, CY, r)
        for t0 in (T['c2'] + 0.9, T['c2'] + 1.7):      # attention rings
            k = (t - t0) / 1.2
            if 0 < k < 1: c.drawCircle(CX, CY, 20 + 90 * k, paint(a=0.6 * (1 - k), Style=skia.Paint.kStroke_Style, StrokeWidth=2))
        return
    P = photos()
    if t < SW:
        k = ramp(t, AD0, AD0 + 0.7)
        arr[:, :, :3] = (b + (P['adapt'] - b) * k).astype(np.uint8)
        fix_dot(c, r=lerp(R0, 11, k))
    else:
        k = ramp(t, AOUT, AOUT + 1.2)
        kt = ramp(t, TRUE0, TRUE0 + 1.1)
        im = P['gray'] if kt <= 0 else P['gray'] + (P['true'] - P['gray']) * kt
        arr[:, :, :3] = (im + (b - im) * k).astype(np.uint8)
        fd = 1 - ramp(t, TRUE0 - 0.2, TRUE0 + 0.6)
        if k < 1 and fd > 0: fix_dot(c, a=fd, r=11)
        if k > 0: dot(c, CX, CY, speak_r(t), a=k)

# ---------------------------------------------------------------- S3 lightness
S3_IN = T['d1'] + 2.4; S3_OUT = E['d5'] + 1.6; S3_END = T['e1'] - 0.1
ISO0 = T['d4'] + 0.1; SL0 = E['d4'] + 0.3; BACK0 = T['d4b'] - 0.1
NB = 7
BO = np.array([752.0, 168.0]); EX = np.array([128.0, 32.5]); EY = np.array([-66.5, 72.0])
CB = np.array([5.5, 1.5]); CR = 1.15; SD = np.array([-0.6, 0.8]); SLEN = 5.0; SRAD = 1.2; SPEN = 0.45
LIGHT, DARK, SHF = 205.0, 123.0, 0.6
def b2s(i, j): return BO + i * EX + j * EY
def shadow_amt(i, j):
    p = np.stack([i - CB[0], j - CB[1]], -1)
    al = np.clip(p @ SD, 0, SLEN)
    d = np.linalg.norm(p - al[..., None] * SD, axis=-1)
    x = np.clip((SRAD + SPEN - d) / SPEN, 0, 1)
    return x * x * (3 - 2 * x)
def pick_squares():
    """B: light square fully inside the umbra; A: dark square fully lit; both interior (four neighbours), not hidden by the cylinder."""
    cand_a, cand_b = [], []
    for i in range(1, NB - 1):
        for j in range(1, NB - 1):
            ci = np.array([i, i + 1, i, i + 1, i + .5]); cj = np.array([j, j, j + 1, j + 1, j + .5])
            sh = shadow_amt(ci, cj)
            if np.hypot(i + .5 - CB[0], j + .5 - CB[1]) < CR + 1.0 or (i >= CB[0] - 1.6 and j <= CB[1] + 0.2): continue
            if (i + j) % 2 == 0 and sh.min() >= 1: cand_b.append((i, j))
            if (i + j) % 2 == 1 and sh.max() <= 0: cand_a.append((i, j))
    best = None
    for a in cand_a:
        for b in cand_b:
            d = abs(a[0] - b[0]) + abs(a[1] - b[1])
            if d >= 3 and a[1] <= b[1] and (best is None or d < best[0]): best = (d, a, b)
    return best[1], best[2]
SQA, SQB = pick_squares()
_board = {}
def board():
    if not _board:
        M = np.array([[EX[0], EY[0]], [EX[1], EY[1]]]); Mi = np.linalg.inv(M)
        ss_ = 3
        gx = (np.arange(W * ss_) + 0.5) / ss_ - BO[0]; gy = (np.arange(H * ss_) + 0.5) / ss_ - BO[1]
        I = Mi[0, 0] * gx[None, :] + Mi[0, 1] * gy[:, None]; J = Mi[1, 0] * gx[None, :] + Mi[1, 1] * gy[:, None]
        inside = (I >= 0) & (I < NB) & (J >= 0) & (J < NB)
        alb = np.where((np.floor(I) + np.floor(J)) % 2 == 0, LIGHT, DARK)
        ill = 1 - (1 - SHF) * shadow_amt(I, J)
        val = alb * ill
        def ds(x): return x.reshape(H, ss_, W, ss_).mean((1, 3))
        _board['val'] = ds(np.where(inside, val, 0)).astype(np.float32)
        _board['a'] = ds(inside.astype(np.float32))
        ys, xs = np.nonzero(_board['a'] > 0)
        _board['box'] = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1)
        for nm, (i, j) in (('A', SQA), ('B', SQB)):
            m = (I >= i) & (I < i + 1) & (J >= j) & (J < j + 1)
            _board[nm] = ds(m.astype(np.float32))
    return _board
def quad(c, pts, p):
    path = skia.Path(); path.moveTo(*pts[0])
    for q in pts[1:]: path.lineTo(*q)
    path.close(); c.drawPath(path, p)
def sq_pts(i, j, off=(0, 0)):
    return [tuple(b2s(i + a, j + b) + off) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
def s3(arr, c, t):
    b = bg(t)
    vis = ramp(t, S3_IN, S3_IN + 1.4) * (1 - ramp(t, S3_OUT, S3_OUT + 0.7))
    iso = ramp(t, ISO0, ISO0 + 1.3) * (1 - ramp(t, BACK0, BACK0 + 1.3))      # 1 = everything else gone
    rest = vis * (1 - iso)
    Bd = board()
    # narrator dot parks top-left
    dk = ramp(t, S3_IN - 1.7, S3_IN + 0.5) * (1 - ramp(t, S3_OUT + 0.45, S3_OUT + 1.3))
    dx, dy = lerp(CX, 1770, dk), lerp(CY, 120, dk)
    TH = np.array([0.0, 46.0])
    # board thickness (side faces)
    if rest > 0:
        f1 = [tuple(b2s(0, NB)), tuple(b2s(NB, NB)), tuple(b2s(NB, NB) + TH), tuple(b2s(0, NB) + TH)]
        f2 = [tuple(b2s(NB, NB)), tuple(b2s(NB, 0)), tuple(b2s(NB, 0) + TH), tuple(b2s(NB, NB) + TH)]
        quad(c, f1, paint((70, 70, 70), rest)); quad(c, f2, paint((104, 104, 104), rest))
        y0, y1, x0, x1 = Bd['box']
        a = Bd['a'][y0:y1, x0:x1, None] * rest
        arr[y0:y1, x0:x1, :3] = (arr[y0:y1, x0:x1, :3] * (1 - a) + Bd['val'][y0:y1, x0:x1, None] * a).astype(np.uint8)
        # cylinder
        m = skia.Matrix(); o = b2s(*CB)
        m.setAll(EX[0] * CR, EY[0] * CR, o[0], EX[1] * CR, EY[1] * CR, o[1], 0, 0, 1)
        el = skia.Path(); el.addCircle(0, 0, 1); el.transform(m)
        bb = el.getBounds(); hgt = 300
        sh = skia.GradientShader.MakeLinear([(bb.left(), 0), (bb.right(), 0)],
              [col((34, 92, 62)), col((58, 150, 98)), col((120, 205, 150)), col((70, 160, 110))], [0, 0.45, 0.8, 1])
        pb = skia.Paint(AntiAlias=True, Shader=sh)
        c.saveLayerAlpha(None, int(255 * rest)); c.save()
        for k in range(0, hgt + 1, 2):
            c.save(); c.translate(0, -k); c.drawPath(el, pb); c.restore()
        c.translate(0, -hgt); c.drawPath(el, paint((150, 222, 172))); c.restore(); c.restore()
    # the two squares, always exactly DARK grey
    g = (DARK, DARK, DARK)
    sl = ramp(t, SL0, SL0 + 1.0) * (1 - ramp(t, BACK0 - 0.95, BACK0 - 0.1))
    tgt = b2s(SQA[0] + 1, SQA[1]) - b2s(*SQB)
    if iso > 0 or True:
        if sl > 0.999:                                    # touching: one polygon, so there is no anti-aliased seam
            quad(c, [tuple(b2s(SQA[0], SQA[1])), tuple(b2s(SQA[0] + 2, SQA[1])), tuple(b2s(SQA[0] + 2, SQA[1] + 1)), tuple(b2s(SQA[0], SQA[1] + 1))], paint(g, vis))
        else:
            quad(c, sq_pts(*SQA), paint(g, vis))
            quad(c, sq_pts(*SQB, off=tgt * sl), paint(g, vis))
    # pointers at d2 and value labels from d3
    for (sq, t0) in ((SQA, T['d2'] + 0.1), (SQB, T['d2'] + 0.75)):
        k = bump(t, t0, t0 + 1.5, 0.3)
        if k > 0: quad(c, sq_pts(*sq), paint((255, 255, 255), k, Style=skia.Paint.kStroke_Style, StrokeWidth=6))
    la = ramp(t, T['d3'] + 0.9, T['d3'] + 1.5) * (1 - ramp(t, S3_OUT, S3_OUT + 0.8))
    if la > 0:
        f = font(ROM, 58)
        pa = b2s(SQA[0] + .5, SQA[1] + .5); pb_ = b2s(SQB[0] + .5, SQB[1] + .5) + tgt * sl
        for p0, lx, ly, al in ((pa, 105, 300, 'l2'), (pb_, 1815 if sl < 0.01 else None, 1000, 'r2')):
            if lx is None: continue
            a2 = la * (1 - ramp(sl, 0, 0.05)) if al == 'r2' else la
            wl_ = f.measureText('R 123  G 123  B 123') + 2 * 17
            ex_ = lx + wl_ + 14 if al == 'l2' else lx - wl_ - 14
            al = 'l' if al == 'l2' else 'r'
            c.drawLine(p0[0], p0[1], ex_, ly - 17, paint(a=0.6 * a2, StrokeWidth=2.2))
            c.drawCircle(p0[0], p0[1], 5, paint(a=0.9 * a2))
            text(c, 'R 123  G 123  B 123', lx, ly, f, a=0.9 * a2, align=al, track=2)
    dot(c, dx, dy, speak_r(t))

# ---------------------------------------------------------------- S4 pitch
GL_P = 24.0; GL_K = 8                    # seconds per octave, octaves spanned
S4_IN = T['e1'] + 1.3; S4_OUT = E['e4'] + 1.0; S4_END = T['f1'] - 0.1
STEP = np.array([104.0, -60.0]); STEP_T = 0.8        # one stair per second (half a semitone of the glissando)
def s4(c, t):
    vis = ramp(t, S4_IN, S4_IN + 1.6) * (1 - ramp(t, S4_OUT, S4_OUT + 1.4))
    tau = (t - S4_IN) / STEP_T; n = math.floor(tau); f = tau - n
    base = np.array([CX, CY + 70.0])
    if vis > 0:
        # faint rising partials of the real glissando, behind
        for j in range(GL_K):
            x = (j + t / GL_P) % GL_K
            a = math.sin(math.pi * x / GL_K) ** 2 * vis
            y = 1000 - x / GL_K * 920
            c.drawLine(120, y, W - 120, y, paint(a=0.16 * a, StrokeWidth=2.5))
        # the staircase scrolls down-left exactly as fast as the dot climbs it
        for k in range(-14, 15):
            p0 = base + (k - tau + n) * STEP          # left end of tread k (relative to the dot's stair)
            d = abs(k - tau + n + 0.5) / 11.0
            a = vis * clamp(1 - d) ** 1.5
            if a <= 0: continue
            pp = paint(a=a, Style=skia.Paint.kStroke_Style, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap)
            c.drawRect(skia.Rect.MakeLTRB(p0[0] - STEP[0] / 2, p0[1], p0[0] + STEP[0] / 2, p0[1] + 900), paint(a=0.085 * a))
            c.drawLine(p0[0] - STEP[0] / 2, p0[1], p0[0] + STEP[0] / 2, p0[1], pp)
            c.drawLine(p0[0] + STEP[0] / 2, p0[1], p0[0] + STEP[0] / 2, p0[1] + STEP[1], pp)
    # the dot rides its stair down for 0.55 of a beat, then hops to the next
    r = speak_r(t)
    if f < 0.55: off = -f * STEP; hop = 0.0
    else:
        h = (f - 0.55) / 0.45; hs = ss(h)
        off = lerp(-0.55 * STEP, (1 - 1.0) * STEP + 0.0, hs) + hs * 0 ; off = lerp(-0.55 * STEP, 0.45 * STEP, hs) - (f - 0.55) * 0 * STEP
        hop = -58 * math.sin(math.pi * h)
    # at f -> 1 the dot is on the next tread, which by then sits where this one started
    px = base[0] + off[0] * 1.0; py = base[1] + off[1] + hop - r - 1.6
    if f >= 0.55:                                   # land exactly on tread n+1 as it scrolls
        tgt = (1 - f) * STEP; st = -0.55 * STEP; hs = ss((f - 0.55) / 0.45)
        px = base[0] + lerp(st[0], tgt[0], hs); py = base[1] + lerp(st[1], tgt[1], hs) + hop - r - 1.6
    px, py = lerp(CX, px, vis), lerp(CY, py, vis)
    dot(c, px, py, r)

# ---------------------------------------------------------------- S5 face
S5_END = T['g1'] + 0.9
def face(c, t, x, y, a=1.0):
    sp = ramp(t, T['f2'], T['f2'] + 0.45)                 # split
    sp *= 1 - ramp(t, T['g1'] + 0.2, T['g1'] + 0.9)
    ln = ramp(t, T['f3'] + 0.15, T['f3'] + 0.6)           # line drawn
    lna = 1 - ramp(t, T['g1'], T['g1'] + 0.4)
    smile = ramp(t, T['f4'] + 0.55, T['f4'] + 1.0) * 0.55
    smile += 0.45 * ramp(t, T['f5'] + 0.9, T['f5'] + 1.2)
    sad = ramp(t, T['f6'] - 0.5, T['f6'] + 0.1) * (1 - ramp(t, E['f6'] + 0.9, E['f6'] + 1.3))
    curve = lerp(smile, -0.75, sad)
    look = 0.0
    for t0, d in ((E['f4'] + 0.75, -1), (E['f4'] + 1.35, 1)):
        look += d * bump(t, t0, t0 + 0.6, 0.15)
    gig = E['f5'] + 0.15
    bob = -10 * abs(math.sin((t - gig) * math.pi * 3.2)) * bump(t, gig, gig + 0.95, 0.1) if gig < t < gig + 0.95 else 0
    y += bob + 12 * sad
    blink = 1.0
    for t0 in (E['f4'] + 0.35, E['f5'] + 1.5, T['f6'] + 2.0, E['f6'] + 1.5):
        if abs(t - t0) < 0.09: blink = 0.12
    ex = 74 * sp - 6 * sad; ey = -34 * sp + 5 * sad
    r = lerp(speak_r(t), 13, sp)
    for s in (-1, 1):
        c.save(); c.translate(x + s * ex + look * 16, y + ey); c.scale(1, blink)
        dot(c, 0, 0, r, a=a); c.restore()
        if sp < 0.02: break
    if ln > 0 and lna > 0:
        hw = 62; my = y + 52
        p = skia.Path(); x0 = x - hw + look * 9
        p.moveTo(x0, my - curve * 8); x1 = x0 + 2 * hw * ln
        p.quadTo(x0 + hw * ln, my - curve * 8 + curve * 62 * ln, x1, my - curve * 8)
        c.drawPath(p, paint(a=a * lna, Style=skia.Paint.kStroke_Style, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap))
def s5(c, t):
    k = 1 + 0.7 * ramp(t, T['f2'], T['f2'] + 0.6) * (1 - ramp(t, T['g1'] + 0.2, T['g1'] + 0.9))
    c.save(); c.translate(CX, CY); c.scale(k, k); face(c, t, 0, 0); c.restore()

# ---------------------------------------------------------------- S6 story
ST0 = E['g1'] + 0.4
DT = 1 / 120
def _key(tau, keys):
    """piecewise smooth interpolation of (time, value...) keys"""
    if tau <= keys[0][0]: return np.array(keys[0][1:], float)
    for a, b in zip(keys, keys[1:]):
        if tau <= b[0]:
            k = ss((tau - a[0]) / (b[0] - a[0])); return lerp(np.array(a[1:], float), np.array(b[1:], float), k)
    return np.array(keys[-1][1:], float)
# story beats (seconds into the drama); the score reads these too
SK = dict(play=1.2, enter=5.4, hide=7.0, lunge1=9.0, lunge2=11.6, feint=13.3, lunge3=14.2, loom0=15.1, loom1=17.9, boo=18.5, turn=19.6,
          gone=21.1, peek=22.0, loop=24.3, nestle=26.0, rest=27.2)
NEST = np.array([730.0, 570.0])
RD0, RL0_, TRL = 30.0, 21.0, 135.0          # radii of the two dots, half-length of the triangle
GR = 72.0                                   # how far in front of the little one the white dot stands guard
CD = GR + RD0 + TRL - 6                     # triangle distance at which its tip meets the guard
PULSE = (15.42, 16.22, 17.02)               # the bully pushes in three times
GIVE = 23.0                                 # how much ground the white one loses to each shove
SHV = [GR - GIVE * (n + 1) + RD0 + TRL * s_ - 4 for n, s_ in enumerate((1.17, 1.34, 1.5))]
# the triangle, in polar coordinates around the nest: (time, angle in degrees, distance)
TRI_POLAR = [(0, -5, 1700), (5.0, -5, 1700), (5.4, -5, 950), (6.3, -5, 560), (7.9, -9, 430), (8.7, -9, 430), (8.87, -9, 468), (9.0, -9, CD), (9.25, -9, CD + 48),
             (9.9, -14, 340), (10.42, -82, 262), (10.95, -150, 330), (11.3, -150, 330), (11.47, -150, 366), (11.6, -150, CD), (11.85, -150, CD + 48), (12.5, -142, 330),
             (13.3, -96, 275), (13.95, 38, 320), (14.07, 40, 350), (14.2, 40, CD + 4), (14.45, 40, CD + 50), (15.1, 28, 345),
             # three separate shoves, each a little bigger, with a breath between; then stillness; then it is thrown back
             (15.35, 27, 362), (15.6, 26, SHV[0]), (15.9, 25, SHV[0] + 20), (16.15, 20, SHV[0] + 30), (16.4, 16, SHV[1]), (16.7, 15, SHV[1] + 22), (16.95, 10, SHV[1] + 32),
             (17.2, 7, SHV[2]), (18.5, 6, SHV[2]), (18.6, 6, SHV[2]), (18.64, 6, SHV[2] + 62), (19.1, 6, 400), (19.6, 9, 440), (20.1, 6, 480), (21.1, 2, 1400)]
TRI_SC = [(0, 1.0), (15.35, 1.0), (15.6, 1.17), (16.15, 1.17), (16.4, 1.34), (16.95, 1.34), (17.2, 1.5), (18.62, 1.5), (19.1, 0.9), (21.1, 0.85)]
IMPULSE = [(9.0, -1.6), (11.6, -1.6), (14.2, -1.7), (18.5, 1.3)]      # on the white dot, along nest -> triangle
FLINCH = [(9.0, 1), (11.6, 1), (13.3, 0.5), (14.2, 1.2)]              # on the little one, away from the triangle
def _unit(v):
    n = math.hypot(v[0], v[1]); return v / n if n > 1e-6 else np.array([1.0, 0.0])
def _sim():
    n = int(45 / DT); D = np.zeros((n, 5)); L = np.zeros((n, 3)); TR = np.zeros((n, 4))
    d = np.array([CX, CY]); dv = np.zeros(2); l = np.array([1750.0, 560.0]); lv = np.zeros(2); ang = math.pi
    prev = -1.0; dfin = None; ufin = None; hist = []
    for i in range(n):
        tau = i * DT
        pa_, pd_ = _key(tau, TRI_POLAR); sc = _key(tau, TRI_SC)[0]
        u = np.array([math.cos(math.radians(pa_)), math.sin(math.radians(pa_))]); tr = NEST + pd_ * u
        perp = np.array([-u[1], u[0]])
        hopd = hopl = 0.0
        # ---- play: the little one runs a figure of eight, the white one chases where it was a moment ago
        ph = 1.9 * max(tau - 0.9, 0)
        lplay = np.array([800 + 190 * math.sin(ph), 530 + 80 * math.sin(2 * ph)])
        hist.append(lplay)
        dplay = hist[max(0, i - int(0.42 / DT))] + np.array([0.0, 6.0])
        if tau < 1.2: dplay = lerp(np.array([CX, CY]), dplay, ss(tau / 1.2))
        k7 = ss((tau - 4.6) / 0.8)                                    # they stop: something is coming
        dplay = lerp(dplay, NEST + (40.0, 3.0), k7); lplay = lerp(lplay, NEST + (125.0, -30.0), k7)
        fear = ss((tau - SK['enter'] - 0.9) / 0.4) * (1 - ss((tau - 19.2) / 1.5))
        press = sum(ss((tau - p) / 0.16) for p in PULSE)
        if tau < SK['hide']:
            dt_, lt = dplay, lplay
            hopd = -11 * abs(math.sin(tau * math.pi * 2.3)) * (1 - k7) * ss((tau - 1.0) / 0.6)
            hopl = -15 * abs(math.sin(tau * math.pi * 3.1 + 1)) * (1 - k7)
            if SK['enter'] + 0.25 < tau < SK['enter'] + 0.75:         # both start
                hopd = hopl = -14 * math.sin((tau - SK['enter'] - 0.25) / 0.5 * math.pi)
        else:
            gk = ss((tau - SK['hide'] - 0.15) / 0.5)
            rad = GR - GIVE * press + (3 * GIVE - 20) * ss((tau - SK['boo'] + 0.05) / 0.33)
            guard = NEST + rad * u
            if tau >= SK['turn'] + 0.5:
                if dfin is None: dfin = guard.copy(); ufin = u.copy()
                guard = dfin
            dt_ = lerp(dplay, guard, gk)
            # the little one hides on the far side, peeks round between attacks, ducks back
            pk_ = 34 * (bump(tau, 9.85, 10.75, 0.3) - bump(tau, 12.5, 13.2, 0.25))
            hide = NEST - (22 + 9 * press) * u + pk_ * perp
            kd = ss((tau - SK['hide']) / 0.35)
            lt = lerp(lplay, hide, kd) + np.array([0.0, -62.0]) * math.sin(math.pi * kd)        # darts round, not through
            if dfin is not None: lt = lerp(lt, dfin - 5 * ufin, ss((tau - SK['gone'] - 0.1) / 0.5))      # tucks right in behind
            if dfin is not None and tau >= SK['peek']:
                pf = np.array([-ufin[1], ufin[0]]); W_ = dfin
                Bh = W_ - 5 * ufin
                p1 = W_ + 27 * ufin - 8 * pf; p2 = W_ + 92 * ufin + 14 * pf
                tp = tau - SK['peek']
                k1 = ss(tp / 0.6) * (1 - ss((tp - 1.0) / 0.12))                        # a slow sliver, hold, snap back
                k2 = ss((tp - 1.5) / 0.4)                                             # then right out, and stay
                lt = Bh + (p1 - Bh) * k1 + (p2 - Bh) * k2
                if tau >= SK['loop']:
                    rel = p2 - W_; a0 = math.atan2(rel[1], rel[0]); r0 = math.hypot(rel[0], rel[1])
                    aend = math.atan2(17, -19)
                    a1 = a0 + ((aend - a0) % (2 * math.pi)) - 4 * math.pi
                    x_ = clamp((tau - SK['loop']) / (SK['rest'] - SK['loop'])); kk = x_ * x_ * (3 - 2 * x_) * 0.5 + 0.5 * (1 - (1 - x_) ** 2)
                    a = lerp(a0, a1, kk); r = lerp(lerp(r0, 84, ss((tau - SK['loop']) / 0.5)), RD0 + RL0_ - 3, ss((tau - SK['nestle']) / (SK['rest'] - SK['nestle'])))
                    a += 0.22 * math.sin((tau - SK['rest']) * 0.8) * ss((tau - SK['rest']) / 2)       # at rest it keeps fidgeting
                    lt = W_ + r * np.array([math.cos(a), math.sin(a)])
                    hopl = -12 * abs(math.sin((tau - SK['loop']) * math.pi * 3.2)) * (1 - ss((tau - SK['nestle'] + 0.4) / 0.6))
                    hopl += -7 * max(0.0, math.sin((tau - SK['rest']) * 2 * math.pi / 3.1)) ** 6 * ss((tau - SK['rest'] - 1) / 1)
        # ---- tremble: stops dead just before the white one has had enough
        still = 1 - ss((tau - SK['loom1']) / 0.15)
        trd = ss((tau - 15.4) / 1.0) * 1.8 * still + 4.0 * bump(tau, SK['boo'] - 0.4, SK['boo'] + 0.02, 0.1)
        trl = (ss((tau - SK['enter'] - 0.9) / 0.2) * 3.2 + ss((tau - 15.3) / 1.0) * 1.6) * (0.45 + 0.55 * still) * (1 - ss((tau - SK['boo']) / 0.3))
        # ---- springs
        wd, zd = 17, 0.62
        wl, zl = (22, 0.55) if tau < SK['peek'] else (30, 0.78) if tau < SK['loop'] else (34, 0.8)
        for (imp_t, amt) in IMPULSE:
            if prev < imp_t <= tau: dv += u * 470 * amt
        for (imp_t, amt) in FLINCH + [(p, 0.7) for p in PULSE]:
            if prev < imp_t <= tau: lv += -u * 520 * amt
        prev = tau
        dv += (wd * wd * (dt_ - d) - 2 * zd * wd * dv) * DT; d = d + dv * DT
        lv += (wl * wl * (lt - l) - 2 * zl * wl * lv) * DT; l = l + lv * DT
        if tau < 0.85:                                                 # it runs in from the right edge
            e_ = 1 - (1 - clamp(tau / 0.8)) ** 2.2; l = lerp(np.array([1560.0, 470.0]), lplay, e_); lv = np.zeros(2)
        rest = ss((tau - SK['rest']) / 1.5)
        sway = rest * np.array([6 * math.sin(tau * 1.1), 2.5 * math.sin(tau * 0.7)]); breath = 1 + 0.07 * rest * math.sin((tau - SK['rest']) * 2 * math.pi / 3.4)
        jd = trd * np.array([math.sin(tau * 2 * math.pi * 11), math.sin(tau * 2 * math.pi * 13 + 1)])
        jl = trl * np.array([math.sin(tau * 2 * math.pi * 12 + 2), math.sin(tau * 2 * math.pi * 9.5)])
        sw = ss((tau - SK['boo'] + 0.05) / 0.33)
        swell = (0.5 * sw + 0.32 * bump(tau, SK['boo'] + 0.02, SK['boo'] + 0.62, 0.2)) * (1 - ss((tau - 20.1) / 1.6))
        rd = RD0 * (1 - 0.05 * press * (1 - sw) + swell) * breath
        rl = RL0_ * (1 - 0.22 * fear) * breath
        # squash along the line of attack: a hit rings, a push holds
        sq = 0.0
        for (imp_t, amt) in IMPULSE[:3]:
            if tau >= imp_t: sq += 0.30 * math.exp(-(tau - imp_t) / 0.09) * math.cos((tau - imp_t) * 34)
        sq += 0.03 * press * (1 - sw) + sum(0.16 * bump(tau, p, p + 0.45, 0.1) for p in PULSE)
        sag = 6 * ss((tau - 20.8) / 1.0) * (1 - ss((tau - SK['peek'] - 1.1) / 0.8))
        D[i] = (*(d + jd + sway + (0, hopd + sag)), rd, sq, math.atan2(u[1], u[0])); L[i] = (*(l + jl + sway + (0, hopl)), rl)
        # ---- triangle heading: at the nest until it loses its nerve, then away
        to_n = math.atan2(NEST[1] - tr[1], NEST[0] - tr[0])
        if tau < SK['boo'] + 0.15: want = to_n; rate = 14
        elif tau < SK['turn']: want = to_n + 0.28 * math.sin((tau - SK['boo']) * 13); rate = 12
        else: want = -0.05; rate = 3.2
        dA = (want - ang + math.pi) % (2 * math.pi) - math.pi
        ang += dA * min(1, rate * DT)
        TR[i] = (*tr, ang, sc)
    return D, L, TR
SIM = _sim()
def story(tau):
    i = int(clamp(tau, 0, 44.9) / DT)
    return SIM[0][i], SIM[1][i], SIM[2][i]
CAM = 1.5; CAMC = (800.0, 522.0)
YEL = (255, 214, 64); RED = (232, 62, 48)
def draw_tri(c, x, y, ang, sc, a=1.0):
    p = skia.Path(); Lh, Bh = TRL * sc, 73 * sc
    p.moveTo(Lh, 0); p.lineTo(-Lh * 0.62, Bh); p.lineTo(-Lh * 0.62, -Bh); p.close()
    c.save(); c.translate(x, y); c.rotate(math.degrees(ang))
    c.drawPath(p, paint(RED, a, PathEffect=skia.CornerPathEffect.Make(6))); c.restore()
# ---- the blind spot: right eye on the white dot, the little one drifts away to the right and falls into the hole
BS0 = T['m1'] - 0.3; BSD0 = E['m3'] + 0.3; BSD1 = T['m6'] - 0.4
BSF = (250.0, 500.0); BSY = 552.0
S6_END = T['j1'] + 1.3
def s6(c, t):
    tau = t - ST0
    D, L, TR = story(tau)
    k = ramp(t, ST0 - 0.2, ST0 + 1.8)
    z = lerp(R0 / RD0, CAM, k); cc = (lerp(CX, CAMC[0], k), lerp(CY, CAMC[1], k))
    pk = ramp(tau, SK['rest'] - 0.5, SK['rest'] + 4.5)          # slow push-in on the pair at rest
    z = lerp(z, 2.1, pk); cc = (lerp(cc[0], D[0] + 6, pk), lerp(cc[1], D[1] + 2, pk))
    c.save(); c.translate(CX, CY); c.scale(z, z); c.translate(-cc[0], -cc[1])
    draw_tri(c, TR[0], TR[1], TR[2], TR[3])
    c.restore()
    scr = lambda p: np.array([CX + (p[0] - cc[0]) * z, CY + (p[1] - cc[1]) * z])
    dp, lp = scr(D), scr(L); dr, lr = D[2] * z * (1 + 0.38 * TL.env(t) * (1 - k)), L[2] * z
    kb = ramp(t, BS0, BS0 + 1.8)
    glow_l = 1 - kb
    if kb > 0:
        p_ = clamp((t - BSD0) / (BSD1 - BSD0)); f_ = 1 - abs(2 * p_ - 1)        # out and back
        x_ = BSF[0] + 310.0 * math.exp(math.log(1630 / 310) * f_)                 # constant angular speed at any viewing distance
        home = ramp(t, T['m6'] - 0.1, T['m6'] + 1.3)
        ly_ = lerp(np.array([x_, BSF[1] + 0.094 * (x_ - BSF[0])]), np.array([BSF[0] + 62, BSF[1] + 26]), home)
        dp = lerp(dp, np.array(BSF), kb); lp = lerp(lp, ly_, kb)
        dr = lerp(dr, R0 * (1 + 0.12 * TL.env(t)), kb); lr = lerp(lr, 21.0, kb)
        glow_l = max(glow_l, home); glow_d = max(1 - kb, home)
        kc = ramp(t, E['m6'] + 0.3, E['m6'] + 2.7)                  # both glide to the centre, the little one circling
        ctr = np.array([CX, FIXY]); off = lp - dp; ar = 2 * math.pi * kc; ca_, sa_ = math.cos(ar), math.sin(ar)
        off = np.array([off[0] * ca_ - off[1] * sa_, off[0] * sa_ + off[1] * ca_]) * (1 + 0.5 * math.sin(math.pi * kc))
        dp = lerp(dp, ctr, kc); lp = dp + off - np.array([0.0, 26.0 * abs(math.sin(kc * math.pi * 4)) * (1 - kc)])
        kt = ramp(t, T['j1'] + 0.1, T['j1'] + 0.7); lp = lerp(lp, dp, kt); lr = lerp(lr, 4.0, ramp(t, T['j1'] + 0.4, T['j1'] + 0.8))   # the little one tucks in behind
        dr = lerp(dr, 6.0, ramp(t, T['j1'] + 0.5, T['j1'] + 1.25))         # and the white one becomes the last fixation dot
        la = 1 - ramp(t, T['j1'] + 0.75, T['j1'] + 0.95)
    else: la = 1.0; glow_d = 1.0
    if 0 < tau < 0.95:                                               # a short trail while it runs in
        for g_, ga in ((0.05, 0.4), (0.1, 0.2), (0.15, 0.1)):
            Lg = story(max(tau - g_, 0))[1]; pg = scr(Lg); dot(c, pg[0], pg[1], lr, rgb=YEL, a=ga * (1 - tau / 0.95), glow=0)
    dot(c, lp[0], lp[1], lr, rgb=YEL, a=la * ramp(tau, 0.0, 0.3), glow=glow_l)
    c.save(); c.translate(dp[0], dp[1]); c.rotate(math.degrees(D[4])); c.scale(1 - D[3], 1 + 0.6 * D[3]); dot(c, 0, 0, dr, glow=glow_d); c.restore()

# ---------------------------------------------------------------- S8 the last face: an afterimage on an empty screen
LF0 = S6_END; SW2 = E['h4'] + 0.5; LF_FADE = E['k3'] + 3.0
WARM = np.array([255, 238, 176.0]); GREYT = np.array([214, 214, 214.0]); INK = (20, 30, 150)
FIXY = CY + 12
def field_col(t):
    b = bg(t)
    if t < SW2:
        return lerp(b, WARM, ramp(t, LF0, LF0 + 1.2))
    return lerp(GREYT, b, ramp(t, LF_FADE, LF_FADE + 1.6))
def s8(c, t):
    if t < SW2:
        a = ramp(t, LF0 + 0.3, LF0 + 1.2)
        for s in (-1, 1): c.drawCircle(CX + s * 190, CY - 110, 56, paint(INK, a))
        p = skia.Path(); p.moveTo(CX - 210, CY + 130); p.quadTo(CX, CY + 320, CX + 210, CY + 130)
        c.drawPath(p, paint(INK, a, Style=skia.Paint.kStroke_Style, StrokeWidth=38, StrokeCap=skia.Paint.kRound_Cap))
    if t < SW2:
        fa = ramp(t, LF0, LF0 + 0.6)
        c.drawCircle(CX, FIXY, 14, paint((0, 0, 0), fa)); c.drawCircle(CX, FIXY, 6, paint())

# ---------------------------------------------------------------- S7 title, credits, PS
TI0 = E['k3'] + 4.0
TITLE = 'a f\u0131lm by you'
def title_geom():
    f = font(ITA, 190); w = f.measureText(TITLE); x0 = CX - w / 2 - 10; y = 600
    xi = x0 + f.measureText('a f'); wi = f.measureText('\u0131')
    # tittle sits above the dotless i, shifted right by the italic slant
    gi = f.textToGlyphs('i'); bi = f.getBounds(gi)[0]
    return f, x0, y, (x0 + 281, y - 139), (x0 + w + 14, y - 9)
CRED = [('motion', 'you'), ('yellow', 'you'), ('colour', 'you'), ('shadow', 'you'), ('up', 'you'),
        ('someone to care about', 'you'), ('the gap in your eye', 'painted over by you'), ('the smile on an empty screen', 'you'), ('light', 'your screen'), ('thirty stills a second', 'the film')]
TI_OUT = TI0 + 6.6; CR0 = TI0 + 7.8; CR_OUT = T['i1'] - 1.6
PS_W = E['i1'] - 1.05; END0 = E['i2'] + 5.0
def s7(c, t):
    f, x0, y, pd, pl = title_geom()
    D = (CX, FIXY); L = (W + 60.0, 820.0)
    k = ramp(t, TI0, TI0 + 1.5)
    ta = ramp(t, TI0 + 0.9, TI0 + 2.2) * (1 - ramp(t, TI_OUT, TI_OUT + 1.0))
    text(c, TITLE, x0, y, f, a=ta, align='l')
    back = ramp(t, TI_OUT + 0.2, TI_OUT + 1.4)            # dot returns to centre-top for credits / PS
    home = (CX, 130)
    dx = lerp(lerp(D[0], pd[0], k), home[0], back); dy = lerp(lerp(D[1], pd[1], k), home[1], back)
    dy -= 60 * math.sin(math.pi * k) * (1 - back)
    kl = ramp(t, TI0 + 0.35, TI0 + 1.9)
    lx = lerp(L[0], pl[0], kl); ly = lerp(L[1], pl[1], kl) - 90 * math.sin(math.pi * kl)
    la = 1 - ramp(t, TI_OUT, TI_OUT + 1.0)
    dot(c, lx, ly, 13, rgb=YEL, a=la)
    ps = ramp(t, T['i1'] - 0.9, T['i1'] - 0.2)
    dx, dy = lerp(dx, CX, ps), lerp(dy, CY, ps)
    dot(c, dx, dy, lerp(lerp(5, 12, k), speak_r(t), back), a=ramp(t, TI0, TI0 + 0.5))
    # credits
    fa = font(ROM, 40); fb = font(ITA, 58)
    for i, (lab, who) in enumerate(CRED):
        a = ramp(t, CR0 + i * 0.42, CR0 + i * 0.42 + 0.6) * (1 - ramp(t, CR_OUT, CR_OUT + 0.9))
        yy = 226 + i * 63
        if i >= 8: yy += 22
        text(c, lab.upper(), CX + 114, yy, fa, a=a * 0.85, align='r', track=8)
        for j in range(3): c.drawCircle(CX + 150 + j * 20, yy - 10, 2.2, paint(a=a * 0.55))
        text(c, who, CX + 226, yy + 3, fb, a=a, align='l')
    a = ramp(t, CR0 + 4.4, CR0 + 5.2) * (1 - ramp(t, CR_OUT, CR_OUT + 0.9))
    text(c, 'photograph   Red tulips under blue sky, Aaron Burden (CC0)   ·   voice   Kokoro TTS', CX, 958, font(ROM, 44), a=a * 0.8, track=1)
    text(c, 'everything else   code, written by Claude', CX, 1016, font(ROM, 44), a=a * 0.8, track=1)

SCENES = [(S0_END, 's0'), (S1_END, 's1'), (S2_END, 's2'), (S3_END, 's3'), (S4_END, 's4'), (S5_END, 's5'), (S6_END, 's6'), (TI0, 's8'), (1e9, 's7')]
def frame(t):
    arr = np.empty((H, W, 4), np.uint8)
    b = bg(t) if t < LF0 else field_col(t)
    arr[:, :, 0] = int(b[0]); arr[:, :, 1] = int(b[1]); arr[:, :, 2] = int(b[2]); arr[:, :, 3] = 255
    if t >= PS_W:                                   # PS: left half shows the opening colour
        k = ramp(t, PS_W, PS_W + 0.9)
        arr[:, :int(CX * k), :3] = BG0.astype(np.uint8)
    surf = skia.Surface(arr); c = surf.getCanvas()
    name = next(n for (te, n) in SCENES if t < te)
    if name == 's0': s0(c, t)
    elif name == 's1': s1(arr, c, t)
    elif name == 's2': s2(arr, c, t)
    elif name == 's3': s3(arr, c, t)
    elif name == 's4': s4(c, t)
    elif name == 's5': s5(c, t)
    elif name == 's6': s6(c, t)
    elif name == 's8': s8(c, t)
    else: s7(c, t)
    stamp(c, t, T['a7'] + 1.0, 'motion'); stamp(c, t, E['b5'] + 2.2, 'yellow', dur=2.6); stamp(c, t, AOUT + 0.9, 'colour', dur=2.6); stamp(c, t, S3_OUT + 0.1, 'shadow', dur=2.2); stamp(c, t, E['e4'] + 0.5, 'up', dur=2.6); stamp(c, t, E['i2'] + 0.3, 'not noticing', who='also you', dur=3.2)
    surf.flushAndSubmit()
    out = arr[:, :, :3]
    if t < 1.2 or t > END0:
        k = ramp(t, 0.2, 1.2) * (1 - ramp(t, END0, END0 + 1.6))
        out = (out.astype(np.float32) * k).astype(np.uint8)
    return out
