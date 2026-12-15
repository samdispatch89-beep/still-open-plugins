"""Shot list driven by the narration timeline."""
import json, math
from art import *
import s_alca, s_alca2, s_exhibit, s_prairie, s_balt, s_docs, s_map
from s_alca import CELLW, NCELL

T = json.load(open('/home/claude/proj/timeline.json'))
LN = T['lines']
def L(i): return LN[i]['start']
def E(i): return LN[i]['end']
CH = {c[0]: c[1] for c in T['chapters']}
TITLE = CH['Title']; CA = CH['Exhibit A: The Coat']; CB = CH['Exhibit B: The Stone']; CC = CH['Exhibit C: The Head']; CF = CH['What the objects keep']
END = T['end_start']; TOTAL = T['total']

# ------------------------------------------------------------ overlays
def overlay(fr, fn):
    s, c = surface(W, H); fn(c); fr.screen_layer(to_np(s))

def loc_text(fr, lt, lines, start=0.4, dur=None, x=150, y=900):
    def fn(c):
        n = (lt - start) * 28
        if n <= 0: return
        a = 1.0 if dur is None else clamp((start + dur - lt) / 0.6)
        yy = y
        for i, l in enumerate(lines):
            text(c, l, x, yy, 'Special Elite', 34 if i == 0 else 28, (0.92, 0.88, 0.8, 0.9 * a), upto=n, spacing=0.08)
            n -= len(l); yy += 46
        c.set_source_rgba(0.92, 0.88, 0.8, 0.6 * a); c.rectangle(x, y - 52, min(260, (lt - start) * 400), 2); c.fill()
    overlay(fr, fn)

