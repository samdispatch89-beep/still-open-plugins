"""Drawing primitives: text, silhouettes, buildings, textures."""
import math, functools
import numpy as np, cv2, cairocffi as cairo
from eng import *

# ---------------------------------------------------------------- text
def font(ctx, family, size, bold=False, italic=False):
    ctx.select_font_face(family, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text(ctx, s, x, y, family='Cormorant Garamond', size=40, color=(1, 1, 1, 1), align=0.0, bold=False, italic=False,
         spacing=0.0, upto=None):
    """Draw text with baseline y; align 0=left,0.5=center,1=right. spacing in em. upto = number of chars to show."""
    font(ctx, family, size, bold, italic)
    if spacing == 0:
        tw = ctx.text_extents(s)[4]
    else:
        tw = sum(ctx.text_extents(ch)[4] for ch in s) + spacing * size * (len(s) - 1)
    ctx.set_source_rgba(*color)
    cx = x - tw * align
    shown = s if upto is None else s[:max(0, int(upto))]
    if spacing == 0:
        ctx.move_to(cx, y); ctx.show_text(shown)
    else:
        for ch in shown:
            ctx.move_to(cx, y); ctx.show_text(ch); cx += ctx.text_extents(ch)[4] + spacing * size
    ctx.new_path()
    return tw

def text_width(ctx, s, family, size, bold=False, italic=False, spacing=0.0):
    font(ctx, family, size, bold, italic)
    if spacing == 0: return ctx.text_extents(s)[4]
    return sum(ctx.text_extents(ch)[4] for ch in s) + spacing * size * (len(s) - 1)

def wrap_lines(ctx, s, family, size, maxw, italic=False):
    font(ctx, family, size, italic=italic); words = s.split(); lines = []; cur = ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if ctx.text_extents(t)[4] > maxw and cur: lines.append(cur); cur = w_
        else: cur = t
    if cur: lines.append(cur)
    return lines

# ---------------------------------------------------------------- shapes
def poly(ctx, pts, close=True):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    if close: ctx.close_path()

def soft_disc(r, color=(1, 1, 1), falloff=2.0, size=None):
    s = size or int(r * 2)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.sqrt((xx - s / 2 + 0.5) ** 2 + (yy - s / 2 + 0.5) ** 2) / (s / 2)
    a = np.clip(1 - d, 0, 1) ** falloff
    return rgba_from(a, color)

def glow_img(size, color, falloff=2.2, core=0.0):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size / 2)
    a = np.clip(1 - d, 0, 1) ** falloff + core * np.clip(1 - d * 6, 0, 1)
    return rgba_from(np.clip(a, 0, 1), color)

