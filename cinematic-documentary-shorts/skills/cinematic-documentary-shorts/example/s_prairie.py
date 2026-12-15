"""Minnesota 1898: prairie dawn farm, aspen grove, the runestone (relit heightmap), roots, granary step, museum case."""
from art import *
import s_alca
C = functools.lru_cache(None)

RUNE = {'a': 'ᛆ', 'b': 'ᛒ', 'c': 'ᛌ', 'd': 'ᛑ', 'e': 'ᛂ', 'f': 'ᚠ', 'g': 'ᚵ', 'h': 'ᚼ', 'i': 'ᛁ', 'j': 'ᛁ', 'k': 'ᚴ', 'l': 'ᛚ',
        'm': 'ᛘ', 'n': 'ᚿ', 'o': 'ᚮ', 'p': 'ᛔ', 'r': 'ᚱ', 's': 'ᛋ', 't': 'ᛏ', 'u': 'ᚢ', 'v': 'ᚡ', 'w': 'ᚡ', 'y': 'ᛦ',
        'ä': 'ᛅ', 'ö': 'ᚯ', 'x': 'ᛋ', 'z': 'ᛋ', 'q': 'ᚴ', '8': 'ᛰ', '2': 'ᛁᛁ', '1': 'ᛁ', '0': '᛭', ' ': '᛫'}
INSCR = ["8 göter ok 22", "norrmen po", "opdagelsefard fro", "vinland of vest vi", "hade läger ved 2 skjar en",
         "dags rise norr fro deno sten", "vi var ok fiske en dagh äptir", "vi kom hem fan 10 man röde",
         "af blod og ded avm", "fräelse af illu"]
def runes(s): return ''.join(RUNE.get(ch, ch) for ch in s.lower())

SW, SH = 1100, 1560

@C
def stone_maps():
    w, h = SW, SH
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # slab outline: slightly tapered, irregular
    def outline(c):
        rng = np.random.default_rng(4)
        pts = [(110, 60), (520, 30), (980, 80), (1040, 500), (1020, 1000), (1060, 1500), (60, 1520), (40, 1000), (70, 450)]
        c.move_to(*pts[0])
        for i in range(1, len(pts) + 1):
            p0 = pts[i - 1]; p1 = pts[i % len(pts)]
            for k in range(1, 9):
                u = k / 8; c.line_to(p0[0] + (p1[0] - p0[0]) * u + rng.normal(0, 7), p0[1] + (p1[1] - p0[1]) * u + rng.normal(0, 7))
        c.close_path(); c.fill()
    m = mask_of(w, h, outline)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    dist = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    bev = np.clip(dist / 40, 0, 1) ** 0.6
    n1 = fbm(w, h, 7, 301, 4); n2 = fbm(w, h, 5, 302, 40); n3 = fbm(w, h, 3, 303, 120)
    hgt = bev * 60 + n1 * 26 + n2 * 6 + n3 * 3
    # carved runes
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 1)
    font(c, 'Noto Sans Runic', 74)
    y = 190
    for line in INSCR:
        c.move_to(110, y); c.show_text(runes(line)); y += 128
    carve = to_np(s)[..., 3].astype(np.float32) / 255
    carve_d = cv2.GaussianBlur(carve, (0, 0), 1.6)
    hgt -= carve_d * 22
    # albedo: greywacke grey-green with lighter weathered grooves
    v = 0.42 + 0.16 * n1 + 0.08 * n2
    alb = np.stack([v * 0.95, v * 0.97, v * 0.9], -1)
    lich = np.clip(fbm(w, h, 4, 304, 10) - 0.62, 0, 1) * 2.2
    alb = alb * (1 - lich[..., None]) + np.array([0.55, 0.55, 0.38]) * lich[..., None]
    alb *= (1 - 0.25 * carve_d)[..., None]
    alb *= m[..., None]
    bgr = np.clip(alb[..., ::-1] * 255, 0, 255).astype(np.uint8)
    return hgt.astype(np.float32), bgr, m

def line_y(i): return 190 + i * 128 - 30

