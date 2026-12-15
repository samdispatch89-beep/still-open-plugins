"""Maps: regional (Gulf to Cahokia), local (St. Louis across the river), and a hand-drawn plan of the city."""
from s_case import *
import json
INKM = (0.2, 0.13, 0.07)
WATER = (0.22, 0.32, 0.42)

def _load(name): return json.load(open(f'/home/claude/assets/{name}'))

GEO = {'gulf': (-100.5, -73.0, 24.0, 43.5, 2800), 'local': (-90.75, -89.55, 38.35, 39.02, 2800)}
MISS_UP = [(-87.6, 30.3), (-88.6, 30.2), (-89.3, 29.6), (-89.9, 29.95), (-90.6, 30.1), (-91.2, 30.45), (-91.45, 31.2), (-91.1, 32.0), (-90.95, 32.4), (-91.15, 33.4),
           (-90.75, 34.3), (-90.25, 34.9), (-90.05, 35.15), (-89.75, 35.8), (-89.55, 36.4), (-89.2, 37.0), (-89.45, 37.3), (-89.95, 37.85), (-90.25, 38.2), (-90.06, 38.66)]
PLACES = {'Cahokia': (-90.06, 38.66), 'St. Louis': (-90.2, 38.627), 'Gulf coast': (-88.6, 30.3), 'Sugarloaf Mound': (-90.2205, 38.5913)}

@C
def geo_map(key):
    lon0, lon1, lat0, lat1, w = GEO[key]
    k = math.cos(math.radians((lat0 + lat1) / 2)); h = int(w * (lat1 - lat0) / ((lon1 - lon0) * k))
    def P(lon, lat): return ((lon - lon0) / (lon1 - lon0) * w, (lat1 - lat) / (lat1 - lat0) * h)
    base = paper(w, h, 81 if key == 'gulf' else 82, base=(0.86, 0.79, 0.62), stain=0.35, edge=0.45)
    s, c = surface(w, h)
    def lines(gj, kinds=('LineString', 'MultiLineString')):
        for f in gj['features']:
            g = f['geometry']
            if g is None: continue
            ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
            for line in ls:
                if any(lon0 - 1 < p[0] < lon1 + 1 and lat0 - 1 < p[1] < lat1 + 1 for p in line): yield f, line
    if key == 'gulf':
        land = _load('land50.geojson')
        c.set_source_rgba(0.55, 0.45, 0.28, 0.3)
        for f in land['features']:
            g = f['geometry']; ps = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            for p in ps:
                ring = p[0]
                if max(pt[0] for pt in ring) < lon0 - 5 or min(pt[0] for pt in ring) > lon1 + 5: continue
                c.move_to(*P(*ring[0]))
                for pt in ring[1:]: c.line_to(*P(*pt))
                c.close_path()
        c.fill_preserve(); c.set_source_rgba(*INKM, 0.85); c.set_line_width(2.4); c.stroke()
        # sea hatching along the coast: soft blue wash
        st = _load('states50.geojson')
        c.set_source_rgba(0.3, 0.22, 0.12, 0.22); c.set_line_width(1.3); c.set_dash([8, 6])
        for f, line in lines(st):
            c.move_to(*P(*line[0]))
            for pt in line[1:]: c.line_to(*P(*pt))
            c.stroke()
        c.set_dash([])
    riv = _load('rivers10.geojson' if key == 'local' else 'rivers50.geojson')
    keep = ('Mississippi', 'Missouri', 'Illinois', 'Ohio', 'Tennessee', 'Arkansas', 'Red', 'Kaskaskia', 'Cumberland', 'Wabash', 'Alabama', 'Tombigbee', 'Meramec')
    for f, line in lines(riv):
        nm = f['properties'].get('name') or ''
        if key == 'gulf' and not any(kw in nm for kw in keep): continue
        sr = f['properties'].get('scalerank', 6) or 6
        lw = (13 if 'Mississippi' in nm else 7) if key == 'local' else max(1.8, 5.0 - sr * 0.45) * (1.4 if 'Mississippi' in nm else 1)
        c.set_source_rgba(*WATER, 0.85); c.set_line_width(lw); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(*P(*line[0]))
        for pt in line[1:]: c.line_to(*P(*pt))
        c.stroke()
    if key == 'local':
        lakes = _load('lakes50.geojson')
    c.set_source_rgba(*INKM, 0.16); c.set_line_width(1)
    step = 5 if key == 'gulf' else 0.25
    lon = math.floor(lon0 / step) * step
    while lon <= lon1: c.move_to(*P(lon, lat0)); c.line_to(*P(lon, lat1)); c.stroke(); lon += step
    lat = math.floor(lat0 / step) * step
    while lat <= lat1: c.move_to(*P(lon0, lat)); c.line_to(*P(lon1, lat)); c.stroke(); lat += step
    ink = to_np(s).astype(np.float32) / 255
    col = base.astype(np.float32) * (1 - ink[..., 3:4]) + ink[..., :3] * 255
    return Img(opaque(np.clip(col, 0, 255).astype(np.uint8))), P, (w, h)