def cone_img(w, h, color, spread=0.35, falloff=1.3, soft=0.25):
    """Light cone from top-center pointing down, as additive image."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = yy / h
    half = (0.02 + spread * t) * w
    dx = np.abs(xx - w / 2) / np.maximum(half, 1)
    edge = np.clip((1 - dx) / soft, 0, 1)
    a = edge * (1 - t) ** falloff * np.clip(t * 8, 0, 1)
    return rgba_from(a, color)

# ---------------------------------------------------------------- silhouette people
def limb(ctx, pts, w):
    ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.stroke()

def capsule(ctx, p0, p1, r0, r1):
    x0, y0 = p0; x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy) or 1e-3
    nx, ny = -dy / d, dx / d
    poly(ctx, [(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)])
    ctx.fill()
    ctx.arc(x0, y0, r0, 0, 2 * math.pi); ctx.fill(); ctx.arc(x1, y1, r1, 0, 2 * math.pi); ctx.fill()

def figure(ctx, x, y, h, phase=None, hat='top', coat=0.55, lean=0.0, arms=None, legs=None, color=(0, 0, 0, 1),
           facing=1, slump=0.0, umbrella=False, bulk=1.0, cap=False, head_tilt=0.0):
    """Silhouette with feet at (x,y), height h. phase = walk cycle (radians) or None.
    arms: ((shoulder, elbow), (shoulder, elbow)) radians from hanging, + = forward.
    legs: ((hip, knee), (hip, knee)); knee + = bend back. facing 1 right / -1 left. slump 0..1 hunches."""
    ctx.set_source_rgba(*color)
    f = facing
    def P(dx, dy): return (x + f * dx, y + dy)
    walk = phase is not None
    if legs is None:
        if not walk: legs = ((0.04, 0.02), (-0.03, 0.02))
        else:
            s_, c_ = math.sin(phase), math.cos(phase)
            legs = ((0.38 * s_, 0.12 + 0.6 * max(0, c_) ** 1.5), (-0.38 * s_, 0.12 + 0.6 * max(0, -c_) ** 1.5))
    bob = -0.015 * h * abs(math.sin(phase)) if walk else 0
    hip = (lean * 0.03 * h, -0.5 * h + bob + 0.01 * h * slump)
    th, sh_ = 0.235 * h, 0.235 * h
    for i, (ha, ka) in enumerate(legs):
        k = (hip[0] + math.sin(ha) * th, hip[1] + math.cos(ha) * th)
        a = (k[0] + math.sin(ha - ka) * sh_, k[1] + math.cos(ha - ka) * sh_)
        capsule(ctx, P(*hip), P(*k), 0.045 * h * bulk, 0.032 * h * bulk)
        capsule(ctx, P(*k), P(*a), 0.032 * h * bulk, 0.02 * h * bulk)
        # shoe
        ctx.save(); ctx.translate(*P(a[0] + 0.03 * h, a[1] + 0.012 * h)); ctx.rotate(f * (ha - ka) * 0.5)
        ctx.scale(0.055 * h, 0.022 * h); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    # torso around hip
    ang = lean * 0.18 + slump * 0.55
    def T(dx, dy):  # torso-local (dx right, dy up from hip) rotated by ang (forward lean)
        ca, sa = math.cos(ang), math.sin(ang)
        return P(hip[0] + dx * ca + dy * sa, hip[1] - dy * ca + dx * sa)
    sw, ww, hw = 0.118 * h * bulk, 0.075 * h * bulk, 0.085 * h * bulk
    tl = 0.31 * h
    ctx.move_to(*T(-hw, 0))
    ctx.curve_to(*T(-ww * 1.05, tl * 0.35), *T(-sw * 1.02, tl * 0.7), *T(-sw * 0.92, tl * 0.98))
    ctx.curve_to(*T(-sw * 0.5, tl * 1.06), *T(sw * 0.5, tl * 1.06), *T(sw * 0.95, tl * 0.98))
    ctx.curve_to(*T(sw * 1.05, tl * 0.7), *T(ww * 1.15, tl * 0.4), *T(hw, 0))
    ctx.close_path(); ctx.fill()
    if coat > 0:
        cl = coat * 0.5 * h
        sw2 = (0.04 * h * math.sin(phase)) if walk else 0
        ctx.move_to(*T(-hw * 1.05, tl * 0.25))
        ctx.curve_to(*T(-hw * 1.2, 0), *T(-hw * 1.5 + sw2 * 0.5, -cl * 0.6), *T(-hw * 1.55 + sw2, -cl))
        ctx.line_to(*T(hw * 1.65 + sw2, -cl))
        ctx.curve_to(*T(hw * 1.5 + sw2 * 0.5, -cl * 0.6), *T(hw * 1.3, 0), *T(hw * 1.1, tl * 0.25))
        ctx.close_path(); ctx.fill()
        # collar
        poly(ctx, [T(-sw * 0.55, tl * 1.0), T(sw * 0.55, tl * 1.0), T(sw * 0.3, tl * 1.12), T(-sw * 0.35, tl * 1.12)]); ctx.fill()
    # neck + head
    nb = T(0.01 * h, tl * 1.0)
    hd = 0.068 * h
    ha_ = ang * 0.6 + head_tilt + slump * 0.35
    hc = (nb[0] + f * (0.012 * h + math.sin(ha_) * 0.07 * h), nb[1] - math.cos(ha_) * 0.075 * h)
    capsule(ctx, nb, hc, 0.033 * h, 0.03 * h)
    ctx.save(); ctx.translate(*hc); ctx.scale(f, 1); ctx.rotate(ha_)
    ctx.save(); ctx.scale(hd * 0.95, hd * 1.12); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    poly(ctx, [(hd * 0.75, -hd * 0.25), (hd * 1.18, hd * 0.2), (hd * 0.85, hd * 0.35)]); ctx.fill()   # nose
    poly(ctx, [(hd * 0.55, hd * 0.6), (hd * 0.85, hd * 0.75), (hd * 0.3, hd * 1.05)]); ctx.fill()     # chin
    if hat == 'top':
        ctx.save(); ctx.translate(0, -hd * 0.78); ctx.scale(hd * 1.55, hd * 0.18); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.move_to(-hd * 0.9, -hd * 0.8); ctx.line_to(-hd * 1.0, -hd * 2.55); ctx.curve_to(-hd * 0.3, -hd * 2.68, hd * 0.5, -hd * 2.68, hd * 1.05, -hd * 2.55)
        ctx.line_to(hd * 0.95, -hd * 0.8); ctx.close_path(); ctx.fill()
    elif hat == 'bowler':
        ctx.save(); ctx.translate(0, -hd * 0.75); ctx.scale(hd * 1.45, hd * 0.2); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.save(); ctx.translate(0, -hd * 0.8); ctx.scale(hd * 0.98, hd * 0.95); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
    elif hat == 'cap':
        ctx.save(); ctx.translate(0, -hd * 0.55); ctx.scale(hd * 1.05, hd * 0.75); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
        poly(ctx, [(0, -hd * 0.62), (hd * 1.75, -hd * 0.45), (hd * 1.65, -hd * 0.3), (0, -hd * 0.38)]); ctx.fill()
    elif hat == 'wide':
        ctx.save(); ctx.translate(0, -hd * 0.72); ctx.scale(hd * 2.1, hd * 0.25); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
        ctx.save(); ctx.translate(0, -hd * 0.8); ctx.scale(hd * 0.95, hd * 0.9); ctx.arc(0, 0, 1, math.pi, 2 * math.pi); ctx.restore(); ctx.fill()
    elif hat == 'hair':
        ctx.save(); ctx.translate(-hd * 0.1, -hd * 0.3); ctx.scale(hd * 1.05, hd * 0.95); ctx.arc(0, 0, 1, math.pi * 0.95, 2.1 * math.pi); ctx.restore(); ctx.fill()
    elif hat == 'knot':   # hair pulled up into a knot at the crown/back
        ctx.save(); ctx.translate(-hd * 0.1, -hd * 0.3); ctx.scale(hd * 1.05, hd * 0.95); ctx.arc(0, 0, 1, math.pi * 0.95, 2.1 * math.pi); ctx.restore(); ctx.fill()
        ctx.save(); ctx.translate(-hd * 0.75, -hd * 0.95); ctx.scale(hd * 0.42, hd * 0.36); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); ctx.fill()
    elif hat == 'long':   # long hair down the back
        ctx.save(); ctx.translate(-hd * 0.1, -hd * 0.3); ctx.scale(hd * 1.05, hd * 0.95); ctx.arc(0, 0, 1, math.pi * 0.95, 2.1 * math.pi); ctx.restore(); ctx.fill()
        ctx.move_to(-hd * 0.95, -hd * 0.3); ctx.curve_to(-hd * 1.25, hd * 0.8, -hd * 1.2, hd * 1.8, -hd * 0.9, hd * 2.6)
        ctx.line_to(-hd * 0.35, hd * 2.4); ctx.curve_to(-hd * 0.55, hd * 1.4, -hd * 0.3, hd * 0.6, -hd * 0.2, 0); ctx.close_path(); ctx.fill()
    elif hat == 'hood':   # monk's cowl
        ctx.save(); ctx.translate(-hd * 0.15, -hd * 0.15); ctx.scale(hd * 1.25, hd * 1.3); ctx.arc(0, 0, 1, math.pi * 0.55, 2.15 * math.pi); ctx.restore(); ctx.fill()
        poly(ctx, [(-hd * 1.2, 0), (-hd * 0.2, hd * 1.4), (-hd * 1.5, hd * 1.6)]); ctx.fill()
    ctx.restore()
    # arms
    if arms is None:
        if not walk: arms = ((0.06, 0.12), (-0.04, 0.1))
        else:
            s_ = math.sin(phase); arms = ((-0.32 * s_, 0.22 + 0.15 * max(0, -s_)), (0.32 * s_, 0.22 + 0.15 * max(0, s_)))
    shp = T(0, tl * 0.93)
    hands = []
    for (sa, ea) in arms:
        sa2 = sa + ang * 0.3
        e = (shp[0] + f * math.sin(sa2) * 0.17 * h, shp[1] + math.cos(sa2) * 0.17 * h)
        w_ = (e[0] + f * math.sin(sa2 + ea) * 0.15 * h, e[1] + math.cos(sa2 + ea) * 0.15 * h)
        capsule(ctx, shp, e, 0.036 * h * bulk, 0.026 * h * bulk)
        capsule(ctx, e, w_, 0.026 * h * bulk, 0.018 * h * bulk)
        ctx.arc(w_[0] + f * math.sin(sa2 + ea) * 0.025 * h, w_[1] + math.cos(sa2 + ea) * 0.025 * h, 0.022 * h, 0, 2 * math.pi); ctx.fill()
        hands.append(w_)
    if umbrella:
        hx2, hy2 = hands[0]
        top = (hx2, hy2 - 0.45 * h)
        ctx.set_line_width(0.012 * h); ctx.move_to(hx2, hy2); ctx.line_to(*top); ctx.stroke()
        R = 0.33 * h
        ctx.move_to(top[0] - R, top[1] + 0.08 * h)
        ctx.curve_to(top[0] - R * 0.85, top[1] - 0.16 * h, top[0] + R * 0.85, top[1] - 0.16 * h, top[0] + R, top[1] + 0.08 * h)
        for i in range(4, 0, -1):
            xx = top[0] - R + 2 * R * (i - 1) / 4
            ctx.curve_to(xx + R * 0.38, top[1] + 0.04 * h, xx + R * 0.12, top[1] + 0.04 * h, xx, top[1] + 0.08 * h)
        ctx.fill()
    return hands

# ---------------------------------------------------------------- textures
def paper(w, h, seed=1, base=(0.86, 0.80, 0.68), stain=0.25, edge=0.35):
    n1 = fbm(w, h, 6, seed, 3); n2 = fbm(w, h, 4, seed + 1, 24)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ed = np.minimum(np.minimum(xx, w - 1 - xx) / (w * 0.08), np.minimum(yy, h - 1 - yy) / (h * 0.08))
    ed = np.clip(ed, 0, 1)
    v = 0.92 + 0.08 * n2 - stain * np.clip(n1 - 0.55, 0, 1) - edge * (1 - ed) ** 2 * (0.6 + 0.4 * n1)
    rng = np.random.default_rng(seed)
    fib = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.8) * 0.03
    v = v + fib
    col = np.stack([v * base[2], v * base[1] * (1 - 0.04 * n1), v * base[0] * (1 - 0.02 * n1)], -1)
    return np.clip(col * 255, 0, 255).astype(np.uint8)

def torn_alpha(w, h, seed=0, amt=6):
    a = np.ones((h, w), np.float32)
    n = fbm(w, h, 5, seed, 30)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    return np.clip((d - amt * n) / 2.0, 0, 1)

def opaque(bgr):
    a = np.empty(bgr.shape[:2] + (4,), np.uint8); a[..., :3] = bgr; a[..., 3] = 255; return a

def cairo_layer(w, h, fn):
    s, c = surface(w, h); fn(c); return to_np(s)

def mask_of(w, h, fn):
    """Run cairo drawing fn(ctx) in white and return float alpha mask."""
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 1); fn(c); a = to_np(s)[..., 3].astype(np.float32) / 255
    return a

def sil(alpha, fill, rim=None, inner=None, tex=None):
    """alpha mask -> premult layer of flat fill color, optional rim light (dx,dy,color,amount,blur),
    optional vertical gradient inner=(top_color,bottom_color), optional tex (HxW multiplier)."""
    h, w = alpha.shape
    col = np.empty((h, w, 3), np.float32)
    if inner:
        t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        for i in range(3): col[..., i] = inner[0][i] * (1 - t) + inner[1][i] * t
    else:
        col[...] = fill[:3]
    if tex is not None: col *= tex[..., None]
    if rim:
        dx, dy, rc, amt, bl = rim
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sh = cv2.warpAffine(alpha, M, (w, h))
        edge = np.clip(alpha - sh, 0, 1)
        if bl: edge = cv2.GaussianBlur(edge, (0, 0), bl) * alpha
        for i in range(3): col[..., i] += edge * rc[i] * amt
    out = np.empty((h, w, 4), np.uint8)
    for i in range(3): out[..., 2 - i] = np.clip(col[..., i] * alpha * 255, 0, 255)
    out[..., 3] = np.clip(alpha * 255, 0, 255)
    return out

def stars(w, h, n, seed=0, maxa=0.8):
    rng = np.random.default_rng(seed); a = np.zeros((h, w), np.float32)
    xs = rng.integers(0, w, n); ys = rng.integers(0, h, n); v = rng.random(n) ** 3 * maxa
    a[ys, xs] = v; a = cv2.GaussianBlur(a, (0, 0), 0.7) * 3
    return a

def fog_tex(w, h, seed, scale=5, lo=0.35, hi=0.85, color=(0.6, 0.7, 0.8), amount=0.5):
    n = tileable_noise(w, h, seed, scale, 5)
    a = np.clip((n - lo) / (hi - lo), 0, 1) ** 1.5 * amount
    return rgba_from(a, color)
