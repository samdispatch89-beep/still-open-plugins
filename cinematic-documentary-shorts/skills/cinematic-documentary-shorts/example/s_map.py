"""Parchment maps with animated routes."""
from art import *
import json
import s_docs
C = functools.lru_cache(None)

def _load(name):
    return json.load(open(f'/home/claude/assets/{name}'))

@C
def map_img(key):
    if key == 'east':
        lon0, lon1, lat0, lat1, w = -81.5, -70.5, 35.8, 42.2, 2400
    else:
        lon0, lon1, lat0, lat1, w = -105, 20, 30, 74, 2600
    k = math.cos(math.radians((lat0 + lat1) / 2))
    h = int(w * (lat1 - lat0) / ((lon1 - lon0) * k))
    def P(lon, lat): return ((lon - lon0) / (lon1 - lon0) * w, (lat1 - lat) / (lat1 - lat0) * h)
    base = s_docs.paper(w, h, 77 if key == 'east' else 78, base=(0.86, 0.79, 0.62), stain=0.35, edge=0.45)
    land = _load('land50.geojson'); lakes = _load('lakes50.geojson')
    s, c = surface(w, h)
    def polys(gj):
        for f in gj['features']:
            g = f['geometry']
            ps = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
            for p in ps:
                for ring in p[:1]:
                    xs = [pt[0] for pt in ring]; ys = [pt[1] for pt in ring]
                    if max(xs) < lon0 - 5 or min(xs) > lon1 + 5 or max(ys) < lat0 - 5 or min(ys) > lat1 + 5: continue
                    yield ring
    # land fill + coast hatching
    c.set_source_rgba(0.55, 0.45, 0.28, 0.35)
    for ring in polys(land):
        c.move_to(*P(*ring[0]))
        for pt in ring[1:]: c.line_to(*P(*pt))
        c.close_path()
    c.fill_preserve(); c.set_source_rgba(0.25, 0.18, 0.1, 0.85); c.set_line_width(2.2); c.stroke()
    c.set_source_rgba(0.86, 0.79, 0.62, 1)
    for ring in polys(lakes):
        c.move_to(*P(*ring[0]))
        for pt in ring[1:]: c.line_to(*P(*pt))
        c.close_path()
    c.fill_preserve(); c.set_source_rgba(0.25, 0.18, 0.1, 0.7); c.set_line_width(1.5); c.stroke()
    if key == 'east':
        st = _load('states50.geojson')
        c.set_source_rgba(0.3, 0.22, 0.12, 0.35); c.set_line_width(1.5); c.set_dash([8, 6])
        for f in st['features']:
            g = f['geometry']; ls = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
            for line in ls:
                if not any(lon0 < p[0] < lon1 and lat0 < p[1] < lat1 for p in line): continue
                c.move_to(*P(*line[0]))
                for pt in line[1:]: c.line_to(*P(*pt))
                c.stroke()
        c.set_dash([])
    # graticule
    c.set_source_rgba(0.3, 0.22, 0.12, 0.18); c.set_line_width(1)
    step = 2 if key == 'east' else 10
    for lon in range(int(lon0) // step * step, int(lon1) + step, step):
        c.move_to(*P(lon, lat0)); c.line_to(*P(lon, lat1)); c.stroke()
    for lat in range(int(lat0) // step * step, int(lat1) + step, step):
        c.move_to(*P(lon0, lat)); c.line_to(*P(lon1, lat)); c.stroke()
    ink = to_np(s).astype(np.float32) / 255
    col = base.astype(np.float32) * (1 - ink[..., 3:4]) + ink[..., :3] * 255
    img = np.clip(col, 0, 255).astype(np.uint8)
    return Img(opaque(img)), P, (w, h)

PLACES_E = {'Richmond': (-77.43, 37.54), 'Baltimore': (-76.61, 39.29), 'Philadelphia': (-75.16, 39.95), 'New York': (-74.0, 40.71)}
PLACES_N = {'Norway': (8.0, 60.5), 'Sweden': (15.0, 59.5), 'Greenland': (-45, 64), 'Vinland': (-55.5, 51.6), 'Kensington, Minn.': (-95.7, 45.8)}

def route_pts(P, pts, n=200):
    xy = [P(*p) for p in pts]
    out = []
    for i in range(len(xy) - 1):
        for k in range(n // (len(xy) - 1)):
            u = k / (n // (len(xy) - 1)); out.append((xy[i][0] + (xy[i + 1][0] - xy[i][0]) * u, xy[i][1] + (xy[i + 1][1] - xy[i][1]) * u))
    out.append(xy[-1]); return out

def map_scene(fr, t, cam, key, routes=(), labels=(), title=None, extra=None):
    """routes: list of (points lonlat, progress 0..1, dashed, color). labels: list of (name, alpha)."""
    img, P, (w, h) = map_img(key)
    fr.cam = cam; fr.look = LOOKS['paper']
    fr.clear((0.02, 0.015, 0.01))
    fr.layer(s_docs.desk_img(), z=1.05, gain=(0.6, 0.6, 0.6))
    s, c = surface(w, h)
    for (pts, prog, dashed, col) in routes:
        rp = route_pts(P, pts)
        n = int(len(rp) * clamp(prog))
        if n < 2: continue
        c.set_source_rgba(*col); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if dashed: c.set_dash([22, 16])
        else: c.set_dash([])
        c.move_to(*rp[0])
        for p in rp[1:n]: c.line_to(*p)
        c.stroke()
        hx, hy = rp[n - 1]
        c.set_dash([]); c.arc(hx, hy, 11, 0, 2 * math.pi); c.fill()
    places = PLACES_E if key == 'east' else PLACES_N
    for (name, a) in labels:
        if a <= 0: continue
        x, y = P(*places[name])
        c.set_source_rgba(0.15, 0.08, 0.05, a); c.arc(x, y, 9, 0, 2 * math.pi); c.fill()
        text(c, name, x + 18, y - 14, 'Cormorant Garamond', 46 if key == 'east' else 52, (0.15, 0.08, 0.05, a), italic=True)
    if title:
        text(c, title, w / 2, 110, 'Cinzel', 64, (0.2, 0.12, 0.06, 0.9), align=0.5, spacing=0.12)
    if extra: extra(c, P)
    ov = to_np(s)
    sc = min(1720 / w, 960 / h)
    fr.layer(Img(s_docs.shadow_of(np.dstack([np.zeros((h, w, 3), np.uint8), np.full((h, w), 255, np.uint8)]), 20, 0.7)), z=1.0, wx=16, wy=24, k=sc)
    fr.layer(img, z=1.0, k=sc)
    fr.layer(Img(ov), z=1.0, k=sc)
    s_docs.lamp_pool(fr, 640, 330, 1500 * cam.zoom, 0.6)
    fr.bloom = 0.2; fr.bthr = 210; fr.vig = 1.2
    return P, sc, (w, h)
