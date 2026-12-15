"""Narration + procedural SFX + soundfont score -> final stereo mix."""
import sys, json, math
sys.path.insert(0, '/home/claude/cahokia')
import numpy as np, soundfile as sf
from scipy import signal
import pedalboard as pb
import tinysoundfont as tsf

SR = 48000
T = json.load(open('/home/claude/cahokia/timeline.json'))
TOTAL = T['total']; N = int(TOTAL * SR) + SR
LN = T['lines']
def L(i): return LN[i]['start']
def E(i): return LN[i]['end']
import seq
from seq import CHT, END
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
        a, sr = sf.read(f'/home/claude/cahokia/vo/{i}.wav', dtype='float32')
        if sr != SR: a = signal.resample_poly(a, SR, sr).astype(np.float32)
        a = norm(a, 0.8)
        fx = qfx if LN[i]['voice'] == 'Q' else nfx
        y = fx(np.stack([a, a]), SR).T
        put(out, y, L(i), 0.9)
        s = int(L(i) * SR); vo[s:s + len(a)] = np.maximum(vo[s:s + len(a)], 1)
    return out, vo