def stone_relit(light_x, light_y=-0.6, elev=0.45, warm=1.0, glow_line=None, glow_k=0.0, amb=0.08):
    hm, alb, mask = stone_maps()
    col = (1.0 * warm + (1 - warm) * 0.75, 0.88 * warm + (1 - warm) * 0.85, 0.7 * warm + (1 - warm) * 1.0)
    img = relight(hm, alb, strength=1.8, light=(light_x, light_y, elev), amb=amb, col=col, spec=0.08)
    img[..., :3] = (img[..., :3].astype(np.float32) * mask[..., None]).astype(np.uint8)
    img[..., 3] = (mask * 255).astype(np.uint8)
    if glow_line is not None and glow_k > 0:
        # golden glow inside carved grooves of the given line(s)
        s, c = surface(SW, SH); c.set_source_rgba(1, 1, 1, 1); font(c, 'Noto Sans Runic', 74)
        for i in (glow_line if isinstance(glow_line, (list, tuple)) else [glow_line]):
            c.move_to(110, 190 + i * 128); c.show_text(runes(INSCR[i]))
        g = to_np(s)[..., 3].astype(np.float32) / 255
        g = cv2.GaussianBlur(g, (0, 0), 1.5) * 0.9 + cv2.GaussianBlur(g, (0, 0), 9) * 0.8
        add = (g * glow_k)[..., None] * np.array([60, 170, 255], np.float32)
        img[..., :3] = np.clip(img[..., :3].astype(np.float32) + add, 0, 255).astype(np.uint8)
    return img

def stone_closeup(fr, t, cam, light_x, glow_line=None, glow_k=0.0, look='cold', bg=(0.01, 0.012, 0.015), warm=1.0, light_y=-0.6, elev=0.45):
    fr.cam = cam; fr.look = LOOKS[look]; fr.clear(bg)
    img = stone_relit(light_x, light_y, elev, warm, glow_line, glow_k)
    fr.layer(Img(img), z=1.0, k=0.75, blur=0)
    fr.bloom = 0.35; fr.bthr = 175

# ------------------------------------------------------------ prairie dawn
@C
def dawn_sky():
    w, h = 2800, 1300
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    top = np.array([0.16, 0.2, 0.34]); mid = np.array([0.72, 0.52, 0.5]); bot = np.array([1.0, 0.78, 0.5])
    col = np.where(t < 0.6, top + (mid - top) * (t / 0.6), mid + (bot - mid) * ((t - 0.6) / 0.4))[..., None, :] * np.ones((1, w, 1), np.float32)
    col = col.reshape(h, w, 3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - 1900) ** 2 + (yy - 1180) ** 2)
    col += (np.exp(-d / 300) * 0.45 + np.exp(-d / 45) * 0.9)[..., None] * np.array([1.0, 0.75, 0.45])
    n = fbm(w, h, 6, 401, 3); n2 = fbm(w, h, 4, 402, 10)
    cl = np.clip((n - 0.5) * 3, 0, 1) * np.clip(1 - t * 1.1, 0, 1)
    lit = np.clip(1 - d / 1600, 0, 1)
    ccol = np.array([0.45, 0.32, 0.38]) + lit[..., None] * np.array([0.55, 0.35, 0.15]) * n2[..., None]
    col = col * (1 - cl[..., None] * 0.8) + ccol * cl[..., None] * 0.8
    return Img(opaque(np.clip(col[..., ::-1] * 255, 0, 255).astype(np.uint8)))

def hills_img(seed, w, h, base, amp, fill, rim=None, tex=True, trees=0, tree_h=(40, 90)):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, w, 60)
    ys = base + amp * (fbm(60, 1, 3, seed, 3)[0] - 0.5) * 2
    def fn(c):
        c.move_to(0, h); c.line_to(0, ys[0])
        for x, y in zip(xs, ys): c.line_to(x, y)
        c.line_to(w, h); c.close_path(); c.fill()
        for i in range(trees):
            x = rng.uniform(0, w); y = np.interp(x, xs, ys) + 4
            th = rng.uniform(*tree_h)
            aspen(c, x, y, th, rng)
    a = mask_of(w, h, fn)
    tx = (0.8 + 0.4 * fbm(w, h, 4, seed + 7, 10)) if tex else None
    return Img(sil(a, fill, rim=rim, tex=tx))

