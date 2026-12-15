"""Science sets: lake sediment core on a bench (the witness), soil trench wall, ground macro (sherds, flint),
shell beads, and the great mound's building stages in cutaway. Hero surfaces use relit height maps."""
from s_case import *

look('lab', sat=0.9, sh=(-4, 2, 10), hi=(12, 6, -4), lift=(0.01, 0.012, 0.018), gamma=(1.04, 1.04, 1.05), gain=(1.08, 1.08, 1.08), contrast=0.2)
look('soil', sat=0.95, sh=(2, 2, 4), hi=(14, 8, -8), lift=(0.02, 0.016, 0.012), contrast=0.18)

# ------------------------------------------------------------ sediment core
YR0, YR1, PXY = 900, 1800, 6.5          # core covers 900..1800 AD, 6.5 px per year
def yr_x(yr): return (yr - 1350) * PXY  # world x (0 = 1350)
CORE_W, CORE_H = int((YR1 - YR0) * PXY) + 80, 300

@C
def core_maps():
    w, h = CORE_W, CORE_H; rng = np.random.default_rng(5)
    xs = np.arange(w, dtype=np.float32)
    prof = np.zeros(w, np.float32); x = 0
    while x < w:  # laminations
        t = int(rng.integers(3, 16)); prof[x:x + t] = rng.normal(0, 0.09) + (0.06 if rng.random() < 0.15 else 0); x += t
    prof = cv2.GaussianBlur(prof[None], (0, 0), 0.8)[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bow = 9 * ((yy - h / 2) / (h / 2)) ** 2                  # coring drag bows the layers
    v = np.interp((xx - bow).ravel(), xs, prof).reshape(h, w)
    n = fbm(w // 2, h // 2, 5, 51, 40); n = cv2.resize(n, (w, h))
    tone = 0.36 + v + 0.06 * (n - 0.5)
    # flood layer: pale silty band c.1155-1185 (schematic)
    fx0, fx1 = yr_x(1155) + w / 2, yr_x(1185) + w / 2
    fl = np.clip(np.minimum(xx - bow - fx0, fx1 - (xx - bow)) / 4, 0, 1)
    tone = tone * (1 - fl) + (0.68 + 0.05 * (n - 0.5)) * fl
    col = np.stack([tone * 0.72, tone * 0.82, tone * 0.95], -1)        # BGR: grey-brown mud
    col = col * (1 - fl[..., None]) + np.stack([tone * 0.7, tone * 0.82, tone * 0.9], -1) * fl[..., None]
    # flecks: charcoal and shell
    for i in range(900):
        cx, cy = rng.uniform(0, w), rng.uniform(10, h - 10); r = rng.uniform(0.8, 2.6)
        cv2.circle(col, (int(cx), int(cy)), int(r), (0.08, 0.08, 0.09) if rng.random() < 0.7 else (0.85, 0.85, 0.82), -1, cv2.LINE_AA)
    hm = fbm(w // 3, h // 3, 5, 52, 30); hm = cv2.resize(hm, (w, h)) * 1.6 + v * 5
    hm += (1 - fl) * 0 + fl * 1.5
    # tube: half-pipe rims top and bottom
    rim = np.clip(1 - np.minimum(yy, h - 1 - yy) / 16, 0, 1)
    hm = hm * (1 - rim) + rim * 14 * np.sin(rim * math.pi / 2)
    col = col * (1 - rim[..., None]) + np.array([0.82, 0.84, 0.84])[None, None] * rim[..., None]
    alb = np.clip(col * 255, 0, 255).astype(np.uint8)
    return hm.astype(np.float32), opaque(alb)

@functools.lru_cache(maxsize=6)
def core_lit(lx_q):
    hm, alb = core_maps()
    lit = relight(hm, alb, 3.0, light=(lx_q, -0.55, 0.62), amb=0.32, col=(1.0, 0.95, 0.86), spec=0.35)
    return Img(lit)

@C
def bench_img():
    w, h = 7600, 1700
    n = cv2.resize(fbm(w // 8, h // 8, 5, 61, 5), (w, h)); n2 = cv2.resize(fbm(w // 4, h // 4, 4, 62, 50), (w, h))
    v = 0.1 + 0.05 * n + 0.02 * n2
    return Img(opaque(np.clip(np.stack([v * 1.05, v * 1.0, v * 0.95], -1) * 255, 0, 255).astype(np.uint8)))

@C
def tape_img():
    w, h = CORE_W, 90
    s, c = surface(w, h); c.set_source_rgba(0.92, 0.9, 0.84, 1); c.rectangle(0, 0, w, h); c.fill()
    for yr in range(YR0, YR1 + 1, 10):
        x = yr_x(yr) + w / 2; big = yr % 100 == 0; mid = yr % 50 == 0
        c.set_source_rgba(0.1, 0.1, 0.1, 1); c.rectangle(x - 1, 0, 2, 34 if big else (22 if mid else 12)); c.fill()
        if big: text(c, f"{yr}", x, 74, 'Special Elite', 30, (0.1, 0.1, 0.1, 1), align=0.5)
    text(c, "years AD (approx.)", 30, 74, 'Special Elite', 22, (0.35, 0.3, 0.25, 1))
    return Img(to_np(s))

def series(kind):
    if kind == 'rain':
        k = [(900, 0.62), (1000, 0.66), (1050, 0.7), (1100, 0.72), (1150, 0.6), (1200, 0.38), (1250, 0.3), (1300, 0.34), (1350, 0.42), (1400, 0.5), (1500, 0.55), (1650, 0.58), (1800, 0.6)]
    elif kind == 'stanol':
        k = [(900, 0.08), (1000, 0.14), (1050, 0.45), (1100, 0.88), (1150, 0.95), (1200, 0.82), (1250, 0.5), (1300, 0.3), (1350, 0.14), (1400, 0.06), (1450, 0.18),
             (1500, 0.42), (1550, 0.55), (1600, 0.68), (1650, 0.8), (1700, 0.4), (1750, 0.25), (1800, 0.2)]
    else:
        k = [(900, 0.1), (1800, 0.1)]
    return k

def graph_strip(fr, kind, prog, y=-340, label=None, col=(0.62, 0.1, 0.06), z=1.0, marks=()):
    """Ink line over the core, drawn up to year `prog` (absolute year) in screen space via projection."""
    pts = series(kind); yrs = np.arange(YR0, YR1 + 1, 4)
    vals = np.interp(yrs, [p[0] for p in pts], [p[1] for p in pts])
    vals = cv2.GaussianBlur(vals.astype(np.float32)[None], (0, 0), 3)[0]
    s, c = surface(W, H)
    # paper strip behind the line
    p0 = fr.project(yr_x(YR0), y - 130, z); p1 = fr.project(yr_x(YR1), y + 130, z)
    c.set_source_rgba(0.9, 0.87, 0.78, 0.93); c.rectangle(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]); c.fill()
    c.set_source_rgba(0.3, 0.45, 0.6, 0.25); c.set_line_width(1)
    for yr in range(YR0, YR1 + 1, 50):
        q = fr.project(yr_x(yr), y, z); c.move_to(q[0], p0[1]); c.line_to(q[0], p1[1]); c.stroke()
    c.set_source_rgba(*col, 0.95); c.set_line_width(4.5 * fr.cam.zoom)
    first = True
    for yr, v in zip(yrs, vals):
        if yr > prog: break
        q = fr.project(yr_x(yr), y + 110 - v * 220, z)
        if first: c.move_to(*q); first = False
        else: c.line_to(*q)
    c.stroke()
    if label:
        q = fr.project(yr_x(YR0) + 40, y - 95, z)
        text(c, label, q[0], q[1], 'Special Elite', 30 * fr.cam.zoom, (0.15, 0.12, 0.1, 0.95))
    for (yr, txt, k) in marks:
        if k <= 0: continue
        v = float(np.interp(yr, yrs, vals)); q = fr.project(yr_x(yr), y + 110 - v * 220, z)
        c.set_source_rgba(*col, k); c.arc(q[0], q[1], 9 * fr.cam.zoom, 0, 2 * math.pi); c.fill()
        text(c, txt, q[0], q[1] - 22 * fr.cam.zoom, 'Special Elite', 28 * fr.cam.zoom, (0.15, 0.12, 0.1, k), align=0.5)
    fr.screen_layer(to_np(s))

def core(fr, gt, cam, light=0.0, flood_mark=0.0, graph=None, gprog=1800, glabel=None, gmarks=(), look_='lab', tape=True):
    """The lake core on the lab bench. cam.x pans along it (world x = (year-1350)*6.5)."""
    fr.cam = cam; fr.look = LOOKS[look_]; fr.bloom = 0.3; fr.bthr = 190; fr.vig = 1.2
    fr.clear((0.02, 0.02, 0.02))
    fr.layer(bench_img(), z=1.06, gain=(0.9, 0.9, 0.95))
    lx = round(clamp(light, -1, 1) * 4) / 4
    im = core_lit(lx)
    fr.layer(Img(shadow_of(im.a, 20, 0.8)), z=1.0, wx=10, wy=30)
    fr.layer(im, z=1.0, wx=0, wy=0)
    if tape: fr.layer(tape_img(), z=1.0, wx=0, wy=CORE_H / 2 + 70)
    # lamp pool following the light
    lamp_pool(fr, *fr.project(light * 600, -200, 1.0), 1100 * cam.zoom, 0.6, (1.0, 0.92, 0.8))
    if flood_mark > 0:
        s, c = surface(W, H)
        a = fr.project(yr_x(1150), -CORE_H / 2 - 18, 1.0); b = fr.project(yr_x(1200), CORE_H / 2 + 18, 1.0)
        c.set_source_rgba(0.95, 0.75, 0.3, 0.95 * flood_mark); c.set_line_width(4)
        c.rectangle(a[0], a[1], (b[0] - a[0]), (b[1] - a[1]) * flood_mark); c.stroke()
        text(c, "FLOOD  c. 1150 – 1200", (a[0] + b[0]) / 2, a[1] - 24, 'Special Elite', 34 * cam.zoom, (0.98, 0.85, 0.55, flood_mark), align=0.5)
        fr.screen_layer(to_np(s))
    if graph: graph_strip(fr, graph, gprog, label=glabel, marks=gmarks)

# ------------------------------------------------------------ soil trench wall
TR_W, TR_H = 2600, 1400
@C
def trench_maps():
    w, h = TR_W, TR_H; rng = np.random.default_rng(9)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = cv2.resize(fbm(w // 4, h // 4, 5, 91, 12), (w, h)); n2 = cv2.resize(fbm(w // 2, h // 2, 4, 92, 90), (w, h))
    # layer boundaries (top -> bottom): sky/grass edge, plow zone, 1800s, stable sequence, city-era midden, older
    bnd = [(120, 0.0), (330, 0.0), (520, 0.0), (760, 0.0), (980, 0.0)]
    tones = [0.28, 0.42, 0.5, 0.33, 0.58, 0.46]
    hues = [(0.45, 0.62, 0.78), (0.5, 0.62, 0.74), (0.55, 0.66, 0.76), (0.42, 0.5, 0.6), (0.5, 0.64, 0.78), (0.52, 0.6, 0.7)]
    idx = np.zeros((h, w), np.float32); col = np.zeros((h, w, 3), np.float32)
    wav = [cv2.resize(fbm(64, 1, 3, 100 + i, 4), (w, 1))[0] * 40 for i in range(len(bnd))]
    prev = np.zeros(w, np.float32)
    lay = np.zeros((h, w), np.int32)
    for i, (y0, _) in enumerate(bnd):
        line = y0 + wav[i] - 20
        lay += (yy > line[None, :]).astype(np.int32)
    for i in range(len(tones)):
        m = (lay == i)
        t = tones[i] * (0.85 + 0.3 * n2)
        for ch in range(3): col[..., ch] = np.where(m, t * hues[i][ch] * 1.4, col[..., ch])
    # roots in the top, charcoal + sherd flecks in the city-era layer
    for i in range(700):
        L_ = int(lay[int(rng.uniform(0, h - 1)), 0])
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        li = lay[int(cy), int(cx)]
        if li == 4 and rng.random() < 0.8:
            cv2.circle(col, (int(cx), int(cy)), int(rng.uniform(2, 6)), (0.06, 0.06, 0.07) if rng.random() < 0.6 else (0.25, 0.36, 0.55), -1, cv2.LINE_AA)
        elif li <= 1:
            p = (int(cx), int(cy)); q = (int(cx + rng.uniform(-30, 30)), int(cy + rng.uniform(10, 60)))
            cv2.line(col, p, q, (0.18, 0.25, 0.32), 1, cv2.LINE_AA)
        else:
            cv2.circle(col, (int(cx), int(cy)), int(rng.uniform(1, 3)), (0.62, 0.66, 0.68), -1, cv2.LINE_AA)
    col[:120 - 20] = 0  # above ground: transparent later
    hm = n * 10 + n2 * 3 + lay * 1.5
    # trowel marks: faint horizontal scrapes
    hm += np.sin(yy / 9 + n * 8) * 0.18
    alpha = (yy > (bnd[0][0] + wav[0] - 20)[None, :]).astype(np.float32)
    return hm.astype(np.float32), opaque(np.clip(col * 255, 0, 255).astype(np.uint8)), alpha, [b[0] for b in bnd]

@functools.lru_cache(maxsize=4)
def trench_lit(lx):
    hm, alb, al, _ = trench_maps()
    lit = relight(hm, alb, 2.6, light=(lx, -0.6, 0.55), amb=0.3, col=(1.0, 0.94, 0.84), spec=0.05)
    lit[..., 3] = (al * 255).astype(np.uint8); lit[..., :3] = (lit[..., :3].astype(np.float32) * al[..., None]).astype(np.uint8)
    return Img(lit)

def trench(fr, gt, cam, light=-0.6, ghost=0.0, ghost_gone=0.0, labels=0.0, stable=0.0, tod='gold'):
    """Trench wall seen face-on beside a mound near the creek. ghost: where flood mud 'should be' (dashed)."""
    from s_land import TOD, sky_img
    fr.cam = cam; fr.look = LOOKS['soil']; fr.bloom = 0.3; fr.bthr = 190
    si = sky_img(tod); fr.layer(si, screen=True, ax=si.w / 2, ay=si.h / 2, wy=-300, k=1)
    hm, alb, al, bnd = trench_maps()
    lx = round(light * 4) / 4
    fr.layer(trench_lit(lx), z=1.0, wx=0, wy=0)
    # grass fringe on top edge
    g = grass_fringe(); fr.layer(g, z=1.0, wx=0, wy=-TR_H / 2 + bnd[0] - 20 - g.h / 2 + 8)
    s, c = surface(W, H)
    def P(x, y): return fr.project(x - TR_W / 2, y - TR_H / 2, 1.0)
    zz = fr.cam.zoom
    if ghost > 0:   # the expected flood-mud layer: dashed outline in the stable sequence
        k = ghost * (1 - ghost_gone)
        c.set_source_rgba(0.95, 0.8, 0.45, 0.95 * k); c.set_line_width(4 * zz); c.set_dash([18 * zz, 12 * zz])
        a = P(0, 560); b = P(TR_W, 660)
        c.rectangle(a[0], a[1], b[0] - a[0], b[1] - a[1]); c.stroke(); c.set_dash([])
        q = P(TR_W / 2, 545)
        text(c, "where the flood mud should be", q[0], q[1], 'Special Elite', 36 * zz, (0.98, 0.88, 0.6, k), align=0.5)
    if labels > 0:
        tags = [(330, "1800s"), (520, "stable"), (760, "stable"), (980, "days of the city")]
        for i, (y, t) in enumerate(tags):
            kk = clamp(labels * 4 - i)
            if kk <= 0: continue
            q = P(140, y - 40)
            c.set_source_rgba(0.95, 0.93, 0.85, 0.95 * kk); c.rectangle(q[0] - 8 * zz, q[1] - 30 * zz, (len(t) * 17 + 30) * zz, 44 * zz); c.fill()
            c.set_source_rgba(0.2, 0.2, 0.2, kk); c.arc(q[0] + 2 * zz, q[1] - 8 * zz, 4 * zz, 0, 2 * math.pi); c.fill()
            text(c, t, q[0] + 16 * zz, q[1], 'Special Elite', 28 * zz, (0.12, 0.1, 0.08, kk))
    if stable > 0:
        q0 = P(TR_W - 260, 330); q1 = P(TR_W - 260, 1000)
        c.set_source_rgba(0.98, 0.9, 0.6, stable); c.set_line_width(5 * zz)
        c.move_to(q0[0], q0[1]); c.line_to(q0[0], lerp(q0[1], q1[1], stable)); c.stroke()
        text(c, "stable ground", q0[0] - 20 * zz, (q0[1] + q1[1]) / 2, 'Special Elite', 34 * zz, (0.98, 0.92, 0.7, stable), align=1.0)
    # string line and meter stick
    a = P(0, 300); b = P(TR_W, 300)
    c.set_source_rgba(0.95, 0.92, 0.8, 0.8); c.set_line_width(2 * zz); c.move_to(*a); c.line_to(*b); c.stroke()
    m0 = P(TR_W - 120, 140); m1 = P(TR_W - 120, 1200)
    for i in range(10):
        c.set_source_rgba(0.9, 0.2, 0.15, 0.95) if i % 2 else c.set_source_rgba(0.95, 0.95, 0.92, 0.95)
        c.rectangle(m0[0] - 12 * zz, lerp(m0[1], m1[1], i / 10), 24 * zz, (m1[1] - m0[1]) / 10); c.fill()
    fr.screen_layer(to_np(s))

@C
def grass_fringe():
    g = grass_img(TR_W, 90, 77, n=2600, tip=(0.75, 0.62, 0.35), hmin=0.4)
    return Img(g)

# ------------------------------------------------------------ ground macro (1811): sherds and flint
GM_W, GM_H = 3600, 1800
@C
def ground_maps():
    w, h = GM_W, GM_H; rng = np.random.default_rng(13)
    n = cv2.resize(fbm(w // 4, h // 4, 6, 131, 10), (w, h)); n2 = cv2.resize(fbm(w // 2, h // 2, 4, 132, 120), (w, h))
    hm = n * 14 + n2 * 4
    col = np.stack([0.18 + 0.1 * n, 0.24 + 0.12 * n, 0.3 + 0.13 * n], -1) * (0.8 + 0.4 * n2[..., None])
    # pebbles
    for i in range(500):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(4, 14)
        cv2.circle(hm, (int(cx), int(cy)), int(r), float(hm[int(min(h - 1, cy)), int(min(w - 1, cx))] + r * 0.7), -1, cv2.LINE_AA)
        g = rng.uniform(0.35, 0.55); cv2.circle(col, (int(cx), int(cy)), int(r), (g * 0.9, g, g * 1.05), -1, cv2.LINE_AA)
    # sherds: smooth irregular fragments with a gentle curve, shell-tempered speckle
    for i in range(14):
        cx, cy = rng.uniform(250, w - 250), rng.uniform(250, h - 250); r = rng.uniform(70, 140)
        ph = rng.uniform(0, 6, 4); ang = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        rr = r * (0.78 + 0.12 * np.sin(ang * 2 + ph[0]) + 0.08 * np.sin(ang * 3 + ph[1]) + 0.05 * np.sin(ang * 5 + ph[2]))
        rr = np.where(np.sin(ang * 1 + ph[3]) > 0.75, rr * 0.8, rr)          # one broken, straighter edge
        pts = np.stack([cx + np.cos(ang) * rr * 1.25, cy + np.sin(ang) * rr * 0.85], 1).astype(np.int32)
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [pts], 1, cv2.LINE_AA)
        d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
        curve = ((np.mgrid[0:h, 0:w][1] - cx) / (r * 1.25)) ** 2 * -6     # vessel curvature
        dome = 7 + np.clip(d / 6, 0, 1) * 5 + curve * mm
        hm = hm * (1 - mm) + (hm.mean() + dome) * mm
        tone = rng.uniform(0.38, 0.55)
        sc = np.array([tone * 0.5, tone * 0.66, tone * 0.92]) if rng.random() < 0.65 else np.array([tone * 0.52, tone * 0.56, tone * 0.62])
        tx = cv2.resize(fbm(64, 64, 3, int(cx), 8), (w, h))[..., None] if False else 1.0
        col = col * (1 - mm[..., None]) + sc[None, None] * mm[..., None]
        for k in range(int(r * 2.2)):  # shell temper flecks
            px_, py_ = int(cx + rng.normal(0, r * 0.45)), int(cy + rng.normal(0, r * 0.32))
            if 0 <= px_ < w and 0 <= py_ < h and m[py_, px_]: cv2.circle(col, (px_, py_), int(rng.integers(1, 3)), (0.78, 0.8, 0.8), -1)
    # flint flakes: angular, glossy grey
    for i in range(12):
        cx, cy = rng.uniform(200, w - 200), rng.uniform(200, h - 200); r = rng.uniform(30, 70)
        pts = [(int(cx + math.cos(a) * r * rng.uniform(0.5, 1.1)), int(cy + math.sin(a) * r * rng.uniform(0.4, 0.9))) for a in np.linspace(0, 2 * math.pi, 6)[:-1] + rng.uniform(0, 1)]
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1, cv2.LINE_AA)
        mm = m.astype(np.float32)
        ridge = cv2.distanceTransform(m, cv2.DIST_L2, 3); hm = hm + ridge * 0.6 * mm + 6 * mm
        g = rng.uniform(0.38, 0.5); col = col * (1 - mm[..., None]) + np.array([g * 1.05, g, g * 0.92])[None, None] * mm[..., None]
    # dry grass stems lying on the ground
    for i in range(70):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h); a = rng.uniform(0, math.pi); L = rng.uniform(150, 420)
        p1 = (int(x0), int(y0)); p2 = (int(x0 + math.cos(a) * L), int(y0 + math.sin(a) * L))
        g_ = rng.uniform(0.45, 0.7)
        cv2.line(col, p1, p2, (0.35 * g_, 0.62 * g_, 0.85 * g_), 4, cv2.LINE_AA); cv2.line(hm, p1, p2, float(hm[int(min(h - 1, y0)), int(min(w - 1, x0))] + 5), 4, cv2.LINE_AA)
    return hm.astype(np.float32), opaque(np.clip(col * 255, 0, 255).astype(np.uint8))

@functools.lru_cache(maxsize=4)
def ground_lit(lx):
    hm, alb = ground_maps()
    return Img(relight(hm, alb, 3.2, light=(lx, -0.55, 0.32), amb=0.18, col=(1.0, 0.82, 0.55), spec=0.25))

def ground_macro(fr, gt, cam, light=-0.7, shadow_x=None):
    fr.cam = cam; fr.look = LOOKS['gold'] if 'gold' in LOOKS else LOOKS['dawn']; fr.bloom = 0.35; fr.bthr = 185; fr.vig = 1.2
    fr.clear((0, 0, 0))
    fr.layer(ground_lit(round(light * 4) / 4), z=1.0)
    if shadow_x is not None:  # a long evening shadow of a figure falls across the ground
        s, c = surface(W, H); c.set_source_rgba(0, 0, 0, 0.45)
        c.save(); c.translate(shadow_x, 1200); c.scale(1.0, 0.35); c.rotate(-0.25); person(c, 0, 0, 2600, 'brack', None); c.restore()
        fr.screen_layer(cv2.GaussianBlur(to_np(s), (0, 0), 6))

# ------------------------------------------------------------ shell beads (Mound 72)
@C
def bead_maps():
    w, h = 3000, 1700; rng = np.random.default_rng(72)
    n = cv2.resize(fbm(w // 4, h // 4, 5, 721, 10), (w, h))
    hm = n * 8; col = np.stack([0.12 + 0.06 * n, 0.15 + 0.07 * n, 0.2 + 0.08 * n], -1)
    for st in range(55):   # strands of disc beads lying in the soil
        x, y = rng.normal(w / 2, w * 0.2), rng.normal(h / 2, h * 0.2); a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(10, 13); L = int(rng.uniform(10, 32))
        for k in range(L):
            a += rng.normal(0, 0.16); x += math.cos(a) * r * 2.05; y += math.sin(a) * r * 2.05
            if not (30 < x < w - 30 and 30 < y < h - 30): break
            e = rng.uniform(0.82, 1.0)        # disc lying flat, slightly tilted
            m = np.zeros((int(r * 2.6) + 2, int(r * 2.6) + 2), np.float32); cc_ = (m.shape[1] // 2, m.shape[0] // 2)
            cv2.ellipse(m, cc_, (int(r), int(r * e)), math.degrees(a), 0, 360, 1.0, -1, cv2.LINE_AA)
            cv2.ellipse(m, cc_, (max(1, int(r * 0.26)), max(1, int(r * 0.26 * e))), math.degrees(a), 0, 360, 0.0, -1, cv2.LINE_AA)
            y0, x0 = int(y - m.shape[0] / 2), int(x - m.shape[1] / 2)
            sl = (slice(y0, y0 + m.shape[0]), slice(x0, x0 + m.shape[1]))
            dome = cv2.GaussianBlur(m, (0, 0), 2.2) * 6 + 5 * m
            hm[sl] = hm[sl] * (1 - m) + (hm[sl].mean() + dome) * m
            g = rng.uniform(0.78, 0.94)
            col[sl] = col[sl] * (1 - m[..., None]) + np.array([g * 0.9, g * 0.95, g])[None, None] * m[..., None]
    return hm.astype(np.float32), opaque(np.clip(col * 255, 0, 255).astype(np.uint8))

@functools.lru_cache(maxsize=4)
def beads_lit(lx):
    hm, alb = bead_maps()
    return Img(relight(hm, alb, 3.0, light=(lx, -0.5, 0.45), amb=0.16, col=(1.0, 0.92, 0.82), spec=0.6))

def beads(fr, gt, cam, light=0.0):
    fr.cam = cam; fr.look = LOOKS['archive']; fr.bloom = 0.45; fr.bthr = 170; fr.vig = 1.35
    fr.clear((0, 0, 0)); fr.layer(beads_lit(round(light * 4) / 4), z=1.0)
    lamp_pool(fr, *fr.project(light * 500, -150, 1.0), 900 * cam.zoom, 0.5)

# ------------------------------------------------------------ the mound in cutaway: 14 stages
@C
def stage_shapes():
    """Nested profiles: stage i grows the mound. Returns list of polygons (screen coords, base at y=0, centre x=0)."""
    out = []; rng = np.random.default_rng(14)
    for i in range(14):
        t = (i + 1) / 14
        hh = 300 * t ** 0.85; ww = 1500 * (0.35 + 0.65 * t ** 0.7); top = ww * (0.62 - 0.1 * t)
        jitter = rng.uniform(-20, 20)
        out.append([(-ww / 2, 0), (-top / 2 + jitter, -hh), (top / 2 + jitter, -hh), (ww / 2, 0)])
    return out

@C
def stage_img(n_full):
    """Cutaway with the first n_full stages, each a soil colour, height-mapped and relit."""
    w, h = 1800, 420; ox, oy = w / 2, h - 40
    cols = [(0.16, 0.14, 0.12), (0.55, 0.42, 0.24), (0.3, 0.24, 0.18), (0.62, 0.52, 0.32), (0.22, 0.2, 0.18), (0.5, 0.32, 0.2), (0.4, 0.34, 0.26)]
    alb = np.zeros((h, w, 3), np.float32); hm = np.zeros((h, w), np.float32); al = np.zeros((h, w), np.float32)
    shapes = stage_shapes()
    n = cv2.resize(fbm(w // 4, h // 4, 5, 141, 30), (w, h))
    for i in range(n_full - 1, -1, -1) if False else range(n_full):
        poly_ = np.array([(ox + x, oy + y) for x, y in shapes[i]], np.int32)
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [poly_], 1, cv2.LINE_AA)
        mm = m.astype(np.float32)
        newm = mm * (1 - al)
        cc = np.array(cols[i % len(cols)])[::-1] * (0.85 + 0.3 * n[..., None])
        alb = alb * (1 - newm[..., None]) + cc * newm[..., None]
        hm = hm + mm * 1.2
        al = np.maximum(al, mm)
    hm = hm + n * 4
    lit = relight(hm, opaque(np.clip(alb * 255, 0, 255).astype(np.uint8)), 3.0, light=(-0.5, -0.6, 0.6), amb=0.35, col=(1, 0.95, 0.88), spec=0.0)
    lit[..., 3] = (al * 255).astype(np.uint8); lit[..., :3] = (lit[..., :3].astype(np.float32) * al[..., None]).astype(np.uint8)
    return Img(lit)

def stages(fr, gt, cam, k):
    """k: 0..14 stages built."""
    fr.cam = cam; fr.look = LOOKS['archive']; fr.bloom = 0.25; fr.bthr = 200; fr.vig = 1.3
    fr.gradient((0.05, 0.05, 0.06), (0.1, 0.09, 0.08))
    n = int(clamp(k, 0, 14)); frac = k - n
    if n > 0: fr.layer(stage_img(n), z=1.0, wx=0, wy=60)
    if n < 14 and frac > 0:
        fr.layer(stage_img(n + 1), z=1.0, wx=0, wy=60, opacity=eout(frac))
    s, c = surface(W, H)
    c.set_source_rgba(0.9, 0.86, 0.78, 0.6); c.set_line_width(2)
    b0 = fr.project(-900, 60 + 170, 1.0); b1 = fr.project(900, 60 + 170, 1.0); c.move_to(*b0); c.line_to(*b1); c.stroke()
    text(c, f"STAGE {max(1, min(14, int(math.ceil(k))))}", W / 2, 200, 'Special Elite', 46, (0.95, 0.9, 0.8, clamp(k)), align=0.5, spacing=0.15)
    fr.screen_layer(to_np(s))
