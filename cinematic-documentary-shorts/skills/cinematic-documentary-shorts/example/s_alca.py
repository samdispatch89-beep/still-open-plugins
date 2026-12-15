"""Alcatraz sets: exterior island at night, water, cellblock gallery, cell interior, dummy head."""
from art import *

NAVY = (0.035, 0.06, 0.1)
MOON = (0.75, 0.85, 1.0)
SODIUM = (1.0, 0.72, 0.38)

C = functools.lru_cache(None)

# ------------------------------------------------------------ exterior
@C
def sky_img():
    w, h = 2600, 1250
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None] * np.ones((1, w), np.float32)
    top, bot = np.array([0.01, 0.02, 0.045]), np.array([0.07, 0.11, 0.17])
    col = top[None, None] * (1 - t[..., None]) + bot[None, None] * t[..., None]
    # moon glow at (1750, 300)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - 1750) ** 2 + (yy - 330) ** 2)
    glow = np.exp(-d / 260) * 0.35 + np.exp(-d / 60) * 0.6
    col += glow[..., None] * np.array([0.55, 0.65, 0.8])[None, None]
    # clouds
    n = fbm(w, h, 6, 11, 3); n2 = fbm(w, h, 5, 12, 6)
    cl = np.clip((n * 0.7 + n2 * 0.3 - 0.48) * 3.2, 0, 1) * np.clip(1.2 - t * 0.6, 0, 1)
    lit = np.clip(1 - d / 900, 0, 1) ** 1.5
    ccol = np.array([0.05, 0.07, 0.1])[None, None] + lit[..., None] * np.array([0.35, 0.42, 0.52])[None, None] * (0.3 + 0.7 * n2[..., None])
    col = col * (1 - cl[..., None] * 0.9) + ccol * cl[..., None] * 0.9
    st = stars(w, h, 900, 3, 0.9) * (1 - cl) * np.clip(1 - glow * 2, 0, 1)
    col += st[..., None] * 0.9
    # moon disc
    md = np.clip((48 - d) / 2.0, 0, 1)
    mt = fbm(w, h, 3, 4, 40)
    col = col * (1 - md[..., None]) + md[..., None] * (np.array([0.92, 0.95, 1.0]) * (0.85 + 0.15 * mt[..., None]))
    bgr = np.clip(col[..., ::-1] * 255, 0, 255).astype(np.uint8)
    return Img(opaque(bgr))

@C
def city_img(bridge=True):
    """far shoreline hills + city lights (left = Golden Gate, right = city)."""
    w, h = 3000, 360
    def hills(c):
        c.move_to(0, h)
        pts = [(0, 250), (300, 210), (520, 230), (700, 190), (900, 240), (1300, 270), (1700, 255), (2100, 235), (2400, 200), (2700, 230), (3000, 215)]
        for p in pts: c.line_to(*p)
        c.line_to(w, h); c.close_path(); c.fill()
    a = mask_of(w, h, hills)
    out = sil(a, (0.025, 0.04, 0.065), rim=(0, 2, (0.3, 0.4, 0.55), 0.25, 1.5))
    # lights
    rng = np.random.default_rng(5); L = np.zeros((h, w), np.float32); Lc = np.zeros((h, w, 3), np.float32)
    for i in range(1400):
        x = int(rng.uniform(1300, 3000)); y = int(rng.uniform(262, 300) - (x - 1300) * 0.005 + rng.normal(0, 6))
        if 0 <= y < h:
            v = rng.random() ** 2
            col = SODIUM if rng.random() < 0.7 else (0.85, 0.9, 1.0)
            L[y, x] = v; Lc[y, x] = col
    Lb = cv2.GaussianBlur(L, (0, 0), 0.8) * 5 + cv2.GaussianBlur(L, (0, 0), 6) * 14
    Lcb = cv2.GaussianBlur(Lc * L[..., None], (0, 0), 3) / np.maximum(cv2.GaussianBlur(L, (0, 0), 3)[..., None], 1e-4)
    light = rgba_from(np.clip(Lb, 0, 1), (1, 1, 1))
    lf = light.astype(np.float32)
    for i in range(3): lf[..., 2 - i] *= np.clip(Lcb[..., i], 0, 1)
    # bridge (left)
    def bridge_fn(c):
        c.set_line_width(5)
        for tx in (260, 820):
            c.rectangle(tx - 7, 40, 14, 220); c.fill()
            c.rectangle(tx - 9, 70, 18, 6); c.fill(); c.rectangle(tx - 9, 130, 18, 6); c.fill()
        c.rectangle(0, 205, 1100, 7); c.fill()
        c.set_line_width(2.5)
        c.move_to(-200, 150); c.curve_to(60, 60, 200, 40, 260, 42); c.stroke()
        c.move_to(260, 42); c.curve_to(450, 200, 630, 200, 820, 42); c.stroke()
        c.move_to(820, 42); c.curve_to(900, 80, 1000, 160, 1100, 205); c.stroke()
    if bridge:
        ba = mask_of(w, h, bridge_fn)
        out = over(out, sil(ba, (0.03, 0.045, 0.07)))
    # bridge lights
    BL = np.zeros((h, w), np.float32)
    if bridge:
        for x in range(0, 1100, 22): BL[208, x] = 1
        for tx in (260, 820): BL[38, tx] = 1.5
    BLb = cv2.GaussianBlur(BL, (0, 0), 0.8) * 4 + cv2.GaussianBlur(BL, (0, 0), 5) * 10
    bl = rgba_from(np.clip(BLb, 0, 1), (1.0, 0.55, 0.35))
    glow = np.clip(lf + bl.astype(np.float32), 0, 255).astype(np.uint8)
    return Img(out), Img(glow)

