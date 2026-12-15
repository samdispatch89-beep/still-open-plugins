"""Exhibit room: three objects under spotlights, evidence tags, title & chapter cards."""
from art import *
import s_alca
C = functools.lru_cache(None)

@C
def room_wall():
    w, h = 3600, 1500
    n = fbm(w, h, 6, 201, 5); n2 = fbm(w, h, 4, 202, 40)
    v = 0.05 + 0.03 * n + 0.012 * n2
    col = np.stack([v * 0.9, v * 0.85, v * 0.8], -1)
    # wainscot panel lines
    img = np.clip(col * 255, 0, 255).astype(np.uint8)
    for x in range(0, w, 300): img[:, x:x + 3] = (img[:, x:x + 3] * 0.6).astype(np.uint8)
    img[980:990] = (img[980:990] * 0.5).astype(np.uint8)
    return Img(opaque(img))

@C
def floor_img():
    w, h = 4200, 700
    n = fbm(w, h, 5, 203, 8)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    v = (0.03 + 0.04 * n) * (0.6 + 0.6 * yy)
    planks = (np.sin(np.arange(w) / w * 140)[None, :] * 0.5 + 0.5) * 0.01
    v = v + planks
    col = np.stack([v * 0.75, v * 0.8, v], -1)
    return Img(opaque(np.clip(col * 255, 0, 255).astype(np.uint8)))

@C
def plinth_img():
    w, h = 520, 760
    def fn(c):
        g = cairo.LinearGradient(0, 0, w, 0)
        g.add_color_stop_rgb(0, 0.06, 0.055, 0.05); g.add_color_stop_rgb(0.45, 0.2, 0.18, 0.16); g.add_color_stop_rgb(1, 0.04, 0.035, 0.03)
        c.set_source(g); c.rectangle(30, 40, w - 60, h - 40); c.fill()
        g2 = cairo.LinearGradient(0, 0, 0, 60); g2.add_color_stop_rgb(0, 0.45, 0.4, 0.34); g2.add_color_stop_rgb(1, 0.18, 0.16, 0.14)
        c.set_source(g2); c.rectangle(10, 0, w - 20, 44); c.fill()
        g3 = cairo.LinearGradient(0, 40, 0, h); g3.add_color_stop_rgba(0, 0, 0, 0, 0); g3.add_color_stop_rgba(1, 0, 0, 0, 0.7)
        c.set_source(g3); c.rectangle(30, 40, w - 60, h - 40); c.fill()
    return Img(cairo_layer(w, h, fn))

