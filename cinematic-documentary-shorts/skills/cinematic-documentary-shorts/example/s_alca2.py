"""More Alcatraz shots: vent digging, utility corridor, workshop, head stages, roof, shore launch, search, drifting objects."""
from art import *
from s_alca import *
import s_alca

WARM = (1.0, 0.78, 0.5)

@C
def back_wall():
    w, h = 2600, 1500
    n = fbm(w, h, 6, 701, 6); n2 = fbm(w, h, 4, 702, 50)
    v = 0.26 + 0.1 * n + 0.04 * n2
    col = np.stack([v * 0.85, v * 0.9, v * 0.95], -1)
    img = np.clip(col * 255, 0, 255).astype(np.uint8)
    return Img(opaque(img))

def vent(fr, t, cam, dig=0.0, panel=0.0, light=1.0, hand=True, open_=0.0):
    """Close-up of the vent grille at the back of a cell. dig: 0..1 (hole widening)."""
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear((0.02, 0.02, 0.025))
    fr.layer(back_wall(), z=1.0, gain=(0.5 * light, 0.48 * light, 0.45 * light))
    s, c = surface(1200, 900)
    cx, cy = 600, 450
    # widened hole (dark) around grille
    r = 1 + dig * 0.55
    c.set_source_rgb(0.015, 0.012, 0.01); c.rectangle(cx - 260 * r, cy - 170 * r, 520 * r, 340 * r); c.fill()
    # rough crumbled edge
    rng = np.random.default_rng(8)
    for i in range(int(80 * dig)):
        a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0.9, 1.05)
        c.arc(cx + math.cos(a) * 260 * r * rr, cy + math.sin(a) * 170 * r * rr, rng.uniform(6, 18), 0, 2 * math.pi); c.fill()
    # grille
    if open_ < 1:
        c.save(); c.translate(cx + open_ * 400, cy + open_ * 200); c.rotate(open_ * 0.4)
        c.set_source_rgb(0.18, 0.17, 0.16); c.rectangle(-240, -150, 480, 300); c.fill()
        c.set_source_rgb(0.03, 0.03, 0.03)
        for i in range(9): c.rectangle(-210 + i * 50, -125, 26, 250); c.fill()
        c.restore()
    if panel > 0:
        c.set_source_rgba(0.42, 0.4, 0.37, panel); c.rectangle(cx - 300, cy - 200, 600, 400); c.fill()
        c.set_source_rgba(0.3, 0.29, 0.27, panel); c.set_line_width(4)
        for i in range(9): c.rectangle(cx - 210 + i * 50, cy - 125, 26, 250); c.stroke()
    img = to_np(s)
    fr.layer(Img(img), z=1.0, gain=(light, light, light))
    if hand and dig < 1:
        # forearm + hand silhouette with spoon scraping along the edge
        u = t * 2.4
        px = cx + math.cos(u) * 250 * r - 600; py = cy + math.sin(u * 1.3) * 160 * r - 450
        s, c = surface(W, H)
        hx, hy = W / 2 + px * cam.zoom, H / 2 + py * cam.zoom
        c.set_source_rgb(0.02, 0.015, 0.012)
        capsule(c, (hx + 700, hy + 600), (hx + 60, hy + 70), 70, 48)
        c.save(); c.translate(hx + 40, hy + 40); c.rotate(-0.8); c.scale(70, 46); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        c.set_source_rgb(0.55, 0.55, 0.58); c.set_line_width(10); c.move_to(hx + 20, hy + 20); c.line_to(hx - 50, hy - 40); c.stroke()
        c.save(); c.translate(hx - 60, hy - 50); c.rotate(-0.7); c.scale(22, 12); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        fr.screen_layer(to_np(s))
        # falling dust
        rng = np.random.default_rng(int(t * 6))
        for i in range(20):
            fr.layer(dust_sprite(), screen=True, wx=hx - W / 2 - 60 + rng.normal(0, 30), wy=hy - H / 2 - 40 + rng.uniform(0, 200), k=0.5, mode=1, opacity=0.4)
    # warm lamp from upper right
    fr.layer(Img(glow_img(800, WARM, 1.4)), screen=True, wx=500, wy=-380, k=2.2, mode=1, opacity=0.35 * light)
    fr.bloom = 0.35; fr.bthr = 170