def aspen(c, x, y, th, rng):
    """Slim aspen/poplar silhouette."""
    c.set_line_width(max(1.5, th * 0.035)); c.move_to(x, y); c.line_to(x + rng.normal(0, th * 0.03), y - th * 0.6); c.stroke()
    for k in range(int(6 + th / 12)):
        cx = x + rng.normal(0, th * 0.12); cy = y - th * rng.uniform(0.35, 1.0)
        r = th * rng.uniform(0.08, 0.16)
        c.arc(cx, cy, r, 0, 2 * math.pi); c.fill()

@C
def grove_img():
    w, h = 2000, 1000
    rng = np.random.default_rng(55)
    def fn(c):
        for i in range(34):
            x = rng.uniform(0, w); th = rng.uniform(420, 900)
            lean = rng.normal(0, 0.04)
            c.set_line_width(max(4, th * 0.018)); c.move_to(x, h); c.curve_to(x + lean * th * 0.3, h - th * 0.4, x + lean * th * 0.6, h - th * 0.7, x + lean * th, h - th * 0.95); c.stroke()
            for k in range(int(th / 5)):
                u = rng.uniform(0.38, 1.0)
                cx = x + lean * th * u + rng.normal(0, th * 0.07 * (1.1 - u * 0.6)); cy = h - th * u
                r = rng.uniform(5, 13)
                c.arc(cx, cy, r, 0, 2 * math.pi); c.fill()
            # a few branches
            for k in range(5):
                u = rng.uniform(0.45, 0.9); bx = x + lean * th * u; by = h - th * u
                c.set_line_width(2.5); c.move_to(bx, by); c.line_to(bx + rng.normal(0, 50), by - rng.uniform(30, 90)); c.stroke()
    a = mask_of(w, h, fn)
    return Img(sil(a, (0.06, 0.05, 0.07), rim=(-3, 2, (1.0, 0.6, 0.3), 0.35, 1.5)))

@C
def farm_img():
    w, h = 1400, 700
    def fn(c):
        # farmhouse
        c.rectangle(200, 420, 300, 200); c.fill(); poly(c, [(180, 425), (350, 300), (520, 425)]); c.fill()
        c.rectangle(430, 330, 24, 60); c.fill()
        # barn
        c.rectangle(650, 380, 360, 240); c.fill(); poly(c, [(630, 385), (700, 290), (960, 290), (1030, 385)]); c.fill()
        # windmill
        c.set_line_width(6); c.move_to(1180, 620); c.line_to(1215, 250); c.line_to(1250, 620); c.stroke()
        c.move_to(1195, 450); c.line_to(1235, 450); c.stroke()
        c.arc(1215, 245, 12, 0, 2 * math.pi); c.fill()
        for k in range(12):
            a_ = k * math.pi / 6; c.set_line_width(5); c.move_to(1215, 245); c.line_to(1215 + 70 * math.cos(a_), 245 + 70 * math.sin(a_)); c.stroke()
        c.rectangle(150, 610, 1150, 14); c.fill()
    a = mask_of(w, h, fn)
    out = sil(a, (0.07, 0.055, 0.07), rim=(-3, 2, (1.0, 0.62, 0.32), 1.0, 1.5))
    L = np.zeros((h, w), np.float32); L[470:520, 250:285] = 1; L[470:520, 400:435] = 0.8
    Lg = cv2.GaussianBlur(L, (0, 0), 3) + cv2.GaussianBlur(L, (0, 0), 18) * 2
    return Img(out), Img(rgba_from(np.clip(Lg, 0, 1), (1.0, 0.7, 0.35)))

@C
def field_img():
    w, h = 3600, 800
    n = fbm(w, h, 6, 405, 6)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    v = 0.08 + 0.08 * n
    col = np.stack([v * 1.1 * (1 - yy * 0.3), v * 0.85, v * 0.6], -1)
    # stubble strokes
    s, c = surface(w, h); rng = np.random.default_rng(6)
    for i in range(9000):
        y = rng.uniform(0, h); x = rng.uniform(0, w); L = 4 + y / h * 26
        c.set_source_rgba(0.95, 0.65, 0.35, 0.10 + 0.25 * rng.random() * (1 - y / h))
        c.set_line_width(1 + y / h * 2); c.move_to(x, y); c.line_to(x + rng.normal(0, 3), y - L); c.stroke()
    st = to_np(s).astype(np.float32) / 255
    col = col * (1 - st[..., 3:4]) + st[..., [2, 1, 0]] * st[..., 3:4]
    edge = 30 + 18 * fbm(w, 1, 3, 406, 20)[0]
    al = np.clip((np.arange(h, dtype=np.float32)[:, None] - edge[None, :] + 30) / 40, 0, 1)
    return Img(bgr_premult(np.clip(col[..., ::-1] * 255, 0, 255).astype(np.uint8), al))

