"""Narration + procedural SFX + soundfont score -> final stereo mix for a Short (-14 LUFS after deliver.py measures it).

The sfx_* generators, narration() and mix() are general. score() and sfx() further down are the LANDSCAPE example
placements from the long-form video (they name its shots and TITLE): read them for technique, don't call them.
For a Short, write sound.py in the project with score(), sfx() and optionally ambience(), each returning buf()-shaped
arrays, using the generators here. mix() picks them up.
"""
import sys, json, math, os
sys.path.insert(0, '/home/claude/proj')
import numpy as np, soundfile as sf
from scipy import signal
import pedalboard as pb
import tinysoundfont as tsf

SR = 48000
T = json.load(open('/home/claude/proj/timeline.json'))
TOTAL = T['total']; N = int(TOTAL * SR) + SR
LN = T['lines']
def L(i): return LN[i]['start']
def E(i): return LN[i]['end']
import seq
SHOT = {s[3]: (s[0], s[1]) for s in seq.SH}
def S0(n): return SHOT[n][0]
def S1(n): return SHOT[n][1]
rng = np.random.default_rng(1)

def buf(): return np.zeros((N, 2), np.float32)
def put(dst, x, t, g=1.0, pan=0.0):
    if x.ndim == 1: x = np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1)
    i = int(t * SR); j = min(N, i + len(x))
    if i >= N or j <= max(0, i): return
    a = max(0, i)
    dst[a:j] += x[a - i:j - i] * g

def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'); return signal.sosfilt(sos, x).astype(np.float32)
def lp(x, f, order=2):
    sos = signal.butter(order, f, 'lowpass', fs=SR, output='sos'); return signal.sosfilt(sos, x).astype(np.float32)
def hp(x, f, order=2):
    sos = signal.butter(order, f, 'highpass', fs=SR, output='sos'); return signal.sosfilt(sos, x).astype(np.float32)
def noise(d): return rng.normal(0, 1, int(d * SR)).astype(np.float32)
def env(n, a, r, d=None):
    e = np.ones(n, np.float32); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if R: e[-R:] *= np.linspace(1, 0, R)
    return e
def verb(x, room=0.6, wet=0.3, damp=0.5):
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    b = pb.Pedalboard([pb.Reverb(room_size=room, wet_level=wet, dry_level=1 - wet * 0.5, damping=damp, width=1.0)])
    return b(st.T.copy(), SR).T.astype(np.float32)
def norm(x, peak=0.9): m = np.abs(x).max(); return x / m * peak if m > 0 else x

# ------------------------------------------------------------ SFX generators
def sfx_waves(d):
    n = noise(d); x = lp(n, 500); x = x / np.abs(x).max()
    t = np.arange(len(x)) / SR
    sw = 0.55 + 0.45 * np.sin(2 * np.pi * t / 7.3) * np.sin(2 * np.pi * t / 11.1 + 1)
    hiss = hp(noise(d), 2500) * 0.08 * np.clip(sw, 0, 1) ** 3
    return np.stack([x * sw + hiss, np.roll(x * sw, 900) + hiss], 1) * 0.5

def sfx_foghorn(d=3.2, f=98):
    t = np.arange(int(d * SR)) / SR
    x = signal.sawtooth(2 * np.pi * f * t) + 0.6 * signal.sawtooth(2 * np.pi * f * 1.5 * t)
    x = bp(x, 80, 700) * env(len(t), 0.4, 1.2)
    return verb(x * 0.5, 0.95, 0.55)

def sfx_rain(d, k=1.0):
    x = hp(noise(d), 1200) * 0.12
    drops = np.zeros(int(d * SR), np.float32)
    idx = rng.integers(0, len(drops) - 400, int(d * 260))
    for i in idx: drops[i:i + 300] += np.exp(-np.arange(300) / 40) * rng.uniform(0.1, 0.5) * np.sin(np.arange(300) * rng.uniform(0.3, 0.9))
    y = x + bp(drops, 800, 6000) * 0.6
    return np.stack([y, np.roll(y, 1300)], 1) * k

def sfx_thump(f=60, d=0.6, k=1.0):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t * 7) + lp(noise(d), 400) * 0.3 * np.exp(-t * 25)
    return x.astype(np.float32) * k

