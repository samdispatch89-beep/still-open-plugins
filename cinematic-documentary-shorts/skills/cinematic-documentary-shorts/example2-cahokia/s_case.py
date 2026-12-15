"""Case materials: desk, papers, index cards, suspect cards, cork board, quote cards, charts, plans."""
from art2 import *
C = functools.lru_cache(None)
INK = (0.13, 0.1, 0.08, 0.95)
RED = (0.62, 0.08, 0.06, 0.9)
BLUEP = (0.15, 0.25, 0.45, 0.85)
GREEN = (0.12, 0.35, 0.18, 0.9)

# ------------------------------------------------------------ desk + paper (from the Coat/Stone/Head toolkit)
@C
def desk_img():
    w, h = 3400, 2200
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = fbm(w // 2, h // 2, 5, 501, 3); n = cv2.resize(n, (w, h))
    grain = np.sin(xx / 5 + n * 18 + np.sin(yy / 300) * 3) * 0.5 + 0.5
    g2 = cv2.resize(fbm(w // 4, h // 4, 4, 502, 40), (w, h))
    v = 0.15 + 0.025 * grain + 0.05 * n + 0.03 * g2
    col = np.stack([v * 0.55, v * 0.75, v * 1.0], -1)
    return Img(opaque(np.clip(col * 255, 0, 255).astype(np.uint8)))

@C
def cork_img():
    w, h = 3400, 2200
    n = cv2.resize(fbm(w // 4, h // 4, 5, 611, 6), (w, h)); rng = np.random.default_rng(3)
    sp = rng.random((h // 2, w // 2)).astype(np.float32); sp = cv2.resize(sp, (w, h), interpolation=cv2.INTER_NEAREST)
    v = 0.34 + 0.1 * n + 0.08 * (sp > 0.82) - 0.07 * (sp < 0.1)
    col = np.stack([v * 0.42, v * 0.62, v * 0.86], -1)
    return Img(opaque(np.clip(col * 255, 0, 255).astype(np.uint8)))

def lamp_pool(fr, x, y, r, k=1.0, col=(1.0, 0.85, 0.65)):
    fr.layer(Img(glow_img(512, col, 1.4)), screen=True, wx=x - W / 2, wy=y - H / 2, k=r / 256, mode=1, opacity=0.55 * k)

def shadow_of(img, blur=14, k=0.6):
    a = img[..., 3].astype(np.float32) / 255
    a = cv2.GaussianBlur(a, (0, 0), blur)
    return rgba_from(a * k, (0, 0, 0))

class Doc:
    """A paper sheet with content drawn by fn(ctx, progress)."""
    def __init__(self, w, h, fn, seed=1, base=(0.86, 0.8, 0.66), torn=4, stain=0.25, edge=0.35):
        self.w, self.h, self.fn, self.seed = w, h, fn, seed
        self.bg = paper(w, h, seed, base=base, stain=stain, edge=edge)
        self.alpha = torn_alpha(w, h, seed, torn)
        self.cache = {}
        self.shadow = Img(shadow_of(bgr_premult(self.bg, self.alpha), 16, 0.7))
    def render(self, prog=1.0):
        key = round(prog, 3)
        if key in self.cache: return self.cache[key]
        s, c = surface(self.w, self.h)
        self.fn(c, prog)
        ink = to_np(s).astype(np.float32) / 255
        bg = self.bg.astype(np.float32)
        a = ink[..., 3:4]
        col = bg * (1 - a) + ink[..., :3] * 255
        im = Img(bgr_premult(np.clip(col, 0, 255).astype(np.uint8), self.alpha))
        if len(self.cache) > 6: self.cache.pop(next(iter(self.cache)))
        self.cache[key] = im
        return im

def place(fr, doc, prog, x, y, rot=0.0, k=1.0, z=1.0, shadow=True, gain=(1, 1, 1), opacity=1.0):
    im = doc.render(prog)
    if shadow: fr.layer(doc.shadow, z=z, wx=x + 14, wy=y + 22, rot=rot, k=k * 1.02, opacity=opacity)
    fr.layer(im, z=z, wx=x, wy=y, rot=rot, k=k, gain=gain, opacity=opacity)

def desk(fr, cam, look='paper', lamp=(560, 300), lamp_r=1300, cork=False):
    fr.cam = cam; fr.look = LOOKS[look]
    fr.clear((0.02, 0.015, 0.01))
    fr.layer(cork_img() if cork else desk_img(), z=1.05, gain=(0.75, 0.75, 0.75) if not cork else (0.85, 0.8, 0.75))
    lamp_pool(fr, *fr.project(lamp[0] - W / 2, lamp[1] - H / 2, 1.05), lamp_r * cam.zoom, 0.9)
    fr.bloom = 0.25; fr.bthr = 200; fr.vig = 1.25

def handwriting(c, lines, x, y, size, prog, lh=1.45, family='Homemade Apple', color=INK):
    total = sum(len(l) for l in lines); n = prog * total
    font(c, family, size)
    for i, line in enumerate(lines):
        yy = y + i * size * lh
        if n <= 0: break
        if n >= len(line):
            c.set_source_rgba(*color); c.move_to(x, yy); c.show_text(line); n -= len(line); continue
        k = int(n); frac = n - k
        part = line[:k]; wpart = c.text_extents(part)[4] if part else 0
        wch = c.text_extents(line[:k + 1])[4] - wpart
        c.save(); c.rectangle(x - 20, yy - size * 2, wpart + wch * frac + 20, size * 3.2); c.clip()
        c.set_source_rgba(*color); c.move_to(x, yy); c.show_text(line); c.restore(); n = 0

def greek(c, x, y, w, lines, lh=26, th=9, seed=0, color=(0.15, 0.12, 0.1, 0.55)):
    rng = np.random.default_rng(seed); c.set_source_rgba(*color)
    for i in range(lines):
        xx = x
        L = w if i < lines - 1 else w * rng.uniform(0.3, 0.8)
        while xx < x + L:
            ww = rng.uniform(18, 70); c.rectangle(xx, y + i * lh, min(ww, x + L - xx), th); c.fill(); xx += ww + rng.uniform(7, 12)

def scribble(c, x, y, w, lines, lh=46, seed=0, color=(0.13, 0.1, 0.08, 0.75), amp=7):
    """Illegible handwriting lines (no real words)."""
    rng = np.random.default_rng(seed); c.set_source_rgba(*color); c.set_line_width(2.0)
    for i in range(lines):
        xx = x + (rng.uniform(40, 90) if i == 0 else 0); L = w if i < lines - 1 else w * rng.uniform(0.35, 0.7)
        yy = y + i * lh
        while xx < x + L:
            wl = rng.uniform(40, 120); n = int(wl / 7)
            c.move_to(xx, yy)
            for k in range(n):
                c.line_to(xx + wl * (k + 0.5) / n, yy - amp * (rng.random() * 1.3 if k % 2 else -0.2) - (amp * 1.6 if rng.random() < 0.12 else 0))
            c.stroke(); xx += wl + rng.uniform(12, 22)

def stamp(c, s, x, y, k, size=56, rot=-0.15, color=RED, box=True):
    if k <= 0: return
    c.save(); c.translate(x, y); c.rotate(rot); sc = 1 + 1.2 * (1 - eout(k)); c.scale(sc, sc)
    tw = text_width(c, s, 'Special Elite', size)
    col = (color[0], color[1], color[2], color[3] * min(1, k * 1.5))
    if box:
        c.set_source_rgba(*col); c.set_line_width(size * 0.09)
        c.rectangle(-tw / 2 - size * 0.35, -size * 1.0, tw + size * 0.7, size * 1.35); c.stroke()
    text(c, s, 0, 0, 'Special Elite', size, col, align=0.5)
    c.restore()

def typed(c, lines, x, y, prog, size=34, lh=1.6, family='Special Elite', color=INK):
    """Typewriter reveal: prog = characters typed."""
    n = prog
    for i, (l) in enumerate(lines):
        if n <= 0: break
        text(c, l, x, y + i * size * lh, family, size, color, upto=n); n -= len(l)

def underline(c, x0, x1, y, k, color=RED, w=4, wobble=0.0):
    if k <= 0: return
    c.set_source_rgba(*color); c.set_line_width(w); c.move_to(x0, y)
    n = 12
    for i in range(1, n + 1):
        t = i / n * k; c.line_to(x0 + (x1 - x0) * t, y + wobble * math.sin(t * 9))
    c.stroke()

# ------------------------------------------------------------ Brackenridge
@C
def title_page():
    def fn(c, p):
        L = [("VIEWS", 64, 0.2), ("OF", 30, 0.1), ("LOUISIANA;", 64, 0.15), ("TOGETHER WITH A", 26, 0.15), ("JOURNAL", 52, 0.2),
             ("OF A", 24, 0.1), ("VOYAGE UP THE MISSOURI RIVER,", 30, 0.05), ("IN 1811.", 30, 0.1)]
        y = 150
        for s_, sz, sp in L:
            y += sz * 1.12; text(c, s_, 450, y, 'Old Standard TT', sz, INK, align=0.5, spacing=sp); y += sz * 0.42
        c.set_source_rgba(*INK); c.rectangle(330, y - 10, 240, 2); c.fill(); y += 50
        text(c, "BY H. M. BRACKENRIDGE, Esq.", 450, y, 'Old Standard TT', 28, INK, align=0.5, spacing=0.05); y += 110
        c.rectangle(380, y - 40, 140, 1.5); c.fill()
        text(c, "PITTSBURGH:", 450, y + 40, 'Old Standard TT', 26, INK, align=0.5, spacing=0.1)
        text(c, "1814.", 450, y + 90, 'Old Standard TT', 28, INK, align=0.5)
    return Doc(900, 1300, fn, seed=31, base=(0.88, 0.83, 0.71), stain=0.35, torn=2)

Q1 = ["What a stupendous pile of earth! To heap up", "such a mass must have required years, and", "the labors of thousands."]
Q2 = ["I concluded, that a very populous town", "had once existed here"]
@C
def book_page():
    """prog 0..1 underline Q1, 1..2 underline Q2."""
    def fn(c, p):
        text(c, "VIEWS OF LOUISIANA.", 520, 80, 'Old Standard TT', 22, INK, align=0.5, spacing=0.12)
        text(c, "187", 960, 80, 'Old Standard TT', 22, INK, align=1.0)
        greek(c, 90, 130, 860, 6, lh=40, th=12, seed=41)
        y = 130 + 6 * 40 + 22
        for i, l in enumerate(Q1): text(c, l, 90, y + i * 40, 'Old Standard TT', 31, INK, italic=False)
        underline(c, 88, 940, y + 8, seg(p, 0.0, 0.4), w=3); underline(c, 88, 920, y + 48, seg(p, 0.35, 0.75), w=3); underline(c, 88, 420, y + 88, seg(p, 0.7, 1.0), w=3)
        y2 = y + 3 * 40 + 22
        greek(c, 90, y2, 860, 9, lh=40, th=12, seed=42)
        y3 = y2 + 9 * 40 + 24
        for i, l in enumerate(Q2): text(c, l, 90, y3 + i * 40, 'Old Standard TT', 31, INK)
        underline(c, 88, 870, y3 + 8, seg(p, 1.0, 1.6), w=3); underline(c, 88, 420, y3 + 48, seg(p, 1.55, 2.0), w=3)
        greek(c, 90, y3 + 2 * 40 + 22, 860, 5, lh=40, th=12, seed=43)
    return Doc(1060, 1500, fn, seed=32, base=(0.88, 0.83, 0.7), stain=0.3, torn=2)
BOOK_Q1_Y = 130 + 6 * 40 + 22
BOOK_Q2_Y = BOOK_Q1_Y + 3 * 40 + 22 + 9 * 40 + 24

@C
def newspaper_1811():
    def fn(c, p):
        c.set_source_rgba(*INK); c.rectangle(40, 60, 920, 3); c.fill(); c.rectangle(40, 150, 920, 2); c.fill()
        text(c, "ST. LOUIS,", 500, 125, 'Old Standard TT', 46, INK, align=0.5, spacing=0.12)
        for col_ in range(3): greek(c, 50 + col_ * 310, 190, 280, 26, lh=30, th=10, seed=col_ + 13)
        c.set_source_rgba(0.86, 0.81, 0.68, 1); c.rectangle(350, 380, 300, 330); c.fill()
        text(c, "ANTIQUITIES.", 500, 420, 'Old Standard TT', 30, INK, align=0.5, bold=True, spacing=0.12)
        greek(c, 360, 450, 280, 8, lh=30, th=10, seed=19)
        if p > 0:
            c.set_source_rgba(0.62, 0.1, 0.06, 0.75); c.set_line_width(4)
            c.save(); c.translate(500, 545); c.scale(185, 200); c.arc(0, 0, 1, -1.6, -1.6 + 2 * math.pi * min(1, p)); c.restore(); c.stroke()
    return Doc(1000, 1000, fn, seed=33, base=(0.84, 0.79, 0.66), stain=0.35)

@C
def letter_1813():
    def fn(c, p):
        handwriting(c, ["July 25th 1813."], 560, 120, 30, clamp(p * 4))
        handwriting(c, ["Sir,"], 90, 220, 32, clamp(p * 4 - 0.6))
        k = clamp(p * 1.6 - 0.15)
        scribble(c, 90, 300, 880, int(1 + k * 6), lh=56, seed=5)
        if p > 0.55:
            text(c, "which attracted no notice", 140, 300 + 6 * 56 + 8, 'Homemade Apple', 30, INK)
            underline(c, 300, 730, 300 + 6 * 56 + 24, seg(p, 0.8, 1.0), w=3.5, wobble=1.5)
        if p > 0.7: scribble(c, 90, 300 + 8 * 56, 880, 4, lh=56, seed=6)
        text(c, "To Thomas Jefferson", 90, 1260, 'Old Standard TT', 26, (0.2, 0.15, 0.1, 0.7), italic=True)
    return Doc(1060, 1360, fn, seed=34, base=(0.9, 0.86, 0.74), stain=0.3)

# ------------------------------------------------------------ cards
def card_base(c, w, h, title, kick=None, lines=True):
    if lines:
        c.set_source_rgba(0.6, 0.15, 0.12, 0.5); c.rectangle(0, 100, w, 3); c.fill()
        for i in range(int((h - 160) / 54)): c.set_source_rgba(0.3, 0.45, 0.6, 0.3); c.rectangle(0, 160 + i * 54, w, 2); c.fill()
    if kick: text(c, kick, 50, 62, 'Special Elite', 26, (0.55, 0.12, 0.1, 0.9), spacing=0.15)
    if title: text(c, title, w - 50, 62, 'Special Elite', 26, INK, align=1.0, spacing=0.1)

def icon_river(c, x, y, s, rise=0.0):
    c.set_source_rgba(*INK); c.set_line_width(3)
    for i in range(5):
        yy = y + i * s * 0.16 - rise * s * 0.25
        c.move_to(x - s * 0.5, yy)
        for k in range(9): c.curve_to(x - s * 0.5 + s * (k + 0.33) / 9, yy - s * 0.04, x - s * 0.5 + s * (k + 0.66) / 9, yy + s * 0.04, x - s * 0.5 + s * (k + 1) / 9, yy)
        c.stroke()
    c.set_line_width(4); c.move_to(x + s * 0.62, y + s * 0.6); c.line_to(x + s * 0.62, y - s * 0.3); c.stroke()
    poly(c, [(x + s * 0.55, y - s * 0.22), (x + s * 0.62, y - s * 0.36), (x + s * 0.69, y - s * 0.22)]); c.fill()

def icon_forest(c, x, y, s):
    c.set_source_rgba(*INK)
    for i, dx in enumerate((-0.42, -0.12)):
        tree(c, x + dx * s, y + s * 0.5, s * 0.85, 7 + i)
    stump(c, x + s * 0.28, y + s * 0.5, s * 0.12)
    c.save(); c.translate(x + s * 0.55, y + s * 0.38); c.rotate(-0.5)
    c.rectangle(-s * 0.012, -s * 0.28, s * 0.024, s * 0.3); c.fill(); c.rectangle(-s * 0.05, -s * 0.3, s * 0.1, s * 0.07); c.fill(); c.restore()
    c.set_line_width(2.5); c.move_to(x - s * 0.65, y + s * 0.5); c.line_to(x + s * 0.75, y + s * 0.5); c.stroke()

def icon_sky(c, x, y, s):
    c.set_source_rgba(*INK); c.set_line_width(3)
    c.new_path(); c.arc(x, y - s * 0.12, s * 0.16, 0, 2 * math.pi); c.stroke()
    for i in range(12):
        a = i * math.pi / 6; c.move_to(x + math.cos(a) * s * 0.22, y - s * 0.12 + math.sin(a) * s * 0.22); c.line_to(x + math.cos(a) * s * 0.32, y - s * 0.12 + math.sin(a) * s * 0.32); c.stroke()
    c.set_line_width(2.5); c.move_to(x - s * 0.7, y + s * 0.42); c.line_to(x + s * 0.7, y + s * 0.42); c.stroke()
    rng = np.random.default_rng(4)
    for i in range(7):  # cracks
        x0 = x + rng.uniform(-0.6, 0.6) * s; c.move_to(x0, y + s * 0.42)
        c.line_to(x0 + rng.uniform(-0.06, 0.06) * s, y + s * 0.5); c.line_to(x0 + rng.uniform(-0.1, 0.1) * s, y + s * 0.58); c.stroke()
    for i, dx in enumerate((-0.5, 0.5)): corn(c, x + dx * s, y + s * 0.42, s * 0.42, i, wilt=0.8)

SUSPECTS = [("THE RIVER", "a great flood", "2015 · lake mud", icon_river),
            ("THE FOREST", "felled trees, eroded hills", "1993 idea · tested 2021", icon_forest),
            ("THE SKY", "drier summers, failed corn", "2019 · tested 2024", icon_sky)]

def suspect_card(i, front=True):
    name, what, tested, icon = SUSPECTS[i]
    def fn(c, p):
        card_base(c, 900, 560, f"No. {i + 1}", "SUSPECT")
        if p < 0.0: return
        icon(c, 200, 300, 200)
        text(c, name, 380, 240, 'Special Elite', 52, INK, spacing=0.06)
        text(c, what, 380, 310, 'Special Elite', 28, INK)
        text(c, tested, 380, 372, 'Special Elite', 26, (0.3, 0.25, 0.2, 0.9))
        stamp(c, "NOT PROVEN", 610, 470, p, 46, -0.1)
    return Doc(900, 560, fn, seed=40 + i, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)
SUSPECT_DOCS = [None, None, None]
def suspect(i):
    if SUSPECT_DOCS[i] is None: SUSPECT_DOCS[i] = suspect_card(i)
    return SUSPECT_DOCS[i]

def note_card(kick, title, lines, stamp_txt=None, stamp_col=RED, seed=50, w=1000, h=620, size=32, stamp_at=(0.55, 0.85), stamp_size=48):
    """prog: 0..1 typing, then stamp (prog in stamp_at window)."""
    total = sum(len(l) for l in lines)
    def fn(c, p):
        card_base(c, w, h, title, kick)
        typed(c, lines, 60, 200, p * total / 0.5 if p < 0.5 else total + 1, size=size, lh=1.68)
        if stamp_txt: stamp(c, stamp_txt, w * 0.6, h - 80, seg(p, *stamp_at), stamp_size, -0.08, stamp_col)
    return Doc(w, h, fn, seed=seed, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

def quote_card(lines, who, role, seed=60, w=1300, h=700):
    total = sum(len(l) for l in lines)
    def fn(c, p):
        text(c, "“", 70, 190, 'Playfair Display', 160, (0.55, 0.12, 0.1, 0.8))
        n = p * total
        for i, l in enumerate(lines):
            if n <= 0: break
            text(c, l, 150, 200 + i * 66, 'Special Elite', 40, INK, upto=n); n -= len(l)
        if p >= 0.999:
            c.set_source_rgba(*INK); c.rectangle(150, 230 + len(lines) * 66, 60, 2); c.fill()
            text(c, who, 230, 240 + len(lines) * 66, 'Special Elite', 32, INK)
            text(c, role, 230, 290 + len(lines) * 66, 'Special Elite', 26, (0.35, 0.3, 0.25, 0.9))
    return Doc(w, h, fn, seed=seed, base=(0.92, 0.89, 0.8), torn=2, stain=0.15)

# ------------------------------------------------------------ evidence specific
@C
def mound72_plan():
    """Excavation plan: pits as outlines, people as small abstract marks (no remains drawn). prog reveals."""
    rng = np.random.default_rng(72)
    pits = [((520, 470), (150, 95), 26, 'central burial'), ((280, 300), (110, 70), 22, ''), ((760, 320), (120, 64), 24, ''),
            ((300, 650), (160, 90), 53, ''), ((760, 640), (170, 100), 39, ''), ((540, 760), (120, 60), 19, ''),
            ((560, 260), (90, 50), 12, ''), ((140, 480), (80, 120), 25, ''), ((900, 480), (80, 110), 22, ''), ((420, 880), (100, 50), 10, ''),
            ((680, 880), (100, 50), 18, '')]
    def fn(c, p):
        c.set_source_rgba(0.3, 0.45, 0.6, 0.25)
        for i in range(0, 1101, 50): c.rectangle(i, 0, 1.2, 1000); c.fill()
        for i in range(0, 1001, 50): c.rectangle(0, i, 1100, 1.2); c.fill()
        text(c, "MOUND 72", 60, 80, 'Special Elite', 40, INK, spacing=0.15)
        text(c, "excavated from 1967  ·  plan (schematic)", 60, 125, 'Special Elite', 24, (0.3, 0.25, 0.2, 0.9))
        c.set_source_rgba(0.35, 0.3, 0.25, 0.7); c.set_line_width(3)
        c.new_path(); c.save(); c.translate(540, 560); c.scale(470, 380); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.stroke()
        shown = 0
        for j, ((x, y), (rx, ry), n, lab) in enumerate(pits):
            k = clamp(p * len(pits) * 1.2 - j)
            if k <= 0: continue
            c.set_source_rgba(*INK); c.set_line_width(2.5)
            c.rectangle(x - rx / 2, y - ry / 2, rx, ry); c.stroke()
            r2 = np.random.default_rng(j)
            for m in range(int(n * k)):
                c.arc(x - rx / 2 + 10 + r2.random() * (rx - 20), y - ry / 2 + 8 + r2.random() * (ry - 16), 3.2, 0, 2 * math.pi); c.fill()
            shown += int(n * k)
        text(c, f"{min(270, int(shown * 270 / 270))}", 960, 940, 'Special Elite', 46, RED, align=1.0)
        text(c, "people", 1060, 940, 'Special Elite', 26, RED, align=1.0)
    return Doc(1100, 1000, fn, seed=72, base=(0.9, 0.88, 0.8), torn=2, stain=0.15)

@C
def card_2016():
    def fn(c, p):
        card_base(c, 1000, 620, "MOUND 72", "CENTRAL BURIAL")
        text(c, "Described for decades as:", 60, 205, 'Special Elite', 30, INK)
        text(c, "two men, two warrior chiefs", 60, 275, 'Special Elite', 38, INK)
        k = seg(p, 0.2, 0.45)
        if k > 0: underline(c, 50, 50 + 630 * 1.0, 262, k, color=RED, w=5)
        if p > 0.5:
            text(c, "2016 study of the bones:", 60, 390, 'Special Elite', 30, INK, upto=(p - 0.5) * 120)
        if p > 0.7:
            text(c, "a man and a woman", 60, 460, 'Special Elite', 46, RED, upto=(p - 0.7) * 100)
    return Doc(1000, 620, fn, seed=73, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

@C
def flow_1993():
    boxes = ["timber cut for the wall", "bare hills erode", "creeks flood the city"]
    def fn(c, p):
        text(c, "HYPOTHESIS, 1993", 60, 80, 'Special Elite', 34, INK, spacing=0.12)
        for i, b in enumerate(boxes):
            k = seg(p, i * 0.3, i * 0.3 + 0.25)
            if k <= 0: continue
            y = 170 + i * 170
            c.set_source_rgba(*INK); c.set_line_width(3); c.rectangle(80, y, 820, 100); c.stroke()
            text(c, b, 490, y + 64, 'Special Elite', 38, INK, align=0.5, upto=k * 40)
            if i < 2 and k >= 1:
                c.move_to(490, y + 105); c.line_to(490, y + 160); c.stroke(); poly(c, [(478, y + 148), (490, y + 166), (502, y + 148)]); c.fill()
    return Doc(980, 720, fn, seed=74, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

@C
def teeth_card():
    def fn(c, p):
        card_base(c, 1000, 620, "TOOTH CHEMISTRY", "EVIDENCE")
        for i in range(5):
            k = seg(p, i * 0.1, i * 0.1 + 0.12)
            if k <= 0: continue
            col = RED if (i == 2 and p > 0.65) else INK
            c.set_source_rgba(*col)
            figure(c, 220 + i * 140, 470, 210, None, hat='hair', coat=0.3, color=col)
        if p > 0.7: text(c, "at least 1 in 5 grew up somewhere else", 500, 560, 'Special Elite', 32, RED, align=0.5, upto=(p - 0.7) * 160)
    return Doc(1000, 620, fn, seed=75, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

@C
def pop_card():
    def fn(c, p):
        card_base(c, 1100, 680, "POPULATION", "AT ITS HEIGHT")
        rows = [("10,000 – 20,000", "National Park Service"), ("≈ London, toward the end of that period", ""), ("up to 30,000", "University of Illinois researchers")]
        for i, (a, b) in enumerate(rows):
            k = seg(p, i * 0.3, i * 0.3 + 0.25)
            if k <= 0: continue
            y = 240 + i * 150
            text(c, a, 70, y, 'Special Elite', 46 if i != 1 else 34, INK if i != 1 else (0.3, 0.25, 0.2, 0.9), upto=k * 60)
            if b: text(c, b, 70, y + 50, 'Special Elite', 26, (0.35, 0.3, 0.25, 0.9), upto=k * 60)
    return Doc(1100, 680, fn, seed=76, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

@C
def osage_card():
    def fn(c, p):
        card_base(c, 1100, 680, "ST. LOUIS", "SUGARLOAF MOUND")
        typed(c, ["The last mound still standing", "in the city.", "", "2025: full ownership returns", "to the Osage Nation."], 70, 230, p * 160, size=40, lh=1.55)
    return Doc(1100, 680, fn, seed=77, base=(0.93, 0.9, 0.82), torn=2, stain=0.12)

def chart_doc(kind):
    """Schematic line charts drawn in ink. kind: 'pop' (population over time), 'span' (timeline)."""
    def fn(c, p):
        X0, X1, Y0, Y1 = 120, 1180, 620, 170
        def xt(yr): return X0 + (yr - 1000) / 500 * (X1 - X0)
        c.set_source_rgba(*INK); c.set_line_width(2.5)
        c.move_to(X0, Y1 - 30); c.line_to(X0, Y0); c.line_to(X1, Y0); c.stroke()
        for yr in (1050, 1100, 1150, 1200, 1250, 1300, 1350, 1400, 1450):
            c.move_to(xt(yr), Y0); c.line_to(xt(yr), Y0 + 10); c.stroke()
            if yr % 100 == 0 or yr == 1050: text(c, str(yr), xt(yr), Y0 + 46, 'Special Elite', 26, INK, align=0.5)
        if kind == 'pop':
            text(c, "PEOPLE IN THE CITY  (schematic)", X0, 110, 'Special Elite', 30, INK, spacing=0.08)
            ys = [(1000, 0.04), (1040, 0.08), (1060, 0.55), (1090, 0.9), (1150, 1.0), (1200, 0.95), (1230, 0.5), (1260, 0.27), (1300, 0.2), (1340, 0.08), (1375, 0.0), (1450, 0.0)]
            pts = [(xt(a), Y0 - b * (Y0 - Y1)) for a, b in ys]
            n = int(1 + p * (len(pts) - 1) * 20); seg_pts = []
            for i in range(len(pts) - 1):
                for k in range(20):
                    t = k / 20; seg_pts.append((lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)))
            seg_pts.append(pts[-1])
            c.set_source_rgba(0.55, 0.1, 0.08, 0.9); c.set_line_width(5)
            c.move_to(*seg_pts[0])
            for q in seg_pts[1:n]: c.line_to(*q)
            c.stroke()
            if p > 0.6:
                k = seg(p, 0.6, 0.8); c.set_source_rgba(0.3, 0.25, 0.2, 0.8 * k)
                text(c, "after 1200: about a quarter", xt(1262), Y0 - 0.34 * (Y0 - Y1), 'Special Elite', 24, (0.3, 0.25, 0.2, 0.9 * k))
                text(c, "empty by the late 1300s", xt(1335), Y0 - 0.14 * (Y0 - Y1) - 10, 'Special Elite', 24, (0.3, 0.25, 0.2, 0.9 * k))
        if kind == 'span':
            text(c, "THE DECLINE", X0, 110, 'Special Elite', 30, INK, spacing=0.12)
            k1 = seg(p, 0.0, 0.25); k2 = seg(p, 0.25, 0.5); k3 = seg(p, 0.5, 0.95)
            c.set_source_rgba(0.55, 0.1, 0.08, 0.9)
            if k1: c.arc(xt(1200), 400, 12 * k1, 0, 2 * math.pi); c.fill(); text(c, "decline begins", xt(1200), 360, 'Special Elite', 28, (0.55, 0.1, 0.08, k1), align=0.5)
            if k2: c.arc(xt(1400), 400, 12 * k2, 0, 2 * math.pi); c.fill(); text(c, "empty", xt(1400), 360, 'Special Elite', 28, (0.55, 0.1, 0.08, k2), align=0.5)
            if k3:
                c.set_line_width(6); c.move_to(xt(1200), 400); c.line_to(xt(1200) + (xt(1400) - xt(1200)) * k3, 400); c.stroke()
                if k3 > 0.95:
                    c.set_line_width(2.5); c.set_source_rgba(*INK)
                    c.move_to(xt(1200), 470); c.line_to(xt(1200), 490); c.line_to(xt(1400), 490); c.line_to(xt(1400), 470); c.stroke()
                    text(c, "close to two centuries", xt(1300), 545, 'Special Elite', 34, INK, align=0.5)
            # a day and a year, to scale (both invisible: a hair's width)
            if p > 0.1:
                c.set_source_rgba(0.3, 0.25, 0.2, 0.8); c.set_line_width(1.5); c.move_to(xt(1200), 425); c.line_to(xt(1200) + 2, 425); c.stroke()
    return Doc(1300, 720, fn, seed=78 if kind == 'pop' else 79, base=(0.92, 0.9, 0.82), torn=2, stain=0.12)
CHART = {}
def chart(kind):
    if kind not in CHART: CHART[kind] = chart_doc(kind)
    return CHART[kind]

# ------------------------------------------------------------ cork board with strings
def pin(fr, x, y, z=1.0, col=(0.75, 0.1, 0.08)):
    s, c = surface(40, 40); g = cairo.RadialGradient(16, 16, 2, 20, 20, 16)
    g.add_color_stop_rgba(0, min(1, col[0] + 0.4), min(1, col[1] + 0.3), min(1, col[2] + 0.3), 1); g.add_color_stop_rgba(1, *col, 1)
    c.set_source(g); c.arc(20, 20, 12, 0, 2 * math.pi); c.fill()
    fr.layer(Img(to_np(s)), z=z, wx=x, wy=y, k=1.0)

def strings(fr, pairs, k=1.0, z=1.0):
    s, c = surface(W, H); c.set_source_rgba(0.72, 0.08, 0.06, 0.9 * k); c.set_line_width(3.0 * fr.cam.zoom)
    for (a, b, t) in pairs:
        if t <= 0: continue
        pa = fr.project(a[0], a[1], z); pb = fr.project(b[0], b[1], z)
        c.move_to(*pa); c.line_to(lerp(pa[0], pb[0], t), lerp(pa[1], pb[1], t) + 8 * math.sin(math.pi * t) * fr.cam.zoom); c.stroke()
    fr.screen_layer(to_np(s))

@C
def river_section():
    """Schematic cross-section: river channel, floodplain, lake basin. prog = water rise 0..1 (to +33 ft)."""
    def fn(c, p):
        X0, X1, GY = 80, 1220, 470
        text(c, "CROSS-SECTION (schematic, not to scale)", 80, 80, 'Special Elite', 26, (0.3, 0.25, 0.2, 0.9), spacing=0.06)
        prof = [(X0, 520), (180, 470), (260, 600), (420, 610), (500, 470), (700, 440), (820, 455), (880, 520), (980, 525), (1040, 450), (X1, 430)]
        lvl = lerp(560, 560 - 110, eio(clamp(p)))
        c.set_source_rgba(0.3, 0.45, 0.65, 0.75); c.rectangle(X0, lvl, X1 - X0, 700 - lvl); c.fill()
        c.rectangle(880, 505, 100, 194); c.fill()
        c.set_source_rgba(0.6, 0.5, 0.34, 1); poly(c, [(X0, 700), *prof, (X1, 700)]); c.fill()
        c.set_source_rgba(*INK); c.set_line_width(3); c.move_to(*prof[0])
        for q in prof[1:]: c.line_to(*q)
        c.stroke()
        text(c, "the Mississippi", 340, 660, 'Special Elite', 28, INK, align=0.5)
        text(c, "a lake on the floodplain", 930, 400, 'Special Elite', 26, INK, align=0.5)
        # gauge
        c.set_source_rgba(0.6, 0.1, 0.06, 0.95); c.set_line_width(4)
        c.move_to(560, 560); c.line_to(560, lvl); c.stroke()
        poly(c, [(548, lvl + 14), (560, lvl - 2), (572, lvl + 14)]); c.fill()
        text(c, f"+{int(round(33 * eio(clamp(p))))} ft", 590, (560 + lvl) / 2 + 12, 'Special Elite', 40, (0.6, 0.1, 0.06, 0.95))
        c.set_source_rgba(*INK); c.set_dash([10, 8]); c.set_line_width(2); c.move_to(X0, 560); c.line_to(X1, 560); c.stroke(); c.set_dash([])
        text(c, "normal river level", 100, 552, 'Special Elite', 22, (0.3, 0.25, 0.2, 0.9))
    return Doc(1300, 740, fn, seed=80, base=(0.92, 0.9, 0.82), torn=2, stain=0.12)