def over(a, b):
    """premult over: b over a"""
    af = a.astype(np.float32); bf = b.astype(np.float32)
    o = bf + af * (1 - bf[..., 3:4] / 255)
    return np.clip(o, 0, 255).astype(np.uint8)

@C
def island_img():
    """Alcatraz island silhouette with cellhouse, lighthouse, water tower. Returns (body, windows glow, lamp pos)."""
    w, h = 2200, 820
    base = 760
    def rock(c):
        c.move_to(0, h); c.line_to(0, base + 10)
        pts = [(40, 742), (90, 728), (120, 735), (170, 700), (215, 690), (240, 660), (300, 650), (330, 628), (390, 615), (420, 590),
               (470, 575), (520, 560), (560, 548), (610, 540), (650, 515), (700, 498), (760, 482), (830, 470), (900, 466), (1000, 458),
               (1100, 452), (1200, 450), (1300, 451), (1400, 453), (1470, 462), (1540, 470), (1600, 488), (1650, 500), (1700, 522),
               (1760, 540), (1800, 562), (1860, 590), (1900, 612), (1950, 640), (2000, 662), (2060, 690), (2120, 716), (2170, 735), (2200, 745)]
        rng = np.random.default_rng(3)
        for (px_, py_) in pts: c.line_to(px_ + rng.normal(0, 3), py_ + rng.normal(0, 4))
        c.line_to(w, h); c.close_path(); c.fill()
        # shrubs along slopes
        for i in range(70):
            x_ = rng.uniform(150, 2100); y_ = np.interp(x_, [p[0] for p in pts], [p[1] for p in pts]) + rng.uniform(-6, 30)
            r_ = rng.uniform(8, 26); c.arc(x_, y_, r_, 0, 2 * math.pi); c.fill()
        # rocky waterline
        for i in range(160):
            x_ = rng.uniform(0, 2200); c.arc(x_, rng.uniform(735, 770), rng.uniform(6, 22), 0, 2 * math.pi); c.fill()
        # terraces
        c.rectangle(250, 610, 520, 40); c.fill(); c.rectangle(1560, 560, 300, 50); c.fill()
        # sea wall / dock
        c.rectangle(1650, 700, 420, 60); c.fill()
        # cellhouse block
        c.rectangle(700, 300, 760, 170); c.fill()
        c.rectangle(740, 270, 680, 40); c.fill()
        # roof vents / monitors
        for x in range(780, 1400, 110): c.rectangle(x, 250, 50, 24); c.fill()
        # lighthouse
        c.move_to(1500, 470); c.line_to(1515, 140); c.line_to(1545, 140); c.line_to(1560, 470); c.fill()
        c.rectangle(1505, 115, 50, 30); c.fill(); c.rectangle(1500, 108, 60, 8); c.fill()
        c.move_to(1512, 108); c.line_to(1530, 86); c.line_to(1548, 108); c.fill()
        # warden house & lower buildings
        c.rectangle(1440, 380, 120, 90); c.fill()
        c.rectangle(300, 560, 300, 90); c.fill(); c.rectangle(330, 530, 200, 40); c.fill()
        c.rectangle(1700, 520, 260, 90); c.fill()
        # water tower
        c.rectangle(560, 330, 110, 70); c.fill()
        for x in (568, 600, 632, 660): c.rectangle(x, 400, 6, 120); c.fill()
        # chimney
        c.rectangle(1000, 140, 34, 160); c.fill()
    a = mask_of(w, h, rock)
    tex = 0.75 + 0.5 * fbm(w, h, 5, 21, 8)
    body = sil(a, (0.03, 0.045, 0.07), rim=(2, 4, (0.45, 0.55, 0.72), 0.9, 1.5), tex=tex)
    # windows
    rng = np.random.default_rng(9); L = np.zeros((h, w), np.float32)
    for row in range(3):
        for col in range(30):
            x = 715 + col * 25; y = 320 + row * 45
            v = 1.0 if rng.random() < 0.35 else (0.18 if rng.random() < 0.5 else 0)
            L[y:y + 22, x:x + 9] = v
    for (x0, y0, x1, y1, n) in [(310, 575, 590, 600, 9), (1710, 540, 1950, 560, 8), (1450, 400, 1550, 420, 3)]:
        for i in range(n):
            x = int(x0 + (x1 - x0) * (i + 0.5) / n)
            if rng.random() < 0.6: L[y0:y1, x:x + 10] = 0.8
    Lb = L * 0.9 + cv2.GaussianBlur(L, (0, 0), 5) * 1.2 + cv2.GaussianBlur(L, (0, 0), 25) * 2.5
    glow = rgba_from(np.clip(Lb, 0, 1), SODIUM)
    return Img(body), Img(glow), (1530, 128)

@C
def wave_noise():
    return tileable_noise(512, 512, 31, 4, 5)

@C
def water_maps(hy, mw, mh):
    ys = np.arange(mh, dtype=np.float32)[:, None]; xs = np.arange(mw, dtype=np.float32)[None, :]
    dy = np.maximum(ys - hy, 0.6)
    depth = 60.0 / dy
    u = (xs - mw / 2) * depth * 0.9
    v = depth * 40 + 0 * xs
    return u.astype(np.float32), v.astype(np.float32), depth.astype(np.float32)