def _on_desk(fr, cam, img, w, h, fit=(1720, 960)):
    fr.cam = cam; fr.look = LOOKS['paper']; fr.clear((0.02, 0.015, 0.01))
    fr.layer(desk_img(), z=1.05, gain=(0.6, 0.6, 0.6))
    sc = min(fit[0] / w, fit[1] / h)
    fr.layer(Img(shadow_of(np.dstack([np.zeros((h, w, 3), np.uint8), np.full((h, w), 255, np.uint8)]), 20, 0.7)), z=1.0, wx=16, wy=24, k=sc)
    fr.layer(img, z=1.0, k=sc)
    lamp_pool(fr, 700, 330, 1500 * cam.zoom, 0.55)
    fr.bloom = 0.2; fr.bthr = 210; fr.vig = 1.2
    return sc

def map_scene(fr, gt, cam, key, draw=None):
    """draw(c, S, zz): S(lon, lat) -> screen xy; zz = screen px per map px."""
    img, P, (w, h) = geo_map(key)
    sc = _on_desk(fr, cam, img, w, h)
    def S(lon, lat):
        x, y = P(lon, lat); return fr.project((x - w / 2) * sc, (y - h / 2) * sc, 1.0)
    if draw:
        s, c = surface(W, H); draw(c, S, sc * cam.zoom); fr.screen_layer(to_np(s))

def label(c, s_, x, y, size, a=1.0, col=INKM, italic=True, family='Cormorant Garamond', align=0.0):
    text(c, s_, x, y, family, size, (*col, a), italic=italic, align=align)

def dot(c, x, y, r, a=1.0, col=INKM):
    c.new_path(); c.set_source_rgba(*col, a); c.arc(x, y, r, 0, 2 * math.pi); c.fill()

def route(c, pts, prog, col=(0.6, 0.1, 0.06), lw=6, dash=(20, 14), a=1.0):
    if prog <= 0: return
    seg_ = []
    for i in range(len(pts) - 1):
        for k in range(30): t = k / 30; seg_.append((lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)))
    seg_.append(pts[-1])
    n = max(2, int(len(seg_) * clamp(prog)))
    c.set_source_rgba(*col, a); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_dash(list(dash)); c.move_to(*seg_[0])
    for p in seg_[1:n]: c.line_to(*p)
    c.stroke(); c.set_dash([])
    c.arc(*seg_[n - 1], lw * 1.3, 0, 2 * math.pi); c.fill()

# ------------------------------------------------------------ the city plan (metres from the great mound: x east, y south)
PW, PH, PS = 3200, 2100, 2.0     # plan px, metres per px
def pm(x, y): return (PW / 2 + x / PS - 200, PH / 2 + y / PS - 150)

