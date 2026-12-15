"""Cahokia: shot list driven by the narration timeline."""
import json, math
from s_sets import *
from s_lab import *
from s_maps import *
from s_close import terrace_close, summit_close
import s_case as SC
from s_land import _rng, _glow

T = json.load(open('/home/claude/cahokia/timeline.json'))
LN = T['lines']
def L(i): return LN[i]['start']
def E(i): return LN[i]['end']
CHT = {c['name']: c['t'] for c in T['chapters']}
END = T['end_start']; TOTAL = T['total']

# ------------------------------------------------------------ overlays and helpers
def overlay(fr, fn):
    s, c = surface(W, H); fn(c); fr.screen_layer(to_np(s))

def fio(lt, d, fi=0.6, fo=0.6): return clamp(lt / fi) * clamp((d - lt) / fo)

def loc_text(fr, lt, lines, start=0.4, dur=None, x=150, y=900):
    def fn(c):
        n = (lt - start) * 28
        if n <= 0: return
        a = 1.0 if dur is None else clamp((start + dur - lt) / 0.6)
        yy = y
        for i, l in enumerate(lines):
            text(c, l, x, yy, 'Special Elite', 34 if i == 0 else 28, (0.94, 0.9, 0.82, 0.92 * a), upto=n, spacing=0.08)
            n -= len(l); yy += 46
        c.set_source_rgba(0.94, 0.9, 0.82, 0.6 * a); c.rectangle(x, y - 52, min(260, (lt - start) * 400), 2); c.fill()
    overlay(fr, fn)

def center_text(fr, big, small=None, a=1.0, y=520, size=96, family='Cinzel', col=(0.96, 0.93, 0.86), small_size=38, spacing=0.12, band=False, small_family='Cormorant Garamond'):
    def fn(c):
        if a <= 0: return
        if band:
            g = cairo.LinearGradient(0, y - size * 1.5, 0, y + size * 1.2)
            g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.5, 0, 0, 0, 0.55 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
            c.set_source(g); c.rectangle(0, y - size * 1.5, W, size * 2.7); c.fill()
        text(c, big, W / 2, y, family, size, col + (a,), align=0.5, spacing=spacing)
        if small: text(c, small, W / 2, y + size * 0.9, small_family, small_size, col + (0.88 * a,), align=0.5, italic=small_family == 'Cormorant Garamond', spacing=0.05)
    overlay(fr, fn)

def quote_overlay(fr, lt, lines, t0, t1, who=None, y=820, size=50, a=1.0):
    """Words of a written quote appear in step with the voice (t0..t1 local)."""
    words = [w for l in lines for w in l.split()]
    n = int(clamp((lt - t0) / max(0.1, t1 - t0)) * len(words) + 0.999) if lt > t0 else 0
    def fn(c):
        if a <= 0: return
        g = cairo.LinearGradient(0, y - 170, 0, H)
        g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.45, 0, 0, 0, 0.5 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0.62 * a)
        c.set_source(g); c.rectangle(0, y - 170, W, H); c.fill()
        k = 0
        for i, l in enumerate(lines):
            ws = l.split(); shown = ' '.join(ws[:max(0, min(len(ws), n - k))]); k += len(ws)
            if shown: text(c, shown, W / 2 - text_width(c, l, 'Cormorant Garamond', size, italic=True) / 2, y - (len(lines) - 1 - i) * size * 1.18,
                           'Cormorant Garamond', size, (0.97, 0.93, 0.84, a), italic=True)
        if who and n >= len(words):
            text(c, who, W / 2, y + size * 1.05, 'Special Elite', 26, (0.9, 0.82, 0.66, a * clamp((lt - t1) / 0.5)), align=0.5, spacing=0.1)
    overlay(fr, fn)

def tag(fr, lt, s_, start=0.3, x=150, y=170, col=(0.95, 0.82, 0.55)):
    def fn(c):
        n = (lt - start) * 24
        if n <= 0: return
        c.set_source_rgba(*col, 0.85); c.set_line_width(2); w = text_width(c, s_, 'Special Elite', 30) + 40
        c.rectangle(x - 20, y - 40, min(w, (lt - start) * 900), 58); c.stroke()
        text(c, s_, x, y, 'Special Elite', 30, (*col, 0.95), upto=n, spacing=0.12)
    overlay(fr, fn)

def caption(fr, lt, lines, start=0.3, x=150, y=860, size=36, who=None, a=1.0):
    total = sum(len(l) for l in lines)
    def fn(c):
        g = cairo.LinearGradient(0, y - 220, 0, H); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.5, 0, 0, 0, 0.55 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0.65 * a)
        c.set_source(g); c.rectangle(0, y - 220, W, H); c.fill()
        n = (lt - start) * 40
        yy = y - (len(lines) - 1) * size * 1.35
        for l in lines:
            text(c, l, x, yy, 'Special Elite', size, (0.95, 0.92, 0.84, 0.95 * a), upto=n); n -= len(l); yy += size * 1.35
        if who and n > 0: text(c, who, x, yy + 6, 'Special Elite', 26, (0.9, 0.8, 0.62, 0.9 * a * clamp(n / 10)), spacing=0.08)
    overlay(fr, fn)

def ink_label(fr, pts_fn):
    overlay(fr, pts_fn)

def camk(c0, c1, u):
    keys = set(c0) | set(c1)
    return Cam(**{k: lerp(c0.get(k, c1.get(k)), c1.get(k, c0.get(k)), u) for k in keys})

def u_of(lt, d): return eio(clamp(lt / d))

def actor(fr, tod, z, wx, kind, phase=None, facing=1, hm=1.75, t=0.0, lean=0.0, yoff=0.0, gain=0.8, fog=0.05, load=1.0, rim=0.0):
    h = px(hm, z); S = int(h * 1.7) + 24
    s, c = surface(S, S); c.set_source_rgba(1, 1, 1, 1)
    person(c, S / 2, S - 6, h, kind, phase=phase, facing=facing, t=t, lean=lean, load=load)
    TT = TOD[tod]; im = Img(to_np(s))
    fr.layer(im, z=z, wx=wx, wy=base_y(z) + yoff - H / 2 - S / 2 + 6, gain=tuple(TT['land'][i] * gain for i in range(3)), fog=clamp(fog * TT['fogk']), fogc=TT['fogc'])

def actors(fr, tod, z, items, gain=0.8, fog=0.05):
    """items: list of (wx, yoff, kind, phase, facing, hm, lean, t, load) drawn on one surface."""
    if not items: return
    xs = [i[0] for i in items]; ys = [i[1] for i in items]; hmax = max(px(i[5], z) for i in items)
    x0, x1 = min(xs) - hmax, max(xs) + hmax; y0, y1 = min(ys) - hmax * 1.6, max(ys) + 10
    w, h = int(x1 - x0) + 2, int(y1 - y0) + 2
    s, c = surface(w, h); c.set_source_rgba(1, 1, 1, 1)
    for (wx, yo, kind, ph, f, hm, lean, t, load) in items:
        person(c, wx - x0, yo - y0, px(hm, z), kind, phase=ph, facing=f, lean=lean, t=t, load=load)
    TT = TOD[tod]
    fr.layer(Img(to_np(s)), z=z, wx=(x0 + x1) / 2, wy=base_y(z) - H / 2 + (y0 + y1) / 2, gain=tuple(TT['land'][i] * gain for i in range(3)), fog=clamp(fog * TT['fogk']), fogc=TT['fogc'])

def desk_doc(fr, lt, d, gt, doc, prog, zoom=1.0, x=0, y=0, rot=0.02, k=0.75, drift=40, look='paper', zoom1=None, x1=None, y1=None):
    u = lt / d
    zz = lerp(zoom, zoom1, eio(u)) if zoom1 else zoom * (1 + 0.05 * u)
    xx = lerp(x, x1, eio(u)) if x1 is not None else x + drift * (u - 0.5)
    yy = lerp(y, y1, eio(u)) if y1 is not None else y
    SC.desk(fr, Cam(x=xx, y=yy, zoom=zz, roll=0.008 * math.sin(gt * 0.1)), look=look)
    SC.place(fr, doc, prog, 0, 0, rot, k=k)

def fade_edges(fr, lt, d, fi=0.0, fo=0.0):
    a = 1.0
    if fi > 0: a *= clamp(lt / fi)
    if fo > 0: a *= clamp((d - lt) / fo)
    fr.fade = a

# ------------------------------------------------------------ cork board
@C
def photo_doc(kind='city'):
    fr = Frame()
    if kind == 'city':
        land(fr, 3.0, Cam(zoom=0.8, ty=170), '1100', 'dawn'); birds(fr, 3.0)
    else:
        land(fr, 3.0, Cam(zoom=0.8, ty=150), 'empty', 'mist')
    finish(fr, 1)
    im = cv2.resize(fr.buf[54:1026], (700, 355), interpolation=cv2.INTER_AREA)
    im = np.ascontiguousarray(im)
    def fn(c, p):
        c.set_source_rgba(0.95, 0.94, 0.9, 1); c.rectangle(0, 0, 760, 500); c.fill()
        buf = np.ascontiguousarray(im); buf[..., 3] = 255
        sfc = cairo.ImageSurface.create_for_data(memoryview(buf.reshape(-1)), cairo.FORMAT_ARGB32, 700, 355, 700 * 4)
        c.set_source_surface(sfc, 30, 30); c.paint()
        text(c, "CAHOKIA, c. 1100  (reconstruction)" if kind == 'city' else "THE SAME GROUND, LATER", 380, 455, 'Homemade Apple', 24, (0.15, 0.12, 0.1, 0.85), align=0.5)
    return Doc(760, 500, fn, seed=90 if kind == 'city' else 91, base=(0.95, 0.94, 0.9), torn=1, stain=0.05, edge=0.1)

def board(fr, gt, cam, items, strings=(), look='paper'):
    """items: (doc, prog, x, y, rot, k). strings: ((x0,y0),(x1,y1),t) in world coords."""
    SC.desk(fr, cam, look=look, cork=True, lamp=(900, 380), lamp_r=1500)
    for (doc, prog, x, y, rot, k) in items:
        SC.place(fr, doc, prog, x, y, rot, k=k)
        SC.pin(fr, x, y - doc.h * k * 0.42)
    if strings: SC.strings(fr, strings)

