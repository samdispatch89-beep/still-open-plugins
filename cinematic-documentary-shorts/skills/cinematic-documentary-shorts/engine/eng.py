"""Multiplane 2.5D render engine: layers in depth, camera, DOF, fog, bloom, god rays, grade, grain."""
import ctypes, math, os, subprocess, functools
import numpy as np, cv2, cairocffi as cairo

W, H, FPS = 1080, 1920, 30   # vertical Short (9:16)
BAR = 0  # no letterbox on Shorts
SW, SH4 = W // 4, H // 4   # quarter-res buffer for bloom and god rays (keeps the frame's aspect)
# safe area for captions and labels: clear of the top 10%, the bottom 25% (title, buttons) and the right-hand button column
SAFE = (60, int(H * 0.10), W - 150, int(H * 0.75))
_lib = ctypes.CDLL('/home/claude/proj/fx.so')
P = ctypes.c_void_p; F = ctypes.c_float; I = ctypes.c_int
_lib.comp.argtypes = [P, I, I, P, I, I, I, P, F, P, I, I, I, I, F, F, F, F, F, F, F, F, I, I]
_lib.radial.argtypes = [P, P, I, I, F, F, I, F, F]
_lib.grade.argtypes = [P, I, I, P, F, P, P, P, I, I, I, I, F, F, F, F, F, F, F, F, I]
_lib.blend.argtypes = [P, I, I, P, P, F, I, I, I, I, F, F, F, F, F, F, F, F, I]
_lib.relight.argtypes = [P, P, P, I, I, F, F, F, F, I, F, F, F, F, F, F, F, F, F]
def ptr(a): return a.ctypes.data_as(ctypes.c_void_p)

cv2.setNumThreads(2)

# ---------------------------------------------------------------- utilities
def clamp(x, a=0., b=1.): return a if x < a else (b if x > b else x)
def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def eio(t): t = clamp(t); return 0.5 - 0.5 * math.cos(math.pi * t)
def eout(t): t = clamp(t); return 1 - (1 - t) ** 3
def ein(t): t = clamp(t); return t ** 3
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h)); return s, cairo.Context(s)
def to_np(s):
    s.flush(); w, h = s.get_width(), s.get_height(); st = s.get_stride()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(h, st // 4, 4)[:, :w]
    return np.array(a, copy=True, order='C')
def from_np(a):
    a = np.ascontiguousarray(a)
    s = cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, a.shape[1], a.shape[0], a.shape[1] * 4)
    return s, a

def fbm(w, h, oct=5, seed=0, base=4, pers=0.55):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(oct):
        n = base * 2 ** o
        g = rng.random((max(2, int(n * h / w) + 2), n + 2)).astype(np.float32)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= pers
    out /= tot; out -= out.min(); out /= max(1e-6, out.max()); return out

