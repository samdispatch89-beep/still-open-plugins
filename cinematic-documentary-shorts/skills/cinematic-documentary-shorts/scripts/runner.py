import sys, os, json
os.environ['OMP_NUM_THREADS'] = '1'
sys.path.insert(0, '/home/claude/proj')
import cv2; cv2.setNumThreads(1)
from seq import SH, TOTAL
# chunks at shot boundaries, ~15 s each, so two workers share a 45 s Short
bounds = [0.0]
for (t0, t1, fn, name) in SH:
    if t0 - bounds[-1] >= 14: bounds.append(t0)
bounds.append(TOTAL)
chunks = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
if sys.argv[1] == 'list':
    for i, c in enumerate(chunks): print(i, c)
    sys.exit()
import render
import eng
for i, (a, b) in enumerate(chunks):
    path = f'/home/claude/proj/out/c{i:02d}.mp4'
    lock = path + '.lock'
    if os.path.exists(path) or os.path.exists(lock): continue
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL)
    except FileExistsError: continue
    render.full(a, b, path)
