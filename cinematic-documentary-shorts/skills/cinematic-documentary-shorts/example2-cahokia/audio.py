"""Cahokia: narration + original soundfont score + designed SFX -> final stereo mix (-16 LUFS target)."""
import os, sys
sys.path.insert(0, '/home/claude/cahokia')
from audio_base import *

SHOT = {s[3]: (s[0], s[1]) for s in seq.SH}
def S0(n): return SHOT[n][0]
def S1(n): return SHOT[n][1]
def span(n): return S0(n), S1(n) - S0(n)
CH = CHT

# ------------------------------------------------------------ extra generators
def sfx_crickets(d, k=0.06, rate=1.0):
    t = np.arange(int(d * SR)) / SR; out = np.zeros(len(t), np.float32)
    for v in range(5):
        f = rng.uniform(3800, 5200); pr = rng.uniform(2.5, 4.5) * rate; ph = rng.uniform(0, 6)
        chirp = (np.sin(2 * np.pi * pr * t + ph) > 0.55).astype(np.float32)
        chirp = lp(chirp, 60) * np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * t / rng.uniform(5, 11) + ph))
        out += chirp
    return np.stack([out, np.roll(out, 700)], 1) * k

def sfx_cicada(d, k=0.05):
    t = np.arange(int(d * SR)) / SR
    am = (0.6 + 0.4 * np.sin(2 * np.pi * t / 6.0)) * (0.8 + 0.2 * np.sin(2 * np.pi * 47 * t))
    x = bp(noise(d), 4200, 7500) * am
    return np.stack([x, np.roll(x, 1100)], 1) * k

def sfx_bird(k=0.12):
    d = rng.uniform(0.25, 0.6); t = np.arange(int(d * SR)) / SR
    f0 = rng.uniform(2200, 3600); f = f0 * (1 + 0.35 * np.sin(2 * np.pi * rng.uniform(6, 14) * t)) * (1 - 0.2 * t / d)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2
    return verb(x.astype(np.float32) * k, 0.7, 0.3)

def birds_bed(d, k=0.1, rate=0.5):
    out = buf_d(d)
    tt = rng.uniform(0.3, 1.5)
    while tt < d - 1:
        b = st(sfx_bird(k * rng.uniform(0.5, 1.0))); i = int(tt * SR)
        n = min(len(b), len(out) - i); out[i:i + n] += b[:n] * np.array([1 - rng.uniform(0, 0.6), 1 - rng.uniform(0, 0.6)], np.float32)
        tt += rng.exponential(1 / rate)
    return out

def buf_d(d): return np.zeros((int(d * SR), 2), np.float32)
def st(x): return x if x.ndim == 2 else np.stack([x, x], 1)

def sfx_grasswind(d, k=0.2):
    n = noise(d); t = np.arange(len(n)) / SR
    g = 0.5 + 0.5 * np.sin(2 * np.pi * t / 7.0) * np.sin(2 * np.pi * t / 3.1 + 1)
    x = bp(n, 1800, 7000) * 0.35 * g + bp(n, 200, 800) * 0.5 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 11))
    return np.stack([x, np.roll(x, 1900)], 1) * k

def sfx_drum(d, bpm=72, k=0.18):
    out = np.zeros(int(d * SR), np.float32); step = 60 / bpm; t = 0.0; i = 0
    while t < d - 0.5:
        th = sfx_thump(62 if i % 4 == 0 else 74, 0.45, 1.0 if i % 4 == 0 else 0.55); j = int(t * SR)
        out[j:j + len(th)] += th[:max(0, len(out) - j)]; t += step; i += 1
    return verb(lp(out, 900) * k, 0.9, 0.45)

def sfx_chop(k=0.6):
    c = sfx_click(0.9); th = sfx_thump(150, 0.18, 0.9)
    y = np.zeros(len(th) + 200, np.float32); y[:len(c)] += c; y[100:100 + len(th)] += th
    return verb(y * k, 0.6, 0.3)

def sfx_treefall(d=3.0):
    t = np.arange(int(d * SR)) / SR
    creak = bp(signal.sawtooth(2 * np.pi * (90 + 40 * t) * t) * (t < 1.4), 200, 1200) * 0.3
    rush = bp(noise(d), 400, 3000) * np.clip((t - 1.0) / 1.2, 0, 1) ** 2 * (t < 2.3) * 0.5
    crash = lp(noise(d), 500) * np.exp(-np.clip(t - 2.3, 0, None) * 4) * (t >= 2.3) * 1.2
    return verb((creak + rush + crash).astype(np.float32), 0.85, 0.4)

def sfx_pour(d=1.2, k=0.3):
    t = np.arange(int(d * SR)) / SR
    x = bp(noise(d), 600, 4000) * np.sin(np.pi * t / d) ** 0.5 * (0.6 + 0.4 * np.abs(lp(noise(d), 30)) * 6)
    return (x * k).astype(np.float32)

def sfx_water(d, k=0.2):
    n = noise(d); t = np.arange(len(n)) / SR
    lap = lp(n, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 3.3) * np.sin(2 * np.pi * t / 5.1))
    gl = np.zeros(len(n), np.float32)
    for i in rng.integers(0, len(n) - 2000, int(d * 3)):
        f = rng.uniform(500, 1400); tt = np.arange(1500) / SR
        gl[i:i + 1500] += np.sin(2 * np.pi * f * tt * (1 + 3 * tt)) * np.exp(-tt * 40) * 0.3
    x = lap + gl
    return np.stack([x, np.roll(x, 1500)], 1) * k

def sfx_thunder(d=5.0, k=0.6):
    t = np.arange(int(d * SR)) / SR
    x = lp(noise(d), 220) * (np.exp(-t * 0.9) * (0.6 + 0.4 * np.abs(lp(noise(d), 3)) * 8))
    return verb((x * k).astype(np.float32), 0.95, 0.5)