SUS_POS = [(-560, 120), (0, 160), (560, 110)]
def suspects_items(stamps=(0, 0, 0), k=0.5):
    return [(SC.suspect(i), stamps[i], SUS_POS[i][0], SUS_POS[i][1], (-0.04, 0.02, -0.02)[i], k) for i in range(3)]

# ------------------------------------------------------------ special compositions
@C
def mound72_spr():
    def d(c):
        rng0 = _rng(71); xs = np.linspace(40, 1160, 90)
        nz = cv2.resize(fbm(90, 1, 3, 9, 4), (90, 1))[0]
        ys = [300 - 150 * max(0, 1 - ((x - 560) / 540) ** 2) ** 0.55 * (0.9 + 0.2 * n) for x, n in zip(xs, nz)]
        poly(c, [(30, 301)] + list(zip(xs, ys)) + [(1170, 301)]); c.fill()
        rng = _rng(72)
        for i in range(260):
            x = rng.uniform(80, 1120); y = float(np.interp(x, xs, ys))
            c.set_line_width(2); c.move_to(x, y + 4); c.line_to(x + rng.uniform(-4, 4), y - rng.uniform(4, 14)); c.stroke()
    return sprite(d, 1200, 310, 72, tex=0.3, shade=0)

def mound72_scene(fr, lt, d, gt, tod='dusk', dig=False, cam=None):
    cam = cam or Cam(zoom=0.9, ty=140, y=60)
    land(fr, gt, cam, 'empty' if dig else '1100', tod, people=False, smoke_on=not dig, grass=(1.4, 0.9) if not dig else False)
    put_sprite(fr, mound72_spr(), tod, 1.9, -150, base_y(1.9) + 4, k=0.95, fog=0.12, rim_k=0.15, gain_mul=1.3)
    meadow(fr, gt, tod, zs=(1.4,), hm=0.9, gain=(0.55, 0.47, 0.42))
    if dig:
        def fn(c):
            for i in range(-6, 7):   # survey stakes along the ridge, one string line
                xw = -150 + i * 80; hh = 120 * max(0, 1 - ((i * 80) / 530) ** 2) ** 0.75
                p0 = fr.project(xw, base_y(1.9) - hh - 26 - H / 2, 1.9); p1 = fr.project(xw, base_y(1.9) - hh + 2 - H / 2, 1.9)
                c.set_source_rgba(0.95, 0.92, 0.85, 0.8); c.set_line_width(3); c.move_to(*p0); c.line_to(*p1); c.stroke()
            q0 = fr.project(-630, base_y(1.9) - 60 - H / 2, 1.9); q1 = fr.project(330, base_y(1.9) - 60 - H / 2, 1.9)
            c.set_source_rgba(0.95, 0.92, 0.85, 0.5); c.set_line_width(1.2); c.move_to(*q0); c.line_to(*q1); c.stroke()
        overlay(fr, fn)
        items = [(-420, -95, 'sci', None, 1, 1.75, 1.4, 0, 1), (-90, -110, 'sci', None, -1, 1.75, 1.2, 0, 1), (260, -60, 'sci', gt * 3, 1, 1.75, 0.0, 0, 1)]
        actors(fr, tod, 1.9, items, gain=0.7)

def ramp_scene(fr, lt, d, gt, tod='dawn', cam=None):
    """Side view of a mound under construction; carriers climb with baskets of earth."""
    cam = cam or Cam(zoom=1.0, ty=60, y=40)
    land(fr, gt, cam, '1100', tod, people=False, grass=False)
    z = 1.4; by = base_y(z)
    @C
    def slope():
        def dd(c):
            poly(c, [(0, 600), (1300, 140), (2400, 120), (2400, 600)]); c.fill()
        return sprite(dd, 2400, 600, 14, tex=0.3, shade=40)
    put_sprite(fr, slope(), tod, z, 500, by + 4, k=1.0, fog=0.05, rim_k=0.9)
    items = []
    for i in range(9):
        u = (gt * 0.045 + i / 9) % 1.0
        x = -700 + u * 1300; y = -(x + 700) / 1300 * 460 + 6
        items.append((x, y, 'carrier' if i % 3 else 'carrier_w', gt * 6 + i * 0.8, 1, 1.7, 0.7, 0, 1.0))
    for i in range(4):
        u = (gt * 0.05 + i / 4 + 0.13) % 1.0
        x = 600 - u * 1300; y = -(x + 700) / 1300 * 460 + 6
        if x < -700: continue
        items.append((x, y, 'man' if i % 2 else 'woman', gt * 6 + i, -1, 1.7, -0.2, 0, 0))
    items.append((660 + 30 * math.sin(gt), -470, 'carrier', None, 1, 1.7, 1.2, 0, 0.2))
    actors(fr, tod, z, items, gain=0.75)
    meadow(fr, gt, tod, zs=(0.75,), hm=0.8, gain=(0.5, 0.42, 0.38))

# ------------------------------------------------------------ chapter cards
def chapter_card(scene, kick, title):
    def fn(fr, lt, d, gt):
        scene(fr, lt, d, gt)
        a = fio(lt - 0.25, d - 0.5, 0.8, 0.8)
        def ov(c):
            g = cairo.LinearGradient(0, 300, 0, 760); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.5, 0, 0, 0, 0.5 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
            c.set_source(g); c.rectangle(0, 300, W, 460); c.fill()
            text(c, kick, W / 2, 440, 'Special Elite', 34, (0.96, 0.84, 0.6, a), align=0.5, spacing=0.45)
            text(c, title.upper(), W / 2, 560, 'Cinzel', 96, (0.97, 0.94, 0.88, a), align=0.5, spacing=0.08)
            c.set_source_rgba(0.96, 0.84, 0.6, 0.7 * a); c.rectangle(W / 2 - 170 * a, 600, 340 * a, 2); c.fill()
        overlay(fr, ov)
    return fn

# ------------------------------------------------------------ shot list
SH = []
def add(t0, t1, fn, name=''): SH.append((t0, t1, fn, name))

def landshot(era, tod, c0, c1, post=None, **kw):
    def fn(fr, lt, d, gt):
        u = u_of(lt, d); args = {k: (v(lt, d, gt) if callable(v) else v) for k, v in kw.items()}
        land(fr, gt, camk(c0, c1, u), era, tod, **args)
        if post: post(fr, lt, d, gt)
    return fn

def scene(fnc, c0, c1, post=None, **kw):
    def fn(fr, lt, d, gt):
        u = u_of(lt, d); args = {k: (v(lt, d, gt) if callable(v) else v) for k, v in kw.items()}
        fnc(fr, gt, camk(c0, c1, u), **args)
        if post: post(fr, lt, d, gt)
    return fn

# ======================= COLD OPEN =======================
Q1L = ["“What a stupendous pile of earth! To heap up such a mass", "must have required years, and the labors of thousands.”"]
def sh_open(fr, lt, d, gt):
    u = u_of(lt, d)
    land(fr, gt, camk(dict(y=250, ty=0, zoom=1.06, dof=0.6, focus=4.5), dict(y=120, ty=120, zoom=0.9, dof=0.35, focus=4.5), u), '1811', 'gold')
    birds(fr, gt, 7, 3, x0=-1300, y0=-330, speed=34)
    t0 = L('o1') - 0; quote_overlay(fr, lt, Q1L, t0 + 0.1, t0 + LN['o1']['dur'] - 0.3, who='H. M. BRACKENRIDGE, 1811', a=clamp((d - lt) / 0.5))
    fade_edges(fr, lt, d, fi=2.8)
add(0, L('o2') - 0.3, sh_open, 'open crane')
add(L('o2') - 0.3, L('o3') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.title_page(), 1.0, zoom=0.95, zoom1=1.18, y=-60, y1=-150, k=0.78, rot=-0.02), 'title page')

def sh_walk(fr, lt, d, gt):
    u = lt / d; cam = Cam(x=lerp(-500, -60, u) * 0.72, y=95, ty=80, zoom=1.0, dof=0.5, focus=0.72)
    land(fr, gt, cam, '1811', 'gold', grass=False)
    meadow(fr, gt, 'gold', zs=(2.0, 1.45), hm=1.2)
    wx = lerp(-560, -60, u)
    actor(fr, 'gold', 0.72, wx, 'brack', phase=gt * 6.2, facing=1, hm=1.8, gain=0.7)
    meadow(fr, gt, 'gold', zs=(0.6, 0.42), hm=0.9, seed0=150)
    loc_text(fr, lt, ["THE AMERICAN BOTTOM, ILLINOIS", "1811  ·  across the river from St. Louis"], start=0.8)
add(L('o3') - 0.2, L('o4') - 0.2, sh_walk, 'brack walks')

def sh_ninety(fr, lt, d, gt):
    land(fr, gt, camk(dict(zoom=0.9, ty=120, y=110, x=-60), dict(zoom=0.95, ty=125, y=110, x=-20), u_of(lt, d)), '1811', 'gold')
    k = clamp((lt - 0.3) / 1.2)
    def fn(c):
        xr = -MW / 2 + MW * 0.2
        top = fr.project(xr, base_y(MZ) - MH - H / 2, MZ); bot = fr.project(xr, base_y(MZ) - H / 2, MZ)
        y = lerp(bot[1], top[1], eio(k))
        c.set_source_rgba(1, 0.92, 0.75, 0.9); c.set_line_width(3); c.set_dash([12, 8]); c.move_to(bot[0] - 60, bot[1]); c.line_to(bot[0] - 60, y); c.stroke(); c.set_dash([])
        for yy in (bot[1], y): c.move_to(bot[0] - 75, yy); c.line_to(bot[0] - 45, yy); c.stroke()
        if k > 0.7: text(c, "about 90 feet", bot[0] - 20, (bot[1] + top[1]) / 2, 'Special Elite', 38, (1, 0.93, 0.78, clamp((k - 0.7) * 4)))
        if k > 0.9: text(c, "(his estimate)", bot[0] - 20, (bot[1] + top[1]) / 2 + 44, 'Special Elite', 26, (1, 0.93, 0.78, 0.8))
    overlay(fr, fn)
add(L('o4') - 0.2, L('o5') - 0.15, sh_ninety, 'ninety feet')

