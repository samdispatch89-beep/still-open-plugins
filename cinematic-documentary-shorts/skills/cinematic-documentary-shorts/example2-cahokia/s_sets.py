"""Location sets built on the land toolkit: Woodhenge, lake with coring raft, wooded bluffs (felling),
cornfield (drought), the wall up close, bison prairie (Illinois villages), Sugarloaf Mound in modern St. Louis."""
from s_land import *
from s_land import _band, _rng, _glow

def M2Z(d): return d / 31.25          # metres of distance -> depth units

# ------------------------------------------------------------ generic silhouette sprite with rims
def sprite(draw, w, h, seed=0, tex=0.2, shade=0.0):
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 1); draw(c)
    a = to_np(s); al = a[..., 3].astype(np.float32) / 255
    n = cv2.resize(fbm(max(8, w // 6), max(8, h // 6), 4, seed, 5), (w, h))
    t = (1 - tex) + tex * n
    if shade > 0:
        from s_land import form_shade
        t = t * form_shade(al, shade)
    alb = a.astype(np.float32); alb[..., :3] *= t[..., None]
    rims = []
    for dx in (4, -4):
        sh_ = cv2.warpAffine(al, np.float32([[1, 0, dx], [0, 1, 3]]), (w, h))
        rim = cv2.GaussianBlur(np.clip(al - sh_, 0, 1), (0, 0), 1.4) * al
        rims.append(Img(rgba_from(np.clip(rim * 1.5, 0, 1), (1, 1, 1))))
    return Img(np.clip(alb, 0, 255).astype(np.uint8)), tuple(rims)

def put_sprite(fr, spr, tod, z, wx, wy_bottom, k=1.0, fog=0.0, gain_mul=1.0, rim_k=0.7, opacity=1.0, ax=None):
    im, rims = spr; T = TOD[tod]
    fk = clamp(fog * T['fogk'])
    ax = im.w / 2 if ax is None else ax
    fr.layer(im, z=z, wx=wx, wy=wy_bottom - H / 2, ax=ax, ay=im.h, k=k, gain=tuple(T['land'][i] * gain_mul for i in range(3)), fog=fk, fogc=T['fogc'], opacity=opacity)
    if rim_k > 0:
        rim = rims[0] if T['sun'][0] < 0 else rims[1]
        fr.layer(rim, z=z, wx=wx, wy=wy_bottom - H / 2, ax=ax, ay=im.h, k=k, mode=1, gain=tuple(T['rim'][i] * rim_k * (1 - fk) for i in range(3)), opacity=opacity)

# ------------------------------------------------------------ Woodhenge
@C
def post_spr():
    def d(c):
        poly(c, [(6, 1000), (12, 40), (34, 4), (60, 0), (84, 30), (94, 1000)]); c.fill()
    return sprite(d, 100, 1000, 7, tex=0.35)

@C
def far_mound_band():
    z = M2Z(850)
    def d(c):
        by = base_y(z); w_ = px(236, z) * 1.7; h_ = px(30, z) * 1.5
        monks_body(c, -w_ / 2, by + 1, w_, h_); c.fill(); monks_terrace(c, -w_ / 2, by + 1, w_, h_); c.fill()
        temple(c, -w_ / 2 + w_ * 0.51, by - h_ + 1, px(32, z) * 1.4, px(15, z) * 1.4, 4)
        for i in range(40):
            x = np.random.default_rng(i).uniform(-1800, 1800)
            if abs(x) < w_ * 0.6: continue
            house(c, x, by + 1, px(8, z) * 1.5, px(6, z) * 1.5, i)
    return _band(z, d, 200, 12), z

WH_R = 62.0
def woodhenge(fr, gt, cam, tod='dawn', people=True, sun=1.0, n_posts=48, cx=34.0):
    """Inside the circle of red-cedar posts, looking east toward the great mound at sunrise."""
    fr.cam = cam; T = TOD[tod]
    fr.bloom = 0.4; fr.bthr = 170
    sky(fr, tod, gt, sun=sun); ground(fr, tod)
    b, z = far_mound_band(); put(fr, b, z, tod, 0.6)
    b2 = bands('1100', 1.0)
    put(fr, b2['far'][1], b2['far'][0], tod, 0.75)
    if T['mist'] > 0: scroll(fr, mist_img(3), 8, 1.6, gt * 6, base_y(8) - H / 2 - 30, gain=T['fogc'], opacity=T['mist'] * 0.6)
    posts = []
    for i in range(n_posts):
        ph = i * 2 * math.pi / n_posts + 0.02
        dx = WH_R * math.cos(ph) - cx; dy = WH_R * math.sin(ph)
        if dx < 4: continue
        posts.append((dx, dy))
    for dx, dy in sorted(posts, key=lambda p: -p[0]):
        z = M2Z(dx); wx = dy * F / z
        hpx = px(6.5, z); k = hpx / 1000
        put_sprite(fr, post_spr(), tod, z, wx, base_y(z), k=k * 1.0, fog=0.25 * (1 - math.exp(-z / 2)), rim_k=0.9)
    if people:
        people_layer(fr, gt * 0.15, M2Z(30), 5, 31, '1100', tod, 0.1, kinds=['man', 'woman', 'child', 'woman', 'man'], xr=(-500, 500), speed=0.05)
    meadow(fr, gt, tod, zs=(0.9, 0.6), wind=0.6, gain=(0.55, 0.45, 0.42))

# ------------------------------------------------------------ lake at dawn with a coring raft
def reflect(fr, ywater, gt, k=0.75, tint=(0.85, 0.9, 1.0), squash=1.0, wob=3.0):
    yw = int(ywater)
    if yw <= 0 or yw >= H - 1: return
    hh = H - yw
    ys = np.arange(hh, dtype=np.float32)[:, None]; xs = np.arange(W, dtype=np.float32)[None, :]
    src_y = yw - 1 - ys * squash + wob * np.sin(ys * 0.35 - gt * 2.2) * (ys / hh + 0.2)
    src_x = xs + wob * 1.5 * np.sin(ys * 0.11 + gt * 1.3 + xs * 0.004) * (ys / hh + 0.1)
    src_y = np.clip(src_y, 0, H - 1).astype(np.float32); src_x = np.clip(src_x + 0 * ys, 0, W - 1).astype(np.float32)
    ref = cv2.remap(fr.buf, src_x, np.broadcast_to(src_y, (hh, W)).astype(np.float32), cv2.INTER_LINEAR)
    fade = np.clip(1 - ys / (hh * 1.4), 0.25, 1)[:, :, None]
    r = ref[..., :3].astype(np.float32) * np.array(tint[::-1], np.float32) * k * fade + fr.buf[yw:, :, :3].astype(np.float32) * (1 - k * fade)
    fr.buf[yw:, :, :3] = np.clip(r, 0, 255).astype(np.uint8)
    # glints
    fr.buf[yw:yw + 2, :, :3] = np.clip(fr.buf[yw:yw + 2, :, :3].astype(np.int16) + 18, 0, 255).astype(np.uint8)

@functools.lru_cache(maxsize=10)
def raft_spr(pull_q=0.0):
    def d(c):
        c.rectangle(10, 500, 520, 26); c.fill()                    # raft deck
        for x in (30, 150, 270, 390, 500): c.rectangle(x, 526, 16, 18); c.fill()   # floats
        c.set_line_width(9)
        c.move_to(200, 500); c.line_to(280, 220); c.line_to(360, 500); c.stroke()   # tripod
        c.move_to(280, 220); c.line_to(300, 500); c.stroke()
        c.rectangle(268, 210, 24, 26); c.fill()
        c.set_line_width(5); c.move_to(280, 230); c.line_to(280, 540 + 30 * (1 - pull_q)); c.stroke()  # core pipe
        p = pull_q
        figure(c, 150, 500, 260, None, hat='cap', coat=0.0, arms=((lerp(1.2, 2.5, p), 0.5), (lerp(1.1, 2.4, p), 0.6)), lean=lerp(0.5, 0.1, p), facing=1, bulk=1.05)
        figure(c, 430, 500, 250, None, hat='hair', coat=0.0, arms=((1.3, 0.6), (1.0, 0.9)), lean=0.25, facing=-1)
    return sprite(d, 540, 550, 9, tex=0.1)

def lake(fr, gt, cam, tod='mist', raft=True, pull=0.0, shore='far', reeds=True):
    """Floodplain lake: far wooded shore, mist, mirror water, coring raft with two figures."""
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.35; fr.bthr = 175
    sky(fr, tod, gt); ground(fr, tod, mul=1.0)
    B = bands('empty', 1.0)
    put(fr, B['bluffs'][1], 30, tod, 0.8); put(fr, B['far'][1], 14, tod, 0.6)
    tb = shore_band(); put(fr, tb, 9, tod, 0.42)
    hz = fr.project(0, base_y(9) - H / 2 + 4, 9)[1]
    # water plane: sky-coloured gradient below the shore line, then mirror
    reflect(fr, hz, gt, k=0.85, tint=(0.9, 0.95, 1.0))
    if T['mist'] > 0:
        scroll(fr, mist_img(4), 7, 1.7, gt * 7, base_y(7) - H / 2 - 20, gain=T['fogc'], opacity=T['mist'] * 0.75)
        scroll(fr, mist_img(5), 3.5, 1.9, -gt * 9, base_y(3.5) - H / 2 - 10, gain=T['fogc'], opacity=T['mist'] * 0.5)
    if raft:
        z = 4.0; k = px(7.5, z) / 540
        bob = math.sin(gt * 1.3) * 2
        put_sprite(fr, raft_spr(round(pull * 6) / 6), tod, z, 120, base_y(z) + 30 + bob, k=k, fog=0.16, rim_k=0.8)
    if reeds:
        rb = reed_band(); fr.layer(rb, z=0.9, wx=0, wy=base_y(0.9) - H / 2 - rb.h + 30, ax=rb.w / 2, ay=0, gain=tuple(T['land'][i] * 0.7 for i in range(3)))

@C
def shore_band():
    def d(c):
        by = base_y(9); rng = np.random.default_rng(91)
        c.rectangle(-LW / 2, by - 6, LW, 10); c.fill()
        for i in range(90):
            x = rng.uniform(-LW / 2, LW / 2); tree(c, x, by, px(rng.uniform(14, 24), 9), int(rng.integers(0, 999)), 'oak' if rng.random() < 0.5 else 'cotton')
    return _band(9, d, 300, 13)

@C
def reed_band():
    s, c = surface(3600, 420); rng = np.random.default_rng(4); c.set_source_rgba(1, 1, 1, 1)
    for i in range(260):
        x = rng.uniform(0, 3600)
        if 1000 < x < 2600: continue
        L = rng.uniform(120, 400); b = rng.normal(0, 30)
        c.set_line_width(rng.uniform(2, 5)); c.move_to(x, 420); c.curve_to(x, 420 - L * 0.5, x + b * 0.5, 420 - L * 0.8, x + b, 420 - L); c.stroke()
        if rng.random() < 0.2:
            c.save(); c.translate(x + b, 420 - L - 20); c.scale(7, 30); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    return Img(to_np(s))

# ------------------------------------------------------------ wooded bluffs: felling and erosion
@C
def hills_layout(z, seed):
    rng = np.random.default_rng(seed); xs = np.linspace(-LW / 2 - 300, LW / 2 + 300, 120)
    prof = px(45, z) * (0.55 + 0.45 * cv2.resize(fbm(120, 1, 3, seed, 3), (120, 1))[0])
    trees = []
    for i in range(int(LW / px(5, z)) * 3):
        x = rng.uniform(-LW / 2, LW / 2); top = float(np.interp(x, xs, prof)); hh = top * rng.uniform(0.0, 0.9) ** 1.5
        trees.append((x, top - hh, px(rng.uniform(10, 16), z), int(rng.integers(0, 999)), rng.random()))
    trees.sort(key=lambda e: -e[1])
    return xs, prof, trees

@functools.lru_cache(maxsize=6)
def hills_band(z, seed, cut_q, gully=False):
    xs, prof, trees = hills_layout(z, seed)
    def d(c):
        by = base_y(z)
        c.move_to(xs[0], by + 2)
        for x, h in zip(xs, prof): c.line_to(x, by - h)
        c.line_to(xs[-1], by + 2); c.close_path(); c.fill()
        for (x, hh, th, sd, k) in trees:
            if k < cut_q: stump(c, x, by - hh + 2, px(0.9, z))
            else: tree(c, x, by - hh + 3, th, sd, 'oak' if sd % 3 else 'cotton')
        if gully:   # erosion gullies down the bare slope
            rng = np.random.default_rng(seed + 5); c.set_source_rgba(0.45, 0.45, 0.45, 1)
            for i in range(60):
                x = rng.uniform(-LW / 2, LW / 2); top = float(np.interp(x, xs, prof)); y = by - top + 4
                c.set_line_width(rng.uniform(2, 5)); c.move_to(x, y)
                for k in range(8): x += rng.uniform(-14, 14); y += top / 8; c.line_to(x, min(by, y))
                c.stroke()
            c.set_source_rgba(1, 1, 1, 1)
    return _band(z, d, int(px(50, z)), seed, shade=30 if gully else 0)

def forest(fr, gt, cam, tod='gold', cut=0.0, axes=True, rain=0.0, mud=0.0):
    """Wooded bluffs; cut 0..1 fells the trees (stumps remain). rain/mud for the erosion theory."""
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.35; fr.bthr = 180
    sky(fr, tod, gt); ground(fr, tod)
    for z, sd, fg in ((16, 3, 0.62), (10, 5, 0.46), (6, 7, 0.28)):
        cq = round(clamp(cut * (1.25 if z < 10 else 0.9)) * 10) / 10
        put(fr, hills_band(z, sd, cq, gully=(mud > 0 and cut >= 0.9)), z, tod, fg)
    if axes and cut > 0:
        z = 1.6; by = base_y(z)
        s_, c = surface(W * 2, 500); c.set_source_rgba(1, 1, 1, 1)
        for i, x in enumerate((700, 1150, 1700, 2300, 2900)):
            person(c, x + 320, 470, px(1.7, z), 'axe', t=gt * 3.2 + i * 1.7, facing=1 if i % 2 else -1)
            stump(c, x + 320 + (70 if i % 2 else -70), 470, px(0.6, z))
        fr.layer(Img(to_np(s_)), z=z, wx=0, wy=by - H / 2 + 30 - 250, gain=tuple(T['land'][i] * 0.8 for i in range(3)))
    if mud > 0:   # muddy creek spilling across the low ground (the hypothesis)
        mb = mud_img(); fr.layer(mb, z=2.0, wx=0, wy=base_y(2.0) - H / 2 + 10, opacity=mud, gain=(0.75, 0.6, 0.45))
    if rain > 0: rain_layer(fr, gt, rain, T)
    meadow(fr, gt, tod, zs=(1.0, 0.65), gain=(0.6, 0.52, 0.45))

@C
def mud_img():
    w, h = 4200, 260
    n = cv2.resize(fbm(w // 4, h // 4, 4, 333, 12), (w, h)); yy = np.linspace(0, 1, h)[:, None]
    a = np.clip((n - 0.38) * 3, 0, 1) * np.clip(1 - np.abs(yy - 0.4) * 2.2, 0, 1)
    return Img(rgba_from(a * 0.9, (0.55, 0.42, 0.28)))

@C
def rain_tex():
    rng = np.random.default_rng(2); w, h = 960, 540
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(1.1)
    for i in range(1600):
        x, y, L = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(10, 26)
        c.move_to(x, y); c.line_to(x - L * 0.15, y + L); c.stroke()
    return to_np(s)

def rain_layer(fr, gt, k, T):
    t = rain_tex(); off = int(gt * 900) % 540
    r = np.roll(t, off, axis=0); r = cv2.resize(r, (W, H), interpolation=cv2.INTER_LINEAR)
    fr.screen_layer(r, opacity=0.55 * k, gain=tuple(lerp(T['fogc'][i], 1, 0.5) for i in range(3)))
    fr.screen_layer(np.zeros((H, W, 4), np.uint8) + np.array([*(int(T['fogc'][2] * 255 * 0.5), int(T['fogc'][1] * 255 * 0.5), int(T['fogc'][0] * 255 * 0.5)), 80], np.uint8), opacity=0.4 * k)

# ------------------------------------------------------------ cornfield
@functools.lru_cache(maxsize=12)
def corn_row(z, seed, wilt_q, n=None):
    h = int(px(2.3, z)) + 10; w = 2800
    s, c = surface(w, h + 6); rng = np.random.default_rng(seed); c.set_source_rgba(1, 1, 1, 1)
    step = px(0.75, z)
    x = rng.uniform(0, step)
    while x < w:
        corn(c, x, h + 4, h * rng.uniform(0.82, 1.0), int(rng.integers(0, 999)), wilt=wilt_q * rng.uniform(0.85, 1.1))
        x += step * rng.uniform(0.7, 1.2)
    c.rectangle(0, h + 2, w, 4); c.fill()
    return Sway(to_np(s), amp=px(0.12, z), k=0.004 * z, speed=1.0), h

def field(fr, gt, cam, tod='gold', wilt=0.0, cracked=0.0, people=None, era='1100', near=0.21):
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.35; fr.bthr = 180
    sky(fr, tod, gt); ground(fr, tod, mul=2.2 if tod == 'dry' else 1.6)
    B = bands(era, 1.0)
    for nm in ('bluffs', 'far', 'mid'): put(fr, B[nm][1], B[nm][0], tod, {'bluffs': 0.8, 'far': 0.6, 'mid': 0.42}[nm])
    if cracked > 0:
        ci = crack_img(); fr.layer(ci, z=1.2, wx=0, wy=base_y(1.2) - H / 2 - 60, ax=ci.w / 2, ay=0, opacity=cracked, gain=(0.55, 0.45, 0.35))
    wq = round(wilt * 8) / 8
    rows = [z for z in (5.0, 3.4, 2.4, 1.7, 1.2, 0.85, 0.6, 0.42, 0.3, 0.21) if z >= near]
    for i, z in enumerate(rows):
        sw, h = corn_row(z, 200 + i, wq)
        fk = clamp(0.4 * T['fogk'] * (1 - math.exp(-z / 3)))
        fr.layer(sw.at(gt + i * 0.7), z=z, wx=0, wy=base_y(z) - H / 2 - h, ax=sw.img.shape[1] / 2, ay=0,
                 gain=tuple(T['land'][j] * (0.26 if tod == 'dry' else 0.8) for j in range(3)), fog=fk, fogc=T['fogc'])
        fr.layer(sw.at(gt + i * 0.7), z=z, wx=0, wy=base_y(z) - H / 2 - h - 2, ax=sw.img.shape[1] / 2, ay=0, mode=1, gain=tuple(T['rim'][j] * 0.12 for j in range(3)))
        if people and i == 3:
            people_layer(fr, gt, z, len(people), 77, era, tod, fk, kinds=people, xr=(-900, 900), speed=0.6)

@C
def crack_img():
    w, h = 4000, 600; rng = np.random.default_rng(6)
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 1)
    for i in range(500):
        x, y = rng.uniform(0, w), rng.uniform(0, h); c.set_line_width(rng.uniform(1, 3) * (0.4 + y / h))
        c.move_to(x, y)
        for k in range(4): x += rng.uniform(-40, 40) * (0.4 + y / h); y += rng.uniform(-8, 8); c.line_to(x, y)
        c.stroke()
    a = to_np(s)
    out = np.zeros_like(a); out[..., 3] = 255; out[..., :3] = 160
    out[..., :3] = np.where(a[..., 3:4] > 40, 30, 160)
    return Img(out)

# ------------------------------------------------------------ the wall up close
@functools.lru_cache(maxsize=4)
def wall_near(z, gaps_q=0.0):
    def d(c):
        by = base_y(z)
        palisade(c, -LW / 2, LW / 2, by + 1, px(4.2, z), 17, bastion_every=px(34, z), gaps=gaps_q, lean=0.1)
    return _band(z, d, int(px(7, z)), 17, tex=0.3)

def wall_scene(fr, gt, cam, tod='dusk', gaps=0.0, archers=True, torches=True, outside=True):
    """Eye level beside the wall. outside=True: open prairie beyond (looking out over the wall's line)."""
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.4; fr.bthr = 170
    sky(fr, tod, gt); ground(fr, tod)
    B = bands('empty' if outside else '1100', 1.0)
    for nm in ('bluffs', 'far', 'mid'): put(fr, B[nm][1], B[nm][0], tod, {'bluffs': 0.8, 'far': 0.6, 'mid': 0.42}[nm])
    if T['mist'] > 0: scroll(fr, mist_img(6), 6, 1.7, gt * 6, base_y(6) - H / 2 - 30, gain=T['fogc'], opacity=T['mist'] * 0.6)
    z = 1.9
    put(fr, wall_near(z, round(gaps, 2)), z, tod, 0.06, rim_k=0.8)
    by = base_y(z); bev = px(34, z)
    if archers:
        s_, c = surface(int(LW), 400); c.set_source_rgba(1, 1, 1, 1)
        bx = -LW / 2 + bev / 2; i = 0
        while bx < LW / 2:
            if abs(bx) < 2200 and (gaps <= 0 or i % 2 == 0):
                person(c, bx + LW / 2, 360, px(1.7, z), 'archer', facing=1 if i % 2 else -1)
            bx += bev; i += 1
        fr.layer(Img(to_np(s_)), z=z, wx=0, wy=by - px(4.2, z) * 1.35 - px(0.06, z) - H / 2 - 160, gain=tuple(T['land'][j] * 0.9 for j in range(3)))
    if torches and tod in ('dusk', 'night'):
        bx = -LW / 2 + bev / 2; i = 0
        while bx < LW / 2:
            if abs(bx) < 2200:
                fire_glows(fr, gt, z, 0.9, [(bx + px(1.2, z), by - px(4.2, z) * 1.45)], size=0.55)
            bx += bev; i += 1
    meadow(fr, gt, tod, zs=(1.2, 0.8), gain=(0.5, 0.42, 0.4))

# ------------------------------------------------------------ bison and later villages
def bison(c, x, y, h, phase=0.0, facing=1):
    f = facing; L = h * 1.6
    def P(dx, dy): return (x + f * dx, y + dy)
    c.new_path()
    c.move_to(*P(-L * 0.5, -h * 0.35))
    c.curve_to(*P(-L * 0.55, -h * 0.7), *P(-L * 0.2, -h * 0.72), *P(L * 0.05, -h * 0.85))      # back to hump
    c.curve_to(*P(L * 0.2, -h * 1.0), *P(L * 0.38, -h * 0.9), *P(L * 0.45, -h * 0.6))          # hump to head
    c.curve_to(*P(L * 0.55, -h * 0.5), *P(L * 0.58, -h * 0.25), *P(L * 0.5, -h * 0.2))         # face
    c.curve_to(*P(L * 0.4, -h * 0.15), *P(L * 0.3, -h * 0.3), *P(L * 0.15, -h * 0.32))         # beard
    c.curve_to(*P(0, -h * 0.3), *P(-L * 0.3, -h * 0.3), *P(-L * 0.5, -h * 0.35)); c.close_path(); c.fill()
    for i, (lx, ph) in enumerate(((-L * 0.38, 0), (-L * 0.28, math.pi), (L * 0.12, math.pi), (L * 0.22, 0))):
        sw = math.sin(phase + ph) * h * 0.07
        capsule(c, P(lx, -h * 0.35), P(lx + f * sw, 0), h * 0.055, h * 0.035)
    c.set_line_width(h * 0.03); c.move_to(*P(L * 0.47, -h * 0.62)); c.line_to(*P(L * 0.5, -h * 0.72)); c.stroke()

def prairie_later(fr, gt, cam, tod='gold', herd=True, lodges=True, hunters=True):
    """After 1500: open prairie, a village of lodges and fields, bison."""
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.35; fr.bthr = 180
    sky(fr, tod, gt); ground(fr, tod)
    B = bands('empty', 1.0)
    for nm in ('bluffs', 'far', 'mid'): put(fr, B[nm][1], B[nm][0], tod, {'bluffs': 0.8, 'far': 0.6, 'mid': 0.42}[nm])
    if lodges:
        put(fr, lodge_band(), 6, tod, 0.35)
        rng = np.random.default_rng(15)
        for i in range(6):
            smoke(fr, gt, 6, rng.uniform(-1500, -300), base_y(6) - H / 2 - 4, k=0.35, opacity=0.4, color=(0.5, 0.45, 0.45), phase=rng.random())
    if herd:
        z = 2.2; s_, c = surface(int(LW), 300); c.set_source_rgba(1, 1, 1, 1); rng = np.random.default_rng(8)
        for i in range(26):
            x = LW / 2 + rng.uniform(100, 1500) + gt * 14 * (1 if i % 5 else 0.6)
            bison(c, x, 270 + rng.uniform(-10, 10), px(1.8, z), phase=gt * 4 + i, facing=1)
        if hunters:
            for i in range(3): person(c, LW / 2 - 300 + i * 90 + gt * 18, 280, px(1.7, z), 'man', phase=gt * 7 + i, facing=1)
        fr.layer(Img(to_np(s_)), z=z, wx=0, wy=base_y(z) - H / 2 - 150 + 20, gain=tuple(T['land'][j] for j in range(3)), fog=0.2 * T['fogk'], fogc=T['fogc'])
    meadow(fr, gt, tod, zs=(1.6, 1.05, 0.7))

@C
def lodge_band():
    z = 6
    def d(c):
        by = base_y(z); rng = np.random.default_rng(16)
        for i in range(22):
            x = rng.uniform(-2000, -100); lodge(c, x, by + 1, px(rng.uniform(8, 14), z), px(rng.uniform(3.5, 4.5), z))
        for i in range(30):
            x = rng.uniform(-2600, 400); c.rectangle(x, by - px(1.6, z), 2, px(1.6, z)); c.fill()
    return _band(z, d, 200, 16)

# ------------------------------------------------------------ Sugarloaf Mound, St. Louis today
@C
def city_band(z, seed, kind):
    def d(c):
        by = base_y(z); rng = np.random.default_rng(seed)
        if kind == 'skyline':
            x = -1500
            while x < 900:
                w_ = rng.uniform(40, 110); h_ = rng.uniform(60, 260) * (1.4 if -600 < x < 100 else 0.7)
                c.rectangle(x, by - h_, w_, h_ + 2); c.fill(); x += w_ + rng.uniform(-10, 20)
            # the Gateway Arch, far off
            ax, aw, ah = 420, 190, 230; c.set_line_width(9)
            c.move_to(ax - aw / 2, by)
            for i in range(41):
                t = i / 40; xx = ax - aw / 2 + aw * t; yy = by - ah * (1 - (2 * t - 1) ** 2) ** 0.75
                c.line_to(xx, yy)
            c.stroke()
        elif kind == 'houses':
            x = -LW / 2
            while x < LW / 2:
                w_ = px(rng.uniform(8, 12), z); h_ = px(rng.uniform(6, 9), z)
                if not (-700 < x < 650):
                    c.rectangle(x, by - h_ * 0.6, w_, h_ * 0.6 + 2); c.fill()
                    poly(c, [(x - 4, by - h_ * 0.58), (x + w_ / 2, by - h_), (x + w_ + 4, by - h_ * 0.58)]); c.fill()
                x += w_ + px(rng.uniform(3, 8), z)
            for i in range(14):
                x = rng.uniform(-LW / 2, LW / 2)
                if -700 < x < 650: continue
                c.rectangle(x, by - px(7, z), 3, px(7, z)); c.fill()
        elif kind == 'mound':
            c.move_to(-560, by + 2); c.curve_to(-380, by - px(11, z), 300, by - px(12, z), 520, by + 2); c.close_path(); c.fill()
            for i in range(9):
                x = rng.uniform(-420, 380); tree(c, x, by - px(9, z) * (1 - (x / 520) ** 2) + 4, px(rng.uniform(9, 14), z), int(rng.integers(0, 999)))
    return _band(z, d, 420, seed)

@C
def windows_img(z, seed):
    by = base_y(z); rng = np.random.default_rng(seed); pts = []
    x = -1500
    while x < 900:
        w_ = rng.uniform(40, 110)
        for k in range(int(w_ / 14)):
            for j in range(18):
                if rng.random() < 0.25: pts.append((x + 6 + k * 14, by - 12 - j * 13))
        x += w_ + 5
    return pts

def sugarloaf(fr, gt, cam, tod='dusk', lights=1.0):
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.45; fr.bthr = 165
    sky(fr, tod, gt); ground(fr, tod)
    put(fr, city_band(16, 61, 'skyline'), 16, tod, 0.55, rim_k=0.4)
    if lights > 0:
        s_, c = surface(W, H)
        for (x, y) in windows_img(16, 61):
            p = fr.project(x, y - H / 2, 16)
            c.set_source_rgba(1.0, 0.82, 0.5, 0.7 * lights); c.rectangle(p[0], p[1], 3 * cam.zoom, 4 * cam.zoom); c.fill()
        fr.screen_layer(to_np(s_))
    put(fr, city_band(5, 62, 'houses'), 5, tod, 0.25)
    put(fr, city_band(3.0, 63, 'mound'), 3.0, tod, 0.12, rim_k=0.8)
    if lights > 0:
        rng = np.random.default_rng(5)
        for i in range(16):
            x = rng.uniform(-2400, 2400)
            if -700 < x < 650: continue
            fire_glows(fr, gt * 0.02, 5, 0.6 * lights, [(x, base_y(5) - px(7, 5) - H / 2 + H / 2)], size=0.18)
    meadow(fr, gt, tod, zs=(1.4, 0.9), gain=(0.4, 0.36, 0.38))
