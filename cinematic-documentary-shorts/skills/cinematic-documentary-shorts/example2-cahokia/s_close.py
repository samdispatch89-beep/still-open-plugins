"""Full-resolution close-ups on the great mound: the first terrace (1811 garden, 1735 village, 1100 houses)
and the summit (1811 wheat, 1100 temple with fires). Ground here = the terrace or summit surface."""
from s_sets import *
from s_land import _band, _rng

@functools.lru_cache(maxsize=4)
def body_spr(era):
    def d(c):
        c.move_to(0, 900); c.curve_to(500, 880, 900, 600, 1400, 330); c.curve_to(1500, 280, 1600, 260, 1800, 255); c.line_to(4400, 240); c.line_to(4400, 900); c.close_path(); c.fill()
        rng = _rng(3)
        for i in range(500):   # tufts along the slope and top edge
            t = rng.uniform(0, 1); x = 600 + t * 3800
            y = 255 if x > 1800 else (330 + (1400 - x) / 800 * 540 if x < 1400 else 280)
            if x < 1400: y = float(np.interp(x, [0, 500, 900, 1400], [900, 880, 600, 330]))
            c.arc(x, y + 2, rng.uniform(3, 9), math.pi, 2 * math.pi); c.fill()
        if era == '1735' or era == 'empty':
            for i in range(6): tree(c, rng.uniform(1700, 4200), 258, rng.uniform(90, 140), 300 + i)
    return sprite(d, 4400, 900, 31, tex=0.3, shade=120)

def _row_img(z, seed, kind):
    w = 3200; h = int(px(0.9, z)) + 10; s, c = surface(w, h + 4); rng = _rng(seed); c.set_source_rgba(1, 1, 1, 1)
    step = px(0.55, z); x = rng.uniform(0, step)
    while x < w:
        if kind == 'cabbage':
            r = px(0.28, z) * rng.uniform(0.8, 1.2); c.arc(x, h + 2, r, math.pi, 2 * math.pi); c.fill()
            for k in range(5):
                a = math.pi + k * math.pi / 4; c.arc(x + math.cos(a) * r, h + 2 + math.sin(a) * r, r * 0.45, 0, 2 * math.pi); c.fill()
        else:
            corn(c, x, h + 2, px(0.9, z) * rng.uniform(0.8, 1.0), int(rng.integers(0, 999)))
        x += step * rng.uniform(0.85, 1.15)
    c.rectangle(0, h, w, 4); c.fill()
    return Img(to_np(s)), h

@functools.lru_cache(maxsize=12)
def row_img(z, seed, kind): return _row_img(z, seed, kind)

def fence(c, x0, x1, y, h):
    x = x0
    while x < x1:
        c.rectangle(x, y - h, h * 0.08, h); c.fill(); x += h * 1.6
    c.rectangle(x0, y - h * 0.8, x1 - x0, h * 0.06); c.fill(); c.rectangle(x0, y - h * 0.45, x1 - x0, h * 0.06); c.fill()

@functools.lru_cache(maxsize=4)
def terrace_items(era):
    z = 2.2
    def d(c):
        by = base_y(z)
        if era == '1735':
            for i, x in enumerate((-820, -560, 380, 640)):
                cabin(c, x, by + 1, px(6.5, z), px(5.5, z), chimney=i % 2 == 0)
            chapel(c, -100, by + 1, px(6.5, z), px(11, z))
            for i in range(14): c.rectangle(-300 + i * 22, by - px(1.2, z), 3, px(1.2, z)); c.fill()   # a little palisade fence
        elif era == '1100':
            for i, x in enumerate((-900, -520, -120, 300, 700)): house(c, x, by + 1, px(8, z), px(6, z), 40 + i)
        elif era == '1811':
            fence(c, -1300, 900, by + 1, px(1.3, z))
            cabin(c, 1150, by + 1, px(5, z), px(4.5, z), chimney=True)
    return _band(z, d, int(px(13, z)), 41, tex=0.25)