def center_text(fr, big, small=None, a=1.0, y=520, size=96, family='Cinzel', col=(0.95, 0.92, 0.85), small_size=36, italic=False, spacing=0.1, band=False):
    def fn(c):
        if a <= 0: return
        if band:
            g = cairo.LinearGradient(0, y - size * 1.4, 0, y + size * 0.9)
            g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(0.5, 0, 0, 0, 0.6 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
            c.set_source(g); c.rectangle(0, y - size * 1.4, W, size * 2.3); c.fill()
        text(c, big, W / 2, y, family, size, col + (a,), align=0.5, spacing=spacing, italic=italic)
        if small: text(c, small, W / 2, y + size * 0.85, 'Cormorant Garamond', small_size, col + (0.85 * a,), align=0.5, italic=True, spacing=0.05)
    overlay(fr, fn)

def fade_in_out(lt, d, fi=0.6, fo=0.6): return clamp(lt / fi) * clamp((d - lt) / fo)

# ------------------------------------------------------------ shot helpers
def head_world_x(ci): return ci * CELLW + 282 - CELLW * NCELL / 2
HEAD_Y = 563 - 450 + 40

def gal_walk(fr, lt, d, gt, x0, x1, beam=1.0, morning=0.0, guard=True, empty=()):
    gx = lerp(x0, x1, lt / d)
    ci = int(round((gx + 260 + CELLW * NCELL / 2 - 282) / CELLW)); ci = max(0, min(NCELL - 1, ci))
    tx = head_world_x(ci)
    # beam lingers on nearest head, drifting slightly
    s_alca.gallery(fr, gt, gx, (tx + 12 * math.sin(gt * 1.7), HEAD_Y), Cam(x=gx + 180, zoom=1.0 + 0.04 * lt / d, dof=5, focus=1.25),
                   guard_phase=gt * 4.2, beam_on=beam, morning=morning, guard=guard, empty=empty)

def room_focus(fr, lt, d, gt, idx, spots, zoom0=1.25, zoom1=1.4, yo=-60, look='archive'):
    x = s_exhibit.OBJ_X[idx] if idx is not None else 0
    s_exhibit.room(fr, gt, Cam(x=x * 2.0 + 30 * math.sin(gt * 0.2), y=yo, zoom=lerp(zoom0, zoom1, eio(lt / d)), dof=4, focus=2.0), spots=spots, look=look)

def tag_shot(fr, lt, d, gt, idx, lines, stampw):
    x = s_exhibit.OBJ_X[idx]
    sp = [0, 0, 0]; sp[idx] = 1
    cx = x * 2.0 + 260
    s_exhibit.room(fr, gt, Cam(x=cx, y=-40, zoom=lerp(1.5, 1.62, lt / d), dof=6, focus=2.0), spots=sp)
    total = sum(len(l[0]) for l in lines)
    typed = (lt - 0.2) * 32
    sk = clamp((lt - (total / 32 + 0.5)) / 0.35)
    tg = s_exhibit.tag_img(lines, stamp=stampw, stamp_k=sk, typed=typed, seed=idx + 5)
    sw = 0.05 * math.sin(gt * 1.1)
    fr.layer(Img(tg), z=1.25, wx=cx / 1.25 + 120, wy=-140, ax=48, ay=150, rot=-0.08 + sw, k=0.9, blur=0)

def chapter_card(fr, lt, d, gt, idx, ex, name, place):
    a = fade_in_out(lt - 0.3, d - 0.6, 0.8, 0.8)
    def fn(c):
        if a <= 0: return
        text(c, ex, 1420, 380, 'Special Elite', 36, (0.95, 0.85, 0.65, a), align=0.5, spacing=0.4)
        text(c, name, 1420, 500, 'Cinzel', 110, (0.97, 0.94, 0.88, a), align=0.5, spacing=0.06)
        c.set_source_rgba(0.95, 0.85, 0.65, 0.7 * a); c.rectangle(1420 - 160 * a, 540, 320 * a, 2); c.fill()
        text(c, place, 1420, 600, 'Cormorant Garamond', 40, (0.92, 0.88, 0.8, a), align=0.5, italic=True)
    room_x = s_exhibit.OBJ_X[idx]
    s_exhibit.room(fr, gt, Cam(x=room_x * 2.0 + 700, y=-60, zoom=lerp(1.1, 1.2, lt / d), dof=4, focus=2.0), spots=[1 if i == idx else 0.0 for i in range(3)])
    overlay(fr, fn)

def desk_doc(fr, lt, d, gt, doc, prog, zoom=1.0, x=0, y=0, rot=0.02, k=0.7, drift=40, look='paper'):
    s_docs.desk(fr, Cam(x=x + drift * (lt / d - 0.5), y=y, zoom=zoom * (1 + 0.05 * lt / d), roll=0.01 * math.sin(gt * 0.1)), look=look)
    s_docs.place(fr, doc, prog, 0, 0, rot, k=k)

def verdict(fr, lt, d, gt, year, who, word, seed, col=s_docs.RED):
    doc = s_docs.verdict_card(year, who, word, seed, col)
    p = clamp((lt - 0.9) / 0.35)
    desk_doc(fr, lt, d, gt, doc, round(p, 2), zoom=1.35, k=1.0, rot=(-0.03 if seed % 2 else 0.03))

# ------------------------------------------------------------ shot list
SH = []
def add(t0, t1, fn, name=''):
    SH.append((t0, t1, fn, name))

# COLD OPEN
def sh_open(fr, lt, d, gt):
    s_alca.exterior(fr, gt, Cam(x=-60 + 40 * lt / d, zoom=lerp(0.95, 1.1, eio(lt / d))), horizon=60)
    loc_text(fr, lt, ["ALCATRAZ ISLAND", "JUNE 12, 1962  ·  3:00 A.M."], start=1.0)
    fr.fade = clamp(lt / 2.0)
add(0, L('o2') - 0.2, sh_open, 'open ext')
add(L('o2') - 0.2, L('o3') - 0.2, lambda fr, lt, d, gt: gal_walk(fr, lt, d, gt, -1300, -650), 'gallery walk')
def sh_head1(fr, lt, d, gt):
    s_alca.head_closeup(fr, gt, (900 + 260 * lt / d, 330 + 30 * math.sin(gt)), 1.0, zoom=lerp(1.0, 1.08, lt / d), cx=-40)
    fr.look = LOOKS['cold']
add(L('o3') - 0.2, L('o4'), sh_head1, 'head1')
def sh_away(fr, lt, d, gt):
    gal_walk(fr, lt, d, gt, -500, 300, beam=clamp(1 - lt / d * 1.3))
add(L('o4'), L('o5') - 0.15, sh_away, 'guard away')
def sh_head2(fr, lt, d, gt):
    k = 0.35 + 0.65 * clamp(lt / 0.5) * clamp((d - 0.6 - lt) / 0.4)
    s_alca.head_closeup(fr, gt, (1120, 420), k, zoom=lerp(1.35, 1.75, ease(lt / d)), cx=lerp(120, 190, lt / d), cy=-20)
    fr.look = LOOKS['cold']
    if lt > d - 0.45: fr.fade = 0.0
add(L('o5') - 0.15, L('o6') - 0.3, sh_head2, 'head reveal')
def sh_room_dark(fr, lt, d, gt):
    s_exhibit.room(fr, gt, Cam(x=0, y=-60, zoom=lerp(0.75, 0.8, lt / d)), spots=(0.08, 0.08, 0.08))
    fr.fade = clamp(lt / 1.0)
add(L('o6') - 0.3, L('o7') - 0.1, sh_room_dark, 'room dark')
def mk_spot(i):
    def f(fr, lt, d, gt):
        sp = [0.08] * 3
        for j in range(i): sp[j] = 0.6
        sp[i] = clamp(lt / 0.25) * (0.9 + 0.1 * math.sin(lt * 40) * clamp(1 - lt * 2))
        s_exhibit.room(fr, gt, Cam(x=s_exhibit.OBJ_X[i] * 2.0, y=-60, zoom=lerp(1.25, 1.35, lt / d), dof=4, focus=2.0), spots=sp)
    return f
add(L('o7') - 0.1, L('o8') - 0.1, mk_spot(0), 'spot coat')
add(L('o8') - 0.1, L('o9') - 0.1, mk_spot(1), 'spot stone')
add(L('o9') - 0.1, L('o10'), mk_spot(2), 'spot head')
def sh_room_wide(fr, lt, d, gt):
    s_exhibit.room(fr, gt, Cam(x=0, y=-60, zoom=lerp(0.95, 0.72, ease(lt / d)), dof=3, focus=2.0), spots=(1, 1, 1))
add(L('o10'), TITLE, sh_room_wide, 'room wide')
def sh_title(fr, lt, d, gt):
    s_exhibit.room(fr, gt, Cam(x=0, y=-60, zoom=0.72 - 0.02 * lt / d), spots=(0.55, 0.55, 0.55))
    a = fade_in_out(lt - 0.5, d - 1.0, 1.2, 1.0)
    def fn(c):
        if a <= 0: return
        c.set_source_rgba(0, 0, 0, 0.55 * a); c.rectangle(0, 330, W, 380); c.fill()
        text(c, "THE COAT, THE STONE", W / 2, 480, 'Cinzel', 98, (0.97, 0.94, 0.88, a), align=0.5, spacing=0.08)
        text(c, "& THE HEAD", W / 2, 590, 'Cinzel', 98, (0.97, 0.94, 0.88, a), align=0.5, spacing=0.08)
        text(c, "three american mysteries", W / 2, 662, 'Cormorant Garamond', 40, (0.95, 0.85, 0.65, a), align=0.5, italic=True, spacing=0.15)
    overlay(fr, fn)
    fr.fade = clamp((d - lt) / 0.6)
add(TITLE, CA, sh_title, 'title')

# EXHIBIT A
add(CA, L('a1') - 0.2, lambda fr, lt, d, gt: chapter_card(fr, lt, d, gt, 0, 'EXHIBIT  A', 'THE COAT', 'Baltimore, Maryland · 1849'), 'card A')
BAY = [(-77.43, 37.54), (-77.0, 37.3), (-76.55, 37.12), (-76.25, 37.0), (-76.1, 37.4), (-76.25, 38.0), (-76.35, 38.5), (-76.4, 38.95), (-76.52, 39.2), (-76.61, 39.29)]
_mi, _P, (_mw, _mh) = s_map.map_img('east'); _msc = min(1720 / _mw, 960 / _mh)
def _mw_xy(lon, lat):
    x, y = _P(lon, lat); return (x - _mw / 2) * _msc, (y - _mh / 2) * _msc
_ri = _mw_xy(-77.43, 37.54); _ba = _mw_xy(-76.61, 39.29); _ny = _mw_xy(-74.0, 40.71)
def sh_mapA(fr, lt, d, gt):
    p = clamp((lt - 0.8) / (d - 1.5))
    u_ = ease(lt / d)
    P, sc, (w, h) = s_map.map_scene(fr, gt, Cam(x=lerp(_ri[0], lerp(_ba[0], _ny[0], 0.3), u_), y=lerp(_ri[1], lerp(_ba[1], _ny[1], 0.3), u_), zoom=lerp(2.6, 2.0, u_)), 'east',
        routes=[(BAY, p, False, (0.62, 0.08, 0.06, 0.9)), ([(-76.61, 39.29), (-75.16, 39.95), (-74.0, 40.71)], clamp((lt - d + 1.6) / 1.4), True, (0.3, 0.2, 0.1, 0.5))],
        labels=[('Richmond', clamp(lt / 0.6)), ('Baltimore', clamp((lt - 0.8 - (d - 1.5) * 0.9) / 0.5)), ('Philadelphia', clamp((lt - d + 1.4) / 0.6) * 0.6), ('New York', clamp((lt - d + 0.8) / 0.6) * 0.6)])
    loc_text(fr, lt, ["SEPTEMBER 27, 1849"], start=0.3, x=1380, y=180)
add(L('a1') - 0.2, L('a3'), sh_mapA, 'map A')
def sh_cameo(fr, lt, d, gt):
    s_docs.desk(fr, Cam(x=40 * lt / d, y=-20, zoom=lerp(1.0, 1.15, ease(lt / d))), lamp=(800, 300), lamp_r=1100)
    fr.layer(Img(s_docs.shadow_of(s_balt.cameo_img().a, 18, 0.8)), z=1.0, wx=16, wy=26, k=0.8)
    fr.layer(s_balt.cameo_img(), z=1.0, k=0.8)
    loc_text(fr, lt, ["EDGAR ALLAN POE", "1809 – 1849"], start=0.6, x=1300, y=820)
add(L('a3'), L('a4'), sh_cameo, 'cameo')
def sh_steam(fr, lt, d, gt):
    s_balt.steamer(fr, gt, Cam(x=lerp(-150, 150, lt / d), zoom=1.05), x_off=-300 + 260 * lt / d)
    loc_text(fr, lt, ["CHESAPEAKE BAY", "SEPTEMBER 28, 1849"], start=1.2)
add(L('a4'), L('a5'), sh_steam, 'steamer')
def sh_days(fr, lt, d, gt):
    labels = ["Sept. 28", "Sept. 29", "Sept. 30", "Oct. 1", "Oct. 2"]
    s_docs.desk(fr, Cam(zoom=1.1, y=-10, x=10 * lt), lamp=(700, 320))
    n = clamp(lt / (d * 0.8)) * 5
    for i in range(5):
        k = clamp(n - i)
        if k <= 0: continue
        doc = s_docs.diary_page(labels[i], 40 + i)
        s_docs.place(fr, doc, 1.0, -380 + i * 190 + (1 - eout(k)) * 300, -40 + i * 12 - (1 - eout(k)) * 200, -0.12 + i * 0.06, k=0.55)
    center_text(fr, "?", None, a=clamp((lt - d * 0.8) / 0.4) * 0.8, y=600, size=140, family='Playfair Display', col=(0.62, 0.08, 0.06))
add(L('a5'), L('a6') - 0.2, sh_days, 'five days')
def sh_st_wide(fr, lt, d, gt):
    u = ease(lt / d)
    s_balt.street(fr, gt, Cam(x=-60, y=lerp(-420, -40, u), zoom=lerp(0.9, 0.82, u)), poe=True, crowd=True)
    loc_text(fr, lt, ["BALTIMORE  ·  OCTOBER 3, 1849", "ELECTION DAY"], start=0.8)
add(L('a6') - 0.2, L('a7'), sh_st_wide, 'street wide')
def sh_walker(fr, lt, d, gt):
    wx = lerp(-900, 150, lt / d)
    s_balt.street(fr, gt, Cam(x=wx * 0.9 + 100, y=40, zoom=1.15), walker_x=wx, walker_phase=gt * 3.6)
add(L('a7'), L('a8'), sh_walker, 'walker')
def sh_find(fr, lt, d, gt):
    u = ease(lt / d)
    s_balt.street(fr, gt, Cam(x=lerp(300, 560, u), y=lerp(40, 160, u), zoom=lerp(1.15, 1.9, u), dof=6, focus=1.55), walker_x=150 + 60 * clamp(lt / 1.5), walker_phase=gt * 3.6 if lt < 1.5 else None, crowd=True)
add(L('a8'), L('a9'), sh_find, 'find poe')
def sh_poe_close(fr, lt, d, gt):
    u = ease(lt / d)
    s_balt.street(fr, gt, Cam(x=lerp(640, 690, u), y=lerp(230, 250, u), zoom=lerp(2.2, 2.6, u), dof=8, focus=1.55), walker_x=None, crowd=True, poe_glow=1.4)
add(L('a9'), L('a11'), sh_poe_close, 'poe close')
def sh_note(fr, lt, d, gt):
    t0 = L('a12') - L('a11'); dur = E('a12') - L('a12')
    p = clamp((lt - t0 + 0.3) / (dur + 0.3))
    # follow current line
    li = p * 12; y = (150 + li * 60 - 20 - 825) * 0.6
    y0 = (150 - 825) * 0.6
    s_docs.desk(fr, Cam(x=lerp(-60, -20, p) * 1.0, y=y if lt > t0 else y0, zoom=lerp(2.2, 2.0, p)), lamp=(500, 260))
    s_docs.place(fr, s_docs.walker_doc(), round(p, 3), 0, 0, 0.015, k=0.6)
add(L('a11'), L('a13'), sh_note, 'walker note')
def sh_hosp(fr, lt, d, gt, zoom0=0.9, zoom1=1.0, x0=0, x1=0, y0=0, **kw):
    u = ease(lt / d)
    s_balt.hospital(fr, gt, Cam(x=lerp(x0, x1, u), y=lerp(y0, y0, u), zoom=lerp(zoom0, zoom1, u), dof=3, focus=1.5), **kw)
def sh_h1(fr, lt, d, gt):
    sh_hosp(fr, lt, d, gt, 0.85, 0.95, -80, 40)
    loc_text(fr, lt, ["WASHINGTON COLLEGE HOSPITAL", "OCTOBER 3 – 7, 1849"], start=1.0)
add(L('a13'), L('a14'), sh_h1, 'hosp 1')
add(L('a14'), L('a15'), lambda fr, lt, d, gt: sh_hosp(fr, lt, d, gt, 1.3, 1.45, 140, 200, 150), 'hosp 2')
add(L('a15'), L('a16'), lambda fr, lt, d, gt: sh_hosp(fr, lt, d, gt, 1.1, 1.25, 350, 420, -120, shadows=clamp(lt / 1.2)), 'hosp shadows')
def sh_rey(fr, lt, d, gt):
    tw = L('a17') - L('a16')
    w = clamp((lt - tw + 0.1) / 0.5) * clamp((d - lt) / 1.4)
    sh_hosp(fr, lt, d, gt, 1.0, 1.15, 250, 420, -80, shadows=0.5, word=w)
add(L('a16'), L('a19'), sh_rey, 'reynolds')
def sh_dawn(fr, lt, d, gt):
    u = lt / d
    sh_hosp(fr, lt, d, gt, 0.95, 0.88, 0, -60, candle=clamp(1 - u * 1.6), dawn=clamp((u - 0.25) * 1.3) * 0.8, breathe=clamp(1 - u * 1.5))
    loc_text(fr, lt, ["SUNDAY, OCTOBER 7, 1849"], start=1.5)
add(L('a19'), L('a21'), sh_dawn, 'dawn')
def sh_card(fr, lt, d, gt):
    p = clamp((lt - (L('a22') - L('a21')) + 0.2) / 3.6)
    desk_doc(fr, lt, d, gt, s_docs.index_card_poe(), round(p, 2), zoom=1.45, k=1.0)
add(L('a21'), L('a23'), sh_card, 'index card')
def sh_news(fr, lt, d, gt):
    p = clamp((lt - 2.6) / 1.4)
    s_docs.desk(fr, Cam(x=lerp(-80, 20, lt / d), y=lerp(-120, 80, ease(lt / d)), zoom=lerp(1.1, 1.9, ease(lt / d))))
    s_docs.place(fr, s_docs.newspaper_doc(), round(p, 2), 0, 0, -0.02, k=0.75)
add(L('a23'), L('a25'), sh_news, 'newspaper')
def board_sh(cards):
    def f(fr, lt, d, gt):
        cs = [clamp((lt - 0.3 * i - (0.4 if c == 2 else 0)) / 0.6) if c else 0 for i, c in enumerate(cards)]
        cs = [1.0 if c == 1 else (clamp((lt - 0.3) / 0.6) if c == 2 else 0) for c in cards]
        s_docs.board(fr, gt, Cam(zoom=lerp(1.1, 0.95, ease(lt / d)) if sum(cards) else lerp(1.6, 1.3, ease(lt / d))), cards=cs)
    return f
add(L('a25'), L('a26'), board_sh((0, 0, 0, 0)), 'board coat')
def sh_obit(fr, lt, d, gt):
    p = clamp((lt - 4.0) / 2.0)
    s_docs.desk(fr, Cam(x=lerp(-60, -20, lt / d), y=lerp(-150, -60, ease(lt / d)), zoom=lerp(1.35, 1.55, lt / d)))
    s_docs.place(fr, s_docs.obit_doc(), round(p, 2), 0, 0, 0.02, k=0.85)
add(L('a26'), L('a27'), sh_obit, 'obit')
add(L('a27'), L('a28'), board_sh((2, 0, 0, 0)), 'board drink')
add(L('a28'), L('a29'), board_sh((1, 2, 0, 0)), 'board cooping')
def sh_coop(fr, lt, d, gt):
    half = d * 0.48
    if lt < half:
        s_balt.cooping(fr, gt, Cam(x=lerp(-100, 60, lt / half), zoom=lerp(1.0, 1.1, lt / half), dof=3, focus=1.5))
    else:
        s_balt.cooping(fr, gt, Cam(zoom=1.0), mode='proc', walk_t=lt - half)
add(L('a29'), L('a30'), sh_coop, 'cooping')
def sh_coop2(fr, lt, d, gt):
    u = ease(lt / d)
    s_balt.street(fr, gt, Cam(x=lerp(-200, 300, u), y=lerp(-40, 60, u), zoom=lerp(0.9, 1.25, u)), crowd=True)
add(L('a30'), L('a31'), sh_coop2, 'street again')
def sh_rabies(fr, lt, d, gt):
    p = clamp((lt - 4.5) / (d - 5.5))
    s_docs.desk(fr, Cam(x=lerp(-40, 30, lt / d), y=lerp(-60, 60, ease(lt / d)), zoom=lerp(1.3, 1.5, lt / d)), lamp=(700, 300))
    s_docs.place(fr, s_docs.rabies_doc(), round(p, 2), 0, 0, -0.015, k=0.85)
    loc_text(fr, lt, ["UNIVERSITY OF MARYLAND", "1996"], start=0.5, x=1350, y=180)
add(L('a31'), L('a33'), sh_rabies, 'rabies')
def sh_grave(fr, lt, d, gt):
    s_balt.graveyard(fr, gt, Cam(x=lerp(-150, 0, lt / d), zoom=lerp(0.95, 1.2, ease(lt / d))), lift=clamp((lt - 1.5) / 5))
    loc_text(fr, lt, ["BALTIMORE  ·  1875"], start=1.0)
add(L('a33'), L('a36'), sh_grave, 'grave')
add(L('a36'), L('a38'), board_sh((1, 1, 1, 2)), 'board all')
add(L('a38'), CB, lambda fr, lt, d, gt: tag_shot(fr, lt, d, gt, 0, [("EXHIBIT A", 40, 'Special Elite'), ("A stranger's coat", 30, 'Special Elite'), ("Baltimore, 1849", 30, 'Special Elite')], "OWNER: UNKNOWN"), 'tag A')

# EXHIBIT B
add(CB, L('b1') - 0.2, lambda fr, lt, d, gt: chapter_card(fr, lt, d, gt, 1, 'EXHIBIT  B', 'THE STONE', 'Douglas County, Minnesota · 1898'), 'card B')
def sh_pr1(fr, lt, d, gt):
    u = ease(lt / d)
    s_prairie.prairie(fr, gt, Cam(x=lerp(-250, 0, u), y=lerp(-60, 0, u), zoom=lerp(0.95, 1.05, u), dof=3, focus=1.5), phase=gt * 2)
    loc_text(fr, lt, ["NEAR KENSINGTON, MINNESOTA", "AUTUMN 1898"], start=1.0)
add(L('b1') - 0.2, L('b2'), sh_pr1, 'prairie')
add(L('b2'), L('b3'), lambda fr, lt, d, gt: s_prairie.prairie(fr, gt, Cam(x=lerp(-500, -350, lt / d), y=40, zoom=lerp(1.5, 1.6, lt / d), dof=5, focus=4), phase=gt * 2), 'farm')
add(L('b3'), L('b4'), lambda fr, lt, d, gt: s_prairie.prairie(fr, gt, Cam(x=lerp(200, 260, lt / d), y=lerp(170, 200, lt / d), zoom=lerp(1.9, 2.2, ease(lt / d)), dof=5, focus=1.5), phase=gt * 2.6), 'stump')
def sh_st1(fr, lt, d, gt):
    u = lt / d
    s_prairie.stone_closeup(fr, gt, Cam(y=lerp(-380, 120, ease(u)), zoom=lerp(1.25, 1.1, u)), lerp(-0.9, 0.9, u), look='dawn', bg=(0.05, 0.035, 0.03), warm=1.0)
add(L('b4'), L('b5'), sh_st1, 'stone reveal')
def sh_st2(fr, lt, d, gt):
    u = lt / d
    s_prairie.stone_closeup(fr, gt, Cam(x=lerp(-200, 120, u), y=-260, zoom=2.4), lerp(-1.0, 1.0, u), look='cold', elev=0.25)
add(L('b5'), L('b6'), sh_st2, 'runes macro')
TRANS = [('b7', [0, 1, 2, 3], "Eight Goths and twenty-two Norwegians, on a journey of exploration from Vinland to the west."),
         ('b8', [6, 7, 8], "We came home, and found ten men, red with blood and dead."),
         ('b9', [8, 9], "Ave Virgo Maria. Save us from evil.")]
def sh_trans(fr, lt, d, gt):
    t = gt
    cur = None
    for (i, lines, txt) in TRANS:
        if L(i) - 0.1 <= t: cur = (i, lines, txt)
    if t >= L('b10') - 0.2: cur = None
    gl = cur[1] if cur else None
    gk = clamp((t - L(cur[0]) + 0.2) / 0.6) if cur else 0
    yfoc = -560 + (s_prairie.line_y(gl[0]) + 64 * len(gl)) * 0.75 if cur else 0
    s_prairie.stone_closeup(fr, gt, Cam(x=0, y=lerp(-200, yfoc * 0.9, 1.0) if cur else -100, zoom=1.35 if cur else 1.05), -0.6, glow_line=gl, glow_k=gk, look='cold', elev=0.5)
    if cur:
        a = clamp((t - L(cur[0])) / 0.5)
        def fn(c):
            lines = wrap_lines(c, cur[2], 'Cormorant Garamond', 54, 1300, italic=True)
            c.set_source_rgba(0, 0, 0, 0.5 * a); c.rectangle(0, 820, W, 60 + 62 * len(lines)); c.fill()
            for k, l in enumerate(lines): text(c, l, W / 2, 880 + k * 62, 'Cormorant Garamond', 54, (0.98, 0.9, 0.72, a), align=0.5, italic=True)
        overlay(fr, fn)
    if t >= L('b10') - 0.2:
        k = clamp((t - L('b10') - 0.6) / 0.5)
        center_text(fr, "1362", None, a=k, y=640, size=220, family='Cinzel', col=(1.0, 0.82, 0.5))
add(L('b6'), L('b11'), sh_trans, 'translation')
NAV = [(8.0, 60.5), (-10, 62), (-30, 62.5), (-45, 61), (-52, 56), (-55.5, 51.6), (-65, 50), (-80, 50), (-88, 48), (-95.7, 45.8)]
def sh_mapB(fr, lt, d, gt):
    p = clamp((lt - 0.3) / (d - 1.0))
    def ex(c, P):
        a = clamp((lt - d * 0.6) / 0.6)
        x, y = P(-60, 36)
        text(c, "1362", x - 300, y, 'Cinzel', 70, (0.62, 0.08, 0.06, a))
        text(c, "Columbus: 1492", x + 40, y, 'Cormorant Garamond', 56, (0.2, 0.12, 0.06, a), italic=True)
    s_map.map_scene(fr, gt, Cam(x=lerp(250, -150, ease(lt / d)), y=lerp(-60, 40, ease(lt / d)), zoom=lerp(1.0, 1.15, lt / d)), 'north',
        routes=[(NAV, p, True, (0.62, 0.08, 0.06, 0.9))],
        labels=[('Norway', clamp(lt / 0.5)), ('Vinland', clamp((p - 0.5) / 0.1)), ('Kensington, Minn.', clamp((p - 0.95) / 0.05))], extra=ex)
add(L('b11'), L('b12'), sh_mapB, 'map B')
add(L('b12'), L('b13'), lambda fr, lt, d, gt: room_focus(fr, lt, d, gt, 1, (0.1, 1, 0.1), 1.1, 1.5), 'stone spot')
add(L('b13'), L('b14'), lambda fr, lt, d, gt: verdict(fr, lt, d, gt, "1899", "Scholars at Northwestern|and the University of Minnesota", "FORGERY", 81), 'v1899')
def sh_gran(fr, lt, d, gt):
    s_prairie.prairie(fr, gt, Cam(x=lerp(-620, -560, lt / d), y=60, zoom=2.0, dof=4, focus=4), show_farmer=False)
    fr.look = LOOKS['cold']
    loc_text(fr, lt, ["THE OHMAN FARM", "1899 – 1907"], start=0.6)
add(L('b14'), L('b15'), sh_gran, 'granary')
add(L('b15'), L('b16'), lambda fr, lt, d, gt: verdict(fr, lt, d, gt, "1907", "Hjalmar Holand acquires|the stone", "GENUINE", 82, (0.1, 0.35, 0.15, 0.9)), 'v1907')
def sh_smith(fr, lt, d, gt):
    room_focus(fr, lt, d, gt, 1, (0.1, 1, 0.1), 0.95, 1.15)
    loc_text(fr, lt, ["SMITHSONIAN INSTITUTION", "1948"], start=0.6)
add(L('b16'), L('b17'), sh_smith, 'smithsonian')
add(L('b17'), L('b18'), lambda fr, lt, d, gt: verdict(fr, lt, d, gt, "1958", "Erik Wahlgren:|The Kensington Stone,|A Mystery Solved", "HOAX", 83), 'v1958')
def sh_tape(fr, lt, d, gt):
    s_docs.desk(fr, Cam(x=lerp(-60, 60, lt / d), zoom=lerp(1.0, 1.15, lt / d)))
    s_docs.tape_recorder(fr, gt, 0, 0, k=0.9, playing=lt > 0.8)
    loc_text(fr, lt, ["THE GRAN TAPES", "RECORDED 1967  ·  RELEASED 1976"], start=0.6, x=150, y=200)
add(L('b18'), L('b20'), sh_tape, 'tape')
add(L('b20'), L('b22'), lambda fr, lt, d, gt: verdict(fr, lt, d, gt, "1935", "Olof Ohman dies.|He never admitted a hoax.", "UNPROVEN", 84, (0.25, 0.25, 0.3, 0.9)), 'v1935')
def sh_macro(fr, lt, d, gt):
    u = lt / d
    s_prairie.stone_closeup(fr, gt, Cam(x=lerp(-300, 0, u), y=lerp(-100, 80, u), zoom=lerp(3.0, 3.4, u)), lerp(-1.0, 1.0, u), look='cold', elev=0.12)
    loc_text(fr, lt, ["WEATHERING IN THE GROOVES", "GEOLOGIST SCOTT WOLTER, 2000s"], start=0.8)
add(L('b22'), L('b23'), sh_macro, 'macro')
def sh_museum(fr, lt, d, gt):
    room_focus(fr, lt, d, gt, 1, (0.15, 1, 0.15), 1.25, 1.05)
    loc_text(fr, lt, ["RUNESTONE MUSEUM", "ALEXANDRIA, MINNESOTA"], start=0.6)
add(L('b23'), L('b25'), sh_museum, 'museum')
add(L('b25'), CC, lambda fr, lt, d, gt: tag_shot(fr, lt, d, gt, 1, [("EXHIBIT B", 40, 'Special Elite'), ("A stone dated 1362", 30, 'Special Elite'), ("Douglas County, 1898", 30, 'Special Elite')], "CARVER: UNKNOWN"), 'tag B')

# EXHIBIT C
add(CC, L('c1') - 0.2, lambda fr, lt, d, gt: chapter_card(fr, lt, d, gt, 2, 'EXHIBIT  C', 'THE HEAD', 'Alcatraz Island · 1962'), 'card C')
add(L('c1') - 0.2, L('c2'), lambda fr, lt, d, gt: gal_walk(fr, lt, d, gt, 200, 600), 'gallery again')
def sh_ext2(fr, lt, d, gt):
    u = ease(lt / d)
    s_alca.exterior(fr, gt, Cam(x=lerp(-300, 100, u), zoom=lerp(1.25, 1.0, u)), horizon=60)
    loc_text(fr, lt, ["U.S. PENITENTIARY, ALCATRAZ", "1934 – 1963"], start=0.8)
add(L('c2'), L('c3'), sh_ext2, 'ext wide')
def sh_ext3(fr, lt, d, gt):
    u = ease(lt / d)
    s_alca.exterior(fr, gt, Cam(x=lerp(400, 200, u), y=lerp(300, 200, u), zoom=lerp(1.6, 1.4, u)), horizon=60, fogk=1.6)
add(L('c3'), L('c4'), sh_ext3, 'ext water')
def sh_ids(fr, lt, d, gt):
    s_docs.desk(fr, Cam(x=lerp(-80, 80, lt / d), zoom=lerp(0.95, 1.05, lt / d)), lamp=(900, 350))
    names = ["FRANK LEE MORRIS", "JOHN WILLIAM ANGLIN", "CLARENCE ANGLIN"]
    for i in range(3):
        k = clamp((lt - 0.2 - i * 0.9) / 0.5)
        if k <= 0: continue
        s_docs.place(fr, s_docs.id_card(names[i], 50 + i), round(clamp((lt - 1.2 - i * 0.9) / 0.4), 2), -560 + i * 560, -60 + (i % 2) * 100 - (1 - eout(k)) * 300, -0.06 + i * 0.05, k=0.62)
add(L('c4'), L('c5'), sh_ids, 'id cards')
add(L('c5'), L('c6'), lambda fr, lt, d, gt: s_alca2.vent(fr, gt, Cam(zoom=lerp(1.0, 1.25, ease(lt / d)), x=lerp(-40, 40, lt / d)), dig=0.15 + 0.55 * lt / d), 'vent dig')
def sh_panel(fr, lt, d, gt):
    s_alca2.vent(fr, gt, Cam(zoom=lerp(0.85, 0.95, lt / d)), dig=0.7, panel=clamp((lt - 0.6) / 1.0), hand=lt < 0.6, light=0.8)
    loc_text(fr, lt, ["EVENING MUSIC HOUR"], start=3.5)
add(L('c6'), L('c7'), sh_panel, 'vent panel')
add(L('c7'), L('c8'), lambda fr, lt, d, gt: s_alca2.corridor(fr, gt, Cam(zoom=0.95, y=lerp(150, -250, ease(lt / d))), climb=lt / d), 'corridor')
add(L('c8'), L('c9'), lambda fr, lt, d, gt: s_alca2.workshop(fr, gt, Cam(x=lerp(-200, 150, lt / d), zoom=lerp(1.0, 1.15, lt / d))), 'workshop')
def sh_heads(fr, lt, d, gt):
    t0 = L('c10') - L('c9'); t1 = L('c11') - L('c9'); t2 = L('c12') - L('c9')
    stage = clamp((lt - t0) / (t1 - t0)) + clamp((lt - t1) / (t2 - t1 + 0.4))
    s_alca2.head_stage(fr, gt, Cam(zoom=lerp(1.0, 1.25, ease(lt / d)), x=lerp(0, 80, lt / d)), stage, light=(lerp(800, 1200, lt / d), 360))
add(L('c9'), L('c13'), sh_heads, 'head making')
def sh_nightcells(fr, lt, d, gt):
    u = lt / d
    s_alca.gallery(fr, gt, 0, (0, 0), Cam(x=lerp(-700, -100, u), zoom=1.15, dof=4, focus=1.6), guard=False, beam_on=0.0)
    loc_text(fr, lt, ["JUNE 11, 1962", "AFTER THE 9:30 P.M. COUNT"], start=0.6)
add(L('c13'), L('c14'), sh_nightcells, 'cells night')
add(L('c14'), L('c15'), lambda fr, lt, d, gt: s_alca2.vent(fr, gt, Cam(zoom=1.1 + 0.05 * math.sin(gt * 9) * 0.1), dig=0.0, hand=True, light=0.7), 'west stuck')
add(L('c15'), L('c16'), lambda fr, lt, d, gt: s_alca2.roof(fr, gt, Cam(x=lerp(-150, 150, lt / d), zoom=1.05), cross=lt / d), 'roof')
add(L('c16'), L('c17'), lambda fr, lt, d, gt: s_alca2.shore(fr, gt, Cam(zoom=lerp(1.0, 1.1, lt / d)), push=lt / d * 0.5), 'launch')
def sh_gone(fr, lt, d, gt):
    s_alca2.shore(fr, gt, Cam(zoom=1.1), push=0.5 + lt / d, raft_on=True, figures=clamp(1 - lt / d * 1.5), fogk=1.6)
add(L('c17'), L('c18'), sh_gone, 'gone')
add(L('c18'), L('c19'), lambda fr, lt, d, gt: gal_walk(fr, lt, d, gt, -900, -200), 'guards look')
def sh_roll(fr, lt, d, gt):
    ci = 4; hx = head_world_x(ci)
    tr = L('c19') + 5.6 - L('c19')
    reach = clamp((lt - tr + 1.6) / 1.2)
    p = clamp((lt - tr) / 1.6)
    s_alca.gallery(fr, gt, hx - 230, (hx, HEAD_Y), Cam(x=lerp(hx - 400, hx - 60, ease(lt / d)), y=lerp(0, 60, ease(lt / d)), zoom=lerp(1.0, 1.5, ease(lt / d)), dof=4, focus=1.5),
                   guard_phase=None, beam_on=0.0, morning=0.55, empty=(ci,), roll=(ci, p), guard_reach=reach)
    loc_text(fr, lt, ["JUNE 12, 1962", "MORNING COUNT"], start=0.6)
add(L('c19'), L('c20'), sh_roll, 'head roll')
add(L('c20'), L('c21'), lambda fr, lt, d, gt: s_alca2.search(fr, gt, Cam(zoom=lerp(1.0, 1.1, lt / d))), 'search')
def sh_drift(fr, lt, d, gt):
    s_alca2.drift(fr, gt, Cam(zoom=1.0), 'paddle' if lt < d * 0.45 else 'packet', pt=lt % (d * 0.45))
add(L('c21'), L('c22'), sh_drift, 'drift')
add(L('c22'), L('c23'), lambda fr, lt, d, gt: s_alca2.shore(fr, gt, Cam(zoom=0.95), raft_on=False, fogk=2.0), 'empty bay')
add(L('c23'), L('c24'), lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, s_docs.case_file("FEDERAL BUREAU OF INVESTIGATION", "San Francisco Office · June 1962", "CLOSED 1979", 91), round(clamp((lt - 2.0) / 0.4), 2), zoom=1.3, k=0.85), 'fbi')
add(L('c24'), L('c25'), lambda fr, lt, d, gt: desk_doc(fr, lt, d, gt, s_docs.case_file("U.S. MARSHALS SERVICE", "Case adopted 1979", "OPEN", 92, (0.7, 0.72, 0.66)), round(clamp((lt - 2.2) / 0.4), 2), zoom=1.3, k=0.85), 'marshals')
def sh_letter(fr, lt, d, gt):
    s_docs.desk(fr, Cam(x=lerp(-100, 60, lt / d), y=lerp(-40, 40, lt / d), zoom=lerp(1.05, 1.25, lt / d)))
    s_docs.place(fr, s_docs.envelope2013(), 1.0, -260, 200, -0.08, k=0.7)
    s_docs.place(fr, s_docs.letter2013(), round(clamp((lt - 2.0) / 2.5), 2), 180, -80, 0.05, k=0.7)