def sfx_boom(d=4.0):
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * 42 * t * (1 - 0.15 * t)) * np.exp(-t * 1.3) + lp(noise(d), 180) * np.exp(-t * 2) * 0.6
    return verb(x.astype(np.float32) * 0.9, 0.9, 0.4)

def sfx_click(k=1.0):
    d = 0.08; t = np.arange(int(d * SR)) / SR
    x = hp(noise(d), 2000) * np.exp(-t * 300) + np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 200) * 0.4
    return x.astype(np.float32) * k

def sfx_clunk():
    x = np.concatenate([sfx_click(0.8), np.zeros(1200, np.float32)])
    th = sfx_thump(90, 0.5, 0.8)
    y = np.zeros(max(len(x), len(th)), np.float32); y[:len(x)] += x; y[600:600 + len(th) - 600] += th[:len(th) - 600]
    return verb(y, 0.7, 0.35)

def sfx_hum(d, f=60, k=0.08):
    t = np.arange(int(d * SR)) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)) * k
    return x.astype(np.float32) * env(len(t), 0.5, 0.5)

def sfx_steps(d, rate=1.7, k=0.5, verbr=0.85):
    out = np.zeros(int(d * SR), np.float32); t = 0.0
    while t < d - 0.3:
        i = int(t * SR); s = np.concatenate([sfx_thump(110 + rng.normal(0, 8), 0.12, 0.7), np.zeros(10, np.float32)])
        s[:400] += hp(noise(400 / SR), 1500) * np.exp(-np.arange(400) / 60) * 0.5
        out[i:i + len(s)] += s[:len(out) - i]
        t += 1 / rate + rng.normal(0, 0.02)
    return verb(out * k, verbr, 0.45)

def sfx_type(n, rate=11, k=0.5):
    d = n / rate + 0.3; out = np.zeros(int(d * SR), np.float32)
    for i in range(n):
        t0 = max(0, int((i / rate + rng.normal(0, 0.01)) * SR))
        c = sfx_click(rng.uniform(0.4, 1.0)); m = sfx_thump(180, 0.05, 0.3)
        out[t0:t0 + len(c)] += c[:max(0, len(out) - t0)]; out[t0:t0 + len(m)] += m[:max(0, len(out) - t0)]
    return verb(out * k, 0.3, 0.15)

def sfx_stamp(): return verb(np.concatenate([sfx_thump(70, 0.4, 1.0)]) + 0 * 1, 0.4, 0.2)

def sfx_paper(d=0.7, k=0.4):
    x = bp(noise(d), 1500, 9000) * (np.abs(lp(noise(d), 18)) * 8) * env(int(d * SR), 0.05, 0.3)
    return x.astype(np.float32) * k

def sfx_pen(d, k=0.15):
    t = np.arange(int(d * SR)) / SR
    am = np.clip(np.sin(2 * np.pi * 5.5 * t + np.sin(2 * np.pi * 1.3 * t) * 2), 0, 1) * (0.5 + 0.5 * np.abs(lp(noise(d), 4)) * 4)
    return (bp(noise(d), 2500, 8000) * am * k).astype(np.float32)

def sfx_scrape(d, k=0.3):
    t = np.arange(int(d * SR)) / SR
    am = np.clip(np.sin(2 * np.pi * 2.4 * t), 0, 1) ** 2
    return verb((bp(noise(d), 900, 5000) * am * k).astype(np.float32), 0.4, 0.25)

def sfx_wind(d, k=0.25):
    n = noise(d); t = np.arange(len(n)) / SR
    x = bp(n, 150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 9.0)) + bp(n, 900, 2500) * 0.2 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 5.3))
    return np.stack([x, np.roll(x, 2400)], 1) * k

def sfx_chug(d, k=0.35):
    t = np.arange(int(d * SR)) / SR
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 1.8 * t)) ** 3
    return (lp(noise(d), 300) * am * k + lp(noise(d), 1200) * 0.05).astype(np.float32)

def sfx_tick(d, k=0.18):
    out = np.zeros(int(d * SR), np.float32)
    for i in range(int(d)):
        c = sfx_click(0.6 if i % 2 else 0.45); j = i * SR; out[j:j + len(c)] += c[:max(0, len(out) - j)]
    return verb(out * k, 0.5, 0.3)