MID_MOUNDS = [(-1900, 7), (-1450, 7), (-1180, 7), (1150, 7), (1500, 7), (1950, 7), (2350, 7), (-2400, 7)]
def sh_forty(fr, lt, d, gt):
    cam = camk(dict(zoom=0.58, ty=230, y=-120, x=0), dict(zoom=0.55, ty=235, y=-140, x=40), u_of(lt, d))
    land(fr, gt, cam, '1811', 'gold', grass=(1.6, 1.0))
    def fn(c):
        pts = [(x, 7) for x, _ in MID_MOUNDS] + [(x, 14) for x in np.linspace(-2600, 2600, 13)]
        rng = _rng(4)
        for i, (x, z) in enumerate(pts):
            kk = clamp((lt - 0.1 - i * 0.05) / 0.3)
            if kk <= 0: continue
            p = fr.project(x, base_y(z) - H / 2 - 6, z)
            c.set_source_rgba(1, 0.9, 0.65, 0.8 * kk); c.set_line_width(2); c.new_path(); c.arc(p[0], p[1], 14 * eout(kk), 0, 2 * math.pi); c.stroke()
        kk = clamp((lt - 0.4) / 0.4)
        text(c, "+ 40 MORE", W / 2, 260, 'Special Elite', 46, (1, 0.93, 0.78, kk), align=0.5, spacing=0.2)
    overlay(fr, fn)
add(L('o5') - 0.15, L('o6') - 0.2, sh_forty, 'forty mounds')

def sh_garden(fr, lt, d, gt):
    terrace_close(fr, gt, camk(dict(zoom=1.15, x=-80, y=40, ty=0), dict(zoom=1.22, x=60, y=40, ty=0), u_of(lt, d)), '1811', 'gold')
add(L('o6') - 0.2, L('o7') - 0.25, sh_garden, 'monks garden')

def sh_wheat(fr, lt, d, gt):
    summit_close(fr, gt, camk(dict(zoom=1.0, y=150, ty=40, x=-40), dict(zoom=1.05, y=40, ty=60, x=40), u_of(lt, d)), '1811', 'gold')
add(L('o7') - 0.25, L('o8') - 0.3, sh_wheat, 'wheat summit')

add(L('o8') - 0.3, L('o9a') - 0.3, scene(ground_macro, dict(zoom=0.95, x=-120, y=40), dict(zoom=1.12, x=140, y=-20), light=-0.75,
                                         shadow_x=lambda lt, d, gt: lerp(-500, 400, lt / d)), 'sherds flint')

Q2L = ["“I concluded, that a very populous town", "had once existed here.”"]
def sh_concluded(fr, lt, d, gt):
    k = clamp((lt - 1.0) / (d - 1.6))
    land(fr, gt, camk(dict(zoom=0.78, ty=150, y=60, x=-30), dict(zoom=0.84, ty=150, y=60, x=30), u_of(lt, d)), '1811', 'gold', ghost=('1100', eio(k) * 0.85))
    t0 = L('o9a') - (L('o9a') - 0.3); quote_overlay(fr, lt, Q2L, 0.3, E('o9c') - L('o9a') + 0.3 - 0.2)
add(L('o9a') - 0.3, L('o10') - 0.3, sh_concluded, 'concluded ghost')

add(L('o10') - 0.3, L('o11') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.newspaper_1811(), clamp((lt - 1.0) / 1.2), zoom=0.95, zoom1=1.1, k=0.82, rot=0.03), 'newspaper')
def sh_letter(fr, lt, d, gt):
    t12 = L('o12') - (L('o11') - 0.2)
    p = clamp(lt / (t12 + 0.6)) * 0.98 + (0.02 if lt > t12 + 0.6 else 0)
    u = clamp((lt - t12 + 0.3) / 1.2)
    desk_doc(fr, lt, d, gt, SC.letter_1813(), lerp(0.0, 1.0, clamp(lt / (t12 + 1.3))), zoom=lerp(0.78, 1.65, eio(u)), x=lerp(0, -20, eio(u)), y=lerp(-30, 250, eio(u)), k=0.72, rot=-0.02, drift=0)
add(L('o11') - 0.2, L('o13') - 0.3, sh_letter, 'jefferson letter')

def sh_reveal(fr, lt, d, gt):
    u = u_of(lt, d)
    land(fr, gt, camk(dict(zoom=1.15, ty=160, y=40, x=0), dict(zoom=0.72, ty=200, y=0, x=0), u), '1100', 'dawn', build=lerp(0.4, 1.0, eio(clamp(lt / d * 1.3))))
    birds(fr, gt, 9, 2, x0=-900, y0=-300)
    fg_walkers(fr, gt, 'dawn', n=3)
add(L('o13') - 0.3, L('o14') - 0.2, sh_reveal, 'city reveal')
add(L('o14') - 0.2, L('o15') - 0.25, lambda fr, lt, d, gt: ramp_scene(fr, lt, d, gt, 'dawn', camk(dict(zoom=1.05, x=-80, ty=60, y=40), dict(zoom=1.12, x=60, ty=60, y=40), u_of(lt, d))), 'by hand')
def sh_left(fr, lt, d, gt):
    k = clamp((lt - 0.2) / 1.6)
    land(fr, gt, camk(dict(zoom=0.74, ty=200, y=0), dict(zoom=0.8, ty=200, y=0), u_of(lt, d)), '1100', 'mist', ghost=('empty', eio(k)), people=lt < 0.8, smoke_on=k < 0.6)
add(L('o15') - 0.25, L('o17') - 0.3, sh_left, 'left it / why')

BOARD_C = dict(zoom=0.9, x=0, y=60)
def sh_board_open(fr, lt, d, gt):
    tt = lambda i: L(i) - (L('o17') - 0.3)
    pr = [clamp((lt - 0.4 - i * 0.35) / 0.5) for i in range(3)]
    foc = [tt('o18'), tt('o19'), tt('o20')]
    # camera: wide, then pushes toward each card as it is named, then pulls back
    cx, cy, cz = 0, 60, 0.9
    for i in range(3):
        a = clamp((lt - foc[i] + 0.2) / 0.5) * clamp((foc[i] + 1.2 - lt) / 0.4) if i < 2 else clamp((lt - foc[i] + 0.2) / 0.5) * clamp((tt('o21') - lt) / 0.6)
        cx = lerp(cx, SUS_POS[i][0], a * 0.85); cy = lerp(cy, SUS_POS[i][1], a * 0.7); cz = lerp(cz, 1.5, a)
    if lt > tt('o21'): cz = lerp(cz, 0.82, clamp((lt - tt('o21')) / 1.5)); cx = lerp(cx, 0, clamp((lt - tt('o21')) / 1.5))
    items = [(photo_doc('city'), 1.0, 0, -330, 0.015, 0.62)] + suspects_items(k=0.5)
    strings = [((0, -160), (SUS_POS[i][0], SUS_POS[i][1] - 120), pr[i]) for i in range(3)]
    board(fr, gt, Cam(x=cx, y=cy, zoom=cz), items, strings)
    if lt > tt('o21'):
        fr.look = LOOKS['paper']
        fl = 0.85 + 0.15 * math.sin(gt * 40) * (1 if (int(gt * 7) % 5 == 0) else 0)
        fr.fade = fl
add(L('o17') - 0.3, CHT['Title'], sh_board_open, 'suspects board')

def sh_title(fr, lt, d, gt):
    land(fr, gt, camk(dict(zoom=0.78, ty=210, y=0, x=-40), dict(zoom=0.84, ty=215, y=0, x=40), u_of(lt, d)), 'empty', 'dusk')
    a = fio(lt - 0.6, d - 1.2, 1.2, 1.0)
    center_text(fr, "CAHOKIA", "the city that emptied", a=a, y=470, size=150, small_size=50, spacing=0.22, band=True)
    fr.fade = clamp(lt / 1.0)
add(CHT['Title'], CHT['A City Without a Name'], sh_title, 'TITLE')

# ======================= PART ONE =======================
add(CHT['A City Without a Name'], L('a1') - 0.3, chapter_card(landshot('1100', 'dawn', dict(zoom=0.85, ty=200), dict(zoom=0.9, ty=205)), "PART ONE", "A City Without a Name"), 'card 1')

def sh_name(fr, lt, d, gt):
    t2 = L('a2') - (L('a1') - 0.3); t3 = L('a3') - (L('a1') - 0.3)
    site(fr, gt, camk(dict(zoom=1.05, y=-60), dict(zoom=1.18, y=-90), u_of(lt, d)), lambda c, S, zz: draw_mounds(c, S, zz, 1.0))
    def fn(c):
        x, y, w_, h_ = W / 2, 300, 760, 170
        c.set_source_rgba(0.95, 0.92, 0.84, 0.94); c.rectangle(x - w_ / 2, y - h_ / 2, w_, h_); c.fill()
        c.set_source_rgba(*INKM, 0.9); c.set_line_width(3); c.rectangle(x - w_ / 2 + 10, y - h_ / 2 + 10, w_ - 20, h_ - 20); c.stroke()
        a1 = clamp(lt / 0.6) * (1 - clamp((lt - t3) / 0.8))
        text(c, "CAHOKIA", x, y + 28, 'Cinzel', 84, (*INKM, a1), align=0.5, spacing=0.2)
        if lt > t2:
            q = clamp((lt - t2) / 0.6)
            c.set_source_rgba(0.62, 0.1, 0.06, 0.9 * a1); c.set_line_width(6); c.move_to(x - 260, y); c.line_to(x - 260 + 520 * q, y); c.stroke()
            text(c, "the name came later", x, y + h_ / 2 + 60, 'Homemade Apple', 34, (0.95, 0.9, 0.8, q * (1 - clamp((lt - t3) / 0.8))), align=0.5)
        k2 = clamp((lt - t3 - 0.3) / 0.6)
        text(c, "?", x, y + 40, 'Cinzel', 110, (0.62, 0.1, 0.06, k2), align=0.5)
        if k2 > 0: text(c, "their own name: unknown", x, y + h_ / 2 + 60, 'Homemade Apple', 34, (0.95, 0.9, 0.8, k2), align=0.5)
    overlay(fr, fn)
add(L('a1') - 0.3, L('a5') - 0.3, sh_name, 'name unknown')