add(L('c25'), L('c26'), sh_letter, 'letter')
add(L('c26'), CF, lambda fr, lt, d, gt: tag_shot(fr, lt, d, gt, 2, [("EXHIBIT C", 40, 'Special Elite'), ("A head of soap and paper", 30, 'Special Elite'), ("Alcatraz, 1962", 30, 'Special Elite')], "OWNER: MISSING"), 'tag C')

# FINALE
def sh_f1(fr, lt, d, gt):
    marks = [L('f2') - CF, L('f3') - CF, L('f4') - CF]
    x = 0
    if lt >= marks[0]: x = s_exhibit.OBJ_X[0]
    if lt >= marks[1]: x = s_exhibit.OBJ_X[1]
    if lt >= marks[2]: x = s_exhibit.OBJ_X[2]
    s_exhibit.room(fr, gt, Cam(x=x * 2.0 + 30 * math.sin(gt * 0.3), y=-60, zoom=1.0 if x == 0 else 1.3, dof=4, focus=2.0), spots=(1, 1, 1))
add(CF, L('f5'), sh_f1, 'finale objects')
add(L('f5'), L('f6'), lambda fr, lt, d, gt: s_exhibit.room(fr, gt, Cam(y=-60, zoom=lerp(1.0, 0.72, ease(lt / d))), spots=(1, 1, 1)), 'finale wide')
add(L('f6'), L('f7'), lambda fr, lt, d, gt: s_balt.street(fr, gt, Cam(x=lerp(500, 600, lt / d), y=200, zoom=lerp(1.8, 2.0, lt / d), dof=6, focus=1.55), crowd=False), 'f coat')
add(L('f7'), L('f8'), lambda fr, lt, d, gt: s_prairie.stone_closeup(fr, gt, Cam(zoom=1.1, y=lerp(-100, 50, lt / d)), lerp(-0.8, 0.8, lt / d), glow_line=list(range(10)), glow_k=0.35, look='cold'), 'f stone')
def sh_f8(fr, lt, d, gt):
    half = d * 0.55
    if lt < half: s_alca2.shore(fr, gt, Cam(zoom=1.05), push=0.2 + lt / d * 0.3, fogk=1.8)
    else: s_alca2.drift(fr, gt, Cam(zoom=1.0), 'paddle', pt=lt - half); fr.look = LOOKS['cold']
