import sys, json, soundfile as sf
sys.path.insert(0, '/home/claude/proj')
from script import S, CH

PRE = 0.15         # the hook starts at once: no ambience lead-in
END = 0.6          # a short tail so the last word isn't cut; no credits (sources go in the description)

def build():
    """Shorts: no title card, no chapter cards. CH markers are allowed but only label beats; they add no time."""
    t = PRE; lines = {}; beats = []; order = []
    for e in S:
        if e[0] == CH:
            beats.append((e[1], t)); continue
        i, v, gap, shown, spoken = e
        d = sf.info(f'/home/claude/proj/vo/{i}.wav').duration
        lines[i] = dict(start=t, dur=d, end=t + d, gap=gap, voice=v, text=shown)
        order.append(i)
        t += d + gap
    total = t + END
    assert total <= 58.5, f"Short runs {total:.1f}s: cut words (target 30-58 s, leaves room under the 60 s mark)"
    return dict(lines=lines, order=order, chapters=beats, total=total, end_start=t)

if __name__ == '__main__':
    T = build()
    json.dump(T, open('/home/claude/proj/timeline.json', 'w'), indent=1)
    for c in T['chapters']: print('BEAT', c)
    print('total', T['total'])
    for i in T['order']:
        L = T['lines'][i]; print(f"{i:5s} {L['start']:7.2f} {L['dur']:5.2f}  {L['text'][:70]}")