def sh_rise(fr, lt, d, gt):
    b = clamp(lt / (d * 0.85))
    land(fr, gt, camk(dict(zoom=0.95, ty=190, y=30), dict(zoom=0.75, ty=210, y=0), u_of(lt, d)), '1100', 'dawn', build=lerp(0.05, 1.0, eio(b)), crowd=b)
    tag(fr, lt, "AROUND 1050", start=0.6, x=150, y=170)
add(L('a5') - 0.3, L('a7') - 0.2, sh_rise, 'rises abruptly')
add(L('a7') - 0.2, L('a9') - 0.25, scene(field, dict(zoom=1.0, ty=60, y=150, x=-20, dof=0.5, focus=0.8), dict(zoom=1.04, ty=60, y=150, x=20, dof=0.5, focus=0.8), tod='gold', wilt=0.0, people=['woman', 'man']), 'warm corn')
def sh_religion(fr, lt, d, gt):
    summit_close(fr, gt, camk(dict(zoom=0.95, y=40, ty=60, x=-60), dict(zoom=1.05, y=40, ty=60, x=40), u_of(lt, d)), '1100', 'dawn', fires=0.9)
add(L('a9') - 0.25, L('a10') - 0.3, sh_religion, 'summit fire')

def sh_extent(fr, lt, d, gt):
    t11 = L('a11') - (L('a10') - 0.3)
    def dr(c, S, zz):
        area_outline(c, S, clamp((lt - 0.3) / 2.2))
        if lt > 2.4: label(c, "more than six square miles", W / 2, 170, 58, a=clamp((lt - 2.4) / 0.6), col=(0.55, 0.1, 0.06), align=0.5)
        n = draw_mounds(c, S, zz, clamp((lt - t11 + 0.6) / 1.6))
        if lt > t11 - 0.6: label(c, f"{n} mounds" if n < 120 else "about 120 mounds", W / 2, 960, 64, a=clamp((lt - t11 + 0.6) / 0.4), col=(0.55, 0.1, 0.06), align=0.5)
    site(fr, gt, camk(dict(zoom=0.95), dict(zoom=1.04), u_of(lt, d)), dr)
add(L('a10') - 0.3, L('a12') - 0.2, sh_extent, 'six sq mi')
def sh_pop(fr, lt, d, gt):
    t13 = L('a13') - (L('a12') - 0.2); t14 = L('a14') - (L('a12') - 0.2)
    p = 0.0
    if lt > t13: p = lerp(0.0, 0.58, clamp((lt - t13) / 4.0))
    if lt > t14: p = lerp(0.58, 1.0, clamp((lt - t14) / 2.0))
    desk_doc(fr, lt, d, gt, SC.pop_card(), round(p, 3), zoom=1.0, zoom1=1.12, k=0.92, rot=-0.02)
add(L('a12') - 0.2, L('a15') - 0.3, sh_pop, 'population')
add(L('a15') - 0.3, L('a16') - 0.2, lambda fr, lt, d, gt: ramp_scene(fr, lt, d, gt, 'gold', camk(dict(zoom=1.5, x=-250, y=-60, ty=40), dict(zoom=1.6, x=50, y=-100, ty=40), u_of(lt, d))), 'basket by basket')
def sh_stages(fr, lt, d, gt):
    t17 = L('a17') - (L('a16') - 0.2)
    k = clamp((lt - 0.3) / (t17 + 2.2)) * 14
    stages(fr, gt, camk(dict(zoom=1.0, y=40), dict(zoom=1.06, y=20), u_of(lt, d)), k)
    def fn(c):
        a1 = clamp((lt - 1.0) / 0.6)
        text(c, "about 22 million cubic feet of earth", W / 2, 880, 'Special Elite', 38, (0.95, 0.9, 0.8, a1), align=0.5)
        a2 = clamp((lt - t17 - 2.6) / 0.6)
        text(c, "still the largest earthen structure north of Mexico", W / 2, 940, 'Special Elite', 30, (0.95, 0.85, 0.6, a2), align=0.5)
    overlay(fr, fn)
add(L('a16') - 0.2, L('a18') - 0.3, sh_stages, '14 stages')
def sh_plaza(fr, lt, d, gt):
    land(fr, gt, camk(dict(zoom=0.7, ty=270, y=-260, x=-60), dict(zoom=0.74, ty=270, y=-260, x=60), u_of(lt, d)), '1100', 'day' if False else 'dawn', crowd=2.2, grass=False)
    tag(fr, lt, "THE GRAND PLAZA  ·  50 ACRES", start=0.4, x=150, y=170)
add(L('a18') - 0.3, L('a19') - 0.2, sh_plaza, 'grand plaza')
def sh_wood(fr, lt, d, gt):
    woodhenge(fr, gt, camk(dict(zoom=0.85, y=160, ty=110, x=-60), dict(zoom=0.95, y=160, ty=110, x=60), u_of(lt, d)), 'dawn', sun=clamp(0.5 + lt / d))
    if lt > L('a20') - (L('a19') - 0.2): tag(fr, lt - (L('a20') - (L('a19') - 0.2)), "WOODHENGE", start=0.1, x=150, y=170)
add(L('a19') - 0.2, L('a21') - 0.3, sh_wood, 'woodhenge')
def sh_trade(fr, lt, d, gt):
    t22 = L('a22') - (L('a21') - 0.3)
    def dr(c, S, zz):
        route(c, [S(*p) for p in MISS_UP], clamp((lt - 0.2) / 2.4), lw=7)
        dot(c, *S(*PLACES['Cahokia']), 12); label(c, "Cahokia", *S(-89.75, 38.85), 62)
        labs = [("shells from the ocean", (-88.4, 30.3), (-97.5, 27.6), 0.0), ("shark teeth", (-86.6, 30.35), (-90.6, 26.4), 1.4), ("leaves for a caffeinated drink", (-84.3, 30.1), (-87.2, 25.3), 2.6)]
        for s_, ll, lp, off in labs:
            a = clamp((lt - t22 - off) / 0.5)
            if a > 0:
                dot(c, *S(*ll), 9, a=a, col=(0.55, 0.1, 0.06)); q = S(*lp)
                c.set_source_rgba(0.55, 0.1, 0.06, 0.6 * a); c.set_line_width(1.5); c.move_to(*S(*ll)); c.line_to(q[0] + 60, q[1] - 30); c.stroke()
                label(c, s_, q[0], q[1], 44, a=a)
    map_scene(fr, gt, camk(dict(zoom=1.05, x=-60, y=0), dict(zoom=1.15, x=-40, y=60), u_of(lt, d)), 'gulf', dr)
add(L('a21') - 0.3, L('a23') - 0.3, sh_trade, 'trade map')
def sh_teeth(fr, lt, d, gt):
    t24 = L('a24') - (L('a23') - 0.3)
    desk_doc(fr, lt, d, gt, SC.teeth_card(), round(clamp((lt - 0.4) / (t24 - 0.2)), 3), zoom=1.0, zoom1=1.1, k=0.9)
add(L('a23') - 0.3, L('a25') - 0.3, sh_teeth, 'teeth 1 in 5')
def sh_notyet(fr, lt, d, gt):
    t26 = L('a26') - (L('a25') - 0.3)
    dim = clamp((lt - t26 + 0.2) / 1.2)
    land(fr, gt, camk(dict(zoom=0.86, ty=200, y=20, x=-50), dict(zoom=0.92, ty=200, y=20, x=40), u_of(lt, d)), '1100', 'gold', crowd=1.6, sun=1 - dim * 0.8)
    fg_walkers(fr, gt, 'gold', n=4, seed=8)
    fr.fade = 1 - 0.45 * dim
add(L('a25') - 0.3, CHT['The Wall'], sh_notyet, 'not yet')

# ======================= PART TWO: THE WALL =======================
add(CHT['The Wall'], L('b1') - 0.3, chapter_card(scene(wall_scene, dict(zoom=0.9, ty=120, y=140, x=-80), dict(zoom=0.95, ty=120, y=140, x=60), tod='dusk'), "PART TWO", "The Wall"), 'card 2')
add(L('b1') - 0.3, L('b2') - 0.2, landshot('1100', 'dusk', dict(zoom=0.85, ty=190, y=40, x=-150), dict(zoom=0.9, ty=190, y=40, x=150), wall=3.1,
                                           wall_prog=lambda lt, d, gt: round(eio(clamp(lt / (d * 0.9))) * 40) / 40, fires=0.4), 'wall rises')
def sh_wallplan(fr, lt, d, gt):
    def dr(c, S, zz):
        draw_mounds(c, S, zz, 1.0)
        draw_wall(c, S, zz, clamp((lt - 0.2) / (d - 0.8)), 1, lw=6)
        if lt > d - 0.9: label(c, "about two miles", *S(480, -330), 54, a=clamp((lt - d + 0.9) / 0.4), col=(0.55, 0.1, 0.06))
    site(fr, gt, camk(dict(zoom=2.2, x=-20, y=-80), dict(zoom=2.35, x=-20, y=-80), u_of(lt, d)), dr)
add(L('b2') - 0.2, L('b3') - 0.2, sh_wallplan, 'wall plan')
def sh_logs(fr, lt, d, gt):
    forest(fr, gt, camk(dict(zoom=1.0, ty=150, y=120, x=-60), dict(zoom=1.04, ty=150, y=120, x=60), u_of(lt, d)), 'gold', cut=lerp(0.1, 0.55, lt / d))
    caption(fr, lt, ["15,000 – 20,000 logs", "for each build of the wall"], start=0.4, x=150, y=900, size=40)
add(L('b3') - 0.2, L('b4') - 0.2, sh_logs, 'logs')
add(L('b4') - 0.2, L('b5') - 0.2, scene(wall_scene, dict(zoom=1.25, ty=170, y=130, x=-500), dict(zoom=1.3, ty=170, y=130, x=-150), tod='dusk'), 'bastions')
def sh_neigh(fr, lt, d, gt):
    def dr(c, S, zz):
        draw_houses(c, S, zz, 1.0, hit=clamp((lt - 1.4) / 0.8))
        draw_wall(c, S, zz, 1.0, 1, lw=6)
    site(fr, gt, camk(dict(zoom=4.2, x=-150, y=20), dict(zoom=4.6, x=-170, y=0), u_of(lt, d)), dr)