def sfx_bell(f=660, d=5.0, k=0.25):
    t = np.arange(int(d * SR)) / SR; x = np.zeros(len(t), np.float32)
    for r, a, dec in ((1.0, 1.0, 1.2), (2.0, 0.5, 1.8), (2.4, 0.35, 2.2), (3.0, 0.25, 2.8), (4.2, 0.15, 3.5)):
        x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dec)
    return verb(x * k, 0.85, 0.45)

def sfx_clock(d, k=0.12, bpm=60):
    out = np.zeros(int(d * SR), np.float32); step = 60 / bpm
    for i in range(int(d / step)):
        c = sfx_click(0.55 if i % 2 else 0.4); j = int(i * step * SR)
        c = bp(c, 1500, 6000) if i % 2 else bp(c, 900, 4000)
        out[j:j + len(c)] += c[:max(0, len(out) - j)]
    return verb(out * k, 0.4, 0.25)

def sfx_room(d, k=0.02):
    x = lp(noise(d), 500) * 0.6 + hp(noise(d), 3000) * 0.05
    return np.stack([x, np.roll(x, 800)], 1) * k

def sfx_traffic(d, k=0.08):
    n = noise(d); t = np.arange(len(n)) / SR
    x = lp(n, 300) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 8.0)) + bp(n, 400, 1500) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 4.7))
    return np.stack([x, np.roll(x, 2500)], 1) * k

def sfx_hooves(d, k=0.15):
    out = np.zeros(int(d * SR), np.float32); t = 0.0
    while t < d - 0.2:
        th = sfx_thump(rng.uniform(70, 110), 0.12, rng.uniform(0.3, 0.8)); j = int(t * SR)
        out[j:j + len(th)] += th[:max(0, len(out) - j)]; t += rng.exponential(0.07)
    return verb(lp(out, 600) * k, 0.7, 0.35)

def sfx_trowel(d, k=0.2):
    out = np.zeros(int(d * SR), np.float32); t = 0.2
    while t < d - 0.6:
        s_ = sfx_scrape(rng.uniform(0.25, 0.45), 0.5); j = int(t * SR)
        s_ = s_[:, 0] if s_.ndim == 2 else s_
        out[j:j + len(s_)] += s_[:max(0, len(out) - j)]; t += rng.uniform(0.6, 1.1)
    return out * k

def sfx_pin(k=0.5):
    c = sfx_click(0.7); th = sfx_thump(300, 0.06, 0.4)
    y = np.zeros(max(len(c), len(th) + 60) + 10, np.float32); y[:len(c)] += c; y[60:60 + len(th)] += th
    return verb(y * k, 0.3, 0.2)

def sfx_drone(d, f=36.7, k=0.1):
    t = np.arange(int(d * SR)) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t) + 0.3 * np.sin(2 * np.pi * f * 2.01 * t)) * env(len(t), min(2.0, d / 3), min(2.0, d / 3))
    return verb((x * k).astype(np.float32), 0.9, 0.4)

def sfx_shutter(k=0.4):
    a = sfx_click(0.8); b = sfx_click(0.5)
    y = np.zeros(int(0.15 * SR), np.float32); y[:len(a)] += a; y[int(0.06 * SR):int(0.06 * SR) + len(b)] += b
    return y * k

def sfx_clink(k=0.15):
    d = 0.4; t = np.arange(int(d * SR)) / SR; f = rng.uniform(2500, 4200)
    x = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.7 * t)) * np.exp(-t * 18)
    return verb(x.astype(np.float32) * k, 0.6, 0.3)