@C
def coat_img():
    """Frock coat on a hanger with a stand, lit from above."""
    w, h = 640, 1000
    def shape(c):
        c.move_to(320, 95)
        c.curve_to(270, 100, 200, 120, 150, 150)   # left shoulder
        c.curve_to(110, 200, 100, 300, 95, 420)    # left sleeve outer
        c.curve_to(92, 520, 100, 600, 110, 640)
        c.line_to(165, 640)                          # cuff
        c.curve_to(170, 520, 175, 420, 185, 330)    # sleeve inner
        c.curve_to(180, 480, 170, 640, 150, 900)    # skirt left
        c.curve_to(250, 915, 390, 915, 490, 900)
        c.curve_to(470, 640, 460, 480, 455, 330)
        c.curve_to(465, 420, 470, 520, 475, 640)
        c.line_to(530, 640)
        c.curve_to(540, 600, 548, 520, 545, 420)
        c.curve_to(540, 300, 530, 200, 490, 150)
        c.curve_to(440, 120, 370, 100, 320, 95)
        c.close_path(); c.fill()
    a = mask_of(w, h, shape)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = fbm(w, h, 5, 205, 14); n2 = fbm(w, h, 3, 206, 60)
    # cloth shading: lit from top, folds as vertical sines
    folds = 0.5 + 0.5 * np.sin(xx / 22 + 3 * n) * np.clip((yy - 380) / 300, 0, 1)
    top = np.clip(1.3 - yy / 900, 0.15, 1.3)
    v = (0.16 + 0.26 * top * (0.6 + 0.4 * folds)) * (0.8 + 0.4 * n) * (0.9 + 0.2 * n2)
    # stains / wear
    v *= 1 - 0.25 * np.clip(fbm(w, h, 4, 207, 6) - 0.6, 0, 1) * 3
    col = np.stack([v * 1.0, v * 0.92, v * 0.78], -1)
    # lapels & buttons
    s, c = surface(w, h)
    c.set_source_rgba(0, 0, 0, 0.55); c.set_line_width(4)
    c.move_to(320, 100); c.line_to(270, 330); c.line_to(305, 470); c.stroke()
    c.move_to(320, 100); c.line_to(372, 330); c.line_to(335, 470); c.stroke()
    c.move_to(320, 470); c.line_to(318, 880); c.stroke()
    for i in range(4):
        c.set_source_rgba(0.55, 0.48, 0.35, 0.9); c.arc(345, 500 + i * 80, 7, 0, 2 * math.pi); c.fill()
    det = to_np(s).astype(np.float32) / 255
    col = col * (1 - det[..., 3:4]) + det[..., [2, 1, 0]] * det[..., 3:4] * (det[..., 3:4] > 0)
    # rim light
    M = np.float32([[1, 0, 0], [0, 1, 6]]); sh = cv2.warpAffine(a, M, (w, h)); rim = np.clip(a - sh, 0, 1)
    col += rim[..., None] * np.array([0.6, 0.5, 0.35]) * 0.8
    out = np.empty((h, w, 4), np.uint8)
    for i in range(3): out[..., 2 - i] = np.clip(col[..., i] * a * 255, 0, 255)
    out[..., 3] = (a * 255).astype(np.uint8)
    # hanger + hook
    def hanger(c):
        c.set_source_rgb(0.35, 0.25, 0.15); c.set_line_width(10)
        c.move_to(150, 150); c.curve_to(220, 100, 420, 100, 490, 150); c.stroke()
        c.set_source_rgb(0.4, 0.4, 0.42); c.set_line_width(5)
        c.move_to(320, 105); c.line_to(320, 60); c.arc_negative(305, 50, 15, 0, math.pi * 1.1); c.stroke()
    hg = cairo_layer(w, h, hanger)
    return Img(s_alca.over(out, hg))

