import sys, os, time, math
sys.path.insert(0, '/home/claude/proj')
from seq import *
import captions

def frame_at(fr, gt, idx):
    for (t0, t1, fn, name) in SH:
        if t0 <= gt < t1 or (gt >= t1 and (t0, t1) == SH[-1][:2]):
            fr.__init__()
            fn(fr, gt - t0, t1 - t0, gt)
            out = finish(fr, idx)
            captions.burn(out, gt)   # after the grade: captions stay sharp, no grain or bloom
            return out

def sheet(out='/home/claude/proj/sheet', which=None, cols=8):
    fr = Frame(); tiles = []
    for i, (t0, t1, fn, name) in enumerate(SH):
        if which and name not in which: continue
        gt = t0 + (t1 - t0) * 0.6
        t = time.time(); frame_at(fr, gt, int(gt * FPS))
        im = cv2.resize(fr.buf[..., :3], (W // 4, H // 4), interpolation=cv2.INTER_AREA)  # vertical tiles
        cv2.putText(im, f'{i} {name}', (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        tiles.append(im); print(i, name, round(time.time() - t, 2), flush=True)
    while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    for k in range(0, len(rows), 4):
        cv2.imwrite(f'{out}_{k // 4}.jpg', np.vstack(rows[k:k + 4]), [cv2.IMWRITE_JPEG_QUALITY, 85])

def full(chunk_start, chunk_end, path):
    fr = Frame()
    f0 = int(round(chunk_start * FPS)); f1 = int(round(chunk_end * FPS))
    wr = Writer(path, crf=20, preset='faster')
    t = time.time()
    for f in range(f0, f1):
        gt = (f + 0.5) / FPS
        wr.write(frame_at(fr, gt, f))
        if (f - f0) % (10 * FPS) == 0: print(path, f - f0, '/', f1 - f0, round(time.time() - t, 1), flush=True)
    rc = wr.close(); print('done', path, rc, round(time.time() - t, 1), flush=True)

if __name__ == '__main__':
    if sys.argv[1] == 'sheet': sheet(which=sys.argv[2:] or None)
    elif sys.argv[1] == 'still':
        fr = Frame(); gt = float(sys.argv[2]); frame_at(fr, gt, int(gt * FPS)); cv2.imwrite(sys.argv[3], fr.buf[..., :3])
    elif sys.argv[1] == 'full':
        a, b = float(sys.argv[2]), float(sys.argv[3]); full(a, b, sys.argv[4])
