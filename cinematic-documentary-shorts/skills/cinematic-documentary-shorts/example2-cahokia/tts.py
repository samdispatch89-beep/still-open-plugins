import sys, os, json, time
import numpy as np, soundfile as sf
sys.path.insert(0, '/home/claude/cahokia')
from script import S, CH
from kokoro_onnx import Kokoro

k = Kokoro('/home/claude/assets/kokoro.onnx', '/home/claude/assets/voices.bin')
VO = {'N': ('af_heart', 0.93, 'en-us'), 'Q': ('bm_george', 0.9, 'en-gb')}
# pronunciation fixes, applied to the phoneme string
FIX = [('kæhˈoʊkiə', 'kəhˈoʊkiə'), ('ˈɑːsɪdʒ', 'ˈoʊseɪdʒ'), ('mjˈuːəlɚ', 'mjˈuːlɚ')]
out = '/home/claude/cahokia/vo'; os.makedirs(out, exist_ok=True)
only = set(sys.argv[1:])
meta = {}
for e in S:
    if e[0] == CH: continue
    i, v, gap, shown, spoken = e
    if only and i not in only: continue
    txt = (spoken or shown).replace('“', '').replace('”', '')
    t = time.time()
    voice, sp, lang = VO[v]
    ph = k.tokenizer.phonemize(txt, lang)
    for a_, b_ in FIX: ph = ph.replace(a_, b_)
    a, sr = k.create(ph, voice=voice, speed=sp, lang=lang, is_phonemes=True)
    a = np.asarray(a, np.float32)
    thr = 0.01 * np.abs(a).max()
    nz = np.where(np.abs(a) > thr)[0]
    a = a[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.08 * sr)]
    sf.write(f'{out}/{i}.wav', a, sr)
    meta[i] = len(a) / sr
    print(i, round(meta[i], 2), round(time.time() - t, 1), flush=True)
json.dump(meta, open(f'{out}/durs_{"part" if only else "all"}.json', 'w'))
print('TTS DONE', flush=True)