def tileable_noise(w, h, seed=0, scale=6, oct=4):
    # tileable via wrapping random grid with INTER_CUBIC on padded grid
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(oct):
        n = scale * 2 ** o; m = max(2, int(round(n * h / w)))
        g = rng.random((m, n)).astype(np.float32)
        gp = np.pad(g, 2, mode='wrap')
        big = cv2.resize(gp, ((n + 4) * w // n, (m + 4) * h // m), interpolation=cv2.INTER_CUBIC)
        ox, oy = 2 * w // n, 2 * h // m
        out += big[oy:oy + h, ox:ox + w] * amp; tot += amp; amp *= 0.5
    out /= tot; out -= out.min(); out /= out.max(); return out

def rgba_from(alpha, color):
    """alpha float HxW (0..1), color (r,g,b) 0..1 -> premult BGRA uint8"""
    a = np.clip(alpha, 0, 1).astype(np.float32)
    out = np.empty(a.shape + (4,), np.uint8)
    out[..., 0] = (a * color[2] * 255).astype(np.uint8); out[..., 1] = (a * color[1] * 255).astype(np.uint8)
    out[..., 2] = (a * color[0] * 255).astype(np.uint8); out[..., 3] = (a * 255).astype(np.uint8)
    return out

def bgr_premult(bgr, alpha):
    a = np.clip(alpha, 0, 1).astype(np.float32)
    out = np.empty(bgr.shape[:2] + (4,), np.uint8)
    out[..., :3] = (bgr.astype(np.float32) * a[..., None]).astype(np.uint8); out[..., 3] = (a * 255).astype(np.uint8)
    return out

# ---------------------------------------------------------------- layers
class Img:
    """Static image with lazy mips and blur levels."""
    SIG = [0, 1.5, 3, 6, 12, 24]
    def __init__(self, a):
        self.a = np.ascontiguousarray(a); self.h, self.w = a.shape[:2]; self._c = {}
    def get(self, mip, bi):
        key = (mip, bi)
        if key not in self._c:
            if bi == 0:
                if mip == 0: im = self.a
                else:
                    p = self.get(mip - 1, 0)
                    im = cv2.resize(p, (max(1, p.shape[1] // 2), max(1, p.shape[0] // 2)), interpolation=cv2.INTER_AREA)
            else:
                b = self.get(mip, 0); s = self.SIG[bi] / (2 ** mip)
                im = cv2.GaussianBlur(b, (0, 0), max(0.5, s)) if s > 0.3 else b
            self._c[key] = np.ascontiguousarray(im)
        return self._c[key]

class Cam:
    def __init__(self, x=0, y=0, z=0, zoom=1, roll=0, focus=1.0, dof=0.0, ty=0.0):
        self.x, self.y, self.z, self.zoom, self.roll, self.focus, self.dof, self.ty = x, y, z, zoom, roll, focus, dof, ty

class Frame:
    def __init__(self):
        self.buf = np.zeros((H, W, 4), np.uint8); self.cam = Cam()
        self.look = LOOKS['neutral']; self.rays = None; self.bloom = 0.35; self.bthr = 170; self.grain = 1.0
        self.fade = 1.0; self.vig = 1.0; self.extra_add = None
    def clear(self, c=(0, 0, 0)):
        self.buf[..., 0] = int(c[2] * 255); self.buf[..., 1] = int(c[1] * 255); self.buf[..., 2] = int(c[0] * 255); self.buf[..., 3] = 255
    def gradient(self, top, bot, mid=None, midpos=0.5):
        ys = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        if mid is None: cols = [np.array(top) * (1 - ys) + np.array(bot) * ys]
        col = np.zeros((H, 3), np.float32)
        for i in range(3):
            if mid is None: col[:, i] = top[i] + (bot[i] - top[i]) * ys[:, 0]
            else: col[:, i] = np.interp(ys[:, 0], [0, midpos, 1], [top[i], mid[i], bot[i]])
        self.buf[..., 0] = (col[:, 2] * 255)[:, None]; self.buf[..., 1] = (col[:, 1] * 255)[:, None]
        self.buf[..., 2] = (col[:, 0] * 255)[:, None]; self.buf[..., 3] = 255

    def layer(self, img, z=1.0, wx=0., wy=0., ax=None, ay=None, k=1.0, rot=0.0, opacity=1.0,
              gain=(1, 1, 1), fog=0.0, fogc=(0, 0, 0), mode=0, wrap=False, blur=None, sx=1.0, sy=1.0, screen=False):
        """Place an image plane at depth z. (ax,ay) image anchor placed at world (wx,wy) (screen px at default camera)."""
        if isinstance(img, np.ndarray): img = Img(img)
        if ax is None: ax = img.w / 2
        if ay is None: ay = img.h / 2
        c = self.cam
        if screen:
            sc = 1.0; ox = W / 2 + wx; oy = H / 2 + wy; dep = 1.0
        else:
            dz = z - c.z
            if dz <= 0.02: return
            sc = c.zoom * z / dz
            ox = W / 2 + c.zoom * (wx * z - c.x) / dz; oy = H / 2 + c.zoom * (wy * z - c.y) / dz + c.ty
        # forward: x = ox + sc*R(rot)*S*k*(u-ax)
        cr, sr = math.cos(rot), math.sin(rot)
        a11, a12 = sc * k * sx * cr, -sc * k * sy * sr
        a21, a22 = sc * k * sx * sr, sc * k * sy * cr
        tx, ty = ox - a11 * ax - a12 * ay, oy - a21 * ax - a22 * ay
        if c.roll and not screen:
            rr, rs = math.cos(c.roll), math.sin(c.roll)
            def R(x, y): return (W / 2 + rr * (x - W / 2) - rs * (y - H / 2), H / 2 + rs * (x - W / 2) + rr * (y - H / 2))
            a11, a12, a21, a22 = rr * a11 - rs * a21, rr * a12 - rs * a22, rs * a11 + rr * a21, rs * a12 + rr * a22
            tx, ty = R(tx, ty)
        eff = math.sqrt(abs(a11 * a22 - a12 * a21))
        mip = 0
        while eff * (2 ** mip) < 0.55 and mip < 5 and min(img.w, img.h) / 2 ** (mip + 1) > 8: mip += 1
        # blur (screen px)
        if blur is None:
            blur = 0 if screen else abs(z - c.focus) / max(z, 0.05) * c.dof
        bimg = blur / max(eff * 2 ** mip, 1e-3)  # sigma in mip image px
        S = Img.SIG; bi = 0
        while bi < len(S) - 1 and S[bi + 1] / 2 ** mip <= bimg: bi += 1
        t2 = 0.0; src2 = None
        lo = S[bi] / 2 ** mip
        if bi < len(S) - 1:
            hi = S[bi + 1] / 2 ** mip
            t2 = clamp((bimg - lo) / (hi - lo)) if hi > lo else 0
        A = img.get(mip, bi)
        if t2 > 0.02: src2 = img.get(mip, bi + 1)
        else: t2 = 0
        m = 2 ** mip
        M = np.array([[a11 * m, a12 * m, tx], [a21 * m, a22 * m, ty]], np.float64)
        if wrap:
            x0, y0, x1, y1 = 0, 0, W, H
        else:
            hh, ww = A.shape[:2]
            pts = np.array([[0, 0], [ww, 0], [0, hh], [ww, hh]], np.float64)
            pp = pts @ M[:, :2].T + M[:, 2]
            x0, y0 = max(0, int(math.floor(pp[:, 0].min())) - 1), max(0, int(math.floor(pp[:, 1].min())) - 1)
            x1, y1 = min(W, int(math.ceil(pp[:, 0].max())) + 1), min(H, int(math.ceil(pp[:, 1].max())) + 1)
            if x0 >= x1 or y0 >= y1: return
        M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
        bm = cv2.BORDER_WRAP if wrap else cv2.BORDER_CONSTANT
        rw, rh = x1 - x0, y1 - y0
        wa = cv2.warpAffine(A, M2, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=bm)
        wb = cv2.warpAffine(src2, M2, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=bm) if src2 is not None else None
        _lib.blend(ptr(self.buf), W, H, ptr(wa), ptr(wb) if wb is not None else None, float(t2), x0, y0, rw, rh,
                   float(opacity), float(gain[2]), float(gain[1]), float(gain[0]),
                   float(fog), float(fogc[2]), float(fogc[1]), float(fogc[0]), int(mode))

    def screen_layer(self, arr, opacity=1.0, mode=0, gain=(1, 1, 1), k=None):
        """Full-frame (or scaled) overlay in screen space; arr may be smaller (k = upscale)."""
        img = arr if isinstance(arr, Img) else Img(arr)
        kk = k if k else W / img.w
        self.layer(img, screen=True, ax=img.w / 2, ay=img.h / 2, k=kk, opacity=opacity, mode=mode, gain=gain, blur=0)

    def project(self, wx, wy, z):
        c = self.cam; dz = z - c.z
        return W / 2 + c.zoom * (wx * z - c.x) / dz, H / 2 + c.zoom * (wy * z - c.y) / dz + c.ty

# ---------------------------------------------------------------- looks
def make_lut(lift=(0, 0, 0), gamma=(1, 1, 1), gain=(1, 1, 1), contrast=0.15, toe=0.0):
    x = np.arange(256) / 255.0; out = np.zeros((3, 256), np.uint8)
    for i, ch in enumerate([2, 1, 0]):  # B,G,R order rows; params given in R,G,B
        y = x * gain[ch] + lift[ch] * (1 - x)
        y = np.clip(y, 0, 1) ** (1 / gamma[ch])
        y = y + contrast * (y - 0.5) * (1 - np.abs(2 * y - 1))  # s-curve
        y = np.clip(y, 0, 1)
        if toe: y = np.clip((y - toe) / (1 - toe), 0, 1) ** 1.0 * 1.0 + toe * 0.35 * (1 - y)
        out[i] = np.clip(y * 255, 0, 255).astype(np.uint8)
    return np.ascontiguousarray(out.ravel())

LOOKS = {}
def look(name, sat=1.0, sh=(0, 0, 0), hi=(0, 0, 0), **kw):
    LOOKS[name] = dict(lut=make_lut(**kw), sat=sat, sh=sh, hi=hi)
look('neutral', sat=1.0, contrast=0.12)
look('night', sat=0.85, sh=(-4, 4, 12), hi=(10, 4, -6), lift=(0.01, 0.02, 0.035), gamma=(1.08, 1.08, 1.1), gain=(1.12, 1.12, 1.12), contrast=0.2)
look('gas', sat=0.95, sh=(-6, 6, 14), hi=(16, 6, -10), lift=(0.012, 0.02, 0.03), contrast=0.22)
look('dawn', sat=1.0, sh=(-2, 2, 10), hi=(14, 6, -8), lift=(0.02, 0.02, 0.03), contrast=0.16)
look('paper', sat=0.92, sh=(4, 2, -4), hi=(8, 4, -6), lift=(0.03, 0.022, 0.015), contrast=0.14)
look('archive', sat=0.85, sh=(2, 3, 6), hi=(14, 6, -8), lift=(0.012, 0.012, 0.016), gamma=(1.06, 1.06, 1.06), gain=(1.1, 1.1, 1.1), contrast=0.22)
look('cold', sat=0.78, sh=(-6, 2, 14), hi=(2, 4, 8), lift=(0.012, 0.022, 0.035), gamma=(1.08, 1.08, 1.1), gain=(1.12, 1.12, 1.12), contrast=0.22)

_vigcache = {}
def vignette(strength):
    key = round(strength, 2)
    if key not in _vigcache:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2)
        v = 1 - strength * np.clip(d - 0.25, 0, 1) ** 1.6
        _vigcache[key] = np.ascontiguousarray((np.clip(v, 0, 1) * 255).astype(np.uint8))
    return _vigcache[key]

_rng = np.random.default_rng(7)
_g = _rng.normal(0, 1, (1024, 1024)).astype(np.float32)
_g = cv2.GaussianBlur(_g, (0, 0), 0.7); _g = _g / _g.std() * 40
GRAIN = np.ascontiguousarray(np.clip(_g, -127, 127).astype(np.int8))

def finish(fr, fidx):
    """bloom + god rays + grade -> returns BGRA frame (in place)."""
    buf = fr.buf
    add = None
    if fr.bloom > 0 or fr.rays:
        small = cv2.resize(buf[..., :3], (SW, SH4), interpolation=cv2.INTER_AREA)
        acc = np.zeros((SH4, SW, 3), np.float32)
        if fr.bloom > 0:
            br = cv2.subtract(small, np.full_like(small, fr.bthr))
            b1 = cv2.GaussianBlur(br, (0, 0), 5); b2 = cv2.GaussianBlur(cv2.resize(br, (SW // 4, SH4 // 4), interpolation=cv2.INTER_AREA), (0, 0), 6)
            acc += b1.astype(np.float32) * fr.bloom + cv2.resize(b2, (SW, SH4)).astype(np.float32) * fr.bloom * 1.6
        if fr.rays:
            rx, ry, rk = fr.rays[:3]; thr = fr.rays[3] if len(fr.rays) > 3 else 120
            src = cv2.subtract(small, np.full_like(small, thr))
            src = np.ascontiguousarray(cv2.GaussianBlur(src, (0, 0), 1.5)); dst = np.empty_like(src)
            _lib.radial(ptr(src), ptr(dst), SW, SH4, float(rx / 4), float(ry / 4), 40, 0.965, 0.85)
            acc += dst.astype(np.float32) * rk
        if fr.extra_add is not None: acc += fr.extra_add
        add = np.ascontiguousarray(cv2.resize(np.clip(acc, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR))
    L = fr.look
    rng = np.random.default_rng(fidx)
    gox, goy = int(rng.integers(0, 1024)), int(rng.integers(0, 1024))
    _lib.grade(ptr(buf), W, H, ptr(add) if add is not None else None, 1.0, ptr(L['lut']), ptr(vignette(0.55 * fr.vig)),
               ptr(GRAIN), 1024, 1024, gox, goy, float(0.075 * fr.grain), float(L['sat']),
               float(L['sh'][2]), float(L['sh'][1]), float(L['sh'][0]), float(L['hi'][2]), float(L['hi'][1]), float(L['hi'][0]), BAR)
    if fr.fade < 0.999:
        cv2.multiply(buf, np.array([fr.fade] * 3 + [1.0]), dst=buf)
    return buf

def relight(hmap, albedo, strength=3.0, light=(0.5, -0.5, 0.7), point=None, amb=0.15, col=(1, 1, 1), spec=0.0, falloff=1e-6):
    h, w = hmap.shape
    out = np.zeros((h, w, 4), np.uint8)
    hm = np.ascontiguousarray(hmap.astype(np.float32)); al = np.ascontiguousarray(albedo[..., :3])
    lx, ly, lz = light; n = math.sqrt(lx * lx + ly * ly + lz * lz)
    px, py, pz = point if point else (0, 0, 0)
    _lib.relight(ptr(hm), ptr(al), ptr(out), w, h, float(strength), lx / n, ly / n, lz / n, 1 if point else 0,
                 float(px), float(py), float(pz), float(amb), float(col[2]), float(col[1]), float(col[0]), float(spec), float(falloff))
    out[0] = out[1]; out[-1] = out[-2]; out[:, 0] = out[:, 1]; out[:, -1] = out[:, -2]
    return out

# ---------------------------------------------------------------- output
class Writer:
    def __init__(self, path, crf=19, preset='fast'):
        self.path = path; self.tmp = path[:-4] + '.part.mp4'
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', preset, '-crf', str(crf),
                                   '-pix_fmt', 'yuv420p', '-x264-params', f'keyint={2 * FPS}:min-keyint={FPS}', '-threads', '1', self.tmp],
                                  stdin=subprocess.PIPE)
    def write(self, buf): self.p.stdin.write(buf.tobytes())
    def close(self):
        self.p.stdin.close(); rc = self.p.wait()
        if rc == 0: os.replace(self.tmp, self.path)
        return rc
