"""Cahokia set pieces: people, houses, trees, prairie grass, mounds, palisade, posts, smoke."""
from art import *
C = functools.lru_cache(None)

# ---------------------------------------------------------------- people
def _torso_pt(x, y, h, f, lean, slump, dx, dy):
    hip = (lean * 0.03 * h, -0.5 * h + 0.01 * h * slump)
    ang = lean * 0.18 + slump * 0.55
    ca, sa = math.cos(ang), math.sin(ang)
    return (x + f * (hip[0] + dx * ca + dy * sa), y + hip[1] - dy * ca + dx * sa)

def person(c, x, y, h, kind='man', phase=None, facing=1, col=(0, 0, 0, 1), lean=0.0, arms=None, legs=None,
           slump=0.0, t=0.0, load=1.0):
    """Silhouette person, feet at (x,y). kinds: man woman child carrier carrier_w archer axe monk hoe brack sci bundle."""
    f = facing; c.set_source_rgba(*col)
    sw, tl = 0.118 * h, 0.31 * h
    if kind in ('man', 'child'):
        return figure(c, x, y, h, phase, hat='knot' if kind == 'man' else 'hair', coat=0.22, lean=lean, arms=arms, legs=legs, color=col, facing=f, slump=slump)
    if kind in ('woman', 'bundle'):
        if kind == 'bundle' and arms is None and phase is not None: arms = ((0.9, 0.9), (-0.1 + 0.25 * math.sin(phase), 0.2))
        hands = figure(c, x, y, h, phase, hat='long', coat=0.74, lean=lean, arms=arms, legs=legs, color=col, facing=f, slump=slump)
        if kind == 'bundle':  # wrapped bundle carried on the back
            p0 = _torso_pt(x, y, h, f, lean, slump, -sw * 1.0, tl * 0.25); p1 = _torso_pt(x, y, h, f, lean, slump, -sw * 1.0, tl * 1.0)
            cx_, cy_ = (p0[0] + p1[0]) / 2 - f * 0.06 * h, (p0[1] + p1[1]) / 2
            c.save(); c.translate(cx_ + f * 0.01 * h, cy_ - 0.04 * h); c.rotate(-f * 0.25); c.scale(0.07 * h, 0.1 * h); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        return hands
    if kind in ('carrier', 'carrier_w'):
        hands = figure(c, x, y, h, phase, hat='knot' if kind == 'carrier' else 'long', coat=0.22 if kind == 'carrier' else 0.7,
                       lean=lean, arms=arms if arms else ((0.6, 1.9), (0.4, 2.0)), legs=legs, color=col, facing=f, slump=slump)
        # basket on the back, wider at top, with earth heaped in it
        b0 = _torso_pt(x, y, h, f, lean, slump, -sw * 0.85, tl * 0.1); b1 = _torso_pt(x, y, h, f, lean, slump, -sw * 0.85, tl * 1.05)
        b2 = _torso_pt(x, y, h, f, lean, slump, -sw * 2.35, tl * 1.12); b3 = _torso_pt(x, y, h, f, lean, slump, -sw * 1.75, tl * 0.12)
        poly(c, [b0, b1, b2, b3]); c.fill()
        if load > 0:
            m = ((b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2)
            c.save(); c.translate(*m); c.scale(abs(b2[0] - b1[0]) * 0.55 + 2, 0.05 * h * load); c.arc(0, 0, 1, math.pi, 2 * math.pi); c.restore(); c.fill()
        # tumpline to the forehead
        hd = _torso_pt(x, y, h, f, lean, slump, sw * 0.4, tl * 1.42)
        c.set_line_width(max(1, 0.012 * h)); c.move_to(*b1); c.line_to(*hd); c.stroke()
        return hands
    if kind == 'archer':
        hands = figure(c, x, y, h, None, hat='knot', coat=0.22, arms=arms if arms else ((1.45, 0.05), (1.3, 1.6)), legs=((0.12, 0.04), (-0.1, 0.02)),
                       color=col, facing=f)
        hx, hy = hands[0]; R = 0.36 * h
        c.set_line_width(max(1.2, 0.016 * h)); c.move_to(hx - f * 0.02 * h, hy - R)
        c.curve_to(hx + f * 0.12 * h, hy - R * 0.5, hx + f * 0.12 * h, hy + R * 0.5, hx - f * 0.02 * h, hy + R); c.stroke()
        c.set_line_width(max(0.6, 0.004 * h)); c.move_to(hx - f * 0.02 * h, hy - R); c.line_to(*hands[1]); c.line_to(hx - f * 0.02 * h, hy + R); c.stroke()
        return hands
    if kind == 'axe':
        sw_ = 0.5 + 0.5 * math.sin(t)  # 0 = raised, 1 = struck
        a = lerp(2.9, 1.2, sw_); e = lerp(0.4, 0.1, sw_)
        hands = figure(c, x, y, h, None, hat='knot', coat=0.22, lean=lerp(-0.2, 0.9, sw_), arms=((a, e), (a - 0.1, e + 0.1)),
                       legs=((0.28, 0.1), (-0.22, 0.05)), color=col, facing=f)
        hx, hy = hands[0]; ang = a + e + lerp(-0.2, 0.2, sw_) + lerp(-0.2, 0.9, sw_) * 0.18
        ex, ey = hx + f * math.sin(ang) * 0.3 * h, hy + math.cos(ang) * 0.3 * h
        c.set_line_width(max(1, 0.018 * h)); c.move_to(hx, hy); c.line_to(ex, ey); c.stroke()
        c.save(); c.translate(ex, ey); c.rotate(-f * ang); c.rectangle(-0.035 * h, -0.02 * h, 0.07 * h, 0.06 * h); c.restore(); c.fill()
        return hands
    if kind in ('monk', 'hoe'):
        if kind == 'hoe':
            k_ = 0.5 + 0.5 * math.sin(t)
            hands = figure(c, x, y, h, None, hat='hood', coat=0.96, lean=lerp(0.5, 1.4, k_), arms=((lerp(1.0, 1.6, k_), 0.3), (lerp(0.8, 1.3, k_), 0.5)),
                           legs=((0.1, 0.05), (-0.12, 0.05)), color=col, facing=f, bulk=1.05)
            hx, hy = hands[0]; gx = hx + f * lerp(0.25, 0.32, k_) * h
            c.set_line_width(max(1, 0.014 * h)); c.move_to(hands[1][0] - f * 0.06 * h, hands[1][1] - 0.08 * h); c.line_to(gx, y - 0.01 * h); c.stroke()
            poly(c, [(gx, y - 0.01 * h), (gx + f * 0.06 * h, y - 0.0 * h), (gx + f * 0.05 * h, y - 0.05 * h)]); c.fill()
            return hands
        return figure(c, x, y, h, phase, hat='hood', coat=0.96, lean=lean, arms=arms if arms else ((0.22, 2.0), (0.18, 2.1)), legs=legs, color=col, facing=f, bulk=1.05)
    if kind == 'brack':  # 1811 gentleman: top hat, tailcoat, cane
        hands = figure(c, x, y, h, phase, hat='top', coat=0.52, lean=lean, arms=arms, legs=legs, color=col, facing=f, slump=slump)
        hx, hy = hands[0]
        c.set_line_width(max(1, 0.012 * h)); c.move_to(hx, hy); c.line_to(hx + f * 0.08 * h, y); c.stroke()
        return hands
    if kind == 'sci':
        return figure(c, x, y, h, phase, hat='cap', coat=0.0, lean=lean, arms=arms, legs=legs, color=col, facing=f, slump=slump, bulk=1.06)
    return figure(c, x, y, h, phase, hat='hair', coat=0.2, lean=lean, arms=arms, legs=legs, color=col, facing=f)

# ---------------------------------------------------------------- buildings
def house(c, x, y, w, h, seed=0, roof='hip', door=False):
    """Mississippian wall-trench house with a steep thatched roof, ground at y."""
    rng = np.random.default_rng(seed)
    hw = h * 0.3
    c.rectangle(x - w * 0.46, y - hw, w * 0.92, hw + 1); c.fill()
    ov = w * 0.07; ridge = w * (0.22 if roof == 'hip' else 0.5)
    top = y - h
    pts = [(x - w / 2 - ov, y - hw + h * 0.04)]
    # ragged thatch eave
    n = int(w / 6) + 4
    for i in range(n + 1):
        xx = x - w / 2 - ov + (w + 2 * ov) * i / n
        pts.append((xx, y - hw + h * 0.04 + rng.uniform(0, h * 0.05)))
    pts += [(x + w / 2 + ov, y - hw + h * 0.02), (x + ridge / 2, top + rng.uniform(0, h * 0.02)), (x - ridge / 2, top)]
    poly(c, pts); c.fill()
    # thatch tufts at the ridge
    for i in range(int(ridge / 8) + 2):
        xx = x - ridge / 2 + ridge * i / max(1, int(ridge / 8) + 1)
        c.move_to(xx, top + 1); c.line_to(xx + rng.uniform(-3, 3), top - rng.uniform(0.5, max(1.0, h * 0.05))); c.set_line_width(max(0.6, min(1.5, h * 0.015))); c.stroke()
    return (x + w * 0.18, y - hw * 0.5)

def temple(c, x, y, w, h, seed=0):
    """Large building on the summit of the great mound."""
    house(c, x, y, w, h, seed, roof='gable')
    c.set_line_width(max(1.5, w * 0.01))
    for s in (-1, 1):  # crossed ridge poles at the gable ends
        c.move_to(x + s * w * 0.25, y - h); c.line_to(x + s * w * 0.32, y - h * 1.14); c.stroke()

def granary(c, x, y, w, h, seed=0):
    for s in (-0.35, -0.1, 0.15, 0.35):
        c.rectangle(x + s * w - 1.5, y - h * 0.4, 3, h * 0.4); c.fill()
    house(c, x, y - h * 0.38, w * 0.8, h * 0.62, seed)

def cabin(c, x, y, w, h, seed=0, chimney=True):
    """European-style log cabin (1735 village, 1811 monks)."""
    c.rectangle(x - w / 2, y - h * 0.55, w, h * 0.55 + 1); c.fill()
    poly(c, [(x - w * 0.56, y - h * 0.53), (x, y - h), (x + w * 0.56, y - h * 0.53)]); c.fill()
    if chimney: c.rectangle(x + w * 0.22, y - h * 0.95, w * 0.1, h * 0.3); c.fill()

def chapel(c, x, y, w, h):
    c.rectangle(x - w / 2, y - h * 0.5, w, h * 0.5 + 1); c.fill()
    poly(c, [(x - w * 0.56, y - h * 0.48), (x, y - h * 0.85), (x + w * 0.56, y - h * 0.48)]); c.fill()
    c.rectangle(x - w * 0.012, y - h * 1.08, w * 0.024, h * 0.26); c.fill()
    c.rectangle(x - w * 0.07, y - h * 1.0, w * 0.14, h * 0.025); c.fill()

def lodge(c, x, y, w, h):
    """Mat-covered arched lodge (Illinois villages)."""
    c.move_to(x - w / 2, y); c.curve_to(x - w / 2, y - h * 1.2, x + w / 2, y - h * 1.2, x + w / 2, y); c.close_path(); c.fill()

# ---------------------------------------------------------------- vegetation
@C
def crown_mask(seed, kind='oak', size=256):
    """Organic tree-crown alpha (size x size) from clustered blobs + noise."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    a = np.zeros((size, size), np.float32)
    ew, eh = (0.46, 0.34) if kind == 'oak' else (0.3, 0.46)
    for i in range(14):
        cx, cy = 0.5 + np.clip(rng.normal(0, ew * 0.4), -0.28, 0.28), 0.52 + np.clip(rng.normal(0, eh * 0.38), -0.22, 0.22)
        r = rng.uniform(0.12, 0.2)
        a = np.maximum(a, 1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r)
    n = fbm(size, size, 5, seed + 11, 6)
    a = a * 1.0 + (n - 0.5) * 0.7
    r = np.sqrt(((xx - 0.5) / 0.5) ** 2 + ((yy - 0.5) / 0.5) ** 2)
    a *= np.clip((1 - r) * 3, 0, 1)
    a = np.clip((a - 0.05) * 8, 0, 1)
    holes = fbm(size, size, 3, seed + 3, 14)
    a *= np.clip((holes - 0.12) * 7, 0, 1)
    return a

def _mask_fill(c, mask, x, y, w, h):
    """Fill current source through an alpha mask scaled into rect (x, y, w, h)."""
    m = np.ascontiguousarray((np.clip(mask, 0, 1) * 255).astype(np.uint8))
    hh, ww = m.shape; st = (ww + 3) // 4 * 4
    buf = np.zeros((hh, st), np.uint8); buf[:, :ww] = m
    ms = cairo.ImageSurface.create_for_data(memoryview(buf.reshape(-1)), cairo.FORMAT_A8, ww, hh, st)
    c.save(); c.translate(x, y); c.scale(w / ww, h / hh); c.mask_surface(ms, 0, 0); c.restore()

def _clump(c, cx, cy, r, rng):
    c.arc(cx, cy, r * 0.72, 0, 2 * math.pi); c.fill()
    for i in range(16):
        a = rng.uniform(0, 2 * math.pi); d = r * rng.uniform(0.45, 0.85)
        c.arc(cx + math.cos(a) * d, cy + math.sin(a) * d * 0.8, r * rng.uniform(0.18, 0.36), 0, 2 * math.pi); c.fill()

def tree(c, x, y, h, seed=0, kind='oak', dead=False, leaf=1.0):
    """Branching silhouette tree with an irregular crown of merged leaf clumps. kind oak (broad) / cotton (tall)."""
    rng = np.random.default_rng(seed)
    spread = (0.28, 0.6) if kind == 'oak' else (0.16, 0.38)
    clumps = []
    def br(x0, y0, ang, L, w, d):
        x1, y1 = x0 + math.sin(ang) * L, y0 - math.cos(ang) * L
        capsule(c, (x0, y0), (x1, y1), w, w * 0.68)
        if d <= 2: clumps.append((x1, y1, L * rng.uniform(0.9, 1.3) * (1.0 + 0.25 * d)))
        if d == 0: return
        n = 3 if rng.random() < 0.45 else 2
        for i in range(n):
            da = rng.uniform(*spread) * (1 if i % 2 else -1) * (0.3 if (n == 3 and i == 2) else 1)
            br(x1, y1, ang * 0.85 + da, L * rng.uniform(0.62, 0.78), w * 0.64, d - 1)
    br(x, y, rng.uniform(-0.06, 0.06), h * (0.3 if kind == 'oak' else 0.26), h * 0.03, 4 if not dead else 5)
    if dead or leaf <= 0: return
    for (cx, cy, r) in clumps:
        _clump(c, cx + rng.uniform(-r, r) * 0.2, cy - r * 0.25, r * 0.72 * leaf, rng)

def stump(c, x, y, h):
    c.move_to(x - h * 0.7, y); c.line_to(x - h * 0.45, y - h); c.line_to(x - h * 0.1, y - h * 0.85); c.line_to(x + h * 0.15, y - h * 1.05)
    c.line_to(x + h * 0.45, y - h * 0.9); c.line_to(x + h * 0.7, y); c.close_path(); c.fill()

def _ribbon(c, pts, w0):
    """Filled tapered ribbon along polyline pts, width w0 at start -> 0 at end."""
    n = len(pts); L = []; R = []
    for i, (px, py) in enumerate(pts):
        qx, qy = pts[min(n - 1, i + 1)] if i < n - 1 else pts[i]
        if i == n - 1: qx, qy = 2 * px - pts[i - 1][0], 2 * py - pts[i - 1][1]
        dx, dy = qx - px, qy - py; d = math.hypot(dx, dy) or 1
        ww = w0 * (1 - i / (n - 1)) ** 0.8 * (0.6 + 0.4 * math.sin(math.pi * min(1, i / (n - 1) * 1.6)))
        L.append((px - dy / d * ww, py + dx / d * ww)); R.append((px + dy / d * ww, py - dx / d * ww))
    poly(c, L + R[::-1]); c.fill()

def corn(c, x, y, h, seed=0, wilt=0.0, sway=0.0):
    """Corn plant silhouette; wilt 0..1 droops and curls the leaves."""
    rng = np.random.default_rng(seed)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    top = (x + sway * h * 0.06, y - h * (1 - 0.08 * wilt))
    c.set_line_width(max(1, h * 0.028)); c.move_to(x, y); c.curve_to(x, y - h * 0.5, top[0], y - h * 0.8, *top); c.stroke()
    for i in range(8):
        t = 0.14 + i * 0.095; px = x + (top[0] - x) * t * t; py = y - h * t * (1 - 0.08 * wilt)
        s = 1 if (i + seed) % 2 else -1; L = h * (0.5 - 0.035 * i) * rng.uniform(0.85, 1.1)
        rise = lerp(0.9, 0.25, wilt) * rng.uniform(0.8, 1.15); droop = lerp(0.6, 1.6, wilt)
        pts = []
        for k in range(12):
            u = k / 11
            pts.append((px + s * L * u * (1 + 0.1 * sway * s), py - L * rise * u + L * droop * u * u * 0.9))
        _ribbon(c, pts, max(1.2, h * 0.04 * (1 - 0.3 * wilt)))
    c.set_line_width(max(0.6, h * 0.008))
    for i in range(5):  # tassel
        c.move_to(*top); c.line_to(top[0] + (i - 2) * h * 0.018 + sway * h * 0.02, top[1] - h * 0.05 + abs(i - 2) * h * 0.015); c.stroke()
    if wilt < 0.7:  # ear
        px, py = x + (top[0] - x) * 0.25, y - h * 0.48
        c.save(); c.translate(px + h * 0.03, py); c.rotate(0.3); c.scale(h * 0.022, h * 0.075); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()

def grass_img(w, h, seed=0, n=2600, base=(0.02, 0.02, 0.015), tip=(0.85, 0.6, 0.3), heads=0.1, hmin=0.35, hmax=1.0, lean=0.0, dry=0.0, depth=0):
    """Tall-grass prairie band; blades darken toward the base and glow at the tips (backlit).
    depth > 0: blades rooted across the bottom `depth` px (a carpet seen from above), image height h + depth."""
    s, c = surface(w, h + depth); rng = np.random.default_rng(seed)
    if depth > 0:
        c.set_source_rgba(*base, 1); c.rectangle(0, h, w, depth); c.fill()
    roots = np.sort(rng.uniform(0, depth, n)) if depth > 0 else np.zeros(n)
    for i in range(n):
        x = rng.uniform(-20, w + 20); L = h * rng.uniform(hmin, hmax) ** 1.3; bw = rng.uniform(1.5, 4.0) * (L / h + 0.3)
        sc_ = 1.0 + roots[i] / max(1, h) * 0.6; L *= sc_; bw *= sc_
        c.save(); c.translate(0, roots[i])
        bend = (rng.normal(0, 0.18) + lean) * L
        g = cairo.LinearGradient(x, h, x + bend, h - L)
        k = rng.uniform(0.6, 1.1)
        g.add_color_stop_rgba(0, *base, 1); g.add_color_stop_rgba(0.55, *[lerp(base[j], tip[j] * k, 0.35) for j in range(3)], 1)
        g.add_color_stop_rgba(1, *[tip[j] * k for j in range(3)], 0.95)
        c.set_source(g)
        tx, ty = x + bend, h - L
        c.move_to(x - bw, h + 2); c.curve_to(x - bw * 0.6, h - L * 0.45, tx - bend * 0.3, ty + L * 0.2, tx, ty)
        c.curve_to(tx - bend * 0.3 + bw * 0.3, ty + L * 0.22, x + bw * 0.6, h - L * 0.45, x + bw, h + 2); c.close_path(); c.fill()
        if rng.random() < heads:  # seed heads: turkey-foot or plume
            if rng.random() < 0.5:
                for a in (-0.5, 0, 0.45):
                    c.set_line_width(1.2); c.move_to(tx, ty); c.line_to(tx + math.sin(a) * L * 0.08, ty - math.cos(a) * L * 0.09); c.stroke()
            else:
                c.save(); c.translate(tx, ty - L * 0.04); c.rotate(math.atan2(bend, L) * 0.6); c.scale(2.6, L * 0.06); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        c.restore()
    return to_np(s)

class Sway:
    """Wind sway via remap: displacement grows toward the top of the image."""
    def __init__(self, img, amp=10, k=0.004, speed=1.2):
        self.img = img if isinstance(img, np.ndarray) else img.a
        h, w = self.img.shape[:2]
        self.xs, self.ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.f = ((1 - self.ys / h) ** 2).astype(np.float32); self.amp, self.k, self.speed = amp, k, speed
    def at(self, t):
        ph = self.xs * self.k
        dx = self.amp * self.f * (np.sin(t * self.speed + ph) * 0.7 + np.sin(t * self.speed * 2.3 + ph * 2.9 + 1.0) * 0.3 + 0.4)
        return Img(cv2.remap(self.img, self.xs - dx, self.ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT))

# ---------------------------------------------------------------- mounds
def monks_body(c, x, y, w, h):
    """Main body of the great mound seen from the plaza (south): flat-topped, with the higher summit set back. Left edge x, ground y."""
    c.move_to(x - w * 0.03, y)
    c.curve_to(x + w * 0.04, y - h * 0.02, x + w * 0.1, y - h * 0.5, x + w * 0.155, y - h * 0.86)
    c.curve_to(x + w * 0.16, y - h * 0.9, x + w * 0.17, y - h * 0.9, x + w * 0.2, y - h * 0.9)
    c.line_to(x + w * 0.31, y - h * 0.905); c.curve_to(x + w * 0.33, y - h * 0.91, x + w * 0.335, y - h * 1.0, x + w * 0.36, y - h * 1.0)
    c.line_to(x + w * 0.66, y - h * 1.0); c.curve_to(x + w * 0.685, y - h * 1.0, x + w * 0.69, y - h * 0.91, x + w * 0.71, y - h * 0.905)
    c.line_to(x + w * 0.81, y - h * 0.9); c.curve_to(x + w * 0.835, y - h * 0.9, x + w * 0.845, y - h * 0.86, x + w * 0.85, y - h * 0.84)
    c.curve_to(x + w * 0.9, y - h * 0.5, x + w * 0.96, y - h * 0.02, x + w * 1.03, y); c.close_path()

def monks_terrace(c, x, y, w, h):
    """First terrace in front (lower, toward the plaza) with the ramp."""
    c.move_to(x + w * 0.04, y)
    c.curve_to(x + w * 0.09, y - h * 0.01, x + w * 0.12, y - h * 0.22, x + w * 0.15, y - h * 0.36)
    c.line_to(x + w * 0.55, y - h * 0.37); c.curve_to(x + w * 0.58, y - h * 0.22, x + w * 0.6, y - h * 0.01, x + w * 0.66, y); c.close_path()

def monks_ramp(c, x, y, w, h):
    poly(c, [(x + w * 0.3, y), (x + w * 0.335, y - h * 0.365), (x + w * 0.37, y - h * 0.365), (x + w * 0.41, y)])

def monks_path(c, x, y, w, h):
    monks_body(c, x, y, w, h)

MONKS_TOP = (0.36, 0.66, 1.0)      # summit platform span (fractions of w) and height (fraction of h)
MONKS_T1 = (0.15, 0.55, 0.37)      # first terrace span and height

def small_mound(c, x, y, w, h, kind='platform'):
    if kind == 'cone':
        c.move_to(x - w / 2, y); c.curve_to(x - w * 0.2, y - h * 0.9, x + w * 0.2, y - h * 0.9, x + w / 2, y); c.close_path(); c.fill()
    elif kind == 'ridge':
        c.move_to(x - w / 2, y); c.curve_to(x - w * 0.35, y - h, x + w * 0.35, y - h, x + w / 2, y); c.close_path(); c.fill()
    else:
        poly(c, [(x - w / 2, y), (x - w * 0.3, y - h), (x + w * 0.3, y - h), (x + w / 2, y)]); c.fill()

# ---------------------------------------------------------------- palisade
def palisade(c, x0, x1, y, h, seed=0, bastion_every=260, gaps=0.0, lean=0.0, bastions=True):
    """Log wall from x0 to x1 with ground at y. gaps 0..1 removes posts (decay)."""
    rng = np.random.default_rng(seed)
    x = x0; pw = h * 0.085
    while x < x1:
        if gaps <= 0 or rng.random() > gaps:
            hh = h * rng.uniform(0.93, 1.04); ln = lean * rng.normal(0, 1) * (1 if gaps > 0 else 0)
            c.save(); c.translate(x, y); c.rotate(ln)
            poly(c, [(-pw / 2, 0), (-pw * 0.45, -hh), (0, -hh - pw * 0.6), (pw * 0.45, -hh), (pw / 2, 0)]); c.fill(); c.restore()
        else:
            rng.random()
        x += pw * rng.uniform(0.95, 1.1)
    if bastions:
        bx = x0 + bastion_every / 2
        while bx < x1:
            if gaps <= 0 or rng.random() > gaps * 0.8:
                bw = h * 0.95; bh = h * 1.35
                c.rectangle(bx - bw / 2, y - bh, bw, bh); c.fill()
                c.rectangle(bx - bw * 0.6, y - bh - h * 0.06, bw * 1.2, h * 0.06); c.fill()
            bx += bastion_every
    return

# ---------------------------------------------------------------- smoke
@C
def smoke_frames(n=48, w=96, h=320, seed=3, bend=0.35):
    """Looping smoke-column frames (premult BGRA, white)."""
    base = tileable_noise(w, h, seed, 4, 4); base2 = tileable_noise(w, h, seed + 7, 8, 3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1 - yy / h  # 0 at bottom ... 1 at top
    out = []
    for i in range(n):
        sh = int(h * i / n)
        nz = np.roll(base, -sh, axis=0) * 0.7 + np.roll(base2, -sh * 2 % h, axis=0) * 0.3
        cx = w * 0.5 + bend * w * v ** 1.6 * 0.8 + (nz - 0.5) * w * 0.25 * v
        width = w * (0.06 + 0.32 * v ** 0.9)
        a = np.clip(1 - np.abs(xx - cx) / width, 0, 1) ** 1.2
        a *= np.clip((nz - 0.25) * 1.8, 0, 1) * np.clip(v * 6, 0, 1) * (1 - v) ** 0.8
        out.append(Img(rgba_from(np.clip(a * 1.1, 0, 1), (1, 1, 1))))
    return out

def smoke(fr, t, z, wx, wy, k=1.0, opacity=0.35, color=(0.85, 0.8, 0.75), phase=0.0, fog=0.0, fogc=(0, 0, 0)):
    fs = smoke_frames()
    i = int((t * 10 + phase * 48)) % len(fs)
    fr.layer(fs[i], z=z, wx=wx, wy=wy, ax=48, ay=320, k=k, opacity=opacity, gain=color, fog=fog, fogc=fogc)

# ---------------------------------------------------------------- posts (Woodhenge)
def post(c, x, y, w, h):
    poly(c, [(x - w / 2, y), (x - w * 0.42, y - h), (x - w * 0.1, y - h - w * 0.15), (x + w * 0.38, y - h - w * 0.05), (x + w / 2, y)]); c.fill()