# ------------------------------------------------------------ ambience beds by shot
AMB = {
    'prairie': ['open crane', 'brack walks', 'ninety feet', 'forty mounds', 'monks garden', 'wheat summit', 'sherds flint', 'concluded ghost', 'nobody knows', 'land empty?', 'if crops failed', 'TITLE', 'they were called', 'osage'],
    'city': ['city reveal', 'by hand', 'rises abruptly', 'basket by basket', 'grand plaza', 'not yet', 'card 1', 'summit fire', 'recap rise', 'first family', 'warm corn', 'lived through it'],
    'woodhenge': ['woodhenge'],
    'dusk': ['card 2', 'wall rises', 'bastions', 'no invader', 'mound 72', 'leave in droves', 'recap wall', 'recap leaving'],
    'night': ['card 3', 'single night?', 'fires go out / wall'],
    'desk': ['title page', 'newspaper', 'jefferson letter', 'name unknown', 'six sq mi', 'population', 'trade map', 'teeth 1 in 5', 'wall plan', 'through neighborhoods', 'rebuilt x3', '270 plan',
             '2016 study', 'mass graves', 'rivals card', 'pop chart', '+33 ft', 'timing damning', 'caveat', 'river verdict', '1993 idea', 'rankin quote + verdict', 'no evidence', 'two centuries',
             'mueller quote', 'case open', 'suspects board', 'mystery board', 'three not proven', 'all evidence'],
    'lab': ['core flood', 'no large floods', 'drier summers', 'traces', 'rebound', 'recap flood', '14 stages', 'shell beads'],
    'lake': ['card river', 'river', 'coring raft', 'card 4', 'lake records'],
    'forest': ['card forest', 'felling', 'cut forests', 'logs', 'warning'],
    'rain': ['erosion'],
    'trench': ['rankin trench', 'where mud should be', 'not there', 'stable ground', 'back to soil'],
    'dry': ['card sky', 'the sky', 'less corn', 'hungry leave', 'recap drought'],
    'archive': ['1967 dig'],
    'later': ['illinois villages', 'card 5', '1735 village', 'same terrace', 'illinois tribe'],
    'modern': ['sugarloaf'],
}
def amb_gen(kind, d):
    if kind == 'prairie': return sfx_grasswind(d, 0.22) + sfx_crickets(d, 0.025) + birds_bed(d, 0.07, 0.35)
    if kind == 'city': return st(sfx_murmur(d, 0.1)) * 0.9 + sfx_grasswind(d, 0.08) + birds_bed(d, 0.05, 0.25) + st(sfx_drum(d, 66, 0.08)) * 0.7
    if kind == 'woodhenge': return sfx_grasswind(d, 0.14) + birds_bed(d, 0.08, 0.6) + st(sfx_drone(d, 49, 0.05))
    if kind == 'dusk': return sfx_wind(d, 0.18) + sfx_crickets(d, 0.03) + st(sfx_crackle(d, 0.04))
    if kind == 'night': return sfx_crickets(d, 0.05, 0.8) + st(sfx_crackle(d, 0.05)) + sfx_wind(d, 0.08)
    if kind == 'desk': return sfx_room(d, 0.03) + st(sfx_clock(d, 0.08))
    if kind == 'lab': return sfx_room(d, 0.02) + st(sfx_hum(d, 60, 0.02))
    if kind == 'lake': return sfx_water(d, 0.18) + birds_bed(d, 0.05, 0.25) + sfx_grasswind(d, 0.06)
    if kind == 'forest': return sfx_grasswind(d, 0.14) + sfx_wind(d, 0.12) + birds_bed(d, 0.08, 0.5)
    if kind == 'rain': return sfx_rain(d, 1.0) + sfx_wind(d, 0.2)
    if kind == 'trench': return sfx_room(d, 0.02) + sfx_grasswind(d, 0.08) + st(sfx_trowel(d, 0.12))
    if kind == 'dry': return sfx_cicada(d, 0.05) + sfx_wind(d, 0.12)
    if kind == 'archive': return st(sfx_hum(d, 50, 0.025)) + st(sfx_crackle(d, 0.08)) + sfx_wind(d, 0.06)
    if kind == 'later': return sfx_grasswind(d, 0.18) + birds_bed(d, 0.07, 0.4)
    if kind == 'modern': return sfx_traffic(d, 0.1) + sfx_crickets(d, 0.03)
    return buf_d(d)

def ambience():
    out = buf()
    kinds = {}
    for k, names in AMB.items():
        for n in names: kinds[n] = k
    # merge consecutive shots of the same kind into one bed with 0.5 s crossfades
    segs = []
    for (t0, t1, fn, name) in seq.SH:
        k = kinds.get(name)
        if segs and segs[-1][2] == k and abs(segs[-1][1] - t0) < 1e-6: segs[-1][1] = t1
        else: segs.append([t0, t1, k])
    for (t0, t1, k) in segs:
        if k is None: continue
        d = t1 - t0 + 1.0
        x = amb_gen(k, d); x = x[:int(d * SR)]
        e = env(len(x), 0.5, 0.5)[:, None]
        put(out, x * e, t0 - 0.5, 1.0)
    return out