@C
def mist_img(): return Img(fog_tex(1024, 384, 410, 4, 0.3, 0.9, (1.0, 0.82, 0.68), 0.6))

def ohman_layer(phase_k, h=520):
    """Farmer heaving on a pry bar at a stump."""
    w_, h_ = 900, 700
    s, c = surface(w_, h_)
    lean = 0.9 + 0.25 * math.sin(phase_k)
    figure(c, 330, h_ - 30, h, hat='wide', coat=0.15, lean=lean * 2.2, color=(0.03, 0.025, 0.03, 1),
           legs=((-0.35, 0.25), (0.25, 0.1)), arms=((1.2 + 0.2 * math.sin(phase_k), 0.5), (1.0 + 0.2 * math.sin(phase_k), 0.7)))
    # pry bar
    c.set_source_rgba(0.03, 0.025, 0.03, 1); c.set_line_width(9)
    bx = 520 + 15 * math.sin(phase_k); by = 330 + 10 * math.sin(phase_k)
    c.move_to(bx, by); c.line_to(640, h_ - 60); c.stroke()
    # stump with roots
    c.rectangle(600, h_ - 150, 140, 110); c.fill()
    for k in range(7):
        c.set_line_width(14 - k); a_ = -0.3 + k * 0.6
        c.move_to(670, h_ - 60); c.curve_to(670 + 60 * math.cos(a_), h_ - 30, 680 + 140 * math.cos(a_), h_ - 20, 690 + 200 * math.cos(a_), h_ - 10); c.stroke()
    a = to_np(s)
    return a

def prairie(fr, t, cam, sun=1.0, show_farmer=True, phase=0.0):
    fr.cam = cam; fr.look = LOOKS['dawn']
    sky = dawn_sky()
    fr.clear((0.2, 0.2, 0.3))
    fr.layer(sky, z=30, wy=-60, ay=1180, wx=300)
    fr.layer(hills_img(411, 3600, 500, 260, 40, (0.32, 0.24, 0.3), tex=False, trees=60, tree_h=(18, 40)), z=10, wy=40, ay=260, wx=0)
    fr.layer(mist_img(), z=8, wx=t * 5, wy=60, k=3, mode=1, opacity=0.5)
    fr.layer(hills_img(412, 3600, 600, 280, 60, (0.17, 0.12, 0.16), rim=(0, 3, (1.0, 0.6, 0.35), 0.8, 2), trees=40, tree_h=(40, 90)), z=5, wy=110, ay=280, wx=-200)
    fb, fg = farm_img()
    fr.layer(fb, z=4, wx=-650, wy=118, ay=624, k=0.62)
    fr.layer(fg, z=4, wx=-650, wy=118, ay=624, k=0.62, mode=1)
    fr.layer(mist_img(), z=3.5, wx=-t * 8, wy=170, k=3, mode=1, opacity=0.45)
    fr.layer(field_img(), z=1.8, wx=0, wy=180, ay=0)
    fr.layer(mist_img(), z=1.9, wx=t * 6, wy=215, k=3.2, sy=0.5, mode=1, opacity=0.55)
    fr.layer(grove_img(), z=2.4, wx=950, wy=205, ay=980, k=0.75)
    if show_farmer:
        o = ohman_layer(phase)
        fr.layer(Img(o), z=1.5, wx=150, wy=330, ay=o.shape[0] - 30, k=0.8)
    sx, sy = fr.project(1900 - 1400 + 300, 1180 - 1180 - 60, 30)
    fr.rays = (sx, sy, 0.9 * sun, 140)
    fr.bloom = 0.5; fr.bthr = 160