@C
def pipes_img():
    w, h = 2400, 2400
    rng = np.random.default_rng(71)
    s, c = surface(w, h)
    c.set_source_rgb(0.05, 0.055, 0.06); c.rectangle(0, 0, w, h); c.fill()
    for i in range(16):
        x = rng.uniform(0, w); r = rng.uniform(16, 50)
        g = cairo.LinearGradient(x - r, 0, x + r, 0)
        g.add_color_stop_rgb(0, 0.04, 0.045, 0.05); g.add_color_stop_rgb(0.35, 0.3, 0.32, 0.34); g.add_color_stop_rgb(1, 0.03, 0.03, 0.035)
        c.set_source(g); c.rectangle(x - r, 0, 2 * r, h); c.fill()
        for y in range(int(rng.uniform(0, 300)), h, 400):
            c.set_source_rgb(0.08, 0.08, 0.09); c.rectangle(x - r - 6, y, 2 * r + 12, 24); c.fill()
    for i in range(6):
        y = rng.uniform(0, h); r = rng.uniform(14, 30)
        c.set_source_rgb(0.12, 0.12, 0.13); c.rectangle(0, y - r, w, 2 * r); c.fill()
    return Img(to_np(s))

def corridor(fr, t, cam, climb=0.0, steam=1.0):
    """Utility corridor looking up: pipes, light from roof vent, three figures climbing."""
    fr.cam = cam; fr.look = LOOKS['cold']
    fr.clear((0.01, 0.012, 0.015))
    fr.layer(pipes_img(), z=2.5, wx=0, wy=-300 - climb * 300, gain=(0.6, 0.65, 0.75))
    fr.layer(Img(glow_img(700, (0.7, 0.8, 1.0), 1.3)), z=2.4, wx=150, wy=-900, k=1.5, mode=1, opacity=0.7)
    fr.layer(Img(cone_img(900, 1800, (0.6, 0.72, 0.95), 0.25, 0.8, 0.5)), z=2.0, wx=150, wy=-1000, ay=0, mode=1, opacity=0.35)
    fr.layer(pipes_img(), z=1.4, wx=900, wy=-climb * 500, k=0.6, gain=(0.35, 0.38, 0.45))
    for i in range(3):
        s, c = surface(400, 700)
        ph = t * 3 + i * 2
        figure(c, 200, 680, 600, arms=((2.8 + 0.3 * math.sin(ph), -0.4), (2.5 - 0.3 * math.sin(ph), -0.3)),
               legs=((0.6 + 0.4 * math.sin(ph), 0.9), (-0.1 - 0.3 * math.sin(ph), 0.5)), hat='hair', coat=0.0, color=(0.01, 0.012, 0.015, 1))
        y = 300 - climb * 900 + i * 380 - 60 * math.sin(ph) * 0.2
        fr.layer(Img(to_np(s)), z=1.8 - i * 0.05, wx=-380 + i * 260, wy=y, k=0.7)
    fr.layer(fog1(), z=1.6, wx=0, wy=-climb * 200 - t * 20, k=2.4, mode=1, opacity=0.3 * steam)
    fr.bloom = 0.45; fr.bthr = 160

