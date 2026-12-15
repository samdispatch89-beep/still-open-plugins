"""The American Bottom: one multiplane world seen from the plaza, looking north at the great mound.
Eras: '1811' prairie, '1100' city, 'empty' (after 1400), '1735' village. Times of day in TOD.
Scale: a layer at depth z draws objects at F/z px per metre (F=48); ground line y = HZ + G/z."""
from art2 import *

HZ, G, F = 590, 240, 48.0
def base_y(z): return HZ + G / z
def px(m, z): return m * F / z

look('gold', sat=1.02, sh=(-2, 2, 8), hi=(16, 8, -10), lift=(0.03, 0.022, 0.02), contrast=0.18)
look('dawnc', sat=1.0, sh=(-4, 2, 12), hi=(14, 6, -6), lift=(0.02, 0.02, 0.035), contrast=0.18)
look('dusk', sat=0.98, sh=(-4, 2, 14), hi=(18, 6, -10), lift=(0.015, 0.012, 0.03), contrast=0.2)
look('nightc', sat=0.85, sh=(-6, 4, 16), hi=(14, 6, -8), lift=(0.008, 0.014, 0.03), gamma=(1.05, 1.05, 1.08), gain=(1.1, 1.1, 1.12), contrast=0.22)
look('dry', sat=0.78, sh=(4, 2, -2), hi=(10, 6, -6), lift=(0.04, 0.035, 0.03), contrast=0.12)
look('mist', sat=0.75, sh=(-4, 2, 8), hi=(4, 4, 2), lift=(0.04, 0.045, 0.05), contrast=0.12)

TOD = {
    'gold':  dict(top=(0.26, 0.36, 0.55), mid=(0.93, 0.68, 0.44), bot=(1.0, 0.85, 0.6), midpos=0.55, sun=(-430, -170), sunr=1.0, sunc=(1.0, 0.88, 0.62),
                  fogc=(0.98, 0.78, 0.55), land=(0.16, 0.11, 0.075), rim=(1.0, 0.72, 0.38), fogk=1.0, mist=0.25, look='gold', rays=0.55),
    'dawn':  dict(top=(0.2, 0.22, 0.4), mid=(0.9, 0.55, 0.48), bot=(1.0, 0.8, 0.58), midpos=0.62, sun=(560, -40), sunr=0.9, sunc=(1.0, 0.85, 0.62),
                  fogc=(0.95, 0.72, 0.6), land=(0.12, 0.09, 0.1), rim=(1.0, 0.7, 0.45), fogk=1.0, mist=0.55, look='dawnc', rays=0.7),
    'day':   dict(top=(0.42, 0.58, 0.78), mid=(0.75, 0.8, 0.82), bot=(0.9, 0.88, 0.8), midpos=0.6, sun=(300, -380), sunr=0.6, sunc=(1, 0.97, 0.88),
                  fogc=(0.82, 0.84, 0.82), land=(0.26, 0.24, 0.17), rim=(1, 0.95, 0.8), fogk=0.8, mist=0.1, look='neutral', rays=0.0),
    'dusk':  dict(top=(0.1, 0.1, 0.22), mid=(0.8, 0.35, 0.25), bot=(0.98, 0.6, 0.36), midpos=0.66, sun=(-620, -10), sunr=1.1, sunc=(1.0, 0.6, 0.32),
                  fogc=(0.85, 0.45, 0.32), land=(0.07, 0.05, 0.06), rim=(1.0, 0.5, 0.28), fogk=0.9, mist=0.35, look='dusk', rays=0.6),
    'night': dict(top=(0.015, 0.02, 0.05), mid=(0.05, 0.07, 0.13), bot=(0.1, 0.12, 0.2), midpos=0.7, sun=(420, -330), sunr=0.25, sunc=(0.8, 0.85, 1.0),
                  fogc=(0.12, 0.14, 0.22), land=(0.02, 0.022, 0.035), rim=(0.5, 0.6, 0.85), fogk=0.75, mist=0.25, look='nightc', rays=0.0, moon=True),
    'dry':   dict(top=(0.6, 0.64, 0.66), mid=(0.93, 0.86, 0.7), bot=(0.98, 0.9, 0.74), midpos=0.55, sun=(80, -470), sunr=0.55, sunc=(1, 0.95, 0.8),
                  fogc=(0.95, 0.86, 0.68), land=(0.3, 0.24, 0.16), rim=(1, 0.9, 0.7), fogk=1.0, mist=0.15, look='dry', rays=0.25),
    'mist':  dict(top=(0.48, 0.52, 0.58), mid=(0.72, 0.73, 0.74), bot=(0.84, 0.82, 0.8), midpos=0.6, sun=(380, -150), sunr=0.7, sunc=(1, 0.93, 0.82),
                  fogc=(0.8, 0.8, 0.8), land=(0.14, 0.14, 0.15), rim=(0.9, 0.88, 0.85), fogk=1.25, mist=0.9, look='mist', rays=0.15),
}