# approximate layout (schematic)
PLAZA = [(-200, 160), (230, 160), (250, 560), (-220, 580)]
WALL = [(-470, -260), (420, -270), (450, 140), (420, 620), (-460, 640), (-500, 150)]
M72 = (-30, 860); WOODHENGE = (-860, 40)
@C
def plan_mounds():
    rng = np.random.default_rng(120); out = []
    fixed = [((-70, 600), 'cone', 26), ((60, 610), 'platform', 30), (M72, 'ridge', 24), ((600, -40), 'platform', 30), ((640, 260), 'platform', 26)]
    out += fixed
    while len(out) < 119:
        r = abs(rng.normal(0, 1100)); a = rng.uniform(0, 2 * math.pi)
        x, y = math.cos(a) * r * 1.25, math.sin(a) * r * 0.85
        if abs(x) < 280 and abs(y) < 260: continue
        if -260 < x < 280 and 140 < y < 600: continue
        if not (-2300 < x < 2400 and -1300 < y < 1500): continue
        out.append(((x, y), ['platform', 'cone', 'ridge'][int(rng.integers(0, 3))], rng.uniform(12, 26)))
    return out

@C
def plan_houses():
    rng = np.random.default_rng(121); out = []
    for cx, cy, n, sp in [(-380, -60, 60, 140), (380, 330, 70, 150), (-420, 420, 60, 140), (500, -200, 50, 160), (-900, -500, 60, 220), (900, 700, 60, 220), (-1100, 600, 50, 200)]:
        for i in range(n):
            out.append((cx + rng.normal(0, sp), cy + rng.normal(0, sp * 0.8), rng.uniform(0, math.pi)))
    return out

@C
def plan_base():
    w, h = PW, PH
    base = paper(w, h, 83, base=(0.87, 0.81, 0.66), stain=0.3, edge=0.45)
    s, c = surface(w, h)
    # Cahokia Creek north of the mound; Horseshoe Lake to the north-west
    c.set_source_rgba(*WATER, 0.7); c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND)
    pts = [pm(-2600, -520), pm(-1500, -420), pm(-700, -560), pm(0, -440), pm(700, -520), pm(1500, -380), pm(2600, -470)]
    c.move_to(*pts[0])
    for i in range(1, len(pts)): c.curve_to(*pts[i - 1], *pts[i - 1], *pts[i]) if False else c.line_to(*pts[i])
    c.stroke()
    lx, ly = pm(-1800, -1050)
    c.save(); c.translate(lx, ly); c.rotate(-0.4); c.scale(420 / PS, 150 / PS)
    c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(*WATER, 0.45); c.fill_preserve(); c.set_source_rgba(*WATER, 0.8); c.set_line_width(3); c.stroke()
    # grand plaza
    c.set_source_rgba(0.72, 0.62, 0.44, 0.45); poly(c, [pm(*p) for p in PLAZA]); c.fill_preserve()
    c.set_source_rgba(*INKM, 0.5); c.set_line_width(2); c.set_dash([10, 8]); c.stroke(); c.set_dash([])
    # the great mound: main body + first terrace
    c.set_source_rgba(*INKM, 0.85)
    poly(c, [pm(-118, -145), pm(118, -145), pm(118, 95), pm(-118, 95)]); c.fill()
    poly(c, [pm(-110, 95), pm(40, 95), pm(40, 150), pm(-110, 150)]); c.fill()
    c.set_source_rgba(0.87, 0.81, 0.66, 1); c.set_line_width(2)
    poly(c, [pm(-95, -125), pm(95, -125), pm(95, 75), pm(-95, 75)]); c.stroke()
    ink = to_np(s).astype(np.float32) / 255
    col = base.astype(np.float32) * (1 - ink[..., 3:4]) + ink[..., :3] * 255
    return Img(opaque(np.clip(col, 0, 255).astype(np.uint8)))