def water(fr, t, horizon_y, moon_x, refl=None, tint=(0.05, 0.08, 0.12), glit=1.0, speed=1.0, fog_y=None):
    """Draw animated water below horizon_y (screen). refl: optional premult BGRA screen-size reflection image."""
    mw, mh = 640, 360
    hy = (horizon_y) / H * mh
    hyi = int(max(0, math.floor(hy)))
    if hyi >= mh: return
    u, v, depth = water_maps(round(hy, 1), mw, mh)
    n = wave_noise()
    ox, oy = t * 9 * speed, t * 22 * speed
    mx = np.mod(u + ox, 512).astype(np.float32); my = np.mod(v + oy, 512).astype(np.float32)
    w1 = cv2.remap(n, mx[hyi:], my[hyi:], cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    mx2 = np.mod(u * 1.7 - ox * 1.3 + 100, 512).astype(np.float32); my2 = np.mod(v * 1.6 - oy * 0.7, 512).astype(np.float32)
    w2 = cv2.remap(n, mx2[hyi:], my2[hyi:], cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    wv = w1 * 0.6 + w2 * 0.4
    rows = mh - hyi
    yrel = np.arange(rows, dtype=np.float32)[:, None] / max(1, rows)
    xs = np.arange(mw, dtype=np.float32)[None, :]
    mxs = moon_x / W * mw
    width = 7 + yrel * 70
    path = np.exp(-((xs - mxs) / width) ** 2)
    gl = np.clip((wv - 0.56) * 7, 0, 1) ** 2.5 * path * 1.1 * glit + path * 0.035 * glit
    base = np.array(tint, np.float32)
    col = np.empty((rows, mw, 3), np.float32)
    shade = 0.55 + 0.9 * (1 - yrel) ** 3 + (wv - 0.5) * 0.35
    for i in range(3): col[..., i] = base[i] * shade
    col += gl[..., None] * np.array(MOON, np.float32)[None, None]
    img = np.zeros((mh, mw, 4), np.uint8)
    img[hyi:, :, 2] = np.clip(col[..., 0] * 255, 0, 255); img[hyi:, :, 1] = np.clip(col[..., 1] * 255, 0, 255)
    img[hyi:, :, 0] = np.clip(col[..., 2] * 255, 0, 255); img[hyi:, :, 3] = 255
    # soft horizon edge
    if hyi > 0: img[hyi - 1, :, 3] = 0
    fr.screen_layer(img)
    if refl is not None:
        # wobble reflection by wave field
        rs = cv2.resize(refl, (mw, mh), interpolation=cv2.INTER_AREA)
        dx = (wv - 0.5) * 10 * (0.3 + yrel * 2)
        ys, xs2 = np.mgrid[hyi:mh, 0:mw].astype(np.float32)
        r = cv2.remap(rs, xs2 + dx, ys + (wv - 0.5) * 6, cv2.INTER_LINEAR)
        full = np.zeros_like(rs); full[hyi:] = r
        fr.screen_layer(full, mode=1, opacity=0.8)

def island_reflection(fr, island, glow, wx, wy, z, horizon_y, k=1.0):
    """Build a screen-space reflection image of island glow (lights) flipped about horizon."""
    tmp = Frame(); tmp.cam = fr.cam; tmp.buf[...] = 0
    tmp.layer(glow, z=z, wx=wx, wy=wy, k=k, ay=glow.h, ax=glow.w / 2, blur=0)
    b = tmp.buf
    hy = int(horizon_y)
    out = np.zeros_like(b)
    n = min(hy, H - hy)
    if n > 0:
        out[hy:hy + n] = b[hy - n:hy][::-1]
    out = cv2.GaussianBlur(out, (0, 0), sigmaX=3, sigmaY=14)
    return out

def dark_reflection(fr, body, wx, wy, z, k):
    """Flipped dark silhouette of the island darkening the water below it."""
    tmp = Frame(); tmp.cam = fr.cam; tmp.buf[...] = 0
    tmp.layer(body, z=z, wx=wx, wy=wy, k=k, ay=body.h - 60, blur=0)
    a = tmp.buf[..., 3]
    _, wl = fr.project(wx, wy, z)
    wl = int(wl); n = min(wl, H - wl)
    if n <= 0: return
    m = np.zeros((H, W), np.float32); m[wl:wl + n] = a[wl - n:wl][::-1].astype(np.float32) / 255
    yy = np.arange(H, dtype=np.float32)[:, None]
    m *= np.clip(1 - (yy - wl) / (n * 0.9 + 1), 0, 1) * 0.75
    m = cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4)), (0, 0), sigmaX=1.5, sigmaY=4)
    img = rgba_from(m, (0.0, 0.01, 0.02))
    fr.screen_layer(img, k=4)
    # foam line at waterline
    fl = np.zeros((H // 4, W // 4), np.float32)
    row = a[min(H - 1, wl + 1)].astype(np.float32) / 255
    row4 = cv2.resize(row[None], (W // 4, 1))[0]
    yy4 = wl // 4
    if 0 <= yy4 < H // 4 - 2: fl[yy4] = row4; fl[yy4 + 1] = row4 * 0.5
    fl = cv2.GaussianBlur(fl, (0, 0), sigmaX=2, sigmaY=0.6) * 0.5
    fr.screen_layer(rgba_from(np.clip(fl, 0, 1), (0.6, 0.7, 0.8)), k=4, mode=1)

def lighthouse_beam(fr, px, py, ang, length=1400, width=0.11, strength=0.9):
    """Additive rotating beam from screen point (px,py). ang: radians (0 = toward camera / right)."""
    s, c = surface(W // 2, H // 2)
    c.scale(0.5, 0.5)
    for side in (0, math.pi):
        a = ang + side
        vis = abs(math.cos(a))  # foreshortening: beam pointing sideways is long
        L = length * (0.25 + 0.75 * abs(math.sin(a)))
        dirx = math.sin(a)
        g = cairo.LinearGradient(px, py, px + dirx * L, py)
        k = strength * (0.35 + 0.65 * vis)
        g.add_color_stop_rgba(0, 1, 0.95, 0.85, 0.55 * k); g.add_color_stop_rgba(1, 1, 0.95, 0.85, 0)
        c.set_source(g)
        sp = width * L
        c.move_to(px, py); c.line_to(px + dirx * L, py - sp); c.line_to(px + dirx * L, py + sp * 0.6); c.close_path(); c.fill()
    a = to_np(s)
    a = cv2.GaussianBlur(a, (0, 0), 6)
    fr.screen_layer(a, mode=1)

# fog
@C
def fog1(): return Img(fog_tex(1024, 512, 41, 4, 0.3, 0.9, (0.55, 0.62, 0.72), 0.55))
@C
def fog2(): return Img(fog_tex(1024, 512, 42, 3, 0.35, 0.95, (0.45, 0.52, 0.62), 0.45))

def exterior(fr, t, cam, fogk=1.0, beam=True, lights=1.0, horizon=0.0):
    """Wide establishing view of Alcatraz. cam: Cam. world: horizon at wy=horizon (screen y H/2+zoom*wy at infinity)."""
    fr.cam = cam
    fr.look = LOOKS['night']
    fr.clear(NAVY)
    sky = sky_img()
    fr.layer(sky, z=30, wy=-330 + horizon, ay=330, wx=-250)  # bottom of sky at near-horizon
    cityb, cityg = city_img()
    hz = horizon + 22
    fr.layer(cityb, z=10, wx=-200, wy=hz + 20, ay=cityb.h)
    fr.layer(cityg, z=10, wx=-200, wy=hz + 20, ay=cityg.h, mode=1, opacity=lights)
    f2 = fog2()
    fr.layer(f2, z=8, wx=t * 6, wy=hz - 40, k=2.2, opacity=0.35 * fogk, wrap=False, mode=1)
    body, glow, lamp = island_img()
    iz, iwx, iwy = 3.2, 120, hz + 26
    horizon_screen = H / 2 + cam.zoom * (hz * 1.0 - cam.y / 1e6)  # approx at infinity
    horizon_screen = fr.project(0, hz + 22, 1e5)[1]
    refl = island_reflection(fr, body, glow, iwx, iwy, iz, horizon_screen, k=0.62)
    water(fr, t, horizon_screen, fr.project(1750 - 1300 - 250, 0, 30)[0], refl=refl)
    dark_reflection(fr, body, iwx, iwy, iz, 0.62)
    fr.layer(body, z=iz, wx=iwx, wy=iwy, ay=body.h - 60, k=0.62)
    fr.layer(glow, z=iz, wx=iwx, wy=iwy, ay=glow.h - 60, k=0.62, mode=1, opacity=lights)
    # lamp position on screen
    lx = iwx + (lamp[0] - body.w / 2) * 0.62; ly = iwy + (lamp[1] - (body.h - 60)) * 0.62
    sx, sy = fr.project(lx, ly, iz)
    if beam:
        lighthouse_beam(fr, sx, sy, t * 0.9, length=1500 * fr.cam.zoom, strength=1.4)
        fr.layer(glow_img(90, (1, 0.95, 0.8), 1.6, 1.0), screen=True, wx=sx - W / 2, wy=sy - H / 2, mode=1, k=1.0)
    f1 = fog1()
    fr.layer(f1, z=2.0, wx=-t * 14, wy=hz + 40, k=2.6, opacity=0.5 * fogk, mode=1)
    fr.bloom = 0.5; fr.bthr = 150
    return sx, sy

# ------------------------------------------------------------ dummy head close-up (heightmap)
def ell(xx, yy, cx, cy, rx, ry, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    X = ((xx - cx) * ca + (yy - cy) * sa) / rx; Y = (-(xx - cx) * sa + (yy - cy) * ca) / ry
    r2 = X * X + Y * Y
    return np.sqrt(np.clip(1 - r2, 0, 1)), r2

HEADM = {}
@C
def head_scene():
    """Returns (height, albedo BGR, alpha-mask-of-head) for a head lying on a pillow, face to the right."""
    w, h = 1800, 1000
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # pillow + blanket base
    pil, _ = ell(xx, yy, 900, 640, 860, 330)
    hgt = pil * 120
    wr = fbm(w, h, 5, 71, 6)
    hgt += (wr - 0.5) * 30 * pil
    # blanket in front (lower part)
    bl_top = 760 + 40 * np.sin(xx / 210) + 20 * np.sin(xx / 73 + 1)
    blanket = np.clip((yy - bl_top) / 40, 0, 1)
    folds = np.sin(xx / 55 + np.sin(yy / 90) * 2) * 12 + (fbm(w, h, 4, 72, 5) - 0.5) * 40
    hgt = np.maximum(hgt, blanket * (150 + folds) )
    # head: skull lying on side (we see side/top), face toward right
    def smax(a, b, k=18.0): return k * np.log(np.exp(a / k) + np.exp(b / k))
    sk, r2 = ell(xx, yy, 850, 470, 220, 185, -0.12)
    head = sk * 185
    fc, _ = ell(xx, yy, 1000, 515, 135, 150, 0.2)
    head = smax(head, fc * 165, 22)
    jaw, _ = ell(xx, yy, 1005, 600, 105, 72, 0.35)
    head = smax(head, jaw * 135, 18)
    def bump(cx, cy, rx, ry, a): return np.exp(-ell(xx, yy, cx, cy, rx, ry, a)[1] * 2.2)
    nose = bump(1105, 505, 30, 44, 0.45); head += nose * 38 * (fc > 0)
    brow = bump(1055, 445, 70, 24, 0.25); head += brow * 9
    eye = bump(1058, 474, 40, 18, 0.25); head -= eye * 8
    lid = bump(1060, 477, 34, 12, 0.25); head += lid * 6
    lip = bump(1078, 588, 30, 11, 0.35); head += lip * 6
    ear = bump(880, 525, 32, 48, 0.1); head += ear * 12
    head = np.where(np.maximum(np.maximum(sk, fc), jaw) > 0, head, 0)
    hm = (np.maximum(np.maximum(sk, fc), jaw) > 0.02).astype(np.float32)
    hm = cv2.GaussianBlur(hm, (0, 0), 1.2)
    base = 110
    hgt = hgt * (1 - hm) + (base + head) * hm
    # hair: strands texture on skull region (upper-left part)
    hair_region = np.clip(sk * 3, 0, 1) * np.clip((1.0 - (xx - 760) / 260) * 0.8 + (440 - yy) / 120, 0, 1)
    hair_region = np.clip(hair_region, 0, 1) * (1 - np.clip((fc - 0.2) * 3, 0, 1))
    rng = np.random.default_rng(5)
    strands = np.zeros((h, w), np.float32)
    s_, c_ = surface(w, h); c_.set_source_rgba(1, 1, 1, 0.5); c_.set_line_width(1.6)
    for i in range(2600):
        x0 = rng.uniform(560, 1020); y0 = rng.uniform(270, 600)
        L = rng.uniform(30, 120); a = rng.normal(-2.6, 0.35)
        c_.move_to(x0, y0); c_.curve_to(x0 + math.cos(a) * L * 0.3, y0 + math.sin(a) * L * 0.3 + rng.normal(0, 8),
                                        x0 + math.cos(a) * L * 0.7, y0 + math.sin(a) * L * 0.7 + rng.normal(0, 8),
                                        x0 + math.cos(a) * L, y0 + math.sin(a) * L)
        c_.stroke()
    strands = to_np(s_)[..., 3].astype(np.float32) / 255
    hair = np.clip(hair_region * 1.3, 0, 1)
    hgt += hair * (strands * 6 + 6)
    # albedo
    alb = np.zeros((h, w, 3), np.float32)
    pill = np.array([0.80, 0.80, 0.78]) * (0.9 + 0.1 * wr[..., None])
    alb[:] = pill
    blk = np.array([0.30, 0.32, 0.34]) * (0.85 + 0.3 * fbm(w, h, 4, 73, 30)[..., None])
    alb = alb * (1 - blanket[..., None]) + blk * blanket[..., None]
    paint = fbm(w, h, 5, 74, 12)
    skin = np.array([0.80, 0.58, 0.45]) * (0.82 + 0.3 * paint[..., None])
    alb = alb * (1 - hm[..., None]) + skin * hm[..., None]
    # cheek blush, lips, painted brow, eyelid line
    ck, _ = ell(xx, yy, 1030, 545, 50, 34, 0.2); alb[..., 0] += ck * 0.08 * hm; alb[..., 1] -= ck * 0.04 * hm
    alb[..., :] -= np.clip(lip[..., None] * 2, 0, 1) * np.array([-0.01, 0.10, 0.08]) * hm[..., None]
    s2, c2 = surface(w, h); c2.set_source_rgba(1, 1, 1, 1)
    c2.set_line_width(3); c2.move_to(1012, 436); c2.curve_to(1040, 418, 1080, 418, 1105, 438); c2.stroke()   # brow
    c2.set_line_width(3); c2.move_to(1025, 476); c2.curve_to(1050, 486, 1080, 486, 1098, 474); c2.stroke()  # eyelid
    for i in range(6): c2.move_to(1030 + i * 12, 480 + i * 0.5); c2.line_to(1027 + i * 13, 488 + i * 0.7); c2.stroke()
    lines = to_np(s2)[..., 3].astype(np.float32) / 255
    alb -= lines[..., None] * np.array([0.42, 0.36, 0.30])
    # cracks in plaster
    s3, c3 = surface(w, h); c3.set_source_rgba(1, 1, 1, 1); c3.set_line_width(1.6)
    for k_ in range(5):
        x0, y0 = rng.uniform(950, 1100), rng.uniform(500, 620)
        c3.move_to(x0, y0)
        for j in range(8): x0 += rng.normal(10, 8); y0 += rng.normal(0, 9); c3.line_to(x0, y0)
        c3.stroke()
    cr = to_np(s3)[..., 3].astype(np.float32) / 255 * hm
    alb -= cr[..., None] * 0.35; hgt -= cr * 3
    # chipped spot revealing white plaster near jaw
    chip, _ = ell(xx, yy, 1040, 640, 18, 10, 0.4); chip = np.clip(chip * 4, 0, 1) * hm
    alb = alb * (1 - chip[..., None]) + np.array([0.92, 0.9, 0.86]) * chip[..., None]; hgt -= chip * 2
    # hair color
    hc = np.array([0.16, 0.11, 0.07]) * (0.6 + 0.8 * strands[..., None])
    alb = alb * (1 - hair[..., None]) + hc * hair[..., None]
    bgr = np.clip(alb[..., ::-1] * 255, 0, 255).astype(np.uint8)
    hgt = cv2.GaussianBlur(hgt.astype(np.float32), (0, 0), 1.0)
    HEADM['hm'] = hm; HEADM['hair'] = hair; HEADM['lines'] = lines; HEADM['strands'] = strands
    return hgt, bgr

def head_closeup(fr, t, light_pos, light_k=1.0, zoom=1.0, cx=0.0, cy=0.0, amb=0.05, warm=True):
    hgt, alb = head_scene()
    lp = light_pos
    col = (1.0, 0.88, 0.7) if warm else (0.6, 0.75, 1.0)
    img = relight(hgt, alb, strength=0.9, point=(lp[0], lp[1], 700), amb=amb, col=tuple(c * light_k for c in col), spec=0.25, falloff=2.2e-6)
    # flashlight vignette: darken outside a soft spot around light target
    h_, w_ = hgt.shape
    yy, xx = np.mgrid[0:h_:4, 0:w_:4].astype(np.float32)
    d = np.sqrt((xx - lp[0]) ** 2 + (yy - lp[1]) ** 2)
    spot = np.clip(1.25 - d / 520, 0.0, 1) ** 1.6 * light_k + amb * 1.5
    spot = cv2.resize(spot, (w_, h_))
    img[..., :3] = (img[..., :3].astype(np.float32) * np.clip(spot, 0, 1.2)[..., None]).clip(0, 255).astype(np.uint8)
    fr.clear((0, 0, 0))
    fr.cam = Cam(x=cx, y=cy, zoom=zoom)
    fr.layer(Img(img), z=1.0, k=1.12)

# ------------------------------------------------------------ cellblock gallery (lateral view)
CELLW = 400
NCELL = 9

def _cell_interior(c, x0, lit, idx, occupied=True, vent_open=False):
    """Draw one cell interior (back wall, bunk, head) into cairo ctx at x offset x0. Image height 900."""
    H_ = 900
    wall = (0.42, 0.40, 0.37) if lit else (0.085, 0.11, 0.15)
    c.set_source_rgb(*wall); c.rectangle(x0, 0, CELLW, H_); c.fill()
    # side wall shading
    g = cairo.LinearGradient(x0, 0, x0 + CELLW, 0)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(0.2, 0, 0, 0, 0.0); g.add_color_stop_rgba(0.85, 0, 0, 0, 0.0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    c.set_source(g); c.rectangle(x0, 0, CELLW, H_); c.fill()
    # vent grille low on back wall
    c.set_source_rgb(*((0.16, 0.15, 0.14) if lit else (0.02, 0.03, 0.04)))
    c.rectangle(x0 + 250, 640, 80, 60); c.fill()
    c.set_source_rgb(*((0.5, 0.48, 0.45) if lit else (0.07, 0.09, 0.12)))
    for i in range(6): c.rectangle(x0 + 254 + i * 13, 644, 5, 52); c.fill()
    # shelf + items
    c.set_source_rgb(*((0.3, 0.27, 0.22) if lit else (0.04, 0.05, 0.07))); c.rectangle(x0 + 40, 300, 170, 14); c.fill()
    for i in range(4):
        c.rectangle(x0 + 50 + i * 36, 250 + (i % 2) * 15, 24, 50 - (i % 2) * 15); c.fill()
    # sink
    c.rectangle(x0 + 300, 480, 70, 40); c.fill()
    # bunk
    frame = (0.22, 0.22, 0.22) if lit else (0.03, 0.04, 0.05)
    c.set_source_rgb(*frame); c.rectangle(x0 + 20, 610, 300, 18); c.fill()
    for xx in (x0 + 24, x0 + 300): c.rectangle(xx, 610, 12, 140); c.fill()
    # mattress & blanket lump
    blanket = (0.33, 0.33, 0.36) if lit else (0.06, 0.075, 0.1)
    c.set_source_rgb(*blanket)
    c.move_to(x0 + 20, 612); c.curve_to(x0 + 60, 560, x0 + 140, 548, x0 + 200, 560)
    c.curve_to(x0 + 250, 570, x0 + 260, 585, x0 + 270, 590); c.line_to(x0 + 320, 600); c.line_to(x0 + 320, 615); c.line_to(x0 + 20, 615); c.fill()
    # pillow
    c.set_source_rgb(*((0.75, 0.74, 0.7) if lit else (0.12, 0.14, 0.18)))
    c.save(); c.translate(x0 + 285, 585); c.scale(44, 20); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    if occupied:
        # head (back of head + hair toward camera, face to wall)
        c.set_source_rgb(*((0.72, 0.52, 0.42) if lit else (0.07, 0.07, 0.08)))
        c.save(); c.translate(x0 + 282, 563); c.scale(28, 25); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        c.set_source_rgb(*((0.18, 0.12, 0.08) if lit else (0.02, 0.02, 0.025)))
        c.save(); c.translate(x0 + 277, 557); c.scale(27, 22); c.arc(0, 0, 1, math.pi * 0.85, math.pi * 2.2); c.restore(); c.fill()

@C
def cells_img(lit, empty=()):
    w, h = CELLW * NCELL, 900
    def fn(c):
        for i in range(NCELL): _cell_interior(c, i * CELLW, lit, i, occupied=(i not in empty))
    a = cairo_layer(w, h, fn)
    if lit:
        tex = fbm(w, h, 5, 88, 20)
        a[..., :3] = (a[..., :3].astype(np.float32) * (0.85 + 0.3 * tex[..., None])).clip(0, 255).astype(np.uint8)
    return Img(a)

@C
def bars_img():
    w, h = CELLW * NCELL, 1200
    def fn(c):
        for i in range(NCELL):
            x0 = i * CELLW
            # concrete pillar between cells
            c.set_source_rgb(0.05, 0.065, 0.085); c.rectangle(x0 - 26, 0, 52, h); c.fill()
            g = cairo.LinearGradient(x0 - 26, 0, x0 + 26, 0); g.add_color_stop_rgba(0, 0.3, 0.35, 0.42, 0.35); g.add_color_stop_rgba(0.3, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0)
            c.set_source(g); c.rectangle(x0 - 26, 0, 52, h); c.fill()
            # top lock housing
            c.set_source_rgb(0.04, 0.05, 0.065); c.rectangle(x0, 120, CELLW, 70); c.fill()
            c.set_source_rgba(0.35, 0.4, 0.48, 0.5); c.rectangle(x0, 120, CELLW, 3); c.fill()
            # bars
            for b in range(1, 16):
                bx = x0 + b * CELLW / 16
                c.set_source_rgb(0.03, 0.04, 0.05); c.rectangle(bx - 5, 190, 10, 870); c.fill()
                c.set_source_rgba(0.45, 0.5, 0.58, 0.35); c.rectangle(bx - 4, 190, 2, 870); c.fill()
            for yb in (420, 690):
                c.set_source_rgb(0.03, 0.04, 0.05); c.rectangle(x0, yb, CELLW, 14); c.fill()
                c.set_source_rgba(0.45, 0.5, 0.58, 0.35); c.rectangle(x0, yb, CELLW, 2); c.fill()
            # floor lip
            c.set_source_rgb(0.04, 0.05, 0.06); c.rectangle(x0 - 30, 1060, CELLW + 60, 140); c.fill()
        # upper tier slab
        c.set_source_rgb(0.03, 0.04, 0.055); c.rectangle(-100, 0, w + 200, 120); c.fill()
    return Img(cairo_layer(w, h, fn))

@C
def railing_img():
    w, h = 5200, 300
    def fn(c):
        c.set_source_rgb(0.015, 0.02, 0.03)
        c.rectangle(0, 200, w, 100); c.fill()
        c.rectangle(0, 60, w, 14); c.fill()
        for x in range(0, w, 60): c.rectangle(x, 60, 8, 150); c.fill()
    return Img(cairo_layer(w, h, fn))

@C
def moon_shafts():
    w, h = 3400, 1300
    s, c = surface(w, h)
    for i in range(7):
        x = 300 + i * 450
        g = cairo.LinearGradient(x, 0, x + 700, h); g.add_color_stop_rgba(0, 0.6, 0.72, 0.9, 0.5); g.add_color_stop_rgba(1, 0.6, 0.72, 0.9, 0.0)
        c.set_source(g); poly(c, [(x, 0), (x + 120, 0), (x + 120 + 700, h), (x + 700, h)]); c.fill()
    a = to_np(s)
    n = fbm(w // 4, h // 4, 4, 91, 6); n = cv2.resize(n, (w, h))
    a = (a.astype(np.float32) * (0.4 + 0.8 * n[..., None])).clip(0, 255).astype(np.uint8)
    return Img(cv2.GaussianBlur(a, (0, 0), 14))

@C
def lamp_glow(): return Img(glow_img(420, (1.0, 0.8, 0.55), 2.4, 0.6))
@C
def dust_sprite(): return Img(glow_img(16, (1, 0.95, 0.85), 1.5))

def guard_layer(phase, beam_ang, lit=0.0, h=440, light=True):
    """Guard silhouette (cap, uniform). Returns (img, hand position in img coords)."""
    w_, h_ = 360, 700
    s, c = surface(w_, h_)
    hands = figure(c, 150, h_ - 20, h, phase=phase, hat='cap', coat=0.12, color=(0.01, 0.012, 0.016, 1),
                   arms=((-0.15 + 0.3 * math.sin(phase) if phase is not None else 0.0, 0.3), (1.35, -0.5)), facing=1)
    # flashlight in forward hand
    hx, hy = hands[1]
    c.save(); c.translate(hx, hy); c.rotate(beam_ang); c.set_source_rgb(0.05, 0.05, 0.06); c.rectangle(-6, -8, 46, 16); c.fill()
    c.set_source_rgb(1, 0.95, 0.85); c.rectangle(38, -7, 4, 14); c.fill(); c.restore()
    return to_np(s), (hx + math.cos(beam_ang) * 42, hy + math.sin(beam_ang) * 42)

def guard_reach_layer(k, h=440):
    w_, h_ = 360, 700
    s, c = surface(w_, h_)
    hands = figure(c, 150, h_ - 20, h, hat='cap', coat=0.12, color=(0.01, 0.012, 0.016, 1), lean=0.6 * k,
                   arms=((0.1, 0.2), (0.8 + 0.9 * k, -0.2 * k)), facing=1)
    return to_np(s), hands[1]

def gallery(fr, t, guard_x, beam_target, cam, guard_phase=None, beam_on=1.0, empty=(), fog=1.0, morning=0.0, guard=True,
            guard_vis=1.0, roll=None, guard_reach=0.0):
    """Lateral view of cell row. World units: cells layer at z=1.6, bars z=1.25, guard z=1.05.
    beam_target: world x at cell-interior depth where the flashlight points (spot center)."""
    fr.cam = cam; fr.look = LOOKS['cold']
    fr.clear((0.01, 0.014, 0.02))
    cz, bz, gz = 1.6, 1.25, 1.05
    dark = cells_img(False, tuple(empty)); lit = cells_img(True, tuple(empty))
    ox = -CELLW * NCELL / 2
    cy = 40
    if morning > 0:
        fr.layer(dark, z=cz, wx=0, wy=cy, gain=(1 + 5 * morning, 1 + 5.5 * morning, 1 + 6 * morning))
    else:
        fr.layer(dark, z=cz, wx=0, wy=cy)
    # flashlight spot on interior
    if beam_on > 0.01:
        sx, sy = fr.project(beam_target[0], beam_target[1], cz)
        tmp = Frame(); tmp.cam = fr.cam; tmp.buf[...] = 0
        tmp.layer(lit, z=cz, wx=0, wy=cy)
        m = np.zeros((H // 4, W // 4), np.float32)
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        d = np.sqrt(((xx - sx / 4) / 1.0) ** 2 + ((yy - sy / 4) / 0.8) ** 2)
        rad = 62 * fr.cam.zoom
        m = np.clip(1.15 - d / rad, 0, 1) ** 1.4 * beam_on
        m = cv2.resize(m, (W, H))
        b = fr.buf.astype(np.float32); l = tmp.buf.astype(np.float32)
        fr.buf[..., :3] = (b[..., :3] * (1 - m[..., None]) + l[..., :3] * m[..., None] * 1.15).clip(0, 255).astype(np.uint8)
    # lamps overhead (between bars and tier) & haze
    for i in range(-3, 4):
        lx = i * 700 + 200
        fr.layer(lamp_glow(), z=1.3, wx=lx, wy=-430, mode=1, opacity=0.45)
    if roll is not None:
        ci, p = roll
        hx0 = ci * CELLW + 282 - CELLW * NCELL / 2; hy0 = 563 - 450 + cy
        fall = clamp((p - 0.25) / 0.75)
        x = hx0 - 40 * eout(clamp(p / 0.4)) - 30 * fall; y = hy0 + 180 * fall ** 2
        s_, c_ = surface(80, 80)
        c_.translate(40, 40); c_.rotate(-p * 4)
        c_.set_source_rgb(0.72, 0.52, 0.42); c_.save(); c_.scale(28, 25); c_.arc(0, 0, 1, 0, 2 * math.pi); c_.restore(); c_.fill()
        c_.set_source_rgb(0.18, 0.12, 0.08); c_.save(); c_.scale(27, 22); c_.arc(0, 0, 1, math.pi * 0.85, math.pi * 2.2); c_.restore(); c_.fill()
        g_ = 0.5 + 0.9 * morning
        fr.layer(Img(to_np(s_)), z=cz, wx=x, wy=y, gain=(g_, g_, g_))
    fr.layer(bars_img(), z=bz, wx=0, wy=cy + 40)
    # guard
    hand_s = None
    if guard:
        ph = guard_phase
        img, hand = guard_layer(ph, 0.0) if guard_reach <= 0 else guard_reach_layer(guard_reach)
        gimg = Img(img)
        gy = 455
        fr.layer(gimg, z=gz, wx=guard_x, wy=gy, ax=150, ay=img.shape[0] - 20, opacity=guard_vis)
        hand_s = fr.project(guard_x + (hand[0] - 150), gy + (hand[1] - (img.shape[0] - 20)), gz)
    # beam cone (additive) from hand to spot
    if beam_on > 0.01 and hand_s is not None:
        sx, sy = fr.project(beam_target[0], beam_target[1], cz)
        s, c = surface(W // 2, H // 2); c.scale(0.5, 0.5)
        hx, hy = hand_s
        ang = math.atan2(sy - hy, sx - hx); L = math.hypot(sx - hx, sy - hy) + 60
        g = cairo.LinearGradient(hx, hy, hx + math.cos(ang) * L, hy + math.sin(ang) * L)
        g.add_color_stop_rgba(0, 1, 0.92, 0.75, 0.55 * beam_on); g.add_color_stop_rgba(1, 1, 0.92, 0.75, 0.08 * beam_on)
        c.set_source(g)
        sp0, sp1 = 8, 70 * fr.cam.zoom
        nx, ny = -math.sin(ang), math.cos(ang)
        ex, ey = hx + math.cos(ang) * L, hy + math.sin(ang) * L
        poly(c, [(hx + nx * sp0, hy + ny * sp0), (ex + nx * sp1, ey + ny * sp1), (ex - nx * sp1, ey - ny * sp1), (hx - nx * sp0, hy - ny * sp0)]); c.fill()
        a = cv2.GaussianBlur(to_np(s), (0, 0), 7)
        fr.screen_layer(a, mode=1, opacity=0.9)
        # dust in beam
        rng = np.random.default_rng(3)
        for i in range(40):
            u = rng.random(); off = (rng.random() - 0.5) * 2
            px = hx + (ex - hx) * u + nx * off * (sp0 + (sp1 - sp0) * u) * 0.8 + math.sin(t * 0.7 + i) * 6
            py = hy + (ey - hy) * u + ny * off * (sp0 + (sp1 - sp0) * u) * 0.8 + math.cos(t * 0.5 + i * 1.3) * 6
            fr.layer(dust_sprite(), screen=True, wx=px - W / 2, wy=py - H / 2, k=0.4 + rng.random() * 0.5, mode=1, opacity=0.5 * beam_on)
        fr.layer(glow_img(60, (1, 0.95, 0.85), 1.6, 1.0), screen=True, wx=hx - W / 2, wy=hy - H / 2, mode=1, k=1.0, opacity=beam_on)
    # haze
    fr.layer(fog1(), z=1.15, wx=-t * 10, wy=0, k=2.4, opacity=0.18 * fog, mode=1)
    # foreground railing (near camera, bottom)
    fr.layer(moon_shafts(), z=1.2, wx=-200 - t * 3, wy=-40, mode=1, opacity=0.32 * fog)
    fr.layer(railing_img(), z=0.62, wx=0, wy=300, ay=0, opacity=1.0)
    fr.bloom = 0.45; fr.bthr = 160
    return hand_s