def workshop(fr, t, cam, raft=1.0):
    """Top of cellblock: raft of raincoats, steam pipe glow, a figure stitching."""
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear((0.015, 0.015, 0.02))
    fr.layer(back_wall(), z=2.4, gain=(0.18, 0.18, 0.2))
    # steam pipe glowing
    s, c = surface(3000, 200)
    g = cairo.LinearGradient(0, 40, 0, 160); g.add_color_stop_rgb(0, 0.12, 0.08, 0.05); g.add_color_stop_rgb(0.4, 0.5, 0.25, 0.1); g.add_color_stop_rgb(1, 0.06, 0.04, 0.03)
    c.set_source(g); c.rectangle(0, 40, 3000, 120); c.fill()
    fr.layer(Img(to_np(s)), z=2.0, wx=0, wy=-260)
    fr.layer(Img(glow_img(500, (1, 0.5, 0.2), 1.6)), z=2.0, wx=-300, wy=-260, k=3, sy=0.3, mode=1, opacity=0.45)
    # raft
    s, c = surface(1600, 600)
    c.set_source_rgb(0.32, 0.3, 0.2)
    c.move_to(150, 300); c.curve_to(150, 150, 400, 120, 800, 120); c.curve_to(1200, 120, 1450, 150, 1450, 300)
    c.curve_to(1450, 450, 1200, 480, 800, 480); c.curve_to(400, 480, 150, 450, 150, 300); c.fill()
    c.set_source_rgb(0.12, 0.11, 0.08)
    c.move_to(260, 300); c.curve_to(260, 220, 450, 200, 800, 200); c.curve_to(1150, 200, 1340, 220, 1340, 300)
    c.curve_to(1340, 380, 1150, 400, 800, 400); c.curve_to(450, 400, 260, 380, 260, 300); c.fill()
    c.set_source_rgba(0.08, 0.07, 0.05, 0.8); c.set_line_width(3)
    for x in range(250, 1400, 90):
        c.move_to(x, 130 + abs(x - 800) * 0.02); c.line_to(x + 10, 470 - abs(x - 800) * 0.02); c.stroke()
    rimg = to_np(s)
    tex = 0.8 + 0.4 * fbm(1600, 600, 4, 72, 20)
    rimg[..., :3] = (rimg[..., :3] * tex[..., None]).clip(0, 255).astype(np.uint8)
    fr.layer(Img(rimg), z=1.5, wx=0, wy=170, k=0.85 * raft + 0.0001, opacity=raft)
    # worker silhouette
    s, c = surface(600, 700)
    ph = t * 2
    figure(c, 300, 690, 560, legs=((1.4, 2.4), (1.2, 2.3)), arms=((1.2 + 0.15 * math.sin(ph), 0.6), (0.9, 0.9)), lean=1.5, hat='hair', coat=0.0, color=(0.012, 0.012, 0.015, 1))
    fr.layer(Img(to_np(s)), z=1.3, wx=-620, wy=300, ay=690, k=0.8)
    fr.layer(Img(glow_img(600, WARM, 1.4)), screen=True, wx=-200, wy=-200, k=2.5, mode=1, opacity=0.25)
    fr.bloom = 0.45; fr.bthr = 150

def head_stage(fr, t, cam, stage, light=(1100, 380)):
    """stage 0 plaster, 1 painted, 2 painted + hair (continuous)."""
    hgt, alb = head_scene()
    M = HEADM
    hm = M['hm'][..., None]; hair = M['hair'][..., None]
    plaster = np.array([200, 205, 205], np.float32)
    a = alb.astype(np.float32)
    # painted without hair: replace hair pixels by skin-ish
    skin = np.array([0.45, 0.58, 0.8]) * 255 * 0.9
    painted = a * (1 - hair) + skin * hair
    k1 = clamp(stage); k2 = clamp(stage - 1)
    base = plaster * hm + a * (1 - hm)
    cur = base * (1 - k1) + painted * k1 * hm + a * (1 - hm) * k1
    cur = cur * (1 - k2 * hair) + a * k2 * hair
    hg = hgt - (1 - k2) * M['hair'] * (M['strands'] * 6 + 6)
    img = relight(hg, np.clip(cur, 0, 255).astype(np.uint8), strength=0.9, point=(light[0], light[1], 700), amb=0.12, col=(1.0, 0.9, 0.75), spec=0.2, falloff=1.6e-6)
    fr.clear((0, 0, 0)); fr.cam = cam; fr.look = LOOKS['archive']
    fr.layer(Img(img), z=1.0, k=1.12)
    fr.bloom = 0.3; fr.bthr = 180

