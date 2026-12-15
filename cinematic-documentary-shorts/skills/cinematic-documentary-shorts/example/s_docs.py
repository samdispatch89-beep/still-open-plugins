"""Desk + documents: handwritten note, clippings, index cards, case files, stamps, tape recorder, theory board."""
from art import *
import s_alca
C = functools.lru_cache(None)
INK = (0.13, 0.1, 0.08, 0.95)
RED = (0.62, 0.08, 0.06, 0.9)

@C
def desk_img():
    w, h = 3400, 2200
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n = fbm(w // 2, h // 2, 5, 501, 3); n = cv2.resize(n, (w, h))
    grain = np.sin(xx / 5 + n * 18 + np.sin(yy / 300) * 3) * 0.5 + 0.5
    g2 = cv2.resize(fbm(w // 4, h // 4, 4, 502, 40), (w, h))
    v = 0.15 + 0.025 * grain + 0.05 * n + 0.03 * g2
    col = np.stack([v * 0.55, v * 0.75, v * 1.0], -1)  # BGR (warm brown)
    return Img(opaque(np.clip(col * 255, 0, 255).astype(np.uint8)))

def lamp_pool(fr, x, y, r, k=1.0, col=(1.0, 0.85, 0.65)):
    fr.layer(Img(glow_img(512, col, 1.4)), screen=True, wx=x - W / 2, wy=y - H / 2, k=r / 256, mode=1, opacity=0.55 * k)

def shadow_of(img, blur=14, k=0.6):
    a = img[..., 3].astype(np.float32) / 255
    a = cv2.GaussianBlur(a, (0, 0), blur)
    return rgba_from(a * k, (0, 0, 0))

class Doc:
    """A paper sheet with content drawn by fn(ctx, progress). Cached by key unless dynamic."""
    def __init__(self, w, h, fn, seed=1, base=(0.86, 0.8, 0.66), torn=4, stain=0.25):
        self.w, self.h, self.fn, self.seed = w, h, fn, seed
        self.bg = paper(w, h, seed, base=base, stain=stain)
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
        out = bgr_premult(np.clip(col, 0, 255).astype(np.uint8), self.alpha)
        im = Img(out)
        if len(self.cache) < 4 or prog >= 0.999: self.cache[key] = im
        return im

def place(fr, doc, prog, x, y, rot=0.0, k=1.0, z=1.0, shadow=True, gain=(1, 1, 1)):
    im = doc.render(prog)
    if shadow: fr.layer(doc.shadow, z=z, wx=x + 14, wy=y + 22, rot=rot, k=k * 1.02)
    fr.layer(im, z=z, wx=x, wy=y, rot=rot, k=k, gain=gain)

def desk(fr, cam, look='paper', lamp=(560, 300), lamp_r=1300):
    fr.cam = cam; fr.look = LOOKS[look]
    fr.clear((0.02, 0.015, 0.01))
    fr.layer(desk_img(), z=1.05, gain=(0.75, 0.75, 0.75))
    lamp_pool(fr, *fr.project(lamp[0] - W / 2, lamp[1] - H / 2, 1.05), lamp_r * cam.zoom, 0.9)
    fr.bloom = 0.25; fr.bthr = 200; fr.vig = 1.25

def handwriting(c, lines, x, y, size, prog, lh=1.45, family='Homemade Apple', color=INK):
    """Reveal handwriting progressively: prog 0..1 over total characters, partial last char via clip."""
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

# ------------------------------------------------------------ specific documents
WALKER = ["Baltimore City, Oct. 3, 1849.", "Dear Sir, —", "There is a gentleman, rather the worse", "for wear, at Ryan's 4th ward polls, who",
          "goes under the cognomen of Edgar A. Poe,", "and who appears in great distress, & he", "says he is acquainted with you, and I",
          "assure you, he is in need of immediate", "assistance.", "            Yours, in haste,", "                  Jos. W. Walker.", "To Dr. J. E. Snodgrass."]

@C
def walker_doc():
    def fn(c, p):
        handwriting(c, WALKER, 90, 150, 30, p, lh=2.0)
    return Doc(1250, 1650, fn, seed=21, base=(0.88, 0.83, 0.7), stain=0.35)

@C
def newspaper_doc():
    def fn(c, p):
        text(c, "BALTIMORE", 560, 120, 'UnifrakturMaguntia', 96, INK, align=0.5)
        c.set_source_rgba(*INK); c.rectangle(60, 150, 1000, 4); c.fill(); c.rectangle(60, 200, 1000, 2); c.fill()
        text(c, "OCTOBER, 1849.", 560, 188, 'Old Standard TT', 28, INK, align=0.5, spacing=0.15)
        for col_ in range(3):
            greek(c, 70 + col_ * 340, 240, 300, 30, lh=30, th=10, seed=col_ + 3)
        # highlighted death notice
        c.set_source_rgba(0.88, 0.83, 0.7, 1); c.rectangle(400, 590, 330, 210); c.fill()
        text(c, "DEATHS.", 565, 630, 'Old Standard TT', 30, INK, align=0.5, bold=True, spacing=0.1)
        greek(c, 410, 650, 310, 2, lh=28, th=10, seed=9)
        text(c, "of congestion of", 565, 742, 'Old Standard TT', 34, INK, align=0.5, italic=True)
        text(c, "the brain.", 565, 784, 'Old Standard TT', 34, INK, align=0.5, italic=True)
        if p > 0:
            c.set_source_rgba(0.7, 0.1, 0.06, 0.8 * min(1, p * 2)); c.set_line_width(5)
            c.save(); c.translate(565, 750); c.scale(190, 70); c.arc(0, 0, 1, 0, 2 * math.pi * min(1, p)); c.restore(); c.stroke()
    return Doc(1120, 1300, fn, seed=22, base=(0.84, 0.79, 0.66), stain=0.3)

@C
def index_card_poe():
    def fn(c, p):
        c.set_source_rgba(0.6, 0.15, 0.12, 0.5); c.rectangle(0, 110, 1100, 3); c.fill()
        for i in range(8): c.set_source_rgba(0.3, 0.45, 0.6, 0.35); c.rectangle(0, 170 + i * 58, 1100, 2); c.fill()
        text(c, "POE, Edgar Allan", 60, 90, 'Special Elite', 46, INK)
        text(c, "Died: Baltimore, Oct. 7, 1849.  Age 40.", 60, 160, 'Special Elite', 32, INK)
        text(c, "Cause of death:", 60, 276, 'Special Elite', 32, INK)
        text(c, "Death certificate:", 60, 392, 'Special Elite', 32, INK)
        text(c, "Autopsy:", 60, 508, 'Special Elite', 32, INK)
        stamp(c, "NONE KNOWN", 700, 392, seg(p, 0.0, 0.3), 40, -0.05, box=False)
        stamp(c, "NONE", 620, 508, seg(p, 0.35, 0.65), 40, 0.04, box=False)
        stamp(c, "UNDETERMINED", 720, 276, seg(p, 0.7, 1.0), 40, -0.08, box=False)
    return Doc(1100, 640, fn, seed=23, base=(0.92, 0.89, 0.8), torn=2, stain=0.15)

@C
def obit_doc():
    def fn(c, p):
        text(c, "DEATH OF EDGAR ALLAN POE.", 520, 110, 'Old Standard TT', 44, INK, align=0.5, bold=True)
        c.set_source_rgba(*INK); c.rectangle(160, 135, 720, 2); c.fill()
        text(c, "Edgar Allan Poe is dead.", 80, 220, 'Old Standard TT', 38, INK)
        greek(c, 80, 250, 880, 2, lh=34, th=12, seed=31)
        text(c, "This announcement will startle many,", 80, 362, 'Old Standard TT', 38, INK)
        text(c, "but few will be grieved by it.", 80, 410, 'Old Standard TT', 38, INK)
        greek(c, 80, 440, 880, 12, lh=34, th=12, seed=32)
        text(c, "LUDWIG.", 960, 900, 'Old Standard TT', 34, INK, align=1.0, italic=True)
        if p > 0:
            c.set_source_rgba(0.7, 0.1, 0.06, 0.75); c.set_line_width(4)
            c.move_to(80, 425); c.line_to(80 + 520 * min(1, p * 1.4), 425); c.stroke()
    return Doc(1040, 960, fn, seed=24, base=(0.85, 0.8, 0.67))

@C
def rabies_doc():
    items = ["Delirium, fluctuating", "Hallucinations", "Profuse sweating", "Tremors", "Refused water?  (reported)"]
    def fn(c, p):
        text(c, "CLINICOPATHOLOGIC CONFERENCE", 80, 110, 'Courier Prime', 40, INK, bold=True)
        text(c, "Baltimore, 1996  ·  Case: “E.P.”, 40, writer", 80, 165, 'Courier Prime', 30, INK)
        c.set_source_rgba(*INK); c.rectangle(80, 190, 1000, 3); c.fill()
        for i, it in enumerate(items[:4]):
            y = 270 + i * 80
            c.set_source_rgba(*INK); c.set_line_width(3); c.rectangle(90, y - 34, 40, 40); c.stroke()
            text(c, it, 160, y, 'Courier Prime', 34, INK)
            k = seg(p, 0.08 + i * 0.13, 0.18 + i * 0.13)
            if k > 0:
                c.set_source_rgba(0.62, 0.08, 0.06, 0.9); c.set_line_width(6)
                c.move_to(96, y - 14); c.line_to(96 + 12 * min(1, k * 2), y - 14 + 14 * min(1, k * 2))
                if k > 0.5: c.line_to(110 + 40 * (k - 0.5) * 2, y - 28 - 30 * (k - 0.5) * 2)
                c.stroke()
        text(c, "Proposed diagnosis:", 80, 640, 'Courier Prime', 34, INK)
        stamp(c, "RABIES", 640, 650, seg(p, 0.75, 0.95), 60, -0.1)
    return Doc(1160, 760, fn, seed=25, base=(0.93, 0.92, 0.88), torn=1, stain=0.08)

@C
def diary_page(label, seed):
    def fn(c, p):
        text(c, label, 70, 120, 'Old Standard TT', 56, INK, italic=True)
        c.set_source_rgba(0.2, 0.3, 0.5, 0.25)
        for i in range(14): c.rectangle(60, 180 + i * 52, 760, 2); c.fill()
    return Doc(880, 1000, fn, seed=seed, base=(0.87, 0.82, 0.7), torn=3)

@C
def theory_card(title, sub, seed):
    def fn(c, p):
        text(c, title, 50, 110, 'Special Elite', 64, INK)
        text(c, sub, 50, 175, 'Special Elite', 30, (0.2, 0.15, 0.1, 0.85))
    return Doc(620, 240, fn, seed=seed, base=(0.92, 0.88, 0.76), torn=2, stain=0.12)

@C
def id_card(name, seed):
    def fn(c, p):
        text(c, "UNITED STATES PENITENTIARY", 40, 64, 'Courier Prime', 26, INK, bold=True)
        text(c, "ALCATRAZ, CALIFORNIA", 40, 98, 'Courier Prime', 26, INK)
        c.set_source_rgba(*INK); c.rectangle(40, 115, 720, 2); c.fill()
        # mugshot panel (silhouette, no likeness)
        c.set_source_rgba(0.55, 0.55, 0.53, 1); c.rectangle(40, 140, 260, 320); c.fill()
        c.set_source_rgba(0.08, 0.08, 0.09, 1)
        c.save(); c.translate(170, 270); c.scale(70, 82); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        c.move_to(60, 460); c.curve_to(80, 360, 260, 360, 280, 460); c.fill()
        text(c, name, 330, 200, 'Special Elite', 40, INK)
        text(c, "Escaped:  June 11–12, 1962", 330, 270, 'Courier Prime', 28, INK)
        text(c, "Status:", 330, 330, 'Courier Prime', 28, INK)
        stamp(c, "MISSING", 560, 340, p, 40, -0.08)
    return Doc(800, 500, fn, seed=seed, base=(0.9, 0.88, 0.8), torn=1, stain=0.1)

@C
def case_file(title1, title2, stampword, seed, base=(0.78, 0.66, 0.42)):
    def fn(c, p):
        c.set_source_rgba(0.95, 0.92, 0.85, 0.9); c.rectangle(120, 120, 900, 230); c.fill()
        text(c, title1, 570, 200, 'Courier Prime', 44, INK, align=0.5, bold=True)
        text(c, title2, 570, 270, 'Courier Prime', 34, INK, align=0.5)
        text(c, "ESCAPE — MORRIS / ANGLIN / ANGLIN", 570, 320, 'Courier Prime', 26, INK, align=0.5)
        stamp(c, stampword, 570, 620, p, 110, -0.12)
    return Doc(1140, 860, fn, seed=seed, base=base, torn=1, stain=0.2)

@C
def letter2013():
    def fn(c, p):
        handwriting(c, ["My name is John Anglin."], 80, 140, 40, min(1, p * 1.5))
        greek(c, 80, 190, 900, 9, lh=60, th=8, seed=41, color=(0.12, 0.12, 0.25, 0.45))
    return Doc(1080, 820, fn, seed=26, base=(0.95, 0.95, 0.93), torn=1, stain=0.05)

@C
def envelope2013():
    def fn(c, p):
        text(c, "San Francisco Police Dept.", 380, 330, 'Courier Prime', 34, INK)
        text(c, "San Francisco, CA", 380, 380, 'Courier Prime', 34, INK)
        c.set_source_rgba(0.35, 0.35, 0.4, 0.6); c.set_line_width(3); c.arc(150, 120, 70, 0, 2 * math.pi); c.stroke()
        text(c, "2013", 150, 130, 'Courier Prime', 30, (0.35, 0.35, 0.4, 0.8), align=0.5)
    return Doc(1000, 560, fn, seed=27, base=(0.93, 0.9, 0.82), torn=1, stain=0.08)

@C
def verdict_card(year, who, verdict, seed, color=RED):
    def fn(c, p):
        text(c, year, 50, 120, 'Playfair Display', 92, INK, bold=True)
        lines = who.split('|')
        for i, l in enumerate(lines): text(c, l, 50, 190 + i * 42, 'Special Elite', 32, INK)
        stamp(c, verdict, 300, 400, p, 54, -0.12, color=color)
    return Doc(600, 480, fn, seed=seed, base=(0.92, 0.88, 0.78), torn=2, stain=0.15)

@C
def translation_card():
    return None

# ------------------------------------------------------------ tape recorder
def tape_recorder(fr, t, x, y, k=1.0, z=1.0, playing=True):
    s, c = surface(1100, 700)
    g = cairo.LinearGradient(0, 0, 0, 700); g.add_color_stop_rgb(0, 0.32, 0.3, 0.28); g.add_color_stop_rgb(1, 0.16, 0.15, 0.14)
    c.set_source(g); c.rectangle(20, 20, 1060, 660); c.fill()
    c.set_source_rgb(0.1, 0.1, 0.1); c.rectangle(60, 540, 980, 110); c.fill()
    for i in range(5):
        c.set_source_rgb(0.75, 0.72, 0.66) if i != 2 else c.set_source_rgb(0.7, 0.15, 0.1)
        c.rectangle(110 + i * 120, 565, 90, 60); c.fill()
    ang = t * 2.2 if playing else 0
    for (cx, r) in ((300, 210), (800, 170)):
        c.set_source_rgb(0.08, 0.06, 0.05); c.arc(cx, 300, r, 0, 2 * math.pi); c.fill()
        c.set_source_rgb(0.62, 0.6, 0.58); c.arc(cx, 300, 70, 0, 2 * math.pi); c.fill()
        c.set_source_rgb(0.2, 0.2, 0.2)
        for k_ in range(3):
            a_ = ang * (210 / r) + k_ * 2 * math.pi / 3
            c.save(); c.translate(cx, 300); c.rotate(a_); c.rectangle(-12, -68, 24, 52); c.fill(); c.restore()
        c.set_source_rgb(0.1, 0.1, 0.1); c.arc(cx, 300, 14, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(0.08, 0.06, 0.05, 1); c.set_line_width(4); c.move_to(300, 510); c.line_to(800, 470); c.stroke()
    # label strip
    c.set_source_rgb(0.9, 0.86, 0.75); c.rectangle(430, 470, 240, 50); c.fill()
    text(c, "GRAN · 1967", 550, 506, 'Special Elite', 28, INK, align=0.5)
    img = to_np(s)
    fr.layer(Img(shadow_of(img, 18, 0.7)), z=z, wx=x + 20, wy=y + 30, k=k)
    fr.layer(Img(img), z=z, wx=x, wy=y, k=k)

def board(fr, t, cam, coat_k=1.0, cards=(1, 1, 1, 1), strings=1.0):
    """Theory board: coat 'photo' centre, four theory cards with red string."""
    desk(fr, cam, lamp=(900, 420), lamp_r=1500)
    import s_exhibit
    coat = s_exhibit.coat_img()
    # photo print of coat
    ph = np.zeros((760, 560, 4), np.uint8); ph[..., :3] = 235; ph[..., 3] = 255
    inner = np.zeros((640, 480, 4), np.uint8); inner[..., :3] = (28, 32, 36); inner[..., 3] = 255
    cs = cv2.resize(coat.a, (380, 594), interpolation=cv2.INTER_AREA)
    a = cs[..., 3:4].astype(np.float32) / 255
    inner[30:624, 50:430, :3] = (cs[..., :3] + inner[30:624, 50:430, :3] * (1 - a)).astype(np.uint8)
    ph[40:680, 40:520] = inner
    phI = Img(ph)
    fr.layer(Img(shadow_of(ph, 16, 0.7)), z=1.0, wx=14, wy=22, rot=0.03, k=0.75)
    fr.layer(phI, z=1.0, wx=0, wy=0, rot=0.03, k=0.75)
    pos = [(-620, -280, -0.06), (620, -300, 0.05), (-600, 300, 0.04), (640, 290, -0.05)]
    names = [("DRINK", "the obvious answer", 61), ("COOPING", "election-day kidnapping", 62), ("RABIES", "1996 case review", 63), ("A TUMOR?", "the 1875 exhumation", 64)]
    s, c = surface(W, H)
    for i, (x, y, r) in enumerate(pos):
        if cards[i] <= 0: continue
        sx, sy = fr.project(x, y, 1.0); px, py = fr.project(0, 0, 1.0)
        kk = cards[i] * strings
        c.set_source_rgba(0.75, 0.08, 0.06, 0.9); c.set_line_width(4 * cam.zoom)
        c.move_to(px, py); c.line_to(px + (sx - px) * kk, py + (sy - py) * kk); c.stroke()
    fr.screen_layer(to_np(s))
    for i, (x, y, r) in enumerate(pos):
        if cards[i] <= 0: continue
        d = theory_card(*names[i])
        place(fr, d, 1.0, x, y - 40 * (1 - eout(cards[i])), r, k=0.85)
        # pin
        fr.layer(Img(glow_img(40, (0.9, 0.15, 0.1), 0.6, 1.0)), z=1.0, wx=x, wy=y - 70, k=0.6)
    fr.layer(Img(glow_img(40, (0.9, 0.15, 0.1), 0.6, 1.0)), z=1.0, wx=0, wy=-250, k=0.6)