# ---------------------------------------------------------------- layer construction
LW = 5600   # layer width (px); world x from -LW/2..LW/2 at default camera

def form_shade(al, scale=40.0, light=(0.0, -0.75, 0.66), lo=0.5, hi=1.25):
    """Bas-relief shading of a silhouette: rounded height from distance-to-edge, lit from above-front."""
    m = (al > 0.5).astype(np.uint8)
    sm = cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA)
    d = cv2.distanceTransform(sm, cv2.DIST_L2, 5).astype(np.float32)
    d = np.clip(d / (scale / 2), 0, 1); hgt = (1 - (1 - d) ** 2) * scale / 2
    hgt = cv2.GaussianBlur(hgt, (0, 0), 3)
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) / 8
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    L = np.array(light, np.float32); L /= np.linalg.norm(L)
    lam = (-gx * L[0] - gy * L[1] + L[2]) * nz
    sh = np.clip(lo + (hi - lo) * lam, 0, 2)
    return cv2.resize(sh, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR)

def _band(z, draw, top_pad=700, seed=0, tex=0.18, ground=False, strip=46, rough=0.0, shade=0.0):
    """Band image for depth z: draw(c) in world coords (x: 0 = screen centre at default cam; y: screen y).
    Image cropped to content. rough: ragged vegetation along top edges; shade: bas-relief form shading scale (px).
    Returns (Img albedo, (Img rimL, Img rimR), (ax, ay)) where (ax, ay) is the image position of world (0, screen y 0)."""
    by = base_y(z); y0 = int(by - top_pad); hh = int(top_pad + strip)
    s, c = surface(LW, hh)
    c.translate(LW / 2, -y0)
    c.set_source_rgba(1, 1, 1, 1)
    draw(c)
    a = to_np(s)
    al = a[..., 3]
    rows = np.where(al.max(1) > 0)[0]; cols = np.where(al.max(0) > 0)[0]
    if len(rows) == 0: rows = cols = np.array([0, 1])
    r0, r1 = max(0, rows[0] - 14), min(hh, rows[-1] + 2); c0, c1 = max(0, cols[0] - 8), min(LW, cols[-1] + 8)
    a = a[r0:r1, c0:c1].copy(); al = a[..., 3].astype(np.float32) / 255
    hh2, ww2 = a.shape[:2]
    if rough > 0:  # tufts of grass/shrub along upward-facing edges
        nn = fbm(ww2, hh2, 4, seed + 31, max(8, ww2 // 9))
        up = np.clip(np.roll(al, -int(rough), axis=0) * (1 - al), 0, 1)
        tuft = np.clip(cv2.dilate(al, np.ones((int(rough) * 2 + 1, 3), np.uint8)) - al, 0, 1) * (nn > 0.5)
        al = np.clip(al + tuft, 0, 1)
        a[..., 3] = (al * 255).astype(np.uint8); a[..., :3] = a[..., 3:4]
    n = cv2.resize(fbm(max(8, ww2 // 8), max(8, hh2 // 8), 5, seed + 900, 6), (ww2, hh2))
    t = (1 - tex) + tex * n
    if shade > 0: t = t * form_shade(al, shade)
    alb = a.astype(np.float32); alb[..., :3] *= t[..., None]
    rims = []
    for dx in (5, -5):   # light from the left -> rim on left/top edges (shift right), and vice versa
        sh_ = cv2.warpAffine(al, np.float32([[1, 0, dx], [0, 1, 4]]), (ww2, hh2))
        rim = np.clip(al - sh_, 0, 1); rim = cv2.GaussianBlur(rim, (0, 0), 1.8) * al
        rims.append(Img(rgba_from(np.clip(rim * 1.4, 0, 1), (1, 1, 1))))
    if ground:
        g = np.clip(1 - (np.arange(hh2, dtype=np.float32) - (by - y0 - r0)) / strip, 0, 1)[:, None] * (np.arange(hh2)[:, None] >= by - y0 - r0)
        alb[..., 3] = np.maximum(alb[..., 3], g * 255); alb[..., :3] = np.maximum(alb[..., :3], g[..., None] * 255 * 0.9)
    return Img(np.clip(alb, 0, 255).astype(np.uint8)), tuple(rims), (LW / 2 - c0, -y0 - r0)

def ground(fr, tod, mul=1.0):
    """Screen-space ground below the horizon: colour by depth (fogged far, darker near)."""
    T = TOD[tod]; c = fr.cam; z0 = c.zoom
    ys = np.arange(H, dtype=np.float32)
    v = (ys - c.ty - H / 2) / z0 + H / 2 - HZ          # = (G - cam.y)/z  -> z = (G - cam.y)/v
    zz = np.where(v > 0.5, (G - c.y) / np.maximum(v, 0.5), 1e4)
    zz = np.where(zz <= 0, 1e4, zz)
    fog = np.clip(T['fogk'] * (1 - np.exp(-zz / 9.0)), 0, 1)
    land = np.array(T['land'], np.float32) * mul * 0.9; fc = np.array(T['fogc'], np.float32)
    col = land[None] * (1 - fog[:, None]) + fc[None] * fog[:, None]
    hz = H / 2 + z0 * (HZ - H / 2) + c.ty
    m = ys >= hz - 1
    row = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    y0 = int(max(0, hz - 1))
    if y0 < H:
        fr.buf[y0:, :, 0] = row[y0:, 2:3]; fr.buf[y0:, :, 1] = row[y0:, 1:2]; fr.buf[y0:, :, 2] = row[y0:, 0:1]

def put(fr, band, z, tod, fog, gain_mul=1.0, rim_k=0.55, opacity=1.0):
    alb, rims, (ax, ay) = band
    rim = rims[0] if TOD[tod]['sun'][0] < 0 else rims[1]
    T = TOD[tod]
    g = tuple(T['land'][i] * gain_mul for i in range(3))
    fk = clamp(fog * T['fogk'])
    if T.get('moon'): rim_k *= 0.3
    fr.layer(alb, z=z, wx=0, wy=-H / 2, ax=ax, ay=ay, gain=g, fog=fk, fogc=T['fogc'], opacity=opacity)
    if rim_k > 0:
        fr.layer(rim, z=z, wx=0, wy=-H / 2, ax=ax, ay=ay, gain=tuple(T['rim'][i] * rim_k * (1 - fk) for i in range(3)), mode=1, opacity=opacity)

# ---------------------------------------------------------------- contents per depth
def _rng(seed): return np.random.default_rng(seed)

def draw_bluffs(c, z=30):
    by = base_y(z); rng = _rng(5)
    xs = np.linspace(-LW / 2 - 200, LW / 2 + 200, 160)
    hs = px(45, z) * (0.55 + 0.45 * np.array([fbm(160, 1, 4, 7, 4)[0, i] for i in range(160)]))
    c.move_to(xs[0], by)
    for x, h in zip(xs, hs): c.line_to(x, by - h)
    c.line_to(xs[-1], by); c.close_path(); c.fill()
    for i in range(260):  # tree texture along the crest
        x = rng.uniform(-LW / 2, LW / 2); hh = float(np.interp(x, xs, hs))
        c.arc(x, by - hh + 1, rng.uniform(2, 5), 0, 2 * math.pi); c.fill()

@C
def houses_layout(z, seed, n, xr=(-2700, 2700), avoid=None):
    rng = _rng(seed); out = []
    for i in range(n):
        x = rng.uniform(*xr)
        if avoid and avoid[0] < x < avoid[1]: continue
        w = px(rng.uniform(6, 10), z); h = px(rng.uniform(4.5, 6.5), z)
        out.append((x, w, h, int(rng.integers(0, 9999)), rng.random()))
    return tuple(sorted(out, key=lambda e: e[4]))

def draw_city_far(c, z, era, seed=11, build=1.0):
    by = base_y(z); rng = _rng(seed)
    if era in ('1100',):
        for (x, w, h, sd, k) in houses_layout(z, seed, 340):
            if k > build: continue
            house(c, x, by + rng.uniform(-1, 1), w, h, sd)
    # far mounds (conical, platform, ridge-top)
    for i, x in enumerate(np.linspace(-2600, 2600, 13)):
        x += _rng(seed + i).uniform(-120, 120); kind = ['platform', 'cone', 'ridge'][i % 3]
        small_mound(c, x, by + 1, px(_rng(i).uniform(40, 90), z), px(_rng(i + 50).uniform(5, 14), z), kind)
    for i in range(46):  # tree clumps
        x = rng.uniform(-LW / 2, LW / 2)
        if era == '1100' and abs(x) < 1800 and rng.random() < 0.8: continue
        tree(c, x, by + 1, px(rng.uniform(12, 20), z), int(rng.integers(0, 99)), 'oak')

def draw_mid(c, z, era, seed=21, build=1.0):
    by = base_y(z); rng = _rng(seed)
    mounds = [(-1900, 70, 16, 'platform'), (-1450, 40, 9, 'cone'), (-1180, 55, 12, 'platform'), (1150, 50, 10, 'cone'),
              (1500, 75, 15, 'platform'), (1950, 45, 9, 'ridge'), (2350, 60, 12, 'platform'), (-2400, 45, 8, 'cone')]
    for (x, w, h, k) in mounds:
        small_mound(c, x, by + 1, px(w, z), px(h, z), k)
        if era == '1100' and k == 'platform': house(c, x, by - px(h, z) + 1, px(10, z), px(7, z), int(x) % 97)
    if era == '1100':
        for (x, w, h, sd, k) in houses_layout(z, seed, 120, avoid=(-1100, 1100)):
            if k > build: continue
            house(c, x, by + rng.uniform(-1, 1), w, h, sd)
    if era in ('1811', 'empty', '1735'):
        for i in range(30):
            x = rng.uniform(-LW / 2, LW / 2)
            if abs(x) < 900: continue
            tree(c, x, by + 1, px(rng.uniform(10, 18), z), int(rng.integers(0, 99)), 'oak' if rng.random() < 0.6 else 'cotton')

MW, MH = 2000, 330   # great mound size (px at its depth)
MZ = 4.5
def mound_x0(): return -MW / 2

def draw_monks(c, z, era):
    by = base_y(z); x0 = -MW / 2
    monks_body(c, x0, by + 2, MW, MH); c.fill()
    top = by - MH
    if era == '1100':
        temple(c, x0 + MW * 0.51, top + 2, px(32, z), px(15, z), 4)
        for s_ in (-1, 1):  # posts at the summit edges
            for k in range(6):
                xx = x0 + MW * (0.51 + s_ * (0.1 + 0.012 * k)); c.rectangle(xx - 1.5, top - px(3, z), 3, px(3, z)); c.fill()
    elif era == '1811':
        rng = _rng(8)
        for i in range(140):  # wheat on the summit
            x = x0 + MW * rng.uniform(0.37, 0.65); hh = rng.uniform(5, 11)
            c.rectangle(x, top - hh + 2, 1.6, hh); c.fill(); c.arc(x + 0.8, top - hh + 1, 1.8, 0, 2 * math.pi); c.fill()
        for i in range(5):
            tree(c, x0 + MW * (0.08 + 0.04 * i if i < 3 else 0.86 + 0.03 * i), by - MH * (0.2 + 0.1 * (i % 2)), px(rng.uniform(9, 13), z), 40 + i)
    elif era in ('empty', '1735'):
        rng = _rng(9)
        for i in range(9):
            tree(c, x0 + MW * rng.uniform(0.05, 0.95), by - MH * rng.uniform(0.0, 0.5), px(rng.uniform(8, 14), z), 60 + i)

def draw_terrace(c, z, era):
    by = base_y(z); x0 = -MW / 2
    monks_terrace(c, x0, by + 2, MW, MH); c.fill()
    t1 = by - MH * 0.37
    if era == '1811':
        rng = _rng(31)
        for r in range(4):  # kitchen-garden rows and a fence
            for i in range(60):
                x = x0 + MW * (0.18 + 0.32 * i / 60); c.arc(x, t1 - 2 - r * 0.0, 2.2 + rng.random() * 1.4, math.pi, 2 * math.pi); c.fill()
        for i in range(36):
            x = x0 + MW * (0.17 + 0.35 * i / 36); c.rectangle(x, t1 - 7, 1.4, 7); c.fill()
        c.rectangle(x0 + MW * 0.17, t1 - 5, MW * 0.35, 1.2); c.fill()
    if era == '1735':
        for i, xx in enumerate([0.2, 0.27, 0.42, 0.49]):
            cabin(c, x0 + MW * xx, t1 + 1, px(6, z), px(5, z), chimney=i % 2 == 0)
        chapel(c, x0 + MW * 0.35, t1 + 1, px(6, z), px(10, z))
    if era == '1100':
        monks_ramp(c, x0, by + 2, MW, MH); c.fill()
        for k, xx in enumerate([0.22, 0.27, 0.43, 0.47]):  # buildings on the first terrace
            house(c, x0 + MW * xx, by - MH * 0.37 + 2, px(6, z), px(4.5, z), 90 + k)

def draw_plaza(c, z, era, seed=41, wall=False, build=1.0):
    by = base_y(z); rng = _rng(seed)
    if era == '1100':
        for (x, w, h, sd, k) in houses_layout(z, seed, 110, xr=(-2700, 2700), avoid=(-950, 950)):
            if k > build: continue
            house(c, x, by + 1, w, h, sd)
        for x in (-1700, 1800, 2300):
            if build > 0.5: granary(c, x, by + 1, px(4, z), px(6, z), int(x) % 7)
    if era in ('1811', 'empty'):
        for i in range(14):
            x = rng.uniform(-LW / 2, LW / 2)
            if abs(x) < 1300: continue
            tree(c, x, by + 1, px(rng.uniform(12, 18), z), 70 + i, 'oak')
    if era == '1811':  # the monks' cabins at the foot of the mound
        for i, x in enumerate([-1260, -1180, -1110]):
            cabin(c, x, by + 1, px(5, z), px(4.5, z), chimney=i != 1)

def draw_near(c, z, era, seed=51, build=1.0):
    by = base_y(z); rng = _rng(seed)
    if era == '1100':
        for (x, w, h, sd, k) in houses_layout(z, seed, 34, xr=(-2700, 2700), avoid=(-760, 760)):
            if k > build: continue
            house(c, x, by + 1, w * 1.0, h, sd)
    if era == '1735':
        for x in (-2000, 1900):
            lodge(c, x, by + 1, px(9, z), px(4, z))

# ---------------------------------------------------------------- cached world bands
@functools.lru_cache(maxsize=3)
def bands(era, build=1.0, wallq=None):
    b = {}
    b['bluffs'] = (30, _band(30, lambda c: draw_bluffs(c), 260, 1, shade=20))
    b['far'] = (14, _band(14, lambda c: draw_city_far(c, 14, era, build=build), 260, 2))
    b['mid'] = (7, _band(7, lambda c: draw_mid(c, 7, era, build=build), 320, 3))
    rg = 3 if era == '1100' else 5
    b['monks'] = (MZ, _band(MZ, lambda c: draw_monks(c, MZ, era), 520, 4, tex=0.3, rough=rg, shade=90))
    b['terrace'] = (MZ - 0.25, _band(MZ - 0.25, lambda c: draw_terrace(c, MZ - 0.25, era), 520, 5, tex=0.3, rough=rg, shade=60))
    b['plaza'] = (2.6, _band(2.6, lambda c: draw_plaza(c, 2.6, era, build=build), 420, 6))
    b['near'] = (1.6, _band(1.6, lambda c: draw_near(c, 1.6, era, build=build), 380, 7))
    return b

@functools.lru_cache(maxsize=3)
def wall_band(gaps=0.0, z=3.1, progress=1.0):
    def d(c):
        by = base_y(z); x1 = lerp(-2800, 2800, progress)
        palisade(c, -2800, x1, by + 1, px(4.2, z), 7, bastion_every=px(34, z), gaps=gaps, lean=0.08)
    return _band(z, d, 300, 8, ground=False)

@functools.lru_cache(maxsize=4)
def grass_band(z, seed, tod_dry=False):
    by = base_y(z); hgt = int(px(1.6, z)) + 20
    tip = (0.95, 0.68, 0.32) if not tod_dry else (0.92, 0.8, 0.55)
    g = grass_img(LW, hgt, seed, n=int(LW * 1.6 * max(1, 1.25 / z) ** 0.5), tip=tip, hmin=0.3)
    full = np.zeros((hgt + 700, LW, 4), np.uint8); full[:hgt] = g
    full[hgt - 3:, :, 3] = 255; full[hgt - 3:, :, :3] = 5
    return Sway(full, amp=px(0.18, z), k=0.005 * z, speed=1.0), by - hgt + 3

@C
def sky_img(tod):
    T = TOD[tod]
    fr = Frame(); fr.gradient(T['top'], T['bot'], T['mid'], T['midpos'])
    a = fr.buf.copy()
    a = np.vstack([np.repeat(a[:1], 500, 0), a, np.repeat(a[-1:], 500, 0)])
    if T.get('moon'):
        hh = a.shape[0]; st = stars(W, hh, 1300, 3, 0.9); a[..., :3] = np.clip(a[..., :3].astype(np.float32) + st[..., None] * 255 * np.clip(1 - np.linspace(-0.4, 1.1, hh), 0, 1)[:, None, None], 0, 255).astype(np.uint8)
    return Img(a)

@C
def cloud_img(tod, seed=4):
    w, h = 4200, 700
    n = tileable_noise(w // 2, h // 2, seed, 5, 5); n = cv2.resize(n, (w, h))
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    band = np.exp(-((yy - 0.55) / 0.22) ** 2)
    a = np.clip((n - 0.5) * 2.2, 0, 1) ** 1.4 * band
    T = TOD[tod]
    col = tuple(lerp(T['mid'][i], T['sunc'][i], 0.45) for i in range(3))
    return Img(rgba_from(a * 0.55, col))

@C
def sun_img():
    return Img(glow_img(700, (1, 1, 1), 2.6, core=1.0))

@C
def mist_img(seed):
    f = fog_tex(2400, 260, seed, 4, 0.3, 0.85, (1, 1, 1), 1.0).astype(np.float32)
    yy = np.linspace(-1, 1, 260, dtype=np.float32)[:, None, None]
    win = np.exp(-(yy / 0.5) ** 2)
    return Img(np.clip(f * win, 0, 255).astype(np.uint8))

def scroll(fr, img, z, k, off, wy, **kw):
    mw = img.w * k; o = off % mw
    for n in (-1, 0, 1):
        fr.layer(img, z=z, wx=-mw / 2 + o + n * mw, wy=wy, k=k, ax=0, ay=img.h / 2, **kw)

# ---------------------------------------------------------------- people
def walkers(c, gt, z, n, seed, era, offset=(0, 0), xr=(-2600, 2600), kinds=None, speed=1.0):
    """Animated people on a layer at depth z; drawn in world coords on a band surface."""
    rng = _rng(seed); by = base_y(z)
    for i in range(n):
        k = kinds[i % len(kinds)] if kinds else ['man', 'woman', 'carrier', 'woman', 'man', 'child', 'bundle'][int(rng.integers(0, 7))]
        f = 1 if rng.random() < 0.5 else -1
        sp = rng.uniform(20, 38) * speed * (z / 2.6) ** -1
        x = rng.uniform(*xr) + f * sp * gt
        span = xr[1] - xr[0]; x = xr[0] + (x - xr[0]) % span
        hh = px(1.65 if k != 'child' else 1.15, z) * rng.uniform(0.92, 1.06)
        person(c, x + offset[0], by + offset[1] + rng.uniform(-2, 6), hh, k, phase=gt * 7.5 * sp / 30 + rng.uniform(0, 6), facing=f)

def people_layer(fr, gt, z, n, seed, era, tod, fog, kinds=None, xr=(-2600, 2600), speed=1.0, gain_mul=1.0):
    x0 = fr.cam.x / z - W / fr.cam.zoom * 0.8 - 100; x1 = fr.cam.x / z + W / fr.cam.zoom * 0.8 + 100
    xr2 = (max(xr[0], x0), min(xr[1], x1))
    by = base_y(z); hgt = int(px(2.4, z)) + 20
    w = int(xr2[1] - xr2[0])
    if w <= 0: return
    s, c = surface(w, hgt); c.translate(-xr2[0], hgt - 8 - by); c.set_source_rgba(1, 1, 1, 1)
    walkers(c, gt, z, n, seed, era, xr=xr, kinds=kinds, speed=speed)
    T = TOD[tod]
    im = to_np(s)
    fr.layer(Img(im), z=z, wx=(xr2[0] + xr2[1]) / 2, wy=by - H / 2 + 8 - hgt / 2, k=1,
             gain=tuple(T['land'][i] * 0.8 * gain_mul for i in range(3)), fog=clamp(fog * T['fogk']), fogc=T['fogc'])

def birds(fr, gt, n=9, seed=1, z=25, x0=-900, y0=-260, speed=40, col=(0.05, 0.04, 0.05), scale=1.0):
    s_, c = surface(W, H); rng = _rng(seed); c.set_source_rgba(*col, 1)
    for i in range(n):
        bx = x0 + speed * gt + (i % 3) * 38 + (i // 3) * 55 + rng.uniform(-12, 12)
        by = y0 + abs(i - n / 2) * 14 + rng.uniform(-8, 8) + 6 * math.sin(gt * 0.7 + i)
        p = fr.project(bx, by, z); fl = math.sin(gt * 9 + i * 1.3); w_ = 9 * scale * fr.cam.zoom
        c.set_line_width(1.6 * scale); c.move_to(p[0] - w_, p[1] - fl * w_ * 0.5); c.line_to(p[0], p[1] + 1); c.line_to(p[0] + w_, p[1] - fl * w_ * 0.5); c.stroke()
    fr.screen_layer(to_np(s_))

def fg_walkers(fr, gt, tod, n=3, seed=3, z=1.12, kinds=('carrier', 'woman', 'man', 'bundle'), xr=(-1400, 1400), speed=1.0):
    people_layer(fr, gt, z, n, seed, '1100', tod, 0.0, kinds=list(kinds), xr=xr, speed=speed, gain_mul=0.7)

@functools.lru_cache(maxsize=12)
def meadow_band(z, seed, dry=False, wdt=3000, hm=1.5):
    hgt = int(px(hm, z)) + 16
    tip = (0.95, 0.68, 0.32) if not dry else (0.9, 0.78, 0.52)
    dep = int(px(2.6, z) + 90)
    g = grass_img(wdt, hgt, seed, n=int(wdt * 1.6 * (1 + dep / hgt * 0.8)), tip=tip, hmin=0.3, depth=dep)
    return Sway(g, amp=px(0.16, z), k=0.006 * z, speed=0.9), base_y(z) - hgt + 4

_SOLID = Img(np.full((4, 4, 4), (4, 4, 4, 255), np.uint8))

def meadow(fr, gt, tod, zs=(2.0, 1.25, 0.8, 0.55), wind=1.0, gain=None, hm=1.5, seed0=100):
    T = TOD[tod]
    for i, z in enumerate(zs):
        sw, gy = meadow_band(z, seed0 + i, tod == 'dry', hm=hm)
        sw.amp = px(0.16, z) * wind
        fk = clamp(0.3 * T['fogk'] * (1 - math.exp(-z / 3)))
        g = gain or ((0.9, 0.82, 0.75) if tod != 'night' else (0.12, 0.14, 0.22))
        hh, ww = sw.img.shape[:2]
        fr.layer(sw.at(gt + i), z=z, wx=0, wy=gy - H / 2, ax=ww / 2, ay=0, gain=g, fog=fk, fogc=T['fogc'])
        fr.layer(_SOLID, z=z, wx=0, wy=gy + hh - 2 - H / 2, ax=2, ay=0, sx=ww / 4, sy=200, gain=g, fog=fk, fogc=T['fogc'], blur=0)

# ---------------------------------------------------------------- render
def sky(fr, tod, gt=0.0, clouds=True, sun=1.0):
    T = TOD[tod]
    fr.look = LOOKS[T['look']]
    si = sky_img(tod); fr.layer(si, screen=True, wx=0, wy=fr.cam.ty * fr.cam.zoom ** 0, ax=si.w / 2, ay=si.h / 2, k=1, blur=0)
    sx, sy = T['sun']
    if sun > 0:
        fr.layer(sun_img(), z=90, wx=sx, wy=sy, k=T['sunr'] * 0.9, mode=1, gain=T['sunc'], opacity=sun)
        if T['rays'] > 0:
            p = fr.project(sx, sy, 90); fr.rays = (p[0], p[1], T['rays'] * sun, 150)
    if clouds:
        scroll(fr, cloud_img(tod), 60, 1.0, gt * 6, -300, opacity=0.9)

def land(fr, gt, cam, era='1100', tod='dawn', people=True, wall=None, smoke_on=True, fires=0.0, build=1.0,
         grass=None, mist=None, fade_city=1.0, ghost=None, sun=1.0, wall_gaps=0.0, wall_prog=1.0, crowd=1.0):
    """Main world render. wall: None or depth; fires: 0..1 hearth glows (night/dusk); build: fraction of houses;
    ghost: (era2, k) cross-dissolve to a second era (double exposure)."""
    fr.cam = cam; T = TOD[tod]
    fr.bloom = 0.35; fr.bthr = 175
    sky(fr, tod, gt, sun=sun)
    ground(fr, tod)
    bq = round(build * 12) / 12
    B = bands(era, bq)
    order = ['bluffs', 'far', 'mid', 'monks', 'terrace', 'plaza', 'near']
    fogs = {'bluffs': 0.8, 'far': 0.6, 'mid': 0.4, 'monks': 0.13, 'terrace': 0.11, 'plaza': 0.09, 'near': 0.04}
    gm = {'monks': 1.35, 'terrace': 1.35}
    mk = T['mist'] if mist is None else mist
    G2 = bands(ghost[0], 1.0) if ghost else None
    for name in order:
        z, band = B[name]
        put(fr, band, z, tod, fogs[name], gain_mul=gm.get(name, 1.0), opacity=1.0 if not ghost else 1 - ghost[1])
        if G2: put(fr, G2[name][1], z, tod, fogs[name], gain_mul=gm.get(name, 1.0), opacity=ghost[1])
        if name == 'far' and mk > 0:
            scroll(fr, mist_img(1), 10, 1.6, gt * 8, base_y(10) - H / 2 - 40, gain=T['fogc'], opacity=mk * 0.7)
        if name == 'mid':
            if (era == '1100' or (ghost and ghost[0] == '1100')) and smoke_on:
                kk = 1.0 if era == '1100' else ghost[1]
                rng = _rng(77)
                for i in range(22):
                    x = rng.uniform(-2600, 2600); zz = 7.0 if i % 2 else 14
                    if zz == 7.0 and abs(x) < 1150: x = math.copysign(1150 + abs(x) * 0.4, x)
                    sc_ = tuple(lerp(T['land'][j] * 3.5, T['fogc'][j], 0.45) for j in range(3))
                    smoke(fr, gt, zz, x, base_y(zz) - H / 2 - 2, k=px(16, zz) / 320 * 2.6 * rng.uniform(0.8, 1.25), opacity=0.55 * kk,
                          color=sc_, phase=rng.random(), fog=0.0)
            if mk > 0:
                scroll(fr, mist_img(2), 5.2, 1.8, -gt * 10, base_y(5.2) - H / 2 - 30, gain=T['fogc'], opacity=mk * 0.55)
        if name == 'plaza':
            if era == '1100' and fires > 0: city_fires(fr, gt, fires)
            if wall is not None:
                wb = wall_band(round(wall_gaps, 2), wall, round(wall_prog, 3))
                put(fr, wb, wall, tod, 0.2, rim_k=1.0)
            if people and era in ('1100', '1735') and crowd > 0:
                people_layer(fr, gt, 2.6, int(34 * crowd), 5, era, tod, 0.22, xr=(-2600, 2600))
        if name == 'near' and people and era == '1100' and crowd > 0:
            people_layer(fr, gt, 1.6, int(10 * crowd), 9, era, tod, 0.08, xr=(-2600, 2600), speed=0.8)
    g = grass if grass is not None else (era in ('1811', 'empty'))
    if g: meadow(fr, gt, tod, zs=g if isinstance(g, tuple) else (2.0, 1.25, 0.8, 0.55))
    if T.get('moon'):
        fr.layer(Img(glow_img(120, (0.9, 0.92, 1.0), 6, core=8)), z=90, wx=T['sun'][0], wy=T['sun'][1], k=0.8, mode=1)

@C
def _glow(): return Img(glow_img(256, (1.0, 0.62, 0.28), 2.0, core=0.6))

def fire_glows(fr, gt, z, k, pts, size=1.0):
    for i, (x, y) in enumerate(pts):
        fl = 0.8 + 0.2 * math.sin(gt * 13 + i * 1.7) * math.sin(gt * 7.1 + i)
        fr.layer(_glow(), z=z, wx=x, wy=y - H / 2, k=size * 0.5 * fl, mode=1, opacity=k)

def city_fires(fr, gt, k):
    """Hearth glows through doorways across the city; k = fraction still burning (1..0)."""
    for z, seed, n in ((14, 11, 340), (7, 21, 120), (2.6, 41, 110)):
        lay = houses_layout(z, seed, n, avoid=(-1100, 1100) if z == 7 else ((-950, 950) if z == 2.6 else None))
        by = base_y(z)
        for (x, w, h, sd, kk) in lay:
            if (sd % 997) / 997 > k: continue
            fl = 0.75 + 0.25 * math.sin(gt * 11 + sd) * math.sin(gt * 6.3 + sd * 0.7)
            fr.layer(_glow(), z=z, wx=x + w * 0.18, wy=by - h * 0.15 - H / 2, k=max(0.05, w / 256 * 1.6) * fl, mode=1, opacity=0.9)