add(L('b5') - 0.2, L('b6') - 0.2, sh_neigh, 'through neighborhoods')
def sh_rebuilt(fr, lt, d, gt):
    def dr(c, S, zz):
        nb = 1 + min(3, int(clamp(lt / (d - 0.4)) * 3.999))
        draw_wall(c, S, zz, 1.0 if nb > 1 else clamp(lt / 0.5), nb, lw=6)
        label(c, f"built ×{nb}" if nb > 1 else "built", *S(480, -330), 56, col=(0.55, 0.1, 0.06))
    site(fr, gt, camk(dict(zoom=2.35, x=-20, y=-80), dict(zoom=2.45, x=-20, y=-80), u_of(lt, d)), dr)
add(L('b6') - 0.2, L('b7') - 0.2, sh_rebuilt, 'rebuilt x3')
def sh_afraid(fr, lt, d, gt):
    t9 = L('b9') - (L('b7') - 0.2)
    wall_scene(fr, gt, camk(dict(zoom=1.6, ty=200, y=140, x=-700), dict(zoom=1.0, ty=150, y=140, x=-200), u_of(lt, d)), 'dusk')
    if lt > t9 + 0.6: caption(fr, lt - t9 - 0.6, ["NO EVIDENCE OF INVASION"], start=0.0, x=150, y=930, size=44)
add(L('b7') - 0.2, L('b10') - 0.3, sh_afraid, 'no invader')
add(L('b10') - 0.3, L('b12') - 0.2, lambda fr, lt, d, gt: (mound72_scene(fr, lt, d, gt, 'dusk', False, camk(dict(zoom=1.0, ty=120, y=80, x=-200), dict(zoom=1.08, ty=120, y=80, x=-120), u_of(lt, d))),
                                                          tag(fr, lt - (L('b11') - (L('b10') - 0.3)), "MOUND 72", start=0.6, x=150, y=170)), 'mound 72')
def sh_1967(fr, lt, d, gt):
    mound72_scene(fr, lt, d, gt, 'mist', True, camk(dict(zoom=1.25, ty=110, y=90, x=-260), dict(zoom=1.32, ty=110, y=90, x=-200), u_of(lt, d)))
    fr.look = LOOKS['archive']
    loc_text(fr, lt, ["MOUND 72", "1967"], start=0.3)
add(L('b12') - 0.2, L('b13') - 0.2, sh_1967, '1967 dig')
add(L('b13') - 0.2, L('b14') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.mound72_plan(), round(clamp((lt - 0.2) / 2.0), 3), zoom=0.95, zoom1=1.0, k=0.8), '270 plan')
add(L('b14') - 0.2, L('b16') - 0.2, scene(beads, dict(zoom=0.95, x=-150), dict(zoom=1.3, x=120), light=lambda lt, d, gt: lerp(-0.75, 0.5, lt / d)), 'shell beads')
def sh_2016(fr, lt, d, gt):
    t17 = L('b17') - (L('b16') - 0.2)
    p = lerp(0.0, 0.45, clamp((lt - 0.3) / 2.6)) if lt < t17 else lerp(0.45, 1.0, clamp((lt - t17) / 2.6))
    desk_doc(fr, lt, d, gt, SC.card_2016(), round(p, 3), zoom=1.0, zoom1=1.1, k=0.95)
add(L('b16') - 0.2, L('b18') - 0.3, sh_2016, '2016 study')
def sh_graves(fr, lt, d, gt):
    t19 = L('b19') - (L('b18') - 0.3); t20 = L('b20') - (L('b18') - 0.3)
    desk_doc(fr, lt, d, gt, SC.mound72_plan(), 1.0, zoom=1.45, zoom1=1.6, x=-120, x1=-200, y=120, y1=140, k=0.8)
    lines = ["mass graves of young women"] + (["likely sacrificed, the researchers believe"] if lt > t20 else [])
    if lt > t19: caption(fr, lt - t19, lines, start=0.0, x=150, y=900, size=40)
add(L('b18') - 0.3, L('b21') - 0.3, sh_graves, 'mass graves')
def sh_rivals(fr, lt, d, gt):
    doc = rivals_card()
    t22 = L('b22') - (L('b21') - 0.3); t23 = L('b23') - (L('b21') - 0.3)
    p = 0.0
    if lt > 0.3: p = lerp(0, 0.33, clamp((lt - 0.3) / 3.0))
    if lt > t22: p = lerp(0.33, 0.55, clamp((lt - t22) / 2.4))
    if lt > t23: p = lerp(0.55, 1.0, clamp((lt - t23) / 4.0))
    desk_doc(fr, lt, d, gt, doc, round(p, 3), zoom=1.0, zoom1=1.12, k=0.95, rot=0.02)
@C
def rivals_card():
    lines = ["one grave, c. 1150:", "dozens of men, women and some children", "unmistakable evidence of violence", "possibly political rivals", "from inside Cahokia's own world"]
    total = sum(len(l) for l in lines)
    def fn(c, p):
        SC.card_base(c, 1100, 680, "c. 1150", "MOUND 72")
        SC.typed(c, lines, 60, 210, p * total, size=36, lh=1.6)
    return SC.Doc(1100, 680, fn, seed=95, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)
add(L('b21') - 0.3, L('b24') - 0.3, sh_rivals, 'rivals card')
def sh_droves(fr, lt, d, gt):
    cx = lerp(-3300, -3600, u_of(lt, d))
    land(fr, gt, Cam(zoom=0.9, ty=100, y=205, x=cx), '1100', 'dusk', fires=0.5, crowd=0.0)
    base = cx / 0.95; items = []
    for i in range(12):
        x = base + 700 - ((gt * 40 + i * 170) % 1900); items.append((x, (i % 3) * 2, ['bundle', 'man', 'woman', 'child', 'carrier'][i % 5], gt * 6.5 + i, -1, 1.7 if i % 5 != 3 else 1.2, 0.1, 0, 1))
    actors(fr, 'dusk', 0.95, items, gain=0.4)
    meadow(fr, gt, 'dusk', zs=(0.8,), hm=0.25, gain=(0.35, 0.3, 0.32))
add(L('b24') - 0.3, L('b25') - 0.2, sh_droves, 'leave in droves')
add(L('b25') - 0.2, L('b27') - 0.3, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.chart('pop'), round(clamp((lt - 0.2) / (d - 1.0)), 3), zoom=0.95, zoom1=1.03, k=0.98), 'pop chart')
def sh_mystery(fr, lt, d, gt):
    t29 = L('b29') - (L('b27') - 0.3)
    k = [clamp((lt - t29 - 0.1 - i * 0.18) / 0.4) for i in range(3)]
    items = [(photo_doc('city'), 1.0, 0, -330, 0.015, 0.62), (wall_note(), 1.0, -620, -300, -0.05, 0.6)]
    for i in range(3):
        if k[i] > 0: items.append((SC.suspect(i), 0, SUS_POS[i][0], SUS_POS[i][1] + (1 - eout(k[i])) * 500, (-0.04, 0.02, -0.02)[i], 0.5))
    board(fr, gt, camk(dict(zoom=1.05, y=-120, x=-150), dict(zoom=0.86, y=40, x=0), u_of(lt, d)), items)
@C
def wall_note():
    return SC.note_card("CASE NOTE", "1100s", ["A wall, rebuilt three times.", "No invader found."], None, seed=96, w=900, h=520, size=36)
add(L('b27') - 0.3, CHT['Suspect No. 1: The River'], sh_mystery, 'mystery board')

# ======================= SUSPECT 1: THE RIVER =======================
add(CHT['Suspect No. 1: The River'], L('r1') - 0.3, chapter_card(scene(lake, dict(zoom=0.95, ty=60, y=150), dict(zoom=1.0, ty=60, y=150), tod='dawn', raft=False), "SUSPECT No. 1", "The River"), 'card river')
add(L('r1') - 0.3, L('r2') - 0.2, scene(lake, dict(zoom=1.0, ty=80, y=170, x=-120), dict(zoom=1.05, ty=80, y=170, x=60), tod='dawn', raft=False, reeds=True), 'river')
def sh_coring(fr, lt, d, gt):
    lake(fr, gt, camk(dict(zoom=2.4, ty=0, y=150, x=120 * 4 + 40), dict(zoom=2.9, ty=-20, y=150, x=120 * 4), u_of(lt, d)), 'mist', pull=0.5 + 0.5 * math.sin(gt * 1.1), reeds=False)
    loc_text(fr, lt, ["2015 STUDY", "mud from two floodplain lakes"], start=0.6)
add(L('r2') - 0.2, L('r3') - 0.2, sh_coring, 'coring raft')
add(L('r3') - 0.2, L('r4') - 0.2, scene(core, dict(zoom=1.0, x=yr_x(1080)), dict(zoom=1.15, x=yr_x(1172)), light=lambda lt, d, gt: lerp(-0.8, 0.2, lt / d),
                                         flood_mark=lambda lt, d, gt: clamp((lt - 1.8) / 1.2)), 'core flood')
add(L('r4') - 0.2, L('r5') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.river_section(), round(clamp((lt - 0.6) / 2.6), 3), zoom=1.0, zoom1=1.06, k=1.1, y=0, y1=20), '+33 ft')
def sh_noflood(fr, lt, d, gt):
    core(fr, gt, Cam(zoom=0.62, x=lerp(yr_x(950), yr_x(1120), u_of(lt, d)), y=-20), light=0.0, flood_mark=1.0)
    def fn(c):
        a = clamp((lt - 0.6) / 0.6)
        p0 = fr.project(yr_x(900), -CORE_H / 2 - 40, 1.0); p1 = fr.project(yr_x(1150), -CORE_H / 2 - 40, 1.0)
        c.set_source_rgba(0.98, 0.88, 0.6, a); c.set_line_width(3)
        c.move_to(p0[0], p0[1] + 14); c.line_to(p0[0], p0[1]); c.line_to(p1[0], p1[1]); c.line_to(p1[0], p1[1] + 14); c.stroke()
        text(c, "hundreds of years without large floods", (p0[0] + p1[0]) / 2, p0[1] - 20, 'Special Elite', 34, (0.98, 0.9, 0.7, a), align=0.5)
    overlay(fr, fn)
