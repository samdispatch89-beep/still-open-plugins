import json, re, textwrap
T = json.load(open('/home/claude/cahokia/timeline.json'))

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"

def chunks(text, maxc=84):
    if len(text) <= maxc: return [text]
    parts = re.split(r'(?<=[,;:.!?”])\s+', text)
    out = []; cur = ''
    for p in parts:
        if len(cur) + len(p) + 1 <= maxc: cur = (cur + ' ' + p).strip()
        else:
            if cur: out.append(cur)
            while len(p) > maxc:
                cut = p.rfind(' ', 0, maxc); out.append(p[:cut]); p = p[cut + 1:]
            cur = p
    if cur: out.append(cur)
    return out

cues = []
for i in T['order']:
    L = T['lines'][i]; text = L['text']
    cs = chunks(text)
    tot = sum(len(c) for c in cs); t = L['start']
    for c in cs:
        d = L['dur'] * len(c) / tot
        lines = textwrap.wrap(c, 44)
        if len(lines) > 2: lines = textwrap.wrap(c, (len(c) + 1) // 2 + 2)
        cues.append((t, t + d, '\n'.join(lines))); t += d
# merge tiny adjacent cues of the split Brackenridge quote (o9a/o9b/o9c)
out = []
for k, (a, b, s) in enumerate(cues):
    end = b + 0.25
    if k + 1 < len(cues): end = min(end, cues[k + 1][0] - 0.02)
    out.append((a, max(end, a + 0.6), s))
with open('/home/claude/cahokia/out/subs.srt', 'w') as f:
    for k, (a, b, s) in enumerate(out, 1): f.write(f"{k}\n{ts(a)} --> {ts(b)}\n{s}\n\n")
chs = [c for c in T['chapters'] if c['name'] != 'Title']
with open('/home/claude/cahokia/out/chapters.txt', 'w') as f:
    f.write(';FFMETADATA1\ntitle=Cahokia: The City That Emptied\n')
    for k, c in enumerate(chs):
        a = c['t']; b = chs[k + 1]['t'] if k + 1 < len(chs) else T['total']
        f.write(f"\n[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(a * 1000)}\nEND={int(b * 1000)}\ntitle={c['name']}\n")
print(len(out), 'cues;', len(chs), 'chapters')