def sfx_whoosh(d=1.6, k=0.5, rev=False):
    n = noise(d); t = np.arange(len(n)) / SR
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    x = bp(n, 300, 3000) * e
    if rev: e2 = (t / d) ** 3; x = bp(n, 200, 4000) * e2
    return verb(x.astype(np.float32) * k, 0.8, 0.35)

def sfx_riser(d=3.0, k=0.4):
    t = np.arange(int(d * SR)) / SR
    f = 80 + 600 * (t / d) ** 2
    x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * 0.2 + bp(noise(d), 500, 6000) * 0.5
    return verb((x * (t / d) ** 2 * k).astype(np.float32), 0.85, 0.4)

def sfx_crackle(d, k=0.05):
    out = np.zeros(int(d * SR), np.float32)
    for i in rng.integers(0, len(out) - 200, int(d * 12)): out[i:i + 200] += np.exp(-np.arange(200) / 20) * rng.uniform(0.2, 1)
    return hp(out, 1000) * k

def sfx_murmur(d, k=0.12):
    """Crowd murmur: filtered noise with syllable-rate modulation in several voices."""
    out = np.zeros(int(d * SR), np.float32); t = np.arange(len(out)) / SR
    for v in range(8):
        f = rng.uniform(250, 900)
        am = np.clip(lp(noise(d), rng.uniform(3, 6)) * 30, 0, 1)
        out += bp(noise(d), f * 0.7, f * 1.4) * am
    return verb(lp(out, 2500) * k, 0.6, 0.3)

def sfx_motor(d, k=0.1):
    t = np.arange(int(d * SR)) / SR
    return ((np.sin(2 * np.pi * 120 * t) * 0.3 + bp(noise(d), 200, 800) * 0.3) * k).astype(np.float32)