add(L('r5') - 0.2, L('r6') - 0.3, sh_noflood, 'no large floods')
def sh_damning(fr, lt, d, gt):
    SC.desk(fr, Cam(zoom=lerp(0.82, 0.9, lt / d), x=0, y=40))
    SC.place(fr, SC.chart('pop'), 1.0, 300, 40, 0.02, k=0.75)
    SC.place(fr, SC.suspect(0), 0, -560, -40, -0.05, k=0.62)
    def fn(c):
        a = clamp((lt - 0.3) / 0.5)
        p0 = fr.project(-380, -40, 1.0); p1 = fr.project(300 + (1175 - 1250) * 0.75 * 1.06, 40 - 60, 1.0)
        c.set_source_rgba(0.75, 0.1, 0.06, 0.9 * a); c.set_line_width(4); c.move_to(*p0); c.line_to(lerp(p0[0], p1[0], a), lerp(p0[1], p1[1], a)); c.stroke()
    overlay(fr, fn)
add(L('r6') - 0.3, L('r7') - 0.2, sh_damning, 'timing damning')
@C
def caveat_card():
    return SC.note_card("A PROBLEM", "THE RIVER", ["At Cahokia itself:", "little archaeological evidence", "of flooding."], None, seed=97, w=1000, h=600, size=40)
add(L('r7') - 0.2, L('r9') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, caveat_card(), round(lerp(0, 0.49, clamp((lt - (L('r8') - L('r7'))) / 2.4)), 3), zoom=1.0, zoom1=1.1, k=0.95), 'caveat')
def sh_v_river(fr, lt, d, gt):
    t11 = L('r11') - (L('r9') - 0.2)
    desk_doc(fr, lt, d, gt, SC.suspect(0), round(clamp((lt - t11 - 0.4) / 0.35), 2), zoom=1.15, zoom1=1.3, k=1.0, rot=-0.03)
    def fn(c):
        lines = ["may have been missed"] + (["can't be ruled out"] if lt > L('r10') - (L('r9') - 0.2) else [])
        for i, l in enumerate(lines): text(c, l, 230, 880 + i * 56, 'Homemade Apple', 34, (0.92, 0.88, 0.8, 0.9))
    overlay(fr, fn)
add(L('r9') - 0.2, CHT['Suspect No. 2: The Forest'], sh_v_river, 'river verdict')

# ======================= SUSPECT 2: THE FOREST =======================
add(CHT['Suspect No. 2: The Forest'], L('f1') - 0.3, chapter_card(scene(forest, dict(zoom=0.95, ty=150, y=120), dict(zoom=1.0, ty=150, y=120), tod='gold', cut=0.0, axes=False), "SUSPECT No. 2", "The Forest"), 'card forest')
add(L('f1') - 0.3, L('f2') - 0.2, scene(forest, dict(zoom=1.2, ty=170, y=130, x=-80), dict(zoom=1.25, ty=170, y=130, x=40), tod='gold', cut=lambda lt, d, gt: lerp(0.05, 0.25, lt / d)), 'felling')
add(L('f2') - 0.2, L('f3') - 0.2, lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, SC.flow_1993(), round(clamp((lt - 0.3) / 2.3), 3), zoom=1.0, zoom1=1.06, k=1.0), '1993 idea')
def sh_cut(fr, lt, d, gt):
    forest(fr, gt, camk(dict(zoom=0.95, ty=150, y=120, x=60), dict(zoom=0.9, ty=150, y=120, x=-60), u_of(lt, d)), 'gold', cut=lerp(0.25, 1.0, eio(lt / d)))
    tag(fr, lt, "THE THEORY", start=0.3)
add(L('f3') - 0.2, L('f5') - 0.2, sh_cut, 'cut forests')
def sh_erode(fr, lt, d, gt):
    forest(fr, gt, camk(dict(zoom=0.95, ty=150, y=120), dict(zoom=1.02, ty=150, y=120), u_of(lt, d)), 'mist', cut=1.0, axes=False, rain=1.0, mud=clamp(lt / 2.0))
    tag(fr, lt, "THE THEORY", start=0.0)
add(L('f5') - 0.2, L('f6') - 0.2, sh_erode, 'erosion')
add(L('f6') - 0.2, L('f7') - 0.3, scene(forest, dict(zoom=1.0, ty=150, y=120, x=-30), dict(zoom=1.08, ty=150, y=120, x=30), tod='dusk', cut=1.0, axes=False), 'warning')
def sh_rankin(fr, lt, d, gt):
    trench(fr, gt, camk(dict(zoom=0.78, y=-40), dict(zoom=0.84, y=-20), u_of(lt, d)), light=lerp(-0.8, -0.3, lt / d))
    loc_text(fr, lt, ["TESTING THE IDEA", "a trench beside a mound, near the creek"], start=0.5)
add(L('f7') - 0.3, L('f8') - 0.2, sh_rankin, 'rankin trench')
add(L('f8') - 0.2, L('f9') - 0.2, scene(trench, dict(zoom=0.75, y=-20), dict(zoom=0.85, y=0), light=-0.4, ghost=lambda lt, d, gt: clamp((lt - 1.4) / 0.8)), 'where mud should be')
def sh_notthere(fr, lt, d, gt):
    trench(fr, gt, Cam(zoom=0.86, y=0), light=-0.4, ghost=1.0, ghost_gone=clamp((lt - 0.2) / 0.6))
    def fn(c):
        k = clamp((lt - 0.4) / 0.3)
        if k > 0:
            c.save(); c.translate(W / 2, 560); c.rotate(-0.08); sc_ = 1 + 1.2 * (1 - eout(k)); c.scale(sc_, sc_)
            c.set_source_rgba(0.85, 0.12, 0.08, 0.9 * k); c.set_line_width(5); c.rectangle(-210, -62, 420, 84); c.stroke()
            text(c, "NOT THERE", 0, 0, 'Special Elite', 64, (0.85, 0.12, 0.08, 0.95 * k), align=0.5); c.restore()
    overlay(fr, fn)
add(L('f9') - 0.2, L('f10') - 0.2, sh_notthere, 'not there')
add(L('f10') - 0.2, L('f11') - 0.3, scene(trench, dict(zoom=0.8, y=0, x=-50), dict(zoom=0.8, y=0, x=50), light=-0.3, labels=lambda lt, d, gt: clamp((lt - 0.2) / 2.0),
                                          stable=lambda lt, d, gt: clamp((lt - 1.6) / 1.6)), 'stable ground')
@C
def rankin_q(): return SC.quote_card(["When we actually revisit this,", "we're not seeing evidence", "of the flooding."], "Caitlin Rankin", "archaeologist", seed=98)
def sh_rq(fr, lt, d, gt):
    tE = E('f11') - (L('f11') - 0.3)
    if lt < tE + 0.1:
        desk_doc(fr, lt, d, gt, rankin_q(), round(clamp((lt - 0.4) / (tE - 0.6)), 3), zoom=1.0, zoom1=1.06, k=0.95)
    else:
        u = lt - tE - 0.1
        desk_doc(fr, u, d - tE, gt, SC.suspect(1), round(clamp((u - 0.5) / 0.3), 2), zoom=1.2, zoom1=1.3, k=1.0, rot=0.03)
add(L('f11') - 0.3, CHT['Suspect No. 3: The Sky'], sh_rq, 'rankin quote + verdict')

# ======================= SUSPECT 3: THE SKY =======================
add(CHT['Suspect No. 3: The Sky'], L('s1') - 0.3, chapter_card(scene(field, dict(zoom=0.95, ty=150, y=200, dof=0.5, focus=0.8), dict(zoom=1.0, ty=150, y=200, dof=0.5, focus=0.8), tod='dry', wilt=0.2, near=0.42), "SUSPECT No. 3", "The Sky"), 'card sky')
add(L('s1') - 0.3, L('s2') - 0.2, scene(field, dict(zoom=1.0, ty=230, y=205, x=-20, dof=0.5, focus=0.8), dict(zoom=1.03, ty=200, y=205, x=20, dof=0.5, focus=0.8), tod='dry', wilt=0.3, near=0.42), 'the sky')
def sh_rain(fr, lt, d, gt):
    prog = lerp(1000, 1450, clamp((lt - 0.8) / (d - 2.0)))
    core(fr, gt, Cam(zoom=0.58, x=lerp(yr_x(1120), yr_x(1240), u_of(lt, d)), y=-150), light=0.0, graph='rain', gprog=prog, glabel=None,
         gmarks=[(1200, 'drier summers', clamp((lt - d * 0.6) / 0.6))])
    def fn(c):
        text(c, "summer rain (schematic)  ·  2019 study", 150, 170, 'Special Elite', 30, (0.95, 0.9, 0.8, clamp(lt / 0.6)))
    overlay(fr, fn)
add(L('s2') - 0.2, L('s3') - 0.2, sh_rain, 'drier summers')
add(L('s3') - 0.2, L('s4') - 0.2, scene(field, dict(zoom=1.0, ty=40, y=170, x=-20, dof=0.5, focus=0.8), dict(zoom=1.05, ty=40, y=170, x=20, dof=0.5, focus=0.8), tod='dry', wilt=lambda lt, d, gt: lerp(0.2, 0.95, lt / d), cracked=lambda lt, d, gt: lt / d), 'less corn')
def sh_hungry(fr, lt, d, gt):
    field(fr, gt, camk(dict(zoom=0.95, ty=60, y=150, dof=0.4, focus=1.0), dict(zoom=1.0, ty=60, y=150, dof=0.4, focus=1.0), u_of(lt, d)), tod='dry', wilt=0.95, cracked=1.0, near=0.6)
    items = [(500 - ((gt * 40 + i * 140) % 1400), 0, ['bundle', 'man', 'child', 'woman'][i % 4], gt * 6 + i, -1, 1.7 if i % 4 != 2 else 1.2, 0.15, 0, 1) for i in range(6)]
    actors(fr, 'dry', 0.5, items, gain=0.5)
add(L('s4') - 0.2, L('s5') - 0.3, sh_hungry, 'hungry leave')
def sh_mueller(fr, lt, d, gt):
    trench(fr, gt, camk(dict(zoom=0.8, y=-40, x=-40), dict(zoom=0.86, y=-30, x=40), u_of(lt, d)), light=lerp(0.6, 0.1, lt / d))
    loc_text(fr, lt, ["BACK TO THE SOIL", "Rankin and Natalie Mueller, Washington University"], start=0.5)