def roof(fr, t, cam, cross=0.0, beam=True):
    """Cellhouse roof line against moonlit sky, three figures crossing."""
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear(NAVY)
    fr.layer(sky_img(), z=30, wy=-200, ay=330, wx=-500)
    s, c = surface(3600, 700)
    c.set_source_rgb(0.02, 0.03, 0.045)
    c.rectangle(0, 300, 3600, 400); c.fill()
    for x in range(200, 3600, 520): c.rectangle(x, 220, 160, 90); c.fill(); poly(c, [(x - 10, 225), (x + 80, 180), (x + 170, 225)]); c.fill()
    c.rectangle(2400, 0, 60, 310); c.fill()
    roofi = to_np(s)
    roofi = sil(roofi[..., 3].astype(np.float32) / 255, (0.02, 0.03, 0.045), rim=(0, 3, (0.5, 0.6, 0.78), 0.8, 1.5))
    fr.layer(Img(roofi), z=1.6, wx=0, wy=380, ay=300, k=0.8)
    for i in range(3):
        s, c = surface(300, 400)
        ph = t * 5 + i
        figure(c, 150, 390, 250, legs=((1.3 + 0.3 * math.sin(ph), 1.9), (0.9 - 0.3 * math.sin(ph), 1.7)), arms=((1.6 + 0.4 * math.sin(ph + 1), 0.2), (1.4, 0.3)), lean=2.4, hat='hair', coat=0.0, color=(0.01, 0.012, 0.018, 1))
        x = -900 + cross * 1700 - i * 230
        fr.layer(Img(to_np(s)), z=1.6, wx=x, wy=385, ay=390, k=0.8)
    if beam:
        sx, sy = fr.project(1300, -500, 6)
        lighthouse_beam(fr, sx, sy, t * 0.9, length=1800, strength=1.2)
    fr.layer(fog1(), z=1.3, wx=-t * 14, wy=200, k=2.6, mode=1, opacity=0.35)
    fr.bloom = 0.5; fr.bthr = 150

def shore(fr, t, cam, push=0.0, figures=1.0, raft_on=True, fogk=1.0):
    """Night shoreline: raft pushing off into fog."""
    fr.cam = cam; fr.look = LOOKS['night']
    fr.clear(NAVY)
    fr.layer(sky_img(), z=30, wy=-450, ay=330, wx=200)
    hy = fr.project(0, -60, 1e5)[1]
    water(fr, t, hy, fr.project(1750 - 1300 + 200, 0, 30)[0], glit=0.9, speed=1.2)
    fr.layer(city_img()[0], z=12, wx=0, wy=-40, ay=360, gain=(0.8, 0.8, 0.9))
    fr.layer(city_img()[1], z=12, wx=0, wy=-40, ay=360, mode=1, opacity=0.7)
    fr.layer(fog2(), z=6, wx=t * 10, wy=-80, k=3, mode=1, opacity=0.5 * fogk)
    if raft_on:
        s, c = surface(900, 300)
        c.set_source_rgb(0.02, 0.025, 0.03)
        c.save(); c.translate(450, 220); c.scale(380, 50); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
        for i in range(3):
            if figures <= 0: break
            figure(c, 250 + i * 200, 230, 210, legs=((1.5, 1.5), (1.4, 1.5)), arms=((1.0 + 0.6 * math.sin(t * 2 + i), 0.5), (0.6, 0.6)), lean=1.0, hat='hair', coat=0, color=(0.015, 0.018, 0.022, figures))
            c.set_line_width(6); c.move_to(330 + i * 200, 120); c.line_to(380 + i * 200 + 30 * math.sin(t * 2 + i), 260); c.stroke()
        bob = 6 * math.sin(t * 1.4)
        zr = 2.0 + push * 6
        fr.layer(Img(to_np(s)), z=zr, wx=-100 + push * 150, wy=40 + bob * 0.2, ay=230, k=0.8)
    # foreground rocks
    s, c = surface(3000, 600); rng = np.random.default_rng(91)
    c.set_source_rgb(0.012, 0.016, 0.022)
    c.move_to(0, 600)
    for x in range(0, 3001, 60): c.line_to(x, 380 + rng.normal(0, 40) + (abs(x - 2200) < 500) * -120)
    c.line_to(3000, 600); c.fill()
    rk = to_np(s)
    rk = sil(rk[..., 3].astype(np.float32) / 255, (0.012, 0.016, 0.022), rim=(0, 3, (0.4, 0.5, 0.65), 0.7, 1.5))
    fr.layer(Img(rk), z=1.1, wx=0, wy=330, ay=420, k=0.8)
    fr.layer(fog1(), z=1.6, wx=-t * 12, wy=80, k=2.6, mode=1, opacity=0.45 * fogk)
    fr.bloom = 0.5; fr.bthr = 150