# ------------------------------------------------------------ score
def score():
    s = tsf.Synth(samplerate=SR, gain=-6)
    sfid = s.sfload('/home/claude/assets/gu.sf2')
    progs = {0: 48, 1: 43, 2: 73, 3: 46, 4: 60, 5: 47, 6: 45, 7: 8, 8: 68, 10: 0, 11: 89, 12: 42, 13: 12, 14: 52}
    for ch, p in progs.items(): s.program_select(ch, sfid, 0, p)
    ev = []
    def chord(t, ch, keys, vel, d):
        for k in keys: ev.append((t, ch, k, vel, d))
    def note(t, ch, k, vel, d): ev.append((t, ch, k, vel, d))
    def mel(t, ch, notes, durs, vel, gap=1.0):
        for n_, d_ in zip(notes, durs):
            if n_: note(t, ch, n_, vel, d_ * gap * 1.05)
            t += d_ * gap
        return t
    def pads(t0, t1, prog_, per, ch=0, vel=38, bass=True, high=None):
        t = t0; i = 0
        while t < t1 - 0.5:
            c = prog_[i % len(prog_)]; dd = min(per, t1 - t)
            chord(t, ch, c[1:], vel, dd)
            if bass: note(t, 1, c[0] - 12, vel + 12, dd)
            if high is not None: chord(t, high, [k + 12 for k in c[2:4]], vel - 6, dd)
            t += per; i += 1
    def osti(t0, t1, pat, step, ch, vel, tr=0):
        t = t0; i = 0
        while t < t1 - 0.2:
            note(t, ch, pat[i % len(pat)] + tr, vel, step * 0.9); t += step; i += 1
    D = [38, 50, 57, 62, 66]; G = [43, 50, 55, 59, 62]; A = [45, 52, 57, 61, 64]; Bm = [47, 50, 54, 59, 62]; Em = [40, 52, 55, 59, 64]
    Dm = [38, 50, 53, 57, 62]; Bb = [34, 50, 53, 58, 62]; Gm = [43, 50, 55, 58, 62]; A7 = [45, 49, 55, 57, 64]; Am = [45, 52, 57, 60, 64]
    F = [41, 53, 57, 60, 65]; C = [36, 52, 55, 60, 64]; Fm = [41, 53, 56, 60, 65]
    THEME = [74, 76, 78, 81, 78, 76, 74, 69]; TD = [1.0, 0.5, 0.5, 1.5, 0.5, 0.5, 1.0, 2.0]
    THEME2 = [69, 71, 74, 76, 74, 71, 69, 66, 69]; TD2 = [0.5, 0.5, 1.0, 1.5, 0.5, 0.5, 1.0, 1.0, 2.0]
    TITLE = CH['Title']; P1 = CH['A City Without a Name']; P2 = CH['The Wall']; R1 = CH['Suspect No. 1: The River']; R2 = CH['Suspect No. 2: The Forest']
    R3 = CH['Suspect No. 3: The Sky']; P3 = CH['Two Centuries']; P4 = CH['The Lake Kept Recording']; P5 = CH['What the Ground Gives Us']
    # COLD OPEN: pastoral, D mixolydian; flute theme over open strings
    note(0.2, 1, 26, 60, S0('newspaper')); chord(1.0, 11, [50, 57, 62], 42, S0('newspaper') - 1)
    pads(3.0, S0('newspaper'), [D, G, D, A], 6.0, 0, 34)
    mel(L('o2') + 0.3, 2, THEME, TD, 58, 1.1)
    mel(S0('wheat summit'), 2, THEME2, TD2, 54, 1.0)
    # letter / no notice: suspended, sparse piano
    for i, k in enumerate([74, 69, 66, 62, 57]): note(S0('newspaper') + 0.5 + i * 1.6, 10, k, 50, 2.5)
    chord(S0('newspaper'), 11, [50, 55, 57], 34, S0('city reveal') - S0('newspaper'))
    # city reveal: swell, horns, full theme
    chord(S0('city reveal'), 0, [38, 50, 57, 62, 66, 69], 55, 5.5); note(S0('city reveal'), 1, 26, 75, 5.5)
    mel(S0('city reveal') + 0.3, 4, THEME[:5], [1.0, 0.5, 0.5, 2.0, 1.0], 62)
    pads(S0('by hand'), S0('left it / why'), [G, D], 2.4, 0, 40)
    # left it: drop to minor drone
    chord(S0('left it / why'), 11, [50, 53, 57], 38, S0('suspects board') - S0('left it / why')); note(S0('left it / why'), 1, 26, 55, S0('suspects board') - S0('left it / why'))
    note(S0('left it / why') + 2.6, 10, 62, 45, 3); note(S0('left it / why') + 3.0, 10, 65, 40, 3)
    # suspects: pizzicato detective pulse in D minor
    osti(S0('suspects board') + 0.3, TITLE - 0.4, [50, 57, 53, 57], 0.5, 6, 58)
    pads(S0('suspects board'), TITLE - 0.4, [Dm, Bb, Gm, A7], 2.6, 0, 34)
    for i, n_ in enumerate(['o18', 'o19', 'o20']): note(L(n_), 5, 38, 90, 0.8)
    # TITLE: big D major chord + timpani roll + choir
    chord(TITLE + 0.3, 0, [38, 50, 57, 62, 66, 69], 85, 6.8); chord(TITLE + 0.3, 14, [62, 66, 69, 74], 65, 6.6); note(TITLE + 0.3, 1, 26, 100, 6.8)
    for k in range(10): note(TITLE + 0.3 + k * 0.08, 5, 38, 60 + k * 5, 0.2)
    mel(TITLE + 1.2, 4, THEME[:4], [1.0, 0.5, 0.5, 2.5], 70)
    # PART ONE: wonder, rising ostinato (harp + marimba), progression D-Bm-G-A
    chord(P1 + 0.2, 11, [50, 57, 62], 40, L('a5') - P1)
    note(P1 + 0.5, 3, 62, 50, 2); note(P1 + 1.5, 3, 66, 50, 2); note(P1 + 2.5, 3, 69, 50, 3)
    t0 = S0('rises abruptly'); t1 = S0('not yet')
    pads(t0, t1, [D, Bm, G, A], 4.8, 0, 38, high=None)
    osti(t0, t1, [62, 66, 69, 74, 69, 66], 0.4, 3, 44)
    osti(S0('basket by basket'), S0('grand plaza'), [50, 57, 50, 62], 0.8, 13, 52)
    for k in range(6): note(S0('14 stages') + 0.4 + k * (S1('14 stages') - S0('14 stages') - 1.5) / 6, 5, 38 + (k % 2) * 7, 70 + k * 4, 0.6)
    mel(S0('woodhenge') + 0.4, 2, THEME, TD, 60, 1.15)
    chord(S0('woodhenge'), 14, [62, 69, 74], 45, S1('woodhenge') - S0('woodhenge'))
    mel(S0('trade map') + 0.3, 8, THEME2, TD2, 50, 0.9)
    # not yet: suspend, drop out
    chord(S0('not yet'), 0, [50, 57, 62, 64], 40, S1('not yet') - S0('not yet') - 0.5)
    note(L('a26') - 0.1, 1, 25, 70, 3.5); note(L('a26'), 5, 37, 80, 1.5)
    # PART TWO: the wall, D minor, drums, low strings
    t0 = P2; t1 = S0('mound 72')
    pads(t0, t1, [Dm, Gm, Dm, A7], 4.0, 0, 42)
    osti(t0 + 0.5, t1, [38, 38, 45, 38, 41, 38, 45, 43], 0.42, 12, 50)
    for k in range(int((t1 - t0) / 1.68)): note(t0 + 0.5 + k * 1.68, 5, 38, 65 if k % 2 == 0 else 50, 0.5)
    note(L('b9') + 0.2, 5, 26, 110, 2.0); chord(L('b9') + 0.2, 14, [50, 53, 57], 55, 4)
    # mound 72: hushed choir + cello
    chord(S0('mound 72'), 14, [50, 53, 57], 38, S0('leave in droves') - S0('mound 72'))
    mel(S0('shell beads') + 0.2, 12, [62, 65, 64, 62, 57, 58, 57], [1.0, 1.0, 1.0, 1.5, 1.0, 1.0, 2.5], 50)
    pads(S0('mass graves'), S0('leave in droves'), [Dm, Bb, Gm, A7], 3.5, 11, 34, bass=True)
    # droves: descending strings
    for i, c in enumerate([Dm, C, Bb, A7]): chord(S0('leave in droves') + i * 2.4, 0, c[1:], 46, 2.6)
    pads(S0('pop chart'), R1, [Dm, Gm, A7, Dm], 2.8, 0, 36)
    osti(S0('mystery board'), R1 - 0.3, [50, 57, 53, 57], 0.5, 6, 55)
    # SUSPECTS: detective pulse, variant per suspect
    def suspect(t0, t1, prog_, pat, inst_ch, tr=0):
        pads(t0, t1, prog_, 3.2, 0, 36)
        osti(t0 + 0.6, t1 - 0.6, pat, 0.5, 6, 55, tr)
        osti(t0 + 0.6, t1 - 0.6, [k + 12 for k in pat[::2]], 1.0, inst_ch, 40, tr)
    suspect(R1, R2, [Am, F, Dm, A7], [45, 52, 48, 52], 3)
    suspect(R2, R3, [Dm, Bb, Gm, A7], [38, 45, 41, 45], 13)
    suspect(R3, S0('three not proven'), [Em, C, Am, Bm], [40, 47, 43, 47], 7)
    for nm in ['river verdict', 'not there', 'no evidence', 'three not proven']: note(S0(nm) + (1.5 if nm != 'not there' else 0.6), 5, 38, 105, 1.0)
    pads(S0('three not proven'), P3, [Dm, A7], 2.5, 0, 40)
    # PART THREE: two centuries -- solo cello, sparse piano, slow
    pads(P3, S0('case open'), [Dm, Bb, F, A7], 5.0, 11, 34)
    mel(P3 + 1.0, 12, [62, 65, 69, 67, 65, 64, 62, 61, 62], [1.5, 1.0, 2.0, 1.0, 1.0, 1.0, 1.5, 1.0, 3.0], 55)
    mel(S0('mueller quote') + 0.5, 12, [57, 62, 64, 65, 64, 62, 57], [1.5, 1.0, 1.0, 2.0, 1.0, 1.0, 3.0], 48)
    t0 = S0('fires go out / wall')
    for i, k in enumerate([74, 72, 70, 69, 67, 65, 64, 62, 61, 57, 55, 50]): note(t0 + 0.4 + i * 0.75, 10, k, 52 - i, 2.0)
    pads(S0('case open'), P4, [Dm, Gm, A7, Dm], 2.8, 0, 38)
    # PART FOUR: the lake -- rising, hopeful (F major to D major)
    chord(P4, 11, [53, 57, 60], 40, S0('traces') - P4)
    mel(S0('lake records') + 0.3, 10, [65, 69, 72, 69, 74], [0.75, 0.75, 1.5, 0.75, 2.0], 50)
    t0 = S0('traces'); t1 = S0('osage')
    pads(t0, t1, [F, C, Dm, A, D, G, D, A], 3.0, 0, 38)
    osti(S0('rebound'), t1, [62, 66, 69, 74], 0.45, 3, 42)
    mel(S0('illinois villages') + 0.5, 2, THEME2, TD2, 56, 1.1)
    pads(S0('osage'), P5, [Bm, G, D, A], 3.4, 0, 40, high=14)
    mel(S0('sugarloaf') + 0.6, 4, THEME[:5], [1.0, 0.5, 0.5, 2.0, 1.5], 58)
    # PART FIVE: recap pulse, then theme return and resolution
    pads(P5, S0('nobody knows'), [D, Bm, G, A], 2.0, 0, 44)
    osti(S0('recap rise'), S0('first family'), [50, 57, 62, 57], 0.3, 6, 55)
    for nm in ['recap rise', 'recap wall', 'recap flood', 'recap drought', 'recap leaving']: note(S0(nm), 5, 38, 85, 0.7)
    chord(S0('first family'), 0, [50, 57, 62, 64], 40, S0('nobody knows') - S0('first family'))
    chord(S0('nobody knows'), 11, [50, 55, 57], 36, S0('1735 village') - S0('nobody knows'))
    pads(S0('1735 village'), S0('they were called'), [G, D, Em, A], 3.6, 0, 40)
    mel(S0('1735 village') + 0.6, 8, THEME, TD, 52, 1.15)
    tF = E('g13') + 0.3
    chord(S0('they were called'), 11, [50, 57, 62], 38, tF - S0('they were called'))
    chord(tF, 0, [38, 50, 57, 62, 66, 69], 70, END - tF + 1); chord(tF, 14, [62, 66, 69, 74], 55, END - tF); note(tF, 1, 26, 85, END - tF + 1)
    for k in range(8): note(tF + k * 0.09, 5, 38, 55 + k * 6, 0.2)
    mel(tF + 0.8, 4, THEME, TD, 64, 1.0)
    # END credits: piano theme, soft
    mel(END + 0.8, 10, THEME + THEME2[:5], TD + TD2[:5], 46, 1.0)
    chord(END, 11, [50, 57, 62, 66], 34, TOTAL - END - 0.5)
    ev.sort()
    offs = []
    for (t0, ch, k, v, d) in ev: offs.append((t0, 1, ch, k, v)); offs.append((t0 + d, 0, ch, k, 0))
    offs.sort(key=lambda e: (e[0], e[1]))
    out = np.zeros((N, 2), np.float32); pos = 0
    for (tt, on, ch, k, v) in offs:
        i = min(N, int(tt * SR))
        if i > pos:
            b = np.frombuffer(s.generate(i - pos), dtype=np.float32).reshape(-1, 2); out[pos:i] = b; pos = i
        if on: s.noteon(ch, int(k), int(max(1, min(127, v))))
        else: s.noteoff(ch, int(k))
    if pos < N: out[pos:] = np.frombuffer(s.generate(N - pos), dtype=np.float32).reshape(-1, 2)
    return verb(out, 0.85, 0.3, 0.4)