add(L('s5') - 0.3, L('s6') - 0.2, sh_mueller, 'back to soil')
def sh_ifgrass(fr, lt, d, gt):
    k = clamp((lt - 1.0) / 2.6)
    if k < 1:
        field(fr, gt, camk(dict(zoom=1.0, ty=60, y=150, dof=0.5, focus=0.8), dict(zoom=1.05, ty=60, y=150, dof=0.5, focus=0.8), u_of(lt, d)), tod='gold', wilt=0.6 * k)
    if k > 0:
        fr2 = Frame(); prairie_later(fr2, gt, camk(dict(zoom=1.0, ty=200, y=150), dict(zoom=1.05, ty=200, y=150), u_of(lt, d)), 'gold', herd=False, lodges=False)
        if k >= 1: fr.__dict__.update(fr2.__dict__)
        else:
            fr.buf = cv2.addWeighted(fr.buf, 1 - eio(k), fr2.buf, eio(k), 0)
    tag(fr, lt, "IF THE CROPS HAD FAILED", start=0.3)
    if lt > 3.6: caption(fr, lt - 3.6, ["prairie grasses take over", "and leave a chemical signature in the soil"], start=0.0, x=150, y=930, size=36)
add(L('s6') - 0.2, L('s7') - 0.2, sh_ifgrass, 'if crops failed')
@C
def soil_card():
    return SC.note_card("2024", "SOIL TEST", ["Looked for: the chemical signature", "of prairie grass taking over.", "", "Found:"], "NO EVIDENCE", seed=99, w=1050, h=640, size=36, stamp_at=(0.6, 0.72))
def sh_soilcard(fr, lt, d, gt):
    t8 = L('s8') - (L('s7') - 0.2)
    p = lerp(0, 0.5, clamp((lt - 0.2) / (t8 - 0.2))) if lt < t8 + 0.2 else lerp(0.5, 1.0, clamp((lt - t8 - 0.2) / 0.6))
    desk_doc(fr, lt, d, gt, soil_card(), round(p, 3), zoom=1.0, zoom1=1.08, k=0.95)
add(L('s7') - 0.2, L('s9') - 0.2, sh_soilcard, 'no evidence')
def sh_survived(fr, lt, d, gt):
    t10 = L('s10') - (L('s9') - 0.2)
    w = 0.6 if lt < t10 else lerp(0.6, 0.0, clamp((lt - t10) / 2.0))
    field(fr, gt, camk(dict(zoom=1.0, ty=60, y=150, x=-20, dof=0.5, focus=0.8), dict(zoom=1.05, ty=60, y=150, x=20, dof=0.5, focus=0.8), u_of(lt, d)), tod='dry' if lt < t10 else 'gold', wilt=w, people=['woman', 'man', 'child'])
add(L('s9') - 0.2, L('s11') - 0.3, sh_survived, 'lived through it')
def sh_three(fr, lt, d, gt):
    st = [1.0, 1.0, clamp((lt - 0.9) / 0.35)]
    board(fr, gt, camk(dict(zoom=1.05, y=120), dict(zoom=0.9, y=90), u_of(lt, d)), suspects_items(st, k=0.55))
add(L('s11') - 0.3, CHT['Two Centuries'], sh_three, 'three not proven')

# ======================= PART THREE: TWO CENTURIES =======================
add(CHT['Two Centuries'], L('t1') - 0.3, chapter_card(landshot('1100', 'night', dict(zoom=0.85, ty=180), dict(zoom=0.9, ty=185), fires=1.0, crowd=0.3), "PART THREE", "Two Centuries"), 'card 3')
def sh_span(fr, lt, d, gt):
    tt = lambda i: L(i) - (L('t1') - 0.3)
    p = 0.0
    if lt > tt('t2'): p = lerp(0.0, 0.25, clamp((lt - tt('t2')) / 1.0))
    if lt > tt('t3'): p = lerp(0.25, 0.5, clamp((lt - tt('t3')) / 1.0))
    if lt > tt('t4'): p = lerp(0.5, 1.0, clamp((lt - tt('t4')) / 3.2))
    desk_doc(fr, lt, d, gt, SC.chart('span'), round(p, 3), zoom=0.95, zoom1=1.05, k=1.0)
add(L('t1') - 0.3, L('t6') - 0.3, sh_span, 'two centuries')
add(L('t6') - 0.3, L('t7') - 0.2, landshot('1100', 'night', dict(zoom=0.8, ty=190, x=-60), dict(zoom=0.9, ty=190, x=60), fires=1.0, crowd=0.25), 'single night?')
@C
def mueller_q(): return SC.quote_card(["I don't envision a scene where thousands", "of people were suddenly streaming out", "of town. People probably just spread out", "to be near kin or to find different", "opportunities."], "Natalie Mueller", "Washington University in St. Louis", seed=100, w=1400, h=760)
def sh_mq(fr, lt, d, gt):
    t8 = L('t8') - (L('t7') - 0.2); te = E('t9') - (L('t7') - 0.2)
    if lt < t8 - 0.1:
        trench(fr, gt, Cam(zoom=0.8, y=-20), light=0.3); loc_text(fr, lt, ["NATALIE MUELLER", "Washington University in St. Louis"], start=0.2)
        return
    desk_doc(fr, lt, d, gt, mueller_q(), round(clamp((lt - t8) / (te - t8 - 0.2)), 3), zoom=0.95, zoom1=1.0, k=0.95)
add(L('t7') - 0.2, L('t10') - 0.3, sh_mq, 'mueller quote')
def sh_fires(fr, lt, d, gt):
    tw = L('t12') - (L('t10') - 0.3) + 2.6
    if lt < tw:
        k = lerp(1.0, 0.03, clamp(lt / tw) ** 0.8)
        land(fr, gt, camk(dict(zoom=0.8, ty=190, x=-40), dict(zoom=0.88, ty=190, x=40), clamp(lt / tw)), '1100', 'night', fires=k, crowd=0.0)
        items = [(lerp(200, -700, clamp(lt / tw)) + i * 40, 0, ['man', 'woman', 'child', 'bundle'][i], gt * 6 + i, -1, 1.7 if i != 2 else 1.2, 0.1, 0, 1) for i in range(4)]
        actors(fr, 'night', 1.3, items, gain=0.5)
    else:
        u = lt - tw
        wall_scene(fr, gt, Cam(zoom=lerp(1.0, 1.08, u / (d - tw)), ty=150, y=140, x=-200), 'night', gaps=0.45, archers=False, torches=False)
add(L('t10') - 0.3, L('t13') - 0.3, sh_fires, 'fires go out / wall')
@C
def open_card():
    return SC.note_card("CASE STATUS", "CAHOKIA", ["River: not found at Cahokia", "Forest: not supported", "Sky: may have been survived", "Outside pressures? All at once?"], "OPEN", stamp_col=(0.12, 0.35, 0.18, 0.9), seed=101, w=1050, h=660, size=36, stamp_at=(0.86, 0.96), stamp_size=60)
def sh_open_case(fr, lt, d, gt):
    t16 = L('t16') - (L('t13') - 0.3)
    p = lerp(0, 0.5, clamp((lt - 0.4) / (t16 - 0.6))) if lt < t16 else lerp(0.5, 1.0, clamp((lt - t16 - 0.5) / 2.0))
    desk_doc(fr, lt, d, gt, open_card(), round(p, 3), zoom=1.0, zoom1=1.1, k=0.95)
add(L('t13') - 0.3, CHT['The Lake Kept Recording'], sh_open_case, 'case open')

# ======================= PART FOUR: THE LAKE =======================
add(CHT['The Lake Kept Recording'], L('l1') - 0.3, chapter_card(scene(lake, dict(zoom=1.0, ty=60, y=150), dict(zoom=1.05, ty=60, y=150), tod='mist', raft=False), "PART FOUR", "The Lake Kept Recording"), 'card 4')
add(L('l1') - 0.3, L('l3') - 0.2, landshot('empty', 'mist', dict(zoom=0.8, ty=200, y=60, x=-100), dict(zoom=0.85, ty=200, y=60, x=100)), 'land empty?')
add(L('l3') - 0.2, L('l4') - 0.2, scene(lake, dict(zoom=1.5, ty=30, y=150, x=420), dict(zoom=1.9, ty=10, y=150, x=480), tod='mist', pull=lambda lt, d, gt: 0.5 + 0.5 * math.sin(gt), reeds=False), 'lake records')
def sh_traces(fr, lt, d, gt):
    prog = lerp(950, 1200, clamp((lt - 0.4) / (d - 1.2)))
    core(fr, gt, Cam(zoom=0.58, x=lerp(yr_x(1050), yr_x(1150), u_of(lt, d)), y=-150), light=-0.2, graph='stanol', gprog=prog)
    def fn(c): text(c, "traces of human waste in the mud (schematic)", 150, 170, 'Special Elite', 30, (0.95, 0.9, 0.8, clamp(lt / 0.6)))
    overlay(fr, fn)
add(L('l4') - 0.2, L('l6') - 0.3, sh_traces, 'traces')
def sh_rebound(fr, lt, d, gt):
    tt = lambda i: L(i) - (L('l6') - 0.3)
    prog = lerp(1200, 1700, clamp((lt - 0.5) / (tt('l10') + 1.4)))
    marks = [(1400, 'lowest  c. 1400', clamp((lt - tt('l7') - 0.6) / 0.5)), (1500, 'people back', clamp((lt - tt('l9') - 0.2) / 0.5)), (1650, 'new peak', clamp((lt - tt('l10') - 0.3) / 0.5))]
    cx = lerp(yr_x(1250), yr_x(1530), u_of(lt, d))
    core(fr, gt, Cam(zoom=0.5, x=cx, y=-150), light=0.2, graph='stanol', gprog=prog, gmarks=marks)
    def fn(c): text(c, "2020 study  ·  traces past the end of the city", 150, 170, 'Special Elite', 30, (0.95, 0.9, 0.8, clamp(lt / 0.6)))
    overlay(fr, fn)
