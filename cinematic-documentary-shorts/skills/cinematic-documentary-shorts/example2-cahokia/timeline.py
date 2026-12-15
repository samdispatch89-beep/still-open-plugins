import sys, json, soundfile as sf
sys.path.insert(0, '/home/claude/cahokia')
from script import S, CH

PRE = 4.0          # ambience before the first line (grass crane-up)
TITLE = 7.5        # title card after the cold open
CARD = 4.6         # chapter card before each part
END = 13.0         # end credits

def build():
    t = PRE; lines = {}; chapters = []; order = []
    for e in S:
        if e[0] == CH:
            name, cue, kick, title = e[1], e[2], e[3], e[4]
            if name == 'Cold open':
                chapters.append(dict(name=name, t=0.0, cue=cue, kick='', title='')); continue
            if not any(c['name'] == 'Title' for c in chapters):
                chapters.append(dict(name='Title', t=t, cue='title', kick='', title='')); t += TITLE
            chapters.append(dict(name=name, t=t, cue=cue, kick=kick, title=title)); t += CARD
            continue
        i, v, gap, shown, spoken = e
        d = sf.info(f'/home/claude/cahokia/vo/{i}.wav').duration
        lines[i] = dict(start=t, dur=d, end=t + d, gap=gap, voice=v, text=shown)
        order.append(i)
        t += d + gap
    total = t + END
    return dict(lines=lines, order=order, chapters=chapters, total=total, end_start=t)

if __name__ == '__main__':
    T = build()
    json.dump(T, open('/home/claude/cahokia/timeline.json', 'w'), indent=1)
    for c in T['chapters']: print('CH', round(c['t'], 2), c['name'])
    print('total', round(T['total'], 2), 'min', round(T['total'] / 60, 2))