def sfx_roll(d=1.6):
    t = np.arange(int(d * SR)) / SR
    x = lp(noise(d), 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * env(len(t), 0.05, 0.3) * 0.4
    return x.astype(np.float32)

# ------------------------------------------------------------ narration
def narration():
    out = buf(); vo = np.zeros(N, np.float32)
    qfx = pb.Pedalboard([pb.HighpassFilter(160), pb.LowpassFilter(5200), pb.Compressor(threshold_db=-18, ratio=3), pb.Reverb(room_size=0.35, wet_level=0.12, dry_level=0.95)])
    nfx = pb.Pedalboard([pb.HighpassFilter(70), pb.Compressor(threshold_db=-20, ratio=2.5, attack_ms=5, release_ms=120), pb.Gain(3)])
    for i in T['order']:
        a, sr = sf.read(f'/home/claude/proj/vo/{i}.wav', dtype='float32')
        if sr != SR: a = signal.resample_poly(a, SR, sr).astype(np.float32)
        a = norm(a, 0.8)
        fx = qfx if LN[i]['voice'] == 'Q' else nfx
        y = fx(np.stack([a, a]), SR).T
        put(out, y, L(i), 0.9)
        s = int(L(i) * SR); vo[s:s + len(a)] = np.maximum(vo[s:s + len(a)], 1)
    return out, vo

# ------------------------------------------------------------ score
def score():
    s = tsf.Synth(samplerate=SR, gain=-6)
    sfid = s.sfload('/home/claude/assets/gu.sf2')
    progs = {0: 48, 1: 43, 2: 0, 3: 46, 4: 52, 5: 47, 6: 45, 7: 8, 8: 73, 9: 60, 10: 14, 11: 89, 12: 42}
    for ch, p in progs.items(): s.program_select(ch, sfid, 0, p)
    ev = []  # (time, ch, key, vel, dur)
    def chord(t, ch, keys, vel, d):
        for k in keys: ev.append((t, ch, k, vel, d))
    def note(t, ch, k, vel, d): ev.append((t, ch, k, vel, d))
    Dm = [38, 45, 50, 53, 57]; Bb = [34, 46, 50, 53, 58]; Gm = [31, 43, 50, 55, 58]; A_ = [33, 45, 49, 52, 57]; F_ = [41, 48, 53, 57, 60]
    # OPEN
    note(0.5, 1, 26, 70, 19.5); chord(3, 0, [38, 45, 53], 45, 17)
    chord(3, 11, [50, 57, 62], 50, 17)
    mot = [74, 69, 65, 64]
    for k, n_ in enumerate(mot): note(L('o6') + 0.2 + k * 1.3, 2, n_, 62, 2.5)
    chord(L('o6'), 0, Dm[1:], 40, TITLE - L('o6')); note(L('o6'), 1, 26, 60, TITLE - L('o6'))
    for k, n_ in enumerate(mot): note(L('o10') + k * 1.3, 2, n_ - 12, 55, 3)
    # TITLE hit
    chord(TITLE + 0.4, 4, [50, 57, 62, 65, 69], 80, 6.0); chord(TITLE + 0.4, 0, [38, 45, 50, 53, 57, 64], 85, 6.2)
    note(TITLE + 0.4, 1, 26, 100, 6); note(TITLE + 0.4, 5, 38, 120, 1.5); note(TITLE + 0.42, 10, 62, 80, 4)
    # EXHIBIT A
    prog = [Dm, Bb, Gm, A_]
    t = CA + 1.0; i = 0
    while t < S0('hosp 1') - 1:
        ch_ = prog[i % 4]
        chord(t, 0, ch_[1:], 38, 8.2); note(t, 1, ch_[0] - 12, 55, 8.2)
        for k in range(8): note(t + k * 0.5 + (k // 4) * 2.0, 3, ch_[1 + (k % 4)] + 12, 42, 1.5)
        if i % 2 == 1: note(t + 2, 12, ch_[2] , 45, 5)
        t += 8.2; i += 1
    # hospital: celesta sparse + pad
    t = S0('hosp 1')
    while t < S0('dawn'):
        note(t, 7, int(rng.choice([74, 77, 81, 79, 72])), 40, 2.5); t += 2.3
    chord(S0('hosp 1'), 11, [50, 53, 57], 40, S0('dawn') - S0('hosp 1'))
    chord(S0('dawn'), 0, F_[1:], 42, 9); chord(S0('dawn'), 11, [53, 57, 60], 40, 9)
    # theories: pizzicato pulse
    t = S0('index card'); i = 0
    while t < S0('tag A'):
        k = [38, 45, 41, 45][i % 4] + (0 if (t < S0('board drink')) else 0)
        note(t, 6, k, 60, 0.4); t += 0.6; i += 1
    t = S0('index card')
    while t < S0('tag A'):
        chord(t, 0, prog[int(t / 9.6) % 4][1:4], 30, 9.6); t += 9.6
    chord(S0('tag A'), 4, [50, 57, 62], 55, 4); note(S0('tag A') + 2.2, 10, 62, 70, 3)
    # EXHIBIT B: open fifths, warmer
    t = CB + 0.5; i = 0
    while t < S0('v1899'):
        root = [45, 41, 43, 40][i % 4]
        chord(t, 0, [root, root + 7, root + 12, root + 16 if i % 2 else root + 15], 40, 8); note(t, 1, root - 12, 50, 8)
        if i % 2 == 0:
            for k, n_ in enumerate([69, 72, 76, 74]): note(t + 1 + k * 1.2, 8, n_, 55, 1.4)
        t += 8; i += 1
    # verdict section: timpani & low strings
    for nm in ['v1899', 'v1907', 'v1958', 'v1935']:
        note(S0(nm) + 1.15, 5, 38, 100, 1); chord(S0(nm), 0, [40, 47, 52], 45, S1(nm) - S0(nm))
    t = S0('granary')
    while t < S0('tag B'):
        if not any(S0(n_) <= t < S1(n_) for n_ in ['v1907', 'v1958', 'v1935']):
            chord(t, 0, [45, 52, 57], 34, 6); note(t + 0.5, 7, int(rng.choice([76, 81, 79])), 35, 2)
        t += 6
    chord(S0('tag B'), 4, [45, 52, 57, 64], 55, 4); note(S0('tag B') + 2.2, 10, 64, 70, 3)
    # EXHIBIT C: ostinato
    t = CC + 0.4; i = 0
    while t < S0('launch'):
        k = [36, 36, 39, 36, 43, 36, 41, 39][i % 8]
        note(t, 6, k, 72, 0.3); note(t, 1, k - 12, 45, 0.35)
        t += 0.42; i += 1
    t = CC
    cm = [[48, 55, 60, 63], [44, 51, 56, 60], [46, 53, 58, 62], [43, 50, 55, 59]]
    i = 0
    while t < S0('launch'):
        chord(t, 11, cm[i % 4], 42, 6.7); t += 6.7; i += 1
    for k in range(6): note(S0('roof') + k * 0.95, 5, 36, 70 + k * 8, 0.6)
    chord(S0('launch'), 0, [36, 43, 48, 51], 60, S0('guards look') - S0('launch'))
    # after gone: search pulse
    t = S0('guards look'); i = 0
    while t < S0('fbi'):
        note(t, 6, [36, 43][i % 2], 55, 0.3); t += 0.84; i += 1
    chord(S0('guards look'), 11, [48, 51, 55], 40, S0('fbi') - S0('guards look'))
    chord(S0('fbi'), 0, [36, 43, 48, 51], 40, S0('tag C') - S0('fbi'))
    note(S0('fbi') + 2.0, 5, 36, 110, 1); note(S0('marshals') + 2.2, 5, 43, 110, 1)
    chord(S0('tag C'), 4, [48, 55, 60, 63], 55, 4); note(S0('tag C') + 2.2, 10, 60, 70, 3)
    # FINALE
    chord(CF, 0, Dm[1:], 45, END - CF); note(CF, 1, 26, 55, END - CF - 2)
    for r in range(3):
        for k, n_ in enumerate(mot): note(CF + 0.5 + r * 14 + k * 1.4, 2, n_, 58, 3)
    chord(S0('q1'), 4, [50, 57, 64], 45, END - S0('q1'))
    note(L('f13') + 1.6, 2, 86, 55, 6); note(L('f13') + 1.6, 2, 62, 40, 6)
    chord(END, 11, [50, 57, 62, 69], 40, TOTAL - END - 1)
    # render
    ev.sort()
    offs = []
    for (t0, ch, k, v, d) in ev: offs.append((t0, 1, ch, k, v)); offs.append((t0 + d, 0, ch, k, 0))
    offs.sort(key=lambda e: (e[0], e[1]))
    out = np.zeros((N, 2), np.float32); pos = 0
    for (tt, on, ch, k, v) in offs:
        i = min(N, int(tt * SR))
        if i > pos:
            b = np.frombuffer(s.generate(i - pos), dtype=np.float32).reshape(-1, 2); out[pos:i] = b; pos = i
        if on: s.noteon(ch, int(k), int(v))
        else: s.noteoff(ch, int(k))
    if pos < N: out[pos:] = np.frombuffer(s.generate(N - pos), dtype=np.float32).reshape(-1, 2)
    out = verb(out, 0.85, 0.32, 0.4)
    return out

# ------------------------------------------------------------ SFX placement
def sfx():
    out = buf()
    def A(x, t, g=1.0, pan=0.0): put(out, x, t, g, pan)
    def span(n_): return S0(n_), S1(n_) - S0(n_)
    # cold open
    A(sfx_waves(S1('open ext') + 1), 0, 0.5); A(sfx_foghorn(), 0.8, 0.5)
    t, d = S0('gallery walk'), S1('guard away') - S0('gallery walk')
    A(sfx_hum(S1('room wide') - t, 60, 0.03), t, 1); A(sfx_steps(d, 1.75, 0.6), t, 0.8)
    A(sfx_click(), t + 0.3, 0.8)
    A(sfx_tick(S1('head1') - S0('head1')), S0('head1'), 0.6)
    A(sfx_click(), S1('guard away') - 1.0, 0.6)
    A(sfx_whoosh(1.2, 0.4, rev=True), S0('head reveal') - 1.0, 0.8)
    A(sfx_boom(), S1('head reveal') - 0.45, 1.0)
    for n_ in ['spot coat', 'spot stone', 'spot head']: A(sfx_clunk(), S0(n_) + 0.02, 0.9)
    A(sfx_riser(3.0), TITLE - 2.6, 0.5); A(sfx_boom(), TITLE + 0.4, 0.8)
    # chapter cards
    for n_ in ['card A', 'card B', 'card C']:
        A(sfx_whoosh(1.8, 0.45), S0(n_) - 0.3, 0.8); A(sfx_clunk(), S0(n_) + 0.1, 0.7)
    # A
    t, d = span('map A'); A(sfx_paper(1.0), t + 0.2, 0.8); A(sfx_pen(d - 1.5, 0.08), t + 0.8, 1)
    t, d = span('cameo'); A(sfx_tick(d), t, 0.35)
    t, d = span('steamer'); A(sfx_waves(d), t, 0.4); A(sfx_chug(d), t, 0.8); A(sfx_foghorn(2.5, 130), t + 1.0, 0.25)
    t, d = span('five days')
    for k in range(5): A(sfx_paper(0.5, 0.5), t + k * d * 0.8 / 5, 0.8)
    t0 = S0('street wide'); t1 = S1('poe close')
    A(sfx_rain(t1 - t0 + 1), t0, 0.9); A(sfx_murmur(t1 - t0), t0, 0.8); A(sfx_boom(), t0 + 5, 0.2)
    t, d = span('walker'); A(sfx_steps(d, 1.9, 0.35, 0.3), t, 0.6)
    t, d = span('walker note'); A(sfx_paper(0.8), t + 0.2, 0.8); A(sfx_pen(E('a12') - L('a12'), 0.12), L('a12'), 1); A(sfx_rain(d, 0.35), t, 0.5)
    t0 = S0('hosp 1'); t1 = S1('dawn')
    A(sfx_rain(t1 - t0, 0.4), t0, 0.6); A(sfx_tick(t1 - t0), t0, 0.5); A(sfx_crackle(S0('dawn') + 4 - t0), t0, 1)
    A(sfx_riser(2.5, 0.3), L('a17') - 2.2, 0.6); A(sfx_boom(), L('a17'), 0.5)
    A(verb(lp(noise(1.4), 3000) * env(int(1.4 * SR), 0.05, 1.0) * 0.05, 0.6, 0.4), S0('dawn') + 3.5, 1)   # candle out puff
    t, d = span('index card'); A(sfx_paper(), t, 0.7)
    for k, off in enumerate([0.0, 0.35, 0.7]): A(sfx_stamp(), L('a22') - 0.2 + off * 3.6 + 0.35, 0.8)
    t, d = span('newspaper'); A(sfx_paper(1.0), t, 0.8); A(sfx_pen(1.4, 0.12), t + 2.6, 1)
    for n_ in ['board coat', 'board drink', 'board cooping', 'board all']: A(sfx_paper(0.5, 0.35), S0(n_) + 0.3, 0.8)
    t, d = span('obit'); A(sfx_paper(), t, 0.8)
    t, d = span('cooping'); A(sfx_murmur(d * 0.5, 0.08), t, 1); A(sfx_rain(d * 0.52, 0.6), t + d * 0.48, 1); A(sfx_steps(d * 0.5, 2.2, 0.4, 0.3), t + d * 0.48, 0.7)
    t, d = span('street again'); A(sfx_rain(d), t, 0.7); A(sfx_murmur(d), t, 0.6)
    t, d = span('rabies'); A(sfx_paper(), t, 0.7); A(sfx_stamp(), t + 4.5 + 0.85 * (d - 5.5) + 0.1, 0.8)
    t, d = span('grave'); A(sfx_wind(d, 0.25), t, 1); A(sfx_scrape(2.0, 0.15), t + 1.5, 0.8); A(sfx_thump(55, 0.8), t + 4.0, 0.6)
    t, d = span('board all'); A(sfx_paper(0.5), t + 0.3, 0.6)
    for n_, L_ in [('tag A', 3), ('tag B', 3), ('tag C', 3)]:
        t, d = span(n_)
        A(sfx_type(int(1.8 * 32), 32, 0.4), t + 0.2, 0.8)
        A(sfx_stamp(), t + 0.2 + 1.85 + 0.35 + 0.1, 0.9)
    # B
    t0 = S0('prairie'); t1 = S1('stump'); A(sfx_wind(t1 - t0 + 1, 0.3), t0, 1)
    t, d = span('stump')
    for k in range(int(d / 1.2)): A(sfx_thump(80, 0.3, 0.6), t + 0.4 + k * 1.2, 0.6)
    A(sfx_boom(), S0('stone reveal') + 0.2, 0.35); A(sfx_scrape(2.5, 0.12), S0('stone reveal'), 0.6)
    A(sfx_whoosh(2.0, 0.3), S0('runes macro') - 0.3, 0.6)
    for (i, _, _) in seq.TRANS: A(sfx_riser(1.2, 0.2), L(i) - 0.6, 0.5)
    A(sfx_boom(), L('b10') + 0.6, 0.6)
    t, d = span('map B'); A(sfx_paper(), t, 0.7); A(sfx_pen(d - 1.0, 0.07), t + 0.3, 1)
    for nm in ['v1899', 'v1907', 'v1958', 'v1935']:
        A(sfx_paper(0.6), S0(nm) + 0.05, 0.7); A(sfx_stamp(), S0(nm) + 1.15, 1.0)
    t, d = span('granary'); A(sfx_wind(d, 0.25), t, 1)
    t, d = span('tape'); A(sfx_clunk(), t + 0.75, 0.6); A(sfx_motor(d - 0.8), t + 0.8, 1); A(sfx_hum(d - 0.8, 50, 0.03), t + 0.8, 1)
    t, d = span('macro'); A(sfx_scrape(d, 0.06), t, 0.6)
    for n_ in ['stone spot', 'smithsonian', 'museum']:
        t, d = span(n_); A(sfx_hum(d, 60, 0.02), t, 1); A(sfx_steps(d, 1.2, 0.15), t, 0.6)
    # C
    t, d = span('gallery again'); A(sfx_steps(d, 1.75, 0.5), t, 0.8); A(sfx_click(), t + 0.2, 0.6)
    t0 = S0('ext wide'); t1 = S1('ext water'); A(sfx_waves(t1 - t0 + 1), t0, 0.6); A(sfx_foghorn(), t0 + 1.0, 0.5); A(sfx_wind(t1 - t0, 0.2), t0, 1)
    t, d = span('id cards')
    for k in range(3): A(sfx_paper(0.5), t + 0.2 + k * 0.9, 0.7); A(sfx_stamp(), t + 1.2 + k * 0.9 + 0.3, 0.6)
    t, d = span('vent dig'); A(sfx_scrape(d, 0.35), t, 1); A(sfx_motor(d * 0.5, 0.06), t + d * 0.5, 1)
    t, d = span('vent panel'); A(sfx_scrape(0.6, 0.3), t, 1); A(sfx_thump(120, 0.2, 0.4), t + 1.2, 0.6)
    t, d = span('corridor'); A(sfx_hum(d, 55, 0.05), t, 1); A(lp(noise(d), 300) * 0.05, t, 1)
    for k in range(int(d / 0.7)): A(sfx_click(0.25), t + k * 0.7 + 0.2, 0.6)
    t, d = span('workshop'); A(sfx_hum(d, 60, 0.04), t, 1); A(hp(noise(d), 3000) * 0.015, t, 1)
    t, d = span('head making'); A(sfx_scrape(2.0, 0.07), t + 2.5, 0.7); A(sfx_paper(0.6, 0.3), t + 3.5, 0.7)
    t, d = span('cells night'); A(sfx_hum(d, 60, 0.03), t, 1)
    t, d = span('west stuck')
    for k in range(5): A(sfx_thump(140, 0.15, 0.7), t + 1.0 + k * 0.9 + rng.uniform(0, 0.2), 0.7)
    t, d = span('roof'); A(sfx_wind(d, 0.35), t, 1)
    t0 = S0('launch'); t1 = S1('gone'); A(sfx_waves(t1 - t0 + 2), t0, 0.8)
    for k in range(int((t1 - t0) / 1.6)): A(lp(noise(0.5), 800) * env(int(0.5 * SR), 0.1, 0.3) * 0.2, t0 + k * 1.6 + 0.3, 0.6)
    A(sfx_foghorn(), S0('gone') + 0.2, 0.45)
    t, d = span('guards look'); A(sfx_steps(d, 1.75, 0.45), t, 0.8)
    t, d = span('head roll'); A(sfx_steps(4.0, 1.75, 0.4), t, 0.7); A(sfx_roll(1.4), t + 5.6, 1.0); A(sfx_thump(140, 0.3, 1.0), t + 5.6 + 1.1, 1.0)
    A(sfx_boom(), t + 5.6 + 1.15, 0.5)
    A(verb((signal.square(2 * np.pi * 700 * np.arange(int(3 * SR)) / SR) * 0.1 * (np.arange(int(3 * SR)) % (SR // 2) < SR // 4)).astype(np.float32), 0.8, 0.4), t + 7.5, 0.25)  # alarm bell
    t, d = span('search'); A(sfx_waves(d), t, 0.6); A(sfx_chug(d, 0.2), t, 1); A(sfx_hum(d, 90, 0.02), t, 1)
    t, d = span('drift'); A(sfx_waves(d), t, 0.6)
    t, d = span('empty bay'); A(sfx_waves(d + 1), t, 0.6); A(sfx_foghorn(), t + 0.2, 0.35)
    for n_, off in [('fbi', 2.0), ('marshals', 2.2)]:
        t, d = span(n_); A(sfx_paper(0.8), t, 0.8); A(sfx_stamp(), t + off + 0.1, 1.0)
    t, d = span('letter'); A(sfx_paper(1.0), t, 0.8); A(sfx_pen(2.5, 0.1), t + 2.0, 1)
    # finale
    t0 = CF; A(sfx_hum(END - t0, 60, 0.02), t0, 1)
    t, d = span('f coat'); A(sfx_rain(d), t, 0.6)
    t, d = span('f cell'); A(sfx_waves(d), t, 0.5)
    t, d = span('q1'); A(sfx_rain(d), t, 0.4)
    t, d = span('q3'); A(sfx_waves(d), t, 0.4); A(sfx_foghorn(), t + 0.2, 0.3)
    t, d = span('lights out'); t1 = L('f13') - L('f12')
    for off in [0.3, t1 * 0.6, t1 + 0.9]: A(sfx_clunk(), t + off, 0.8)
    A(sfx_boom(), t + t1 + 0.9, 0.4)
    return out

def mix():
    import os
    if os.path.exists('/home/claude/proj/out/nar.npy'):
        nar = np.load('/home/claude/proj/out/nar.npy'); vo = np.load('/home/claude/proj/out/vo.npy')
    else:
        nar, vo = narration(); np.save('/home/claude/proj/out/nar.npy', nar); np.save('/home/claude/proj/out/vo.npy', vo)
    print('narration', flush=True)
    import sound   # the Short's own score(), sfx(), ambience() (see the docstring)
    if os.path.exists('/home/claude/proj/out/mus.npy'): mus = np.load('/home/claude/proj/out/mus.npy')
    else: mus = sound.score(); np.save('/home/claude/proj/out/mus.npy', mus)
    print('score', flush=True)
    fx = sound.sfx(); print('sfx', flush=True)
    amb = sound.ambience() if hasattr(sound, 'ambience') else buf()
    # duck music & sfx under voice (smoothed envelope)
    k = int(0.35 * SR)
    ve = np.convolve(vo, np.ones(k, np.float32) / k, mode='same')
    duck_m = 1 - 0.55 * np.clip(ve, 0, 1); duck_f = 1 - 0.4 * np.clip(ve, 0, 1)
    mus = norm(mus, 1.0) * 0.22 * duck_m[:, None]
    fx = fx * 0.32 * duck_f[:, None]
    amb = amb * 0.45 * duck_f[:, None]
    m = nar + mus + fx + amb
    print('fx rms', float(np.sqrt((fx ** 2).mean())), 'mus rms', float(np.sqrt((mus ** 2).mean())), 'nar rms', float(np.sqrt((nar ** 2).mean())))
    m = pb.Pedalboard([pb.Compressor(threshold_db=-14, ratio=2.0, attack_ms=10, release_ms=200)])(m.T.copy(), SR).T
    rms = np.sqrt(np.mean(m[vo[:len(m)] > 0] ** 2)); g = 10 ** (GAIN_DB / 20) / rms
    print('gain', g, 'rms', rms, flush=True)
    m = (m * g).astype(np.float32)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    pk = np.abs(m).max(1)
    need = np.minimum(1.0, 0.84 / np.maximum(pk, 1e-6))
    la = int(0.004 * SR)
    gmin = -maximum_filter1d(-need, size=2 * la + 1)
    gsm = uniform_filter1d(gmin, size=la)
    gsm = np.minimum(gsm, gmin)
    m = (m * gsm[:, None]).astype(np.float32)
    m = np.clip(m, -0.95, 0.95)
    sf.write('/home/claude/proj/out/mix.wav', m[:int(TOTAL * SR)], SR, subtype='PCM_16')
    print('mix written', flush=True)

GAIN_DB = float(os.environ.get('GAIN_DB', '-15.5'))   # start here; deliver.py measures LUFS, then nudge and re-run
if __name__ == '__main__': mix()