add(L('l6') - 0.3, L('l11') - 0.3, sh_rebound, 'rebound')
def sh_illinois(fr, lt, d, gt):
    t12 = L('l12') - (L('l11') - 0.3)
    prairie_later(fr, gt, camk(dict(zoom=0.95, ty=170, y=140, x=-250), dict(zoom=1.0, ty=170, y=140, x=200), u_of(lt, d)), 'gold')
    if lt > t12: loc_text(fr, lt - t12, ["ILLINOIS CONFEDERATION", "corn fields and bison hunts  ·  1500s–1600s"], start=0.6)
add(L('l11') - 0.3, L('l13') - 0.3, sh_illinois, 'illinois villages')
def sh_osage(fr, lt, d, gt):
    land(fr, gt, camk(dict(zoom=0.85, ty=200, y=40, x=-60), dict(zoom=0.9, ty=200, y=40, x=60), u_of(lt, d)), 'empty', 'dusk')
    t14 = L('l14') - (L('l13') - 0.3)
    if lt > t14: caption(fr, lt - t14, ["Its ancestors were among the people", "who raised the mounds of this region;", "the Osage are among their heirs."], start=0.3, x=150, y=900, size=38, who="— THE OSAGE NATION")
add(L('l13') - 0.3, L('l15') - 0.3, sh_osage, 'osage')
def sh_sugar(fr, lt, d, gt):
    sugarloaf(fr, gt, camk(dict(zoom=0.95, ty=140, y=40, x=-80), dict(zoom=1.05, ty=140, y=40, x=40), u_of(lt, d)), 'dusk', lights=clamp(lt / 2))
    loc_text(fr, lt, ["SUGARLOAF MOUND, ST. LOUIS", "2025  ·  full ownership: the Osage Nation"], start=1.0)
add(L('l15') - 0.3, CHT['What the Ground Gives Us'], sh_sugar, 'sugarloaf')

# ======================= PART FIVE: FINALE =======================
add(CHT['What the Ground Gives Us'], L('g1') - 0.3, chapter_card(scene(ground_macro, dict(zoom=1.0, x=-60), dict(zoom=1.1, x=60), light=-0.6), "PART FIVE", "What the Ground Gives Us"), 'card 5')
def sh_all(fr, lt, d, gt):
    items = [(photo_doc('city'), 1.0, 0, -330, 0.015, 0.6), (wall_note(), 1.0, -640, -310, -0.05, 0.55)] + suspects_items((1, 1, 1), k=0.5) + [(open_card(), 1.0, 640, -300, 0.04, 0.5)]
    board(fr, gt, camk(dict(zoom=1.0, y=40), dict(zoom=0.8, y=20), u_of(lt, d)), items)
add(L('g1') - 0.3, L('g2') - 0.2, sh_all, 'all evidence')
add(L('g2') - 0.2, L('g3') - 0.2, landshot('1100', 'dawn', dict(zoom=0.9, ty=200), dict(zoom=0.8, ty=200), build=lambda lt, d, gt: lerp(0.1, 1.0, eio(clamp(lt / (d * 0.8))))), 'recap rise')
add(L('g3') - 0.2, L('g4') - 0.2, scene(wall_scene, dict(zoom=1.1, ty=160, y=140, x=-300), dict(zoom=1.15, ty=160, y=140, x=-150), tod='dusk'), 'recap wall')
add(L('g4') - 0.2, L('g5') - 0.2, scene(core, dict(zoom=1.05, x=yr_x(1150)), dict(zoom=1.15, x=yr_x(1172)), light=-0.3, flood_mark=1.0), 'recap flood')
add(L('g5') - 0.2, L('g6') - 0.2, scene(field, dict(zoom=1.0, ty=60, y=160, dof=0.5, focus=0.8), dict(zoom=1.05, ty=60, y=160, dof=0.5, focus=0.8), tod='dry', wilt=lambda lt, d, gt: lerp(0.8, 0.3, lt / d)), 'recap drought')
add(L('g6') - 0.2, L('g7') - 0.3, sh_droves, 'recap leaving')
def sh_family(fr, lt, d, gt):
    cx = lerp(2600, 2750, u_of(lt, d))
    land(fr, gt, Cam(zoom=0.95, ty=100, y=205, x=cx), '1100', 'dawn', crowd=0.0)
    u = clamp((lt - 1.2) / (d - 1.2)); base = cx / 0.8
    items = [(base + lerp(-150, 520, u) + i * 70, 0, ['man', 'woman', 'child'][i], gt * 6 + i if u > 0 else None, 1, 1.75 if i < 2 else 1.2, 0.1, 0, 1) for i in range(3)]
    actors(fr, 'dawn', 0.8, items, gain=0.35)
    meadow(fr, gt, 'dawn', zs=(0.7,), hm=0.25, gain=(0.35, 0.3, 0.32))
add(L('g7') - 0.3, L('g8') - 0.2, sh_family, 'first family')
add(L('g8') - 0.2, L('g9') - 0.3, landshot('empty', 'mist', dict(zoom=0.8, ty=200, y=40), dict(zoom=0.84, ty=200, y=40)), 'nobody knows')
def terrace_cam(u, zz=(1.9, 2.1)):
    z = MZ - 0.25; x0 = -MW / 2; cx = x0 + MW * 0.36; ty_ = base_y(z) - MH * 0.37
    return Cam(zoom=lerp(zz[0], zz[1], u), x=cx * z, y=(ty_ - H / 2) * z - 60, ty=40)
def sh_1735(fr, lt, d, gt):
    terrace_close(fr, gt, camk(dict(zoom=1.0, x=-120, y=40, ty=10), dict(zoom=1.08, x=40, y=40, ty=10), u_of(lt, d)), '1735', 'dawn')
    loc_text(fr, lt, ["THE GREAT MOUND", "1735"], start=1.0)
add(L('g9') - 0.3, L('g11') - 0.3, sh_1735, '1735 village')
def sh_terrace(fr, lt, d, gt):
    k = clamp((lt - 2.2) / 2.6)
    terrace_close(fr, gt, camk(dict(zoom=1.1, x=40, y=40, ty=0), dict(zoom=1.18, x=0, y=40, ty=0), u_of(lt, d)), '1735', 'gold', ghost=('1811', eio(k)))
    if k > 0.6: loc_text(fr, lt - 4.0, ["THE SAME TERRACE", "1811"], start=0.2)
add(L('g11') - 0.3, L('g12') - 0.3, sh_terrace, 'same terrace')
def sh_illini(fr, lt, d, gt):
    terrace_close(fr, gt, camk(dict(zoom=0.9, x=60, y=40, ty=20), dict(zoom=0.95, x=-60, y=40, ty=20), u_of(lt, d)), '1735', 'dawn')
add(L('g12') - 0.3, L('g13') - 0.3, sh_illini, 'illinois tribe')
def sh_final(fr, lt, d, gt):
    land(fr, gt, camk(dict(zoom=0.88, ty=210, y=0), dict(zoom=0.76, ty=215, y=0), u_of(lt, d)), 'empty', 'dusk')
    tE = E('g13') - (L('g13') - 0.3)
    a = clamp((lt - tE - 0.4) / 1.4)
    center_text(fr, "CAHOKIA", None, a=a, y=500, size=170, spacing=0.25, band=True)
    fr.fade = clamp((d - lt) / 1.2)
add(L('g13') - 0.3, END, sh_final, 'they were called')

CREDITS = [
    ("CAHOKIA", 'Cinzel', 64, 0.97),
    ("the city that emptied", 'Cormorant Garamond', 40, 0.85),
    ("", None, 30, 0),
    ("SOURCES", 'Special Elite', 30, 0.9),
    ("H. M. Brackenridge, Views of Louisiana (1814); letter to Thomas Jefferson, 25 July 1813 (Founders Online)", 'Cormorant Garamond', 30, 0.85),
    ("National Park Service  ·  Cahokia Mounds State Historic Site  ·  Illinois State Museum", 'Cormorant Garamond', 30, 0.85),
    ("University of Illinois: Revealing Greater Cahokia; strife at Cahokia; Mound 72 burials (2016); Mythic Mississippi Project", 'Cormorant Garamond', 30, 0.85),
    ("Munoz et al., PNAS (2015)  ·  White et al., PNAS (2019)  ·  White et al., American Antiquity (2020)", 'Cormorant Garamond', 30, 0.85),
    ("Rankin et al., Geoarchaeology (2021)  ·  Mueller & Rankin, The Holocene (2024)  ·  Washington University in St. Louis", 'Cormorant Garamond', 30, 0.85),
    ("KGOU: Osage Nation reacquires Sugarloaf Mound (2025)", 'Cormorant Garamond', 30, 0.85),
    ("", None, 24, 0),
    ("Quotations of Caitlin Rankin and Natalie Mueller as reported by Washington University in St. Louis.", 'Cormorant Garamond', 28, 0.75),
    ("Illustrations are reconstructions, not photographs. Charts marked schematic are illustrative.", 'Cormorant Garamond', 28, 0.75),
    ("Narration: synthetic voice.", 'Cormorant Garamond', 28, 0.75),
]
def sh_end(fr, lt, d, gt):
    fr.cam = Cam(); fr.look = LOOKS['neutral']; fr.clear((0.012, 0.01, 0.01)); fr.vig = 1.3
    a = clamp((lt - 0.4) / 1.2) * clamp((d - lt) / 1.5)
    def fn(c):
        y = 200 - lt * 6
        for s_, fam, sz, al in CREDITS:
            if fam: text(c, s_, W / 2, y, fam, sz, (0.95, 0.92, 0.85, al * a), align=0.5, italic=(fam == 'Cormorant Garamond' and sz < 40) and False, spacing=0.1 if fam != 'Cormorant Garamond' else 0.0)
            y += sz * 1.75
    overlay(fr, fn)
add(END, TOTAL, sh_end, 'END credits')

def check():
    t = 0.0; bad = []
    for (t0, t1, fn, name) in SH:
        if abs(t0 - t) > 1e-6: bad.append((name, round(t, 2), round(t0, 2)))
        if t1 <= t0: bad.append((name, 'neg', round(t0, 2), round(t1, 2)))
        t = t1
    if abs(t - TOTAL) > 1e-6: bad.append(('END', t, TOTAL))
    return bad

if __name__ == '__main__':
    print(len(SH), 'shots', check())