add(L('f8'), L('f9'), sh_f8, 'f cell')
def q(fr, lt, d, gt, scene, qtext):
    scene(fr, lt, d, gt)
    center_text(fr, qtext, None, a=fade_in_out(lt - 0.2, d - 0.2, 0.5, 0.4), y=560, size=72, family='Playfair Display', italic=True, spacing=0.02, band=True)
add(L('f9'), L('f10'), lambda fr, lt, d, gt: q(fr, lt, d, gt, lambda fr, lt, d, gt: s_balt.street(fr, gt, Cam(x=0, y=-40, zoom=0.85), poe=False, crowd=False), "Where did he go?"), 'q1')
add(L('f10'), L('f11'), lambda fr, lt, d, gt: q(fr, lt, d, gt, lambda fr, lt, d, gt: s_prairie.stone_closeup(fr, gt, Cam(zoom=1.6, y=-200), 0.3, look='cold'), "Who carved it?"), 'q2')
add(L('f11'), L('f12'), lambda fr, lt, d, gt: q(fr, lt, d, gt, lambda fr, lt, d, gt: s_alca.exterior(fr, gt, Cam(zoom=1.0), horizon=60, fogk=1.5), "Did they reach the shore?"), 'q3')
def sh_out(fr, lt, d, gt):
    t1 = L('f13') - L('f12')
    sp = [clamp(1 - (lt - 0.3) / 0.15), clamp(1 - (lt - t1 * 0.6) / 0.15), clamp(1 - (lt - t1 - 0.9) / 0.15)]
    s_exhibit.room(fr, gt, Cam(y=-60, zoom=0.75), spots=sp, dust=1.0)
