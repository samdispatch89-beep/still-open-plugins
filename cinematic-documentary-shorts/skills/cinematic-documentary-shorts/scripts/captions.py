"""Burned-in Shorts captions: 1-3 words at a time, big, centred in the safe area, timed from timeline.json.

Kokoro gives no word timings, so each narration line's duration is shared out by spoken length: characters, with
digits weighted as the words they are read as ("1962" is said "nineteen sixty-two").
(shortcut: drifts up to ~0.15 s inside long lines; if a word must land on a hard cut, split the line in script.py).
Usage: render.py calls burn(buf, gt) on every finished frame. Self-check: python captions.py --selftest
"""
import json, os, sys

MAX_WORDS, MAX_CHARS = 3, 16   # per caption group
FONT = 'Montserrat'            # installed by setup.sh (ExtraBold weight)
SIZE = 92                      # px at 1080 wide
Y = 0.66                       # caption centre as a fraction of H: inside SAFE (10% to 75%)
_T = None


def spoken_len(s):
    """Approximate spoken length in characters: each digit reads as about 4.5 letters (1962 -> 'nineteen sixty-two')."""
    return sum(4.5 if ch.isdigit() else 1 for ch in s) + 1


def groups(text, start, dur):
    """Split one line into (t0, t1, words) groups, timed by character share. Quotes stay attached to words."""
    words = text.split()
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= MAX_WORDS or len(' '.join(cur + [w])) > MAX_CHARS):
            out.append(cur); cur = []
        cur.append(w)
        if w[-1] in '.,;:!?”' and len(cur) >= 1:   # break after punctuation so pauses read as breaks
            out.append(cur); cur = []
    if cur: out.append(cur)
    tot = sum(spoken_len(' '.join(g)) for g in out); t = start; res = []
    for g in out:
        d = dur * spoken_len(' '.join(g)) / tot
        res.append((t, t + d, ' '.join(g))); t += d
    return res


def timeline(path='/home/claude/proj/timeline.json'):
    global _T
    if _T is None:
        T = json.load(open(path)); cues = []
        for i in T['order']:
            L = T['lines'][i]; cues += groups(L['text'], L['start'], L['dur'])
        # hold each group until the next starts (no flicker in the short gaps between lines), max +0.4 s
        _T = [(a, min(b + 0.4, cues[k + 1][0]) if k + 1 < len(cues) else b + 0.4, s) for k, (a, b, s) in enumerate(cues)]
    return _T


def current(gt, cues):
    for a, b, s in cues:
        if a <= gt < b: return s, gt - a
    return None, 0.0


def burn(buf, gt):
    """Draw the caption for global time gt onto the finished BGRA frame (in place)."""
    s, age = current(gt, timeline())
    if not s: return
    import cairocffi as cairo
    from eng import W, H, SAFE, from_np
    surf, _ = from_np(buf)            # shares memory with buf
    c = cairo.Context(surf)
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = SIZE
    c.set_font_size(size)
    half = min(W / 2 - SAFE[0], SAFE[2] - W / 2)        # widest line that stays centred on the frame and inside SAFE
    while c.text_extents(s.upper())[4] > 2 * half and size > 48:   # [4] = x advance; shrink to fit
        size -= 4; c.set_font_size(size)
    pop = 1.0 + 0.08 * max(0.0, 1 - age / 0.12)                              # tiny scale pop as a group appears
    txt = s.upper(); adv = c.text_extents(txt)[4]
    cx, cy = W / 2, H * Y                               # true centre: the right-hand button column is covered by half
    c.translate(cx, cy); c.scale(pop, pop); c.move_to(-adv / 2, size * 0.35)
    c.text_path(txt)
    c.set_source_rgba(0, 0, 0, 0.85); c.set_line_width(size * 0.16); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(1, 1, 1, 1); c.fill()
    c.new_path(); surf.flush()


if __name__ == '__main__' and '--selftest' in sys.argv:
    g = groups('In 1962, three men vanished from Alcatraz.', 1.0, 3.0)
    assert [x[2] for x in g] == ['In 1962,', 'three men', 'vanished from', 'Alcatraz.'], g   # 'three men vanished' is 18 chars > MAX_CHARS
    assert abs(g[0][0] - 1.0) < 1e-9 and abs(g[-1][1] - 4.0) < 1e-9, g          # covers the whole line exactly
    assert all(g[k][1] == g[k + 1][0] for k in range(len(g) - 1))               # no gaps inside a line
    assert all(len(x[2]) <= MAX_CHARS or ' ' not in x[2] for x in g)             # only a single long word may exceed
    n = groups('In 1962, three men', 0, 2.0)
    assert n[0][1] - n[0][0] > n[1][1] - n[1][0], n          # '1962' gets more time than its 4 characters suggest
    long = groups('Unquestionably', 0, 1)
    assert long == [(0, 1, 'Unquestionably')], long
    _T = None; cues = [(0, 1, 'a'), (1.2, 2, 'b')]
    held = [(a, min(b + 0.4, cues[k + 1][0]) if k + 1 < len(cues) else b + 0.4, s) for k, (a, b, s) in enumerate(cues)]
    assert held[0][1] == 1.2 and current(1.1, held)[0] == 'a' and current(2.5, held)[0] is None
    print('captions selftest ok')