def terrace_close(fr, gt, cam, era='1811', tod='gold', people=True, ghost=None):
    """Standing on the first terrace. ghost=(era2, k) cross-dissolves the terrace contents."""
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.38; fr.bthr = 175
    sky(fr, tod, gt); ground(fr, tod)
    B = bands('empty', 1.0)
    put(fr, B['bluffs'][1], 30, tod, 0.8); put(fr, B['far'][1], 14, tod, 0.62)
    if T['mist'] > 0: scroll(fr, mist_img(2), 9, 1.6, gt * 6, base_y(9) - H / 2 - 30, gain=T['fogc'], opacity=T['mist'] * 0.6)
    for e, op in ((era, 1.0 if not ghost else 1 - ghost[1]), (ghost[0], ghost[1]) if ghost else (None, 0)):
        if e is None or op <= 0: continue
        put_sprite(fr, body_spr(e), tod, 3.2, 900, base_y(3.2) + 4, k=1.0, fog=0.1, rim_k=0.7, opacity=op)
        put(fr, terrace_items(e), 2.2, tod, 0.08, opacity=op)
        if e == '1811':
            for i, z in enumerate((2.0, 1.6, 1.3, 1.08, 0.9)):
                im, h = row_img(z, 60 + i, 'cabbage'); fr.layer(im, z=z, wx=-200, wy=base_y(z) - H / 2 - h, ax=im.w / 2, ay=0, gain=tuple(T['land'][j] * 0.9 for j in range(3)), opacity=op)
                if people and i == 3:
                    actors(fr, tod, 1.0, [(-300, 0, 'hoe', None, 1, 1.75, 0, gt * 2.2, 1), (180, 0, 'hoe', None, -1, 1.75, 0, gt * 2.0 + 1.6, 1)], gain=0.75)
        if e == '1735':
            rng = _rng(2)
            for i, x in enumerate((-820, 380)): smoke(fr, gt, 2.2, x + px(1.4, 2.2), base_y(2.2) - px(5.3, 2.2) - H / 2, k=0.5, opacity=0.5 * op, color=(0.55, 0.47, 0.48), phase=i * 0.3)
            if people:
                actors(fr, tod, 1.7, [(-650 + ((gt * 25 + i * 300) % 1400), 0, ['woman', 'man', 'child', 'bundle'][i], gt * 6 + i, 1, 1.7 if i != 2 else 1.2, 0, 0, 1) for i in range(4)], gain=0.7)
        if e == '1100' and people:
            actors(fr, tod, 1.7, [(-700 + ((gt * 30 + i * 260) % 1500), 0, ['woman', 'man', 'carrier', 'child', 'bundle'][i], gt * 6 + i, 1, 1.7 if i != 3 else 1.2, 0, 0, 1) for i in range(5)], gain=0.7)
    meadow(fr, gt, tod, zs=(0.7, 0.5), hm=0.4, gain=(0.62, 0.55, 0.48))

def actors(fr, tod, z, items, gain=0.8):
    if not items: return
    xs = [i[0] for i in items]; hmax = max(px(i[5], z) for i in items)
    x0, x1 = min(xs) - hmax, max(xs) + hmax; y0, y1 = -hmax * 1.6, 10
    s, c = surface(int(x1 - x0) + 2, int(y1 - y0) + 2); c.set_source_rgba(1, 1, 1, 1)
    for (wx, yo, kind, ph, f, hm, lean, t, load) in items:
        person(c, wx - x0, yo - y0, px(hm, z), kind, phase=ph, facing=f, lean=lean, t=t, load=load)
    TT = TOD[tod]
    fr.layer(Img(to_np(s)), z=z, wx=(x0 + x1) / 2, wy=base_y(z) - H / 2 + (y0 + y1) / 2, gain=tuple(TT['land'][i] * gain for i in range(3)))

@functools.lru_cache(maxsize=4)
def wheat_band(z, seed):
    hgt = int(px(1.1, z)) + 14
    g = grass_img(3000, hgt, seed, n=int(3000 * 2.2), tip=(1.0, 0.8, 0.42), base=(0.06, 0.04, 0.02), heads=0.0, hmin=0.75, hmax=1.0, depth=int(px(1.6, z) + 60))
    # wheat ears: thicken the top of each blade with a bright head
    return Sway(g, amp=px(0.12, z), k=0.006 * z, speed=1.1), base_y(z) - hgt + 4

@C
def temple_spr():
    def d(c):
        temple(c, 450, 520, 700, 340, 4)
        for s_ in (-1, 1):
            for k in range(7): c.rectangle(450 + s_ * (420 + k * 36) - 4, 520 - 70, 8, 70); c.fill()
    return sprite(d, 900, 560, 33, tex=0.3)

def summit_close(fr, gt, cam, era='1811', tod='gold', fires=0.0, people=True):
    fr.cam = cam; T = TOD[tod]; fr.bloom = 0.4; fr.bthr = 170
    sky(fr, tod, gt); ground(fr, tod)
    B = bands('empty' if era == '1811' else '1100', 1.0)
    put(fr, B['bluffs'][1], 30, tod, 0.8); put(fr, B['far'][1], 14, tod, 0.6); put(fr, B['mid'][1], 7, tod, 0.42)
    if era == '1811':
        for i, z in enumerate((2.4, 1.6, 1.1, 0.75)):
            sw, gy = wheat_band(z, 70 + i)
            fr.layer(sw.at(gt + i), z=z, wx=0, wy=gy - H / 2, ax=sw.img.shape[1] / 2, ay=0, gain=(0.95, 0.88, 0.78), fog=0.25 * (1 - math.exp(-z / 3)), fogc=T['fogc'])
    else:
        put_sprite(fr, temple_spr(), tod, 2.6, 0, base_y(2.6) + 6, k=1.0, fog=0.08, rim_k=0.8)
        if fires > 0:
            fire_glows(fr, gt, 2.4, fires, [(-420, base_y(2.4) - 30), (420, base_y(2.4) - 30)], 0.9)
            for x in (-420, 420): smoke(fr, gt, 2.4, x, base_y(2.4) - 40 - H / 2, k=1.1, opacity=0.45 * fires, color=(0.45, 0.38, 0.42))
        if people:
            actors(fr, tod, 1.8, [(-760 + i * 110 + 6 * math.sin(gt + i), 0, ['man', 'woman', 'man', 'child', 'woman', 'man'][i % 6], None, 1, 1.7 if i % 6 != 3 else 1.2, 0.05, 0, 1) for i in range(5)]
                   + [(420 + i * 110, 0, ['woman', 'man', 'woman', 'man'][i], None, -1, 1.7, 0.05, 0, 1) for i in range(4)], gain=0.6)
        meadow(fr, gt, tod, zs=(1.2, 0.85), hm=0.35, gain=(0.5, 0.42, 0.4))