add(L('f12'), END, sh_out, 'lights out')
def sh_end(fr, lt, d, gt):
    fr.clear((0, 0, 0)); fr.look = LOOKS['archive']; fr.bloom = 0; fr.rays = None
    a = fade_in_out(lt - 0.6, d - 1.0, 1.0, 1.0)
    def fn(c):
        text(c, "THE COAT, THE STONE & THE HEAD", W / 2, 420, 'Cinzel', 64, (0.95, 0.92, 0.86, a), align=0.5, spacing=0.08)
        text(c, "Sources", W / 2, 540, 'Cormorant Garamond', 36, (0.95, 0.85, 0.65, a), align=0.5, italic=True)
        srcs = ["National Park Service · Edgar Allan Poe Society of Baltimore", "Minnesota Historical Society (MNopedia) · Minnesota History, 1976",
                "FBI · U.S. Marshals Service · National Park Service, Alcatraz"]
        for i, s_ in enumerate(srcs): text(c, s_, W / 2, 600 + i * 46, 'Cormorant Garamond', 32, (0.85, 0.82, 0.76, a * 0.9), align=0.5)
        text(c, "Illustrations are reconstructions, not photographs.", W / 2, 800, 'Cormorant Garamond', 28, (0.7, 0.68, 0.62, a * 0.8), align=0.5, italic=True)
    overlay(fr, fn)
add(END, TOTAL, sh_end, 'end')

SH.sort(key=lambda s: s[0])
def check():
    for i in range(len(SH) - 1):
        if abs(SH[i][1] - SH[i + 1][0]) > 1e-6: print('GAP/OVERLAP', SH[i][3], SH[i][1], SH[i + 1][3], SH[i + 1][0])
    print(len(SH), 'shots, end', SH[-1][1], 'total', TOTAL)

if __name__ == '__main__': check()