def search(fr, t, cam):
    """Search boats with searchlights on the bay near the island."""
    sx, sy = exterior(fr, t, cam, beam=True, horizon=60)
    hy = fr.project(0, 82, 1e5)[1]
    for i, (bx, bz) in enumerate([(-700, 1.6), (600, 2.1), (-150, 2.6)]):
        s, c = surface(500, 200)
        c.set_source_rgb(0.015, 0.02, 0.03)
        poly(c, [(20, 120), (480, 120), (440, 180), (60, 180)]); c.fill(); c.rectangle(180, 60, 140, 60); c.fill(); c.rectangle(240, 20, 10, 50); c.fill()
        bx2 = bx + 40 * math.sin(t * 0.2 + i)
        fr.layer(Img(to_np(s)), z=bz, wx=bx2, wy=82 + 40 / bz, ay=180, k=0.5)
        px, py = fr.project(bx2 + 25, 82 + 40 / bz - 50, bz)
        ang = 0.6 * math.sin(t * 0.5 + i * 2) + math.pi / 2 + 0.3
        s, c = surface(W // 2, H // 2)
        L = 900 / bz
        g = cairo.LinearGradient(px / 2, py / 2, px / 2 + math.cos(ang) * L, py / 2 + math.sin(ang) * L * 0.25)
        g.add_color_stop_rgba(0, 1, 0.95, 0.85, 0.5); g.add_color_stop_rgba(1, 1, 0.95, 0.85, 0)
        c.set_source(g)
        ex, ey = px / 2 + math.cos(ang) * L, py / 2 + math.sin(ang) * L * 0.25
        poly(c, [(px / 2, py / 2), (ex - 40, ey + 15), (ex + 40, ey + 25)]); c.fill()
        fr.screen_layer(cv2.GaussianBlur(to_np(s), (0, 0), 5), mode=1)
        fr.layer(Img(glow_img(60, (1, 0.95, 0.85), 1.5, 1.0)), screen=True, wx=px - W / 2, wy=py - H / 2, mode=1)

def drift(fr, t, cam, obj='paddle', pt=0.0):
    """Close on dark water with an object drifting."""
    fr.cam = cam; fr.look = LOOKS['cold']
    fr.clear(NAVY)
    hy = 80
    water(fr, t, hy, W * 0.7, glit=0.6, tint=(0.06, 0.09, 0.12), speed=0.6)
    s, c = surface(900, 400)
    if obj == 'paddle':
        c.set_source_rgb(0.22, 0.17, 0.11); c.save(); c.translate(450, 200); c.rotate(-0.15); c.rectangle(-380, -14, 560, 28); c.fill()
        c.move_to(180, -14); c.curve_to(260, -60, 360, -60, 400, -20); c.line_to(400, 20); c.curve_to(360, 60, 260, 60, 180, 14); c.fill(); c.restore()
    else:
        c.set_source_rgb(0.15, 0.14, 0.12); c.save(); c.translate(450, 200); c.rotate(0.2); c.rectangle(-150, -100, 300, 200); c.fill()
        c.set_source_rgb(0.3, 0.28, 0.22); c.rectangle(-150, -20, 300, 40); c.fill(); c.restore()
    img = to_np(s)
    fr.layer(Img(img), z=1.0, wx=-200 + pt * 25, wy=160 + 8 * math.sin(t * 1.3), rot=0.03 * math.sin(t), k=0.9)
    fr.layer(fog1(), z=0.9, wx=-t * 15, wy=-100, k=2.4, mode=1, opacity=0.35)
    fr.bloom = 0.35; fr.bthr = 170