@C
def stone_small_img():
    import s_prairie
    hm, alb, mask = s_prairie.stone_maps()
    img = relight(hm, alb, strength=1.6, light=(-0.4, -0.9, 0.7), amb=0.18, col=(1.0, 0.92, 0.8), spec=0.05)
    img[..., :3] = (img[..., :3].astype(np.float32) * mask[..., None]).astype(np.uint8); img[..., 3] = (mask * 255).astype(np.uint8)
    sm = cv2.resize(img, (img.shape[1] // 2, img.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return Img(sm)

@C
def head_small_img():
    hgt, alb = s_alca.head_scene()
    img = relight(hgt, alb, strength=0.9, light=(0.2, -0.9, 0.8), amb=0.15, col=(1.0, 0.9, 0.75), spec=0.2)
    h, w = hgt.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.clip(1.4 - np.sqrt(((xx - 900) / 760) ** 2 + ((yy - 560) / 380) ** 2) * 1.4, 0, 1)
    img[..., :3] = (img[..., :3].astype(np.float32) * m[..., None]).astype(np.uint8); img[..., 3] = (m * 255).astype(np.uint8)
    sm = cv2.resize(img, (w // 3, h // 3), interpolation=cv2.INTER_AREA)
    return Img(sm)

def tag_img(lines, stamp=None, stamp_k=1.0, typed=None, w=520, h=300, seed=3):
    """Manila evidence tag. lines: list of (text, size, family). typed: chars to show (None=all)."""
    base = paper(w, h, seed, base=(0.82, 0.68, 0.45), stain=0.3, edge=0.5)
    a = np.ones((h, w), np.float32)
    s, c = surface(w, h)
    # clipped corners on left
    c.set_source_rgba(1, 1, 1, 1); poly(c, [(60, 0), (w, 0), (w, h), (60, h), (0, h - 60), (0, 60)]); c.fill()
    a = to_np(s)[..., 3].astype(np.float32) / 255 * torn_alpha(w, h, seed, 2)
    out = bgr_premult(base, a)
    sf_, c2 = surface(w, h)
    # hole ring
    c2.set_source_rgba(0.55, 0.42, 0.25, 1); c2.arc(48, h / 2, 22, 0, 2 * math.pi); c2.fill()
    c2.set_operator(cairo.OPERATOR_CLEAR); c2.arc(48, h / 2, 10, 0, 2 * math.pi); c2.fill(); c2.set_operator(cairo.OPERATOR_OVER)
    y = 70; total = sum(len(l[0]) for l in lines); shown = total if typed is None else typed
    for (txt, sz, fam) in lines:
        n = int(max(0, min(len(txt), shown))); shown -= len(txt)
        text(c2, txt[:n], 100, y, fam, sz, (0.12, 0.09, 0.07, 0.92)); y += sz * 1.35
    if stamp and stamp_k > 0:
        c2.save(); c2.translate(w * 0.62, h * 0.78); c2.rotate(-0.12); sc = 1 + 0.6 * (1 - stamp_k); c2.scale(sc, sc)
        tw = text_width(c2, stamp, 'Special Elite', 34)
        c2.set_source_rgba(0.62, 0.08, 0.06, 0.85 * stamp_k); c2.set_line_width(4)
        c2.rectangle(-tw / 2 - 14, -38, tw + 28, 54); c2.stroke()
        text(c2, stamp, 0, 0, 'Special Elite', 34, (0.62, 0.08, 0.06, 0.85 * stamp_k), align=0.5)
        c2.restore()
    ink = to_np(sf_)
    out = s_alca.over(out, (ink.astype(np.float32) * a[..., None]).astype(np.uint8))
    return out

@C
def spot_cone():
    return Img(cone_img(1100, 1500, (1.0, 0.9, 0.72), spread=0.33, falloff=0.9, soft=0.4))

@C
def pool_img():
    return Img(glow_img(900, (1.0, 0.88, 0.7), 1.6))

OBJ_X = [-1150, 0, 1150]

def room(fr, t, cam, spots=(1, 1, 1), objs=(True, True, True), look='archive', dust=1.0, extra=None):
    """Three plinths with coat / stone / head under spotlights. World: plinth top at wy=160, z=2.0."""
    fr.cam = cam; fr.look = LOOKS[look]
    fr.clear((0.01, 0.01, 0.012))
    z = 2.0
    fr.layer(room_wall(), z=3.0, wx=0, wy=-120, gain=(0.9, 0.9, 1.0))
    # light pools on the wall behind each object
    for i, x in enumerate(OBJ_X):
        if spots[i] > 0: fr.layer(pool_img(), z=2.9, wx=x, wy=-150, k=1.3, mode=1, opacity=0.35 * spots[i])
    fr.layer(floor_img(), z=1.6, wx=0, wy=330, ay=0, gain=(1, 1, 1))
    for i, x in enumerate(OBJ_X):
        sp = spots[i]
        g = 0.12 + 0.88 * sp
        fr.layer(plinth_img(), z=z, wx=x, wy=160, ay=0, gain=(g, g, g))
        if objs[i]:
            if i == 0: fr.layer(coat_img(), z=z, wx=x, wy=170, ay=900, k=0.62, gain=(g, g, g))
            elif i == 1: fr.layer(stone_small_img(), z=z, wx=x, wy=172, ay=stone_small_img().h - 6, k=0.82, gain=(g, g, g))
            else: fr.layer(head_small_img(), z=z, wx=x, wy=180, ay=head_small_img().h * 0.8, k=0.95, gain=(g, g, g))
        if sp > 0:
            fr.layer(spot_cone(), z=z, wx=x, wy=-760, ay=0, k=0.9, mode=1, opacity=0.33 * sp)
            fr.layer(pool_img(), z=1.65, wx=x * 0.98, wy=360, k=0.7, sy=0.22, mode=1, opacity=0.5 * sp)
    if dust > 0:
        rng = np.random.default_rng(11)
        for i in range(90):
            k_ = int(rng.integers(0, 3))
            if spots[k_] <= 0: continue
            x = OBJ_X[k_] + rng.normal(0, 170) + 30 * math.sin(t * 0.3 + i)
            y = rng.uniform(-700, 150) + ((t * 12 + i * 37) % 300) * 0.3
            fr.layer(s_alca.dust_sprite(), z=z - 0.15, wx=x, wy=y, k=0.4 + rng.random() * 0.6, mode=1, opacity=0.6 * spots[k_] * dust)
    if extra: extra(fr)
    fr.bloom = 0.4; fr.bthr = 165