# ------------------------------------------------------------ event SFX
def sfx():
    out = buf()
    def A(x, t, g=1.0, pan=0.0): put(out, x, t, g, pan)
    TITLE = CH['Title']
    # cards: whoosh + low clunk at each chapter card
    for nm in ['card 1', 'card 2', 'card river', 'card forest', 'card sky', 'card 3', 'card 4', 'card 5']:
        A(sfx_whoosh(1.8, 0.4), S0(nm) - 0.4, 0.8); A(sfx_thump(48, 1.2, 0.7), S0(nm) + 0.3, 0.6)
    A(sfx_riser(3.2, 0.45), TITLE - 3.0, 0.7); A(sfx_boom(), TITLE + 0.3, 0.9)
    # cold open
    t, d = span('brack walks'); A(sfx_steps(d - 0.5, 1.8, 0.25, 0.2), t + 0.3, 0.5); A(sfx_grasswind(d, 0.15), t, 1)
    t, d = span('title page'); A(sfx_paper(0.8), t + 0.2, 0.8)
    t, d = span('ninety feet'); A(sfx_pen(1.2, 0.08), t + 0.3, 0.8)
    t, d = span('forty mounds')
    for k in range(0, 21, 3): A(sfx_click(0.25), t + 0.1 + k * 0.05, 0.4)
    t, d = span('monks garden')
    for k in range(int(d / 1.4)): A(sfx_scrape(0.3, 0.25), t + 0.4 + k * 1.4, 0.6, -0.3); A(sfx_scrape(0.3, 0.2), t + 1.0 + k * 1.4, 0.6, 0.3)
    t, d = span('sherds flint'); A(sfx_steps(d * 0.7, 1.6, 0.18, 0.2), t + 0.3, 0.5)
    for k in range(3): A(sfx_clink(0.08), t + 1.0 + k * 0.9, 0.5)
    A(sfx_riser(2.4, 0.25), S0('concluded ghost') + 0.6, 0.6)
    t, d = span('newspaper'); A(sfx_paper(1.0), t, 0.8); A(sfx_pen(1.3, 0.1), t + 1.0, 1)
    t, d = span('jefferson letter'); A(sfx_paper(0.8), t, 0.7); A(sfx_pen(L('o12') - t - 0.5, 0.09), t + 0.4, 1); A(sfx_pen(1.0, 0.12), L('o12') + 0.6, 1)
    A(sfx_riser(2.0, 0.3), S0('city reveal') - 1.2, 0.7); A(sfx_boom(), S0('city reveal') + 0.3, 0.45)
    t, d = span('by hand')
    for k in range(int(d / 0.8)): A(sfx_pour(0.7, 0.25), t + 0.3 + k * 0.8, 0.5)
    t, d = span('left it / why'); A(sfx_wind(d, 0.25), t, 1)
    t, d = span('suspects board')
    for k in range(4): A(sfx_pin(), t + 0.4 + k * 0.35, 0.6)
    for nm in ['o18', 'o19', 'o20']: A(sfx_thump(65, 0.5, 0.7), L(nm), 0.6)
    A(sfx_drone(3.5, 36.7, 0.15), L('o21'), 1)
    # part one
    t, d = span('name unknown'); A(sfx_pen(0.8, 0.12), L('a2') + 0.2, 1); A(sfx_paper(0.6), t + 0.2, 0.6)
    t, d = span('rises abruptly')
    for k in range(int(d / 0.45)): A(sfx_thump(rng.uniform(90, 140), 0.12, 0.35), t + 0.3 + k * 0.45, 0.4, rng.uniform(-0.6, 0.6))
    t, d = span('warm corn'); A(sfx_grasswind(d, 0.15), t, 1)
    t, d = span('summit fire'); A(sfx_crackle(d, 0.12), t, 1); A(sfx_drum(d, 70, 0.25), t, 0.8)
    t, d = span('six sq mi'); A(sfx_pen(2.2, 0.08), t + 0.3, 1)
    for k in range(16): A(sfx_click(0.2), L('a11') - 0.6 + k * 0.1, 0.35)
    t, d = span('population'); A(sfx_type(40, 12, 0.35), L('a13'), 0.6); A(sfx_type(18, 12, 0.35), L('a14'), 0.6)
    t, d = span('basket by basket')
    for k in range(int(d / 0.7)): A(sfx_pour(0.6, 0.22), t + 0.2 + k * 0.7, 0.5)
    t, d = span('14 stages')
    for k in range(14): A(sfx_thump(60 + k * 3, 0.5, 0.45), t + 0.3 + k * (S1('14 stages') - S0('14 stages') - 2.0) / 14, 0.5)
    t, d = span('grand plaza'); A(st(sfx_murmur(d, 0.12)), t, 0.7)
    t, d = span('trade map'); A(sfx_paper(0.6), t, 0.6); A(sfx_pen(2.4, 0.09), t + 0.2, 1)
    t, d = span('teeth 1 in 5')
    for k in range(5): A(sfx_click(0.4), t + 0.4 + k * 0.1 * (d / 1.2) + 0.3, 0.5)
    A(sfx_type(36, 14, 0.3), t + 0.4 + 0.7 * (L('a24') - t - 0.2), 0.5)
    A(sfx_drone(4.0, 34.6, 0.18), L('a26') - 0.3, 1)
    # part two
    t, d = span('wall rises')
    for k in range(int(d / 0.35)): A(sfx_thump(rng.uniform(80, 110), 0.2, 0.5), t + 0.2 + k * 0.35, 0.5, rng.uniform(-0.5, 0.5))
    t, d = span('wall plan'); A(sfx_pen(d - 0.6, 0.1), t + 0.2, 1)
    t, d = span('logs')
    for k in range(int(d / 0.55)): A(sfx_chop(0.5), t + 0.2 + k * 0.55, 0.5, rng.uniform(-0.6, 0.6))
    t, d = span('bastions'); A(sfx_crackle(d, 0.1), t, 1)
    t, d = span('through neighborhoods'); A(sfx_pen(1.2, 0.1), t + 1.2, 1)
    t, d = span('rebuilt x3')
    for k in range(3): A(sfx_thump(60, 0.6, 0.8), t + (k + 1) * (d - 0.4) / 4, 0.7)
    t, d = span('no invader'); A(sfx_boom(), L('b9') + 0.3, 0.6); A(sfx_type(22, 14, 0.4), L('b9') + 0.6 + t - t, 0.6)
    t, d = span('mound 72'); A(sfx_crickets(d, 0.04), t, 1)
    t, d = span('1967 dig')
    for k in range(3): A(sfx_shutter(), t + 0.4 + k * 1.1, 0.6)
    A(st(sfx_trowel(d, 0.15)), t, 1)
    t, d = span('270 plan'); A(sfx_paper(0.6), t, 0.6)
    for k in range(30): A(sfx_click(0.15), t + 0.25 + k * 0.065, 0.3, rng.uniform(-0.4, 0.4))
    t, d = span('shell beads')
    for k in range(10): A(sfx_clink(0.08), t + 0.5 + k * d / 11, 0.5, rng.uniform(-0.5, 0.5))
    t, d = span('2016 study'); A(sfx_pen(0.9, 0.14), t + 0.3 + 0.2 * 2.6 / 0.45 * 0.45, 1); A(sfx_type(40, 14, 0.35), L('b17') + 0.1, 0.6)
    t, d = span('mass graves'); A(sfx_type(26, 14, 0.3), L('b19'), 0.5); A(sfx_type(40, 14, 0.3), L('b20'), 0.5)
    t, d = span('rivals card'); A(sfx_type(80, 13, 0.35), t + 0.3, 0.6)
    t, d = span('leave in droves'); A(sfx_steps(d, 2.4, 0.25, 0.3), t, 0.6); A(st(sfx_murmur(d, 0.06)), t, 0.6)
    t, d = span('pop chart'); A(sfx_pen(d - 1.0, 0.1), t + 0.2, 1)
    t, d = span('mystery board')
    for k in range(3): A(sfx_pin(), L('b29') + 0.4 + k * 0.18, 0.7)
    # suspects
    t, d = span('coring raft'); A(sfx_water(d, 0.15), t, 1)
    for k in range(int(d / 1.8)): A(bp(noise(0.6), 300, 1500) * env(int(0.6 * SR), 0.2, 0.3) * 0.15, t + 0.4 + k * 1.8, 0.6)
    t, d = span('core flood'); A(sfx_click(0.5), t + 0.2, 0.5); A(sfx_whoosh(1.4, 0.25), t + 1.6, 0.5); A(sfx_thump(55, 0.8, 0.7), t + 2.0, 0.5)
    t, d = span('+33 ft'); A(sfx_water(d, 0.25), t, 0.8); A(sfx_riser(2.6, 0.25), t + 0.5, 0.5)
    t, d = span('timing damning'); A(sfx_pin(), t + 0.3, 0.6); A(sfx_drone(d, 36.7, 0.12), t, 1)
    t, d = span('caveat'); A(sfx_type(60, 14, 0.35), L('r8'), 0.6)
    t, d = span('river verdict'); A(sfx_pen(1.0, 0.1), t + 0.2, 1); A(sfx_pen(1.0, 0.1), L('r10'), 1); A(sfx_stamp(), L('r11') + 0.45, 1.0)
    t, d = span('felling')
    for k in range(int(d / 0.5)): A(sfx_chop(0.6), t + 0.2 + k * 0.5, 0.55, rng.uniform(-0.6, 0.6))
    t, d = span('1993 idea'); A(sfx_paper(0.6), t, 0.6); A(sfx_pen(d - 0.6, 0.08), t + 0.3, 1)
    t, d = span('cut forests')
    for k in range(int(d / 0.45)): A(sfx_chop(0.5), t + 0.1 + k * 0.45, 0.45, rng.uniform(-0.7, 0.7))
    A(sfx_treefall(), t + 0.6, 0.6, -0.3); A(sfx_treefall(), t + 2.8, 0.5, 0.4)
    t, d = span('erosion'); A(sfx_thunder(), t + 0.8, 0.8)
    t, d = span('warning'); A(sfx_wind(d, 0.3), t, 1); A(sfx_drone(d, 36.7, 0.12), t, 1)
    t, d = span('where mud should be'); A(sfx_pen(1.2, 0.08), t + 1.4, 1)
    t, d = span('not there'); A(sfx_stamp(), t + 0.45, 1.0); A(sfx_boom(), t + 0.45, 0.35)
    t, d = span('stable ground'); A(sfx_pen(d - 1.0, 0.07), t + 0.3, 1)
    t, d = span('rankin quote + verdict'); A(sfx_type(70, 15, 0.35), t + 0.4, 0.6)
    A(sfx_stamp(), E('f11') + 0.1 + 0.5 + 0.1, 1.0)
    t, d = span('the sky'); A(sfx_cicada(d, 0.06), t, 1)
    t, d = span('drier summers'); A(sfx_pen(d - 2.0, 0.09), t + 0.8, 1)
    t, d = span('less corn'); A(bp(noise(d), 2000, 7000) * 0.04 * env(int(d * SR), 0.5, 0.5), t, 1)
    t, d = span('hungry leave'); A(sfx_steps(d, 2.0, 0.2, 0.2), t, 0.6)
    t, d = span('back to soil'); A(st(sfx_trowel(d, 0.2)), t, 1)
    t, d = span('if crops failed'); A(sfx_grasswind(d, 0.18), t, 1)
    t, d = span('no evidence'); A(sfx_type(60, 15, 0.35), t + 0.3, 0.6); A(sfx_stamp(), L('s8') + 0.3, 1.0)
    t, d = span('three not proven'); A(sfx_stamp(), t + 0.95, 1.0)
    # part three
    t, d = span('two centuries'); A(st(sfx_clock(d, 0.25)), t, 1)
    A(sfx_pen(1.0, 0.1), L('t2'), 1); A(sfx_pen(1.0, 0.1), L('t3'), 1); A(sfx_pen(3.0, 0.08), L('t4'), 1)
    t, d = span('mueller quote'); A(sfx_type(140, 16, 0.3), L('t8'), 0.55)
    t, d = span('fires go out / wall')
    tw = L('t12') - t + 2.6
    for k in range(10): A(verb(lp(noise(0.8), 2500) * env(int(0.8 * SR), 0.05, 0.6) * 0.05, 0.6, 0.4), t + 0.5 + k * tw / 11, 0.7, rng.uniform(-0.6, 0.6))
    A(sfx_steps(tw * 0.8, 1.8, 0.15, 0.3), t + 0.3, 0.5); A(sfx_wind(d - tw + 0.5, 0.3), t + tw - 0.3, 1)
    t, d = span('case open'); A(sfx_type(90, 15, 0.35), t + 0.4, 0.6); A(sfx_stamp(), L('t16') + 0.5 + 0.8 * 2.0 * 0.5, 1.0)
    # part four
    t, d = span('lake records'); A(sfx_water(d, 0.2), t, 1)
    t, d = span('traces'); A(sfx_pen(d - 1.0, 0.09), t + 0.4, 1)
    t, d = span('rebound'); A(sfx_pen(d - 1.0, 0.09), t + 0.4, 1)
    t, d = span('illinois villages'); A(sfx_hooves(d, 0.15), t, 0.6, 0.4)
    t, d = span('sugarloaf'); A(sfx_traffic(d, 0.12), t, 1)
    # finale
    for nm in ['recap rise', 'recap wall', 'recap flood', 'recap drought', 'recap leaving']: A(sfx_whoosh(1.0, 0.25), S0(nm) - 0.5, 0.6)
    t, d = span('first family'); A(sfx_steps(d - 1.2, 1.8, 0.2, 0.3), t + 1.2, 0.5)
    t, d = span('nobody knows'); A(sfx_wind(d + 0.5, 0.3), t, 1)
    t, d = span('1735 village'); A(sfx_bell(660, 5.0, 0.25), t + 1.2, 0.6); A(sfx_bell(660, 5.0, 0.2), t + 4.0, 0.5)
    tF = E('g13') + 0.3; A(sfx_boom(), tF, 0.6)
    return out