def site(fr, gt, cam, draw=None):
    """draw(c, S, zz) with S(x_m, y_m) -> screen xy."""
    sc = _on_desk(fr, cam, plan_base(), PW, PH)
    def S(x, y):
        px_, py_ = pm(x, y); return fr.project((px_ - PW / 2) * sc, (py_ - PH / 2) * sc, 1.0)
    zz = sc * cam.zoom / PS   # screen px per metre
    if draw:
        s, c = surface(W, H); draw(c, S, zz); fr.screen_layer(to_np(s))

def draw_mounds(c, S, zz, k=1.0, col=INKM):
    ms = plan_mounds(); n = int(len(ms) * clamp(k))
    for i, ((x, y), kind, r) in enumerate(ms[:n]):
        p = S(x, y); rr = max(2.5, r * zz)
        c.set_source_rgba(*col, 0.85); c.new_path()
        if kind == 'cone': c.arc(p[0], p[1], rr, 0, 2 * math.pi)
        elif kind == 'ridge': c.save(); c.translate(*p); c.scale(rr * 1.8, rr * 0.7); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        else: c.rectangle(p[0] - rr, p[1] - rr * 0.8, rr * 2, rr * 1.6)
        c.fill()
    return n + 1  # + the great mound

def draw_wall(c, S, zz, prog=1.0, n_builds=1, col=(0.55, 0.1, 0.06), lw=None, bastions=True):
    pts = [S(*p) for p in WALL + [WALL[0]]]
    for b in range(n_builds):
        off = b * 3
        q = [(x + off, y + off) for x, y in pts]
        a = 0.95 if b == n_builds - 1 else 0.35
        route(c, q, prog if b == n_builds - 1 else 1.0, col=col, lw=lw or max(3, 5 * zz * 6), dash=(1, 0), a=a)
    if bastions and prog >= 1:
        for i in range(len(WALL)):
            a_, b_ = WALL[i], WALL[(i + 1) % len(WALL)]
            L = math.hypot(b_[0] - a_[0], b_[1] - a_[1]); n = int(L / 70)
            for k in range(1, n):
                t = k / n; p = S(lerp(a_[0], b_[0], t), lerp(a_[1], b_[1], t)); r = max(2.5, 9 * zz)
                c.set_source_rgba(*col, 0.95); c.rectangle(p[0] - r, p[1] - r, 2 * r, 2 * r); c.fill()

def draw_houses(c, S, zz, k=1.0, hit=0.0):
    hs = plan_houses(); n = int(len(hs) * clamp(k))
    for i, (x, y, a) in enumerate(hs[:n]):
        p = S(x, y); r = max(1.6, 6 * zz)
        on_wall = _near_wall(x, y)
        if on_wall and hit > 0: c.set_source_rgba(0.75 * hit + 0.2 * (1 - hit), 0.12, 0.08, 0.95)
        else: c.set_source_rgba(*INKM, 0.6)
        c.save(); c.translate(*p); c.rotate(a); c.rectangle(-r, -r * 0.7, 2 * r, 1.4 * r); c.restore(); c.fill()

@C
def _wall_segs(): return [(WALL[i], WALL[(i + 1) % len(WALL)]) for i in range(len(WALL))]
def _near_wall(x, y, d=26):
    for (a, b) in _wall_segs():
        ax, ay = a; bx, by = b; t = clamp(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))
        if math.hypot(x - (ax + t * (bx - ax)), y - (ay + t * (by - ay))) < d: return True
    return False

def area_outline(c, S, k=1.0, col=(0.55, 0.1, 0.06)):
    """About six square miles: dashed oval around the mound field."""
    if k <= 0: return
    pts = []
    for i in range(121):
        a = -math.pi / 2 + 2 * math.pi * i / 120 * k
        pts.append(S(math.cos(a) * 2700 + 80, math.sin(a) * 1830 + 100))
    c.set_source_rgba(*col, 0.85); c.set_line_width(4); c.set_dash([16, 12]); c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.stroke(); c.set_dash([])
