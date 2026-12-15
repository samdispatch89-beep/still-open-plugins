"""Baltimore 1849: rainy election-night street, Gunner's Hall, slumped figure, hospital room, steamer, cameo, cooping, graveyard."""
from art import *
import s_alca
C = functools.lru_cache(None)
GAS = (1.0, 0.68, 0.32)
TEAL = (0.03, 0.06, 0.07)

def rowhouses(c, x0, x1, base, rng, hmin=260, hmax=420, win=True, wins=None):
    x = x0
    while x < x1:
        bw = rng.uniform(150, 260); bh = rng.uniform(hmin, hmax)
        c.rectangle(x, base - bh, bw - 4, bh); c.fill()
        # cornice / chimney
        c.rectangle(x - 4, base - bh - 10, bw + 4, 12); c.fill()
        if rng.random() < 0.6: c.rectangle(x + rng.uniform(10, bw - 40), base - bh - 50, 24, 46); c.fill()
        if wins is not None:
            for fl in range(int(bh // 95)):
                for k in range(int(bw // 60)):
                    if rng.random() < 0.28: wins.append((x + 20 + k * 60, base - bh + 40 + fl * 95, rng.uniform(0.5, 1.0)))
        x += bw

@C
def far_city():
    w, h = 4200, 900
    rng = np.random.default_rng(601); wins = []
    def fn(c):
        rowhouses(c, 0, w, h - 40, rng, 300, 520, wins=wins)
        # church spire
        c.rectangle(2700, 200, 90, 680); c.fill(); poly(c, [(2690, 205), (2745, 20), (2800, 205)]); c.fill()
        c.rectangle(0, h - 40, w, 40); c.fill()
    a = mask_of(w, h, fn)
    body = sil(a, (0.035, 0.055, 0.065), tex=0.8 + 0.4 * fbm(w, h, 3, 602, 8))
    L = np.zeros((h, w), np.float32)
    for (x, y, v) in wins: L[int(y):int(y) + 34, int(x):int(x) + 18] = v
    Lg = L * 0.7 + cv2.GaussianBlur(L, (0, 0), 6) * 1.5
    return Img(body), Img(rgba_from(np.clip(Lg, 0, 1), GAS))

@C
def hall_img():
    """Gunner's Hall facade (3 storeys), banner, sign. Returns body, glow."""
    w, h = 2600, 1250
    def fn(c):
        c.rectangle(500, 180, 1300, 1070); c.fill()          # main building
        c.rectangle(480, 160, 1340, 30); c.fill()            # cornice
        c.rectangle(0, 330, 520, 920); c.fill()              # neighbour left
        c.rectangle(1780, 260, 820, 990); c.fill()           # neighbour right
        c.rectangle(1900, 190, 30, 80); c.fill(); c.rectangle(260, 270, 30, 70); c.fill()
    a = mask_of(w, h, fn)
    n = fbm(w, h, 5, 611, 16)
    # brick texture
    yy, xx = np.mgrid[0:h, 0:w]
    brick = (((yy % 28) < 2) | (((xx + (yy // 28 % 2) * 30) % 60) < 2)).astype(np.float32)
    tex = (0.85 + 0.3 * n) * (1 - brick * 0.35)
    body = sil(a, (0.11, 0.07, 0.06), tex=tex)
    # windows, door, details drawn on top
    s, c = surface(w, h)
    win = []
    for fl, y in enumerate((300, 560)):
        for k in range(6):
            x = 590 + k * 200
            win.append((x, y, 110, 180, 0.9 if (k + fl) % 3 else 0.35))
    for k in range(4):
        win.append((40 + k * 120, 470, 70, 140, 0.6 if k % 2 else 0));
    for k in range(5):
        win.append((1840 + k * 150, 420, 80, 150, 0.7 if k % 2 == 0 else 0.2))
    for (x, y, ww, hh, v) in win:
        c.set_source_rgb(0.03, 0.025, 0.02); c.rectangle(x - 10, y - 10, ww + 20, hh + 20); c.fill()
        c.set_source_rgb(0.02 + v * 0.0, 0.02, 0.02); c.rectangle(x, y, ww, hh); c.fill()
    # ground floor tavern windows and door
    c.set_source_rgb(0.02, 0.015, 0.01)
    c.rectangle(600, 840, 300, 260); c.fill(); c.rectangle(1400, 840, 300, 260); c.fill()
    c.rectangle(1030, 820, 240, 430); c.fill()
    # sign board
    c.set_source_rgb(0.16, 0.1, 0.06); c.rectangle(830, 745, 640, 70); c.fill()
    text(c, "GUNNER'S HALL", 1150, 797, 'Old Standard TT', 50, (0.85, 0.7, 0.42, 1), align=0.5, bold=True, spacing=0.12)
    # election banner
    c.set_source_rgb(0.75, 0.7, 0.6); c.rectangle(700, 505, 900, 34); c.fill()
    text(c, "4TH WARD POLLS", 1150, 532, 'Old Standard TT', 30, (0.12, 0.08, 0.06, 1), align=0.5, bold=True, spacing=0.25)
    # bunting
    for k in range(5):
        x0 = 520 + k * 255
        c.set_source_rgb(0.55, 0.08, 0.06); c.move_to(x0, 230); c.curve_to(x0 + 60, 290, x0 + 190, 290, x0 + 250, 230); c.line_to(x0 + 250, 236); c.curve_to(x0 + 190, 270, x0 + 60, 270, x0, 236); c.fill()
        c.set_source_rgb(0.75, 0.72, 0.66); c.move_to(x0, 236); c.curve_to(x0 + 60, 276, x0 + 190, 276, x0 + 250, 236); c.line_to(x0 + 250, 244); c.curve_to(x0 + 190, 262, x0 + 60, 262, x0, 244); c.fill()
    det = to_np(s)
    body = s_alca.over(body, (det.astype(np.float32) * (a[..., None] > 0.5)).astype(np.uint8))
    # glow
    L = np.zeros((h, w), np.float32)
    for (x, y, ww, hh, v) in win: L[y:y + hh, x:x + ww] = v * 0.8
    L[840:1100, 600:900] = 1.0; L[840:1100, 1400:1700] = 1.0; L[820:1250, 1030:1270] = 0.9
    # mullions
    for (x, y, ww, hh, v) in win: L[y:y + hh, x + ww // 2 - 3:x + ww // 2 + 3] *= 0.1; L[y + hh // 2 - 3:y + hh // 2 + 3, x:x + ww] *= 0.1
    for xx0 in (600, 1400):
        for k in range(1, 4): L[840:1100, xx0 + k * 75 - 3:xx0 + k * 75 + 3] *= 0.1
    Lg = L * 0.85 + cv2.GaussianBlur(L, (0, 0), 10) * 0.9 + cv2.GaussianBlur(L, (0, 0), 50) * 1.2
    glow = rgba_from(np.clip(Lg, 0, 1), GAS)
    return Img(body), Img(glow)

@C
def street_img():
    w, h = 4000, 700
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # cobbles in perspective-ish rows
    rowh = 10 + yy * 0.08
    n = fbm(w, h, 4, 621, 20)
    stones = np.abs(np.sin(xx / (18 + yy * 0.06) + np.floor(yy / rowh) * 1.7)) * np.abs(np.sin(yy / rowh * math.pi))
    v = 0.02 + 0.05 * stones * (0.6 + 0.6 * n)
    col = np.stack([v * 1.1, v * 1.0, v * 0.85], -1)
    return Img(opaque(np.clip(col * 255, 0, 255).astype(np.uint8)))

@C
def lamp_post():
    w, h = 220, 1100
    def fn(c):
        c.rectangle(100, 200, 20, 900); c.fill(); c.rectangle(80, 1060, 60, 40); c.fill()
        c.rectangle(85, 180, 50, 25); c.fill()
        poly(c, [(60, 70), (160, 70), (140, 180), (80, 180)]); c.fill()
        poly(c, [(55, 70), (110, 25), (165, 70)]); c.fill()
        c.rectangle(103, 5, 14, 24); c.fill()
    a = mask_of(w, h, fn)
    body = sil(a, (0.02, 0.025, 0.03), rim=(0, 3, GAS, 0.6, 1.5))
    s, c = surface(w, h); c.set_source_rgba(1, 0.75, 0.4, 1); poly(c, [(72, 80), (148, 80), (132, 172), (88, 172)]); c.fill()
    pane = to_np(s)
    return Img(s_alca.over(body, pane))

@C
def gas_glow(): return Img(glow_img(700, GAS, 2.0, 0.8))

def rain(fr, t, k=1.0, wind=0.18, n=900, seed=1, near=True, lights=()):
    """Screen-space rain streaks at half resolution. lights: [(x,y,r)] screen spots that brighten nearby drops."""
    s, c = surface(W // 2, H // 2)
    rng = np.random.default_rng(seed)
    xs = rng.uniform(-200, W + 200, n); ys0 = rng.uniform(0, H, n); sp = rng.uniform(1600, 2600, n); ln = rng.uniform(20, 60, n)
    ys = (ys0 + t * sp) % (H + 200) - 100
    xs2 = xs + (ys - ys0) * wind * 0 + ys * wind
    c.set_line_width(1.0)
    for i in range(n):
        x, y = xs2[i] % (W + 400) - 200, ys[i]
        b = 0.10
        for (lx, ly, lr) in lights:
            d = math.hypot(x - lx, y - ly)
            if d < lr: b += 0.6 * (1 - d / lr) ** 2
        c.set_source_rgba(0.75, 0.8, 0.85, min(0.85, b * k))
        c.move_to(x / 2, y / 2); c.line_to((x + ln[i] * wind) / 2, (y + ln[i]) / 2); c.stroke()
    fr.screen_layer(to_np(s), mode=1)

def street_reflections(fr, lights, horizon_y, t, strength=0.9):
    """Vertical streak reflections of light sources on wet cobbles. lights: [(x, y_screen, radius, color)]."""
    img = np.zeros((H // 4, W // 4, 3), np.float32)
    for (x, y, r, col) in lights:
        ry = horizon_y + (horizon_y - y) * 0.35
        if ry > H: continue
        x4, y4 = int(x / 4), int(ry / 4)
        if 0 <= x4 < W // 4:
            L = int(max(4, r / 3))
            for k in range(L):
                yy = y4 - L // 3 + k
                if 0 <= yy < H // 4:
                    a = math.exp(-((k - L / 3) / (L / 2)) ** 2)
                    wv = 1 + 0.5 * math.sin(yy * 0.9 + t * 6 + x)
                    xs = int(x4 + 2 * math.sin(yy * 0.7 + t * 3))
                    if 0 <= xs < W // 4: img[yy, max(0, xs - 1):xs + 2] += np.array(col[::-1]) * a * wv
    img = cv2.GaussianBlur(img, (0, 0), sigmaX=1.6, sigmaY=2.2)
    a = np.clip(img.max(-1), 0, 1)
    out = np.zeros((H // 4, W // 4, 4), np.uint8)
    out[..., :3] = np.clip(img * 255 * strength, 0, 255); out[..., 3] = (a * 255).astype(np.uint8)
    fr.screen_layer(out, mode=1, k=4)

def poe_slumped(scale=1.0, rimk=1.0):
    w_, h_ = 700, 520
    s, c = surface(w_, h_)
    c.set_source_rgba(0.015, 0.012, 0.012, 1)
    # seated against wall, knees up, head bowed, hat fallen
    capsule(c, (300, 470), (420, 330), 34, 26)   # thigh
    capsule(c, (420, 330), (470, 480), 26, 18)   # shin
    c.save(); c.translate(492, 490); c.scale(40, 15); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    capsule(c, (330, 480), (480, 420), 30, 22); capsule(c, (480, 420), (540, 492), 22, 16)
    c.move_to(230, 480); c.curve_to(220, 380, 240, 260, 280, 200); c.curve_to(320, 190, 350, 210, 360, 260)
    c.curve_to(370, 330, 380, 420, 380, 490); c.close_path(); c.fill()       # torso
    c.save(); c.translate(345, 200); c.rotate(0.6); c.scale(40, 46); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()  # bowed head
    capsule(c, (300, 230), (380, 330), 22, 17); capsule(c, (380, 330), (430, 340), 17, 14)  # arm on knee
    # coat skirt on ground
    c.move_to(220, 470); c.curve_to(180, 490, 150, 505, 120, 510); c.line_to(400, 510); c.line_to(380, 470); c.close_path(); c.fill()
    # hat on ground
    c.save(); c.translate(600, 500); c.scale(55, 12); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    c.rectangle(560, 440, 80, 60); c.fill()
    a = to_np(s)[..., 3].astype(np.float32) / 255
    return sil(a, (0.015, 0.012, 0.012), rim=(-4, 2, GAS, 0.9 * rimk, 2))

def street(fr, t, cam, walker_x=None, walker_phase=0.0, poe=True, crowd=True, rainy=1.0, poe_glow=1.0):
    """Night street facing Gunner's Hall. World: hall at z=2.2; lamp at z=1.4; street plane below wy=330."""
    fr.cam = cam; fr.look = LOOKS['gas']
    fr.clear(TEAL)
    fr.gradient((0.02, 0.035, 0.045), (0.06, 0.08, 0.085))
    fb, fg = far_city()
    fr.layer(fb, z=6, wx=0, wy=-40, ay=860, k=0.8)
    fr.layer(fg, z=6, wx=0, wy=-40, ay=860, k=0.8, mode=1)
    fr.layer(s_alca.fog2(), z=5, wx=t * 8, wy=-160, k=2.8, mode=1, opacity=0.35, gain=(0.8, 0.75, 0.6))
    hb, hg = hall_img()
    hz = 2.2
    fr.layer(hb, z=hz, wx=0, wy=330, ay=1250, k=0.62)
    fr.layer(hg, z=hz, wx=0, wy=330, ay=1250, k=0.62, mode=1)
    # street plane (two layers for depth)
    fr.layer(street_img(), z=1.6, wx=0, wy=330 * 2.2 / 1.6 * 0 + 245, ay=0, gain=(1.2, 1.1, 1.0))
    # light reflections
    lights = []
    for (wx_, wy_, r) in [(-380, 80, 120), (-130, 80, 120), (130, 80, 120), (380, 80, 120), (0, 120, 150)]:
        sx, sy = fr.project(wx_ * 0.62 * 2.2 / 2.2, (wy_ - 0) * 0.62 + 160, hz)
        lights.append((sx, sy, r * cam.zoom, GAS))
    lsx, lsy = fr.project(560, -330, 1.4)
    lights.append((lsx, lsy, 220 * cam.zoom, GAS))
    hy = fr.project(0, 330, hz)[1]
    street_reflections(fr, lights, hy + 10, t)
    # crowd near door
    if crowd:
        s, c = surface(1600, 500)
        rng = np.random.default_rng(7)
        for i in range(9):
            x = 300 + i * 120 + rng.normal(0, 20); hh = rng.uniform(250, 300)
            ph = None if i % 3 else t * 3 + i
            hat = ['top', 'bowler', 'wide'][i % 3]
            figure(c, x + (30 * math.sin(t * 0.4 + i) if ph is None else 0), 480, hh, phase=ph, hat=hat, coat=0.5, color=(0.02, 0.018, 0.016, 1), facing=1 if i % 2 else -1,
                   umbrella=(i % 4 == 1))
        crowd_img = to_np(s)
        fr.layer(Img(crowd_img), z=2.0, wx=-60, wy=335, ay=480, k=0.75)
    # Poe slumped by the right window, under lamp
    if poe:
        p = poe_slumped(rimk=poe_glow)
        fr.layer(Img(p), z=1.55, wx=330, wy=330, ay=505, k=0.55)
    # walker
    if walker_x is not None:
        s, c = surface(500, 800)
        figure(c, 200, 780, 640, phase=walker_phase, hat='bowler', coat=0.5, color=(0.012, 0.012, 0.014, 1), umbrella=True)
        wim = to_np(s)
        fr.layer(Img(wim), z=1.3, wx=walker_x, wy=340, ax=200, ay=780, k=0.55)
    # gas lamp foreground right
    fr.layer(lamp_post(), z=1.4, wx=560, wy=340, ay=1100, k=0.62)
    fr.layer(gas_glow(), z=1.4, wx=560, wy=-330, k=1.1, mode=1, opacity=0.8)
    # rain
    if rainy > 0:
        rain(fr, t, rainy, lights=[(lsx, lsy, 330 * cam.zoom)] + [(l[0], l[1], 180) for l in lights[:5]])
        rain(fr, t * 0.8 + 3, rainy * 0.5, n=500, seed=2)
    fr.layer(s_alca.fog1(), z=1.2, wx=-t * 12, wy=100, k=2.6, mode=1, opacity=0.22, gain=(1.0, 0.85, 0.65))
    fr.bloom = 0.55; fr.bthr = 140
    return lsx, lsy

# ------------------------------------------------------------ hospital room
@C
def room_bg():
    w, h = 2600, 1400
    n = fbm(w, h, 6, 631, 4); n2 = fbm(w, h, 4, 632, 30)
    v = 0.12 + 0.06 * n + 0.02 * n2
    col = np.stack([v * 0.8, v * 0.88, v * 0.92], -1)
    img = np.clip(col * 255, 0, 255).astype(np.uint8)
    img[1080:] = (img[1080:] * 0.6).astype(np.uint8)   # floor
    img[1070:1090] = (img[1070:1090] * 0.4).astype(np.uint8)
    return Img(opaque(img))

@C
def window_img():
    """Tall barred window with night sky and rain on glass. Returns (frame body, sky pane, lightpattern for wall)."""
    w, h = 700, 1100
    def fr_(c):
        c.rectangle(0, 0, w, h); c.fill()
    a = mask_of(w, h, fr_)
    s, c = surface(w, h)
    c.set_source_rgb(0.04, 0.045, 0.05); c.rectangle(0, 0, w, h); c.fill()
    c.set_operator(cairo.OPERATOR_CLEAR)
    for (x, y, ww, hh) in [(60, 60, 270, 470), (370, 60, 270, 470), (60, 570, 270, 470), (370, 570, 270, 470)]:
        c.rectangle(x, y, ww, hh); c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    c.set_source_rgb(0.02, 0.02, 0.025)
    for x in range(110, 640, 90): c.rectangle(x - 7, 40, 14, 1020); c.fill()
    frame = to_np(s)
    return Img(frame)

def spectral(fr, t, k):
    """Drifting shadow shapes on the wall."""
    if k <= 0: return
    w4, h4 = W // 4, H // 4
    n = tileable_noise(256, 256, 77, 3, 4)
    yy, xx = np.mgrid[0:h4, 0:w4].astype(np.float32)
    u = (xx * 0.8 + t * 6 + 20 * np.sin(yy / 30 + t * 0.4)) % 256; v = (yy * 0.8 + 10 * np.sin(xx / 25 + t * 0.3)) % 256
    a = cv2.remap(n, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    a = np.clip((a - 0.55) * 4, 0, 1) * k * 0.75
    a *= np.clip(1 - yy / (h4 * 0.95), 0, 1)
    fr.screen_layer(rgba_from(a, (0, 0, 0.005)), k=4)

def hospital(fr, t, cam, candle=1.0, dawn=0.0, shadows=0.0, word=0.0, breathe=1.0, figure_on=True):
    fr.cam = cam; fr.look = LOOKS['night'] if dawn < 0.5 else LOOKS['dawn']
    fr.clear((0.02, 0.025, 0.03))
    fl = 0.85 + 0.15 * math.sin(t * 9.1) * math.sin(t * 5.3 + 1) if candle > 0 else 0
    wallg = 0.35 + 0.55 * candle * fl + 1.0 * dawn
    fr.layer(room_bg(), z=2.0, wx=0, wy=0, gain=(wallg * (1 + 0.3 * candle), wallg, wallg * (0.85 + dawn * 0.3)))
    # window: sky behind
    skyc = (0.05 + 0.5 * dawn, 0.08 + 0.45 * dawn, 0.14 + 0.35 * dawn)
    sk = np.zeros((1100, 700, 4), np.uint8); sk[..., 0] = int(skyc[2] * 255); sk[..., 1] = int(skyc[1] * 255); sk[..., 2] = int(skyc[0] * 255); sk[..., 3] = 255
    fr.layer(Img(sk), z=2.0, wx=-560, wy=-150, k=0.95)
    fr.layer(window_img(), z=2.0, wx=-560, wy=-150, k=0.95)
    # moon/dawn light pattern on floor & wall (additive)
    s, c = surface(W // 2, H // 2)
    wx_, wy_ = fr.project(-560, -150, 2.0)
    c.set_source_rgba(0.6 + 0.4 * dawn, 0.7 + 0.2 * dawn, 0.9 - 0.2 * dawn, 0.35 + 0.4 * dawn)
    for (dx, dy) in [(-150, -260), (150, -260), (-150, 230), (150, 230)]:
        x0 = (wx_ + dx * cam.zoom) / 2; y0 = (wy_ + dy * cam.zoom) / 2
        poly(c, [(x0 - 60 * cam.zoom, y0 - 110 * cam.zoom), (x0 + 60 * cam.zoom, y0 - 110 * cam.zoom), (x0 + 380 * cam.zoom, y0 + 420 * cam.zoom), (x0 + 260 * cam.zoom, y0 + 420 * cam.zoom)])
        c.fill()
    beams = cv2.GaussianBlur(to_np(s), (0, 0), 10)
    fr.screen_layer(beams, mode=1, opacity=0.5 + 0.5 * dawn)
    spectral(fr, t, shadows)
    if word > 0:
        s, c = surface(W, H)
        c.save(); c.translate(1300, 380); c.rotate(-0.04)
        text(c, "Reynolds", 0, 0, 'Playfair Display', 120, (0.0, 0.0, 0.0, 0.55 * word), align=0.5, italic=True)
        c.restore()
        wim = cv2.GaussianBlur(to_np(s), (0, 0), 2 + 6 * (1 - word))
        fr.screen_layer(wim)
    # bed
    s, c = surface(1500, 700)
    c.set_source_rgb(0.03, 0.03, 0.035)
    c.rectangle(80, 120, 22, 560); c.fill(); c.rectangle(1380, 260, 22, 420); c.fill()
    c.set_line_width(10); c.move_to(80, 140); c.curve_to(150, 80, 250, 80, 300, 140); c.stroke()
    for x in (120, 170, 220, 270): c.rectangle(x, 120, 8, 200); c.fill()
    c.rectangle(80, 430, 1320, 30); c.fill()
    c.set_source_rgb(0.55, 0.55, 0.52)
    c.move_to(100, 430); c.curve_to(300, 380, 600, 360, 800, 380); c.curve_to(1000, 330, 1250, 380, 1390, 420); c.line_to(1400, 560); c.line_to(100, 560); c.fill()
    # pillow & head
    c.set_source_rgb(0.7, 0.7, 0.67); c.save(); c.translate(240, 360); c.scale(130, 48); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    if figure_on:
        c.set_source_rgb(0.05, 0.045, 0.04); c.save(); c.translate(250, 320 - 3 * breathe * math.sin(t * 1.3)); c.scale(52, 46); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        c.set_source_rgb(0.5, 0.5, 0.48)
        c.move_to(300, 400); c.curve_to(500, 330 - 6 * math.sin(t * 1.3), 800, 340, 1100, 370); c.line_to(1100, 440); c.line_to(300, 440); c.fill()
    bed = to_np(s)
    bg_ = 0.25 + 0.75 * candle * fl + 0.8 * dawn
    fr.layer(Img(bed), z=1.5, wx=120, wy=200, k=0.95, gain=(bg_ * 1.2, bg_, bg_ * 0.85))
    # side table + candle
    s, c = surface(400, 700)
    c.set_source_rgb(0.05, 0.035, 0.025); c.rectangle(40, 300, 320, 30); c.fill(); c.rectangle(70, 330, 30, 370); c.fill(); c.rectangle(300, 330, 30, 370); c.fill()
    c.set_source_rgb(0.85, 0.8, 0.7); c.rectangle(185, 200 + 40 * (1 - candle), 30, 100 - 40 * (1 - candle)); c.fill()
    tbl = to_np(s)
    fr.layer(Img(tbl), z=1.4, wx=880, wy=230, k=0.9, gain=(0.4 + 0.8 * fl * candle + dawn, 0.35 + 0.7 * fl * candle + dawn, 0.3 + 0.6 * fl * candle + dawn))
    if candle > 0:
        fx, fy = fr.project(880 + (200 - 200) * 0.9, 230 + (195 + 40 * (1 - candle) - 350) * 0.9, 1.4)
        flame = np.zeros((80, 40, 4), np.uint8)
        s, c = surface(40, 80); c.set_source_rgba(1, 0.8, 0.4, 1)
        c.move_to(20, 75); c.curve_to(2, 50, 14 + 4 * math.sin(t * 13), 15, 20 + 3 * math.sin(t * 11), 2); c.curve_to(26, 15, 38, 50, 20, 75); c.fill()
        fr.layer(Img(cv2.GaussianBlur(to_np(s), (0, 0), 1.2)), screen=True, wx=fx - W / 2, wy=fy - H / 2 - 30 * cam.zoom, k=cam.zoom * 0.9, mode=1, opacity=candle)
        fr.layer(gas_glow(), screen=True, wx=fx - W / 2, wy=fy - H / 2 - 30, k=1.4 * cam.zoom, mode=1, opacity=0.65 * candle * fl)
    fr.bloom = 0.5; fr.bthr = 150

# ------------------------------------------------------------ steamer on the bay
@C
def steamer_img():
    w, h = 1600, 700
    def fn(c):
        c.move_to(60, 520); c.line_to(1540, 520); c.line_to(1460, 620); c.line_to(140, 620); c.close_path(); c.fill()   # hull
        c.rectangle(300, 420, 900, 100); c.fill()              # deckhouse
        c.rectangle(450, 340, 500, 80); c.fill()
        c.rectangle(760, 120, 60, 300); c.fill(); c.rectangle(745, 110, 90, 16); c.fill()   # stack
        c.arc(1000, 520, 140, math.pi, 2 * math.pi); c.fill()  # paddle box
        c.set_line_width(5); c.move_to(250, 520); c.line_to(250, 80); c.stroke(); c.move_to(1350, 520); c.line_to(1350, 130); c.stroke()
        c.set_line_width(2); c.move_to(250, 90); c.line_to(60, 520); c.stroke(); c.move_to(250, 90); c.line_to(760, 130); c.stroke(); c.move_to(1350, 140); c.line_to(1540, 520); c.stroke()
    a = mask_of(w, h, fn)
    body = sil(a, (0.025, 0.03, 0.04), rim=(0, 3, (0.5, 0.6, 0.75), 0.6, 1.5))
    L = np.zeros((h, w), np.float32)
    for x in range(340, 1180, 70): L[445:480, x:x + 26] = 0.9
    for x in range(480, 930, 90): L[360:390, x:x + 30] = 0.7
    Lg = L * 0.8 + cv2.GaussianBlur(L, (0, 0), 6) * 1.5 + cv2.GaussianBlur(L, (0, 0), 30) * 1.5
    return Img(body), Img(rgba_from(np.clip(Lg, 0, 1), GAS))

def steamer(fr, t, cam, x_off=0.0):
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear(s_alca.NAVY)
    sky = s_alca.sky_img()
    fr.layer(sky, z=30, wy=-330, ay=330, wx=-900)
    hz = 40
    hy = fr.project(0, hz, 1e5)[1]
    sb, sg = steamer_img()
    tmp_refl = s_alca.island_reflection(fr, sb, sg, x_off, hz + 60, 3.0, hy + 4, k=0.55)
    s_alca.water(fr, t, hy, fr.project(1750 - 1300 - 900, 0, 30)[0], refl=tmp_refl, glit=0.8)
    # far shore
    fr.layer(s_alca.city_img(False)[0], z=12, wx=900, wy=hz + 30, ay=360, gain=(0.7, 0.7, 0.7))
    bob = 4 * math.sin(t * 1.1)
    fr.layer(sb, z=3.0, wx=x_off, wy=hz + 60 + bob, ay=620, k=0.55, rot=0.01 * math.sin(t * 0.9))
    fr.layer(sg, z=3.0, wx=x_off, wy=hz + 60 + bob, ay=620, k=0.55, mode=1, rot=0.01 * math.sin(t * 0.9))
    # smoke
    sx, sy = fr.project(x_off + (790 - 800) * 0.55, hz + 60 + bob + (110 - 620) * 0.55, 3.0)
    s, c = surface(W // 2, H // 2)
    rng = np.random.default_rng(4)
    for i in range(40):
        u = ((t * 0.25 + i / 40) % 1)
        px = sx / 2 - u * 420 + rng.normal(0, 8); py = sy / 2 - u * 90 - math.sin(u * 3) * 20
        r = 8 + u * 60
        g = cairo.RadialGradient(px, py, 0, px, py, r); g.add_color_stop_rgba(0, 0.4, 0.42, 0.48, 0.35 * (1 - u)); g.add_color_stop_rgba(1, 0.4, 0.42, 0.48, 0)
        c.set_source(g); c.arc(px, py, r, 0, 2 * math.pi); c.fill()
    fr.screen_layer(to_np(s))
    fr.layer(s_alca.fog1(), z=2.0, wx=-t * 10, wy=hz + 60, k=2.6, mode=1, opacity=0.35)
    fr.bloom = 0.5; fr.bthr = 150

# ------------------------------------------------------------ cameo silhouette portrait
@C
def cameo_img():
    w, h = 900, 1100
    s, c = surface(w, h)
    # oval mount
    c.set_source_rgb(0.12, 0.09, 0.06); c.save(); c.translate(450, 550); c.scale(420, 520); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    g = cairo.RadialGradient(450, 500, 50, 450, 550, 420); g.add_color_stop_rgb(0, 0.86, 0.8, 0.68); g.add_color_stop_rgb(1, 0.65, 0.58, 0.46)
    c.set_source(g); c.save(); c.translate(450, 550); c.scale(380, 480); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    # profile silhouette facing right: broad forehead, swept wavy hair, moustache, high collar
    c.set_source_rgb(0.05, 0.04, 0.035)
    c.move_to(250, 900); c.curve_to(250, 820, 300, 760, 360, 735)
    c.curve_to(380, 700, 390, 660, 385, 640)
    c.curve_to(330, 620, 300, 560, 300, 490)     # back of head
    c.curve_to(290, 410, 300, 330, 360, 285)
    c.curve_to(410, 250, 470, 240, 530, 262)     # crown, hair
    c.curve_to(565, 275, 590, 300, 600, 330)
    c.curve_to(612, 360, 610, 395, 606, 420)     # big forehead
    c.curve_to(604, 435, 612, 448, 626, 470)     # brow/nose bridge
    c.curve_to(640, 500, 650, 515, 640, 525)     # nose tip
    c.curve_to(630, 532, 620, 535, 615, 540)
    c.curve_to(632, 548, 636, 560, 622, 568)     # moustache
    c.curve_to(612, 575, 615, 585, 610, 595)     # lips
    c.curve_to(608, 615, 598, 632, 580, 640)     # chin
    c.curve_to(560, 650, 540, 655, 520, 660)
    c.curve_to(520, 690, 540, 720, 580, 740)     # collar / cravat
    c.curve_to(620, 760, 640, 820, 640, 900)
    c.close_path(); c.fill()
    # hair waves
    c.set_line_width(14)
    for k in range(4):
        c.move_to(330 - k * 6, 330 + k * 50); c.curve_to(300 - k * 4, 350 + k * 50, 300, 380 + k * 45, 320, 400 + k * 45); c.stroke()
    # frame ring
    c.set_source_rgb(0.62, 0.48, 0.24); c.set_line_width(22); c.save(); c.translate(450, 550); c.scale(430, 530); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.stroke()
    c.set_source_rgba(1, 0.9, 0.6, 0.5); c.set_line_width(4); c.save(); c.translate(445, 540); c.scale(432, 532); c.arc(0, 0, 1, 3.6, 5.2); c.restore(); c.stroke()
    return Img(to_np(s))

# ------------------------------------------------------------ cooping back room + procession
def cooping(fr, t, cam, mode='room', walk_t=0.0):
    fr.cam = cam; fr.look = LOOKS['gas']
    fr.clear((0.02, 0.015, 0.01))
    if mode == 'room':
        fr.layer(room_bg(), z=2.0, gain=(1.1, 0.7, 0.45))
        # door with bar
        s, c = surface(600, 1100); c.set_source_rgb(0.06, 0.035, 0.02); c.rectangle(50, 50, 500, 1050); c.fill()
        c.set_source_rgb(0.02, 0.015, 0.01); c.rectangle(0, 480, 600, 50); c.fill()
        c.set_source_rgb(0.3, 0.25, 0.2); c.arc(450, 600, 18, 0, 2 * math.pi); c.fill()
        fr.layer(Img(to_np(s)), z=1.9, wx=-620, wy=40, k=0.8)
        # hanging lantern
        sw = math.sin(t * 1.2) * 0.08
        fr.layer(gas_glow(), z=1.7, wx=math.sin(sw) * 300, wy=-260, k=1.3, mode=1, opacity=0.8)
        # men slumped on bench + guard standing
        s, c = surface(1800, 800)
        c.set_source_rgb(0.03, 0.02, 0.015); c.rectangle(100, 560, 1300, 40); c.fill()
        for i in range(5):
            x = 220 + i * 240
            figure(c, x, 760, 420, legs=((1.5, 1.5), (1.45, 1.45)), arms=((0.25, 0.5), (0.1, 0.6)), slump=0.0, lean=0.6 + 0.2 * math.sin(i + t * 0.3),
                   hat=['top', 'bowler', 'none', 'wide', 'bowler'][i], coat=0.3, color=(0.02, 0.015, 0.012, 1))
        figure(c, 1560, 780, 560, hat='bowler', coat=0.5, arms=((0.6 + 0.05 * math.sin(t), 0.9), (0.1, 0.2)), facing=-1, color=(0.015, 0.012, 0.01, 1))
        # bottles
        for i in range(6):
            c.rectangle(1450 + i * 28, 520, 16, 50); c.rectangle(1454 + i * 28, 500, 8, 22); c.fill()
        fr.layer(Img(to_np(s)), z=1.5, wx=60, wy=330, ay=780, k=0.7)
        fr.layer(Img(glow_img(500, (1, 0.6, 0.3), 1.5)), z=1.5, wx=math.sin(sw) * 300, wy=-120, k=2.5, mode=1, opacity=0.25)
    else:
        # procession of men being marched past poll signs, lateral
        fr.gradient((0.02, 0.03, 0.035), (0.05, 0.06, 0.06))
        fb, fg = far_city()
        fr.layer(fb, z=4, wx=-walk_t * 40, wy=-20, ay=860, k=0.8); fr.layer(fg, z=4, wx=-walk_t * 40, wy=-20, ay=860, k=0.8, mode=1)
        fr.layer(street_img(), z=1.6, wx=0, wy=245, ay=0, gain=(1.2, 1.1, 1.0))
        # poll signs on posts every so often
        s, c = surface(3600, 700)
        for k in range(4):
            x = 300 + k * 900
            c.set_source_rgb(0.03, 0.025, 0.02); c.rectangle(x, 200, 16, 480); c.fill()
            c.set_source_rgb(0.75, 0.7, 0.6); c.rectangle(x - 120, 150, 260, 90); c.fill()
            text(c, ["1ST", "2ND", "3RD", "4TH"][k] + " WARD", x + 10, 190, 'Old Standard TT', 30, (0.12, 0.08, 0.06, 1), align=0.5, bold=True)
            text(c, "POLLS", x + 10, 228, 'Old Standard TT', 30, (0.12, 0.08, 0.06, 1), align=0.5, bold=True)
        signs = to_np(s)
        fr.layer(Img(signs), z=1.5, wx=-walk_t * 220 + 600, wy=320, ay=680, k=0.7)
        s, c = surface(1600, 640)
        for i in range(5):
            figure(c, 200 + i * 260, 620, 480, phase=t * 4.2 + i * 0.7, hat=['top', 'bowler', 'none', 'wide', 'bowler'][i], coat=0.45,
                   lean=0.3, color=(0.015, 0.012, 0.01, 1), slump=0.15 if i % 2 else 0.0)
        fr.layer(Img(to_np(s)), z=1.25, wx=0, wy=330, ay=620, k=0.7)
        for wx_ in (-500, 500):
            fr.layer(gas_glow(), z=1.4, wx=wx_ - (walk_t * 220 % 1000), wy=-300, k=1.0, mode=1, opacity=0.6)
        rain(fr, t, 0.7)
    fr.bloom = 0.5; fr.bthr = 150

# ------------------------------------------------------------ graveyard 1875
def graveyard(fr, t, cam, lift=0.0):
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear((0.02, 0.03, 0.05))
    sky = s_alca.sky_img()
    fr.layer(sky, z=30, wy=-330, ay=330, wx=300, gain=(0.8, 0.8, 0.9))
    # church wall & stones
    s, c = surface(3000, 900); rng = np.random.default_rng(12)
    c.set_source_rgb(0.03, 0.035, 0.045)
    c.rectangle(0, 400, 1200, 500); c.fill(); poly(c, [(150, 400), (600, 120), (1050, 400)]); c.fill()
    c.rectangle(1700, 200, 160, 700); c.fill(); poly(c, [(1690, 205), (1780, 0), (1870, 205)]); c.fill()
    for i in range(30):
        x = rng.uniform(0, 3000); hh = rng.uniform(60, 160); ww = rng.uniform(40, 80)
        c.rectangle(x, 880 - hh, ww, hh); c.fill(); c.arc(x + ww / 2, 880 - hh, ww / 2, math.pi, 2 * math.pi); c.fill()
    c.rectangle(0, 870, 3000, 30); c.fill()
    bg = to_np(s)
    fr.layer(Img(bg), z=3.0, wx=0, wy=280, ay=900, k=0.8)
    fr.layer(s_alca.fog2(), z=2.6, wx=t * 5, wy=200, k=2.4, mode=1, opacity=0.4)
    # workers lifting coffin, lantern on ground
    s, c = surface(1600, 800)
    up = lift * 120
    c.set_source_rgb(0.02, 0.02, 0.025)
    c.rectangle(0, 700, 1600, 100); c.fill()
    c.rectangle(500, 690, 600, 30); c.fill()  # grave edge
    poly(c, [(560, 600 - up), (1040, 600 - up), (1060, 650 - up), (540, 650 - up)]); c.fill()  # coffin
    figure(c, 470, 720, 440, legs=((0.3, 0.6), (-0.2, 0.3)), arms=((1.4, 0.3), (1.2, 0.4)), lean=1.2, hat='cap', coat=0.2, color=(0.015, 0.015, 0.02, 1))
    figure(c, 1130, 720, 440, legs=((0.3, 0.6), (-0.2, 0.3)), arms=((1.4, 0.3), (1.2, 0.4)), lean=1.2, hat='wide', coat=0.2, facing=-1, color=(0.015, 0.015, 0.02, 1))
    c.rectangle(250, 640, 40, 60); c.fill()
    fr.layer(Img(to_np(s)), z=1.6, wx=0, wy=330, ay=800, k=0.7)
    lx, ly = fr.project(-375, 330 - 130, 1.6)
    fr.layer(gas_glow(), screen=True, wx=lx - W / 2, wy=ly - H / 2, k=0.6 * cam.zoom, mode=1, opacity=0.9)
    fr.layer(s_alca.fog1(), z=1.3, wx=-t * 8, wy=200, k=2.5, mode=1, opacity=0.3)
    fr.bloom = 0.5; fr.bthr = 150