def mix():
    os.makedirs('/home/claude/cahokia/out', exist_ok=True)
    if os.path.exists('/home/claude/cahokia/out/nar.npy'):
        nar = np.load('/home/claude/cahokia/out/nar.npy'); vo = np.load('/home/claude/cahokia/out/vo.npy')
    else:
        nar, vo = narration(); np.save('/home/claude/cahokia/out/nar.npy', nar); np.save('/home/claude/cahokia/out/vo.npy', vo)
    print('narration', flush=True)
    if os.path.exists('/home/claude/cahokia/out/mus.npy'): mus = np.load('/home/claude/cahokia/out/mus.npy')
    else: mus = score(); np.save('/home/claude/cahokia/out/mus.npy', mus)
    print('score', flush=True)
    if os.path.exists('/home/claude/cahokia/out/amb.npy'): amb = np.load('/home/claude/cahokia/out/amb.npy')
    else: amb = ambience(); np.save('/home/claude/cahokia/out/amb.npy', amb)
    print('ambience', flush=True)
    fx = sfx(); print('sfx', flush=True)
    k = int(0.35 * SR)
    ve = np.convolve(vo, np.ones(k, np.float32) / k, mode='same')
    duck_m = 1 - 0.55 * np.clip(ve, 0, 1); duck_f = 1 - 0.35 * np.clip(ve, 0, 1)
    mus = norm(mus, 1.0) * 0.3 * duck_m[:, None]
    fx = fx * 0.34 * duck_f[:, None]
    amb = amb * 0.5 * duck_f[:, None]
    m = nar + mus + fx + amb
    for nm, x in (('nar', nar), ('mus', mus), ('fx', fx), ('amb', amb)): print(nm, 'rms', round(float(np.sqrt((x ** 2).mean())), 4))
    m = pb.Pedalboard([pb.Compressor(threshold_db=-14, ratio=2.0, attack_ms=10, release_ms=200)])(m.T.copy(), SR).T
    rms = np.sqrt(np.mean(m[vo[:len(m)] > 0] ** 2)); g = 10 ** (GAIN_DB / 20) / rms
    m = (m * g).astype(np.float32)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    pk = np.abs(m).max(1)
    need = np.minimum(1.0, 0.82 / np.maximum(pk, 1e-6))
    la = int(0.004 * SR)
    gmin = -maximum_filter1d(-need, size=2 * la + 1)
    gsm = np.minimum(uniform_filter1d(gmin, size=la), gmin)
    m = np.clip(m * gsm[:, None], -0.84, 0.84).astype(np.float32)
    sf.write('/home/claude/cahokia/out/mix.wav', m[:int(TOTAL * SR)], SR, subtype='PCM_16')
    print('mix written', flush=True)

GAIN_DB = float(os.environ.get('GAIN_DB', '-16.5'))
if __name__ == '__main__': mix()
