"""Final assembly for a Short: join the rendered chunks, re-encode, mux the mix, then check it.

Checks (the run fails if any is off): duration equals the timeline total (+-0.1 s), 1080x1920 at 30 fps,
-14 LUFS +-1 integrated, true peak -1 dBTP or lower. Writes out/final.mp4 and out/cover.png (frame 0 = the cover).
Usage: python deliver.py            (after runner.py has finished every chunk and audio.py wrote out/mix.wav)
Self-check: python deliver.py --selftest   (tiny synthetic chunks, a few seconds of ffmpeg)
"""
import glob, json, os, re, subprocess, sys, tempfile

P = os.environ.get('PROJ', '/home/claude/proj')


def ff(*a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)


def probe(path):
    o = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                        '-show_entries', 'format=duration', '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    j = json.loads(o); s = j['streams'][0]; n, d = s['r_frame_rate'].split('/')
    return float(j['format']['duration']), s['width'], s['height'], float(n) / float(d)


def loudness(path):
    err = subprocess.run(['ffmpeg', '-v', 'info', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    summ = err[err.rfind('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', summ).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', summ).group(1))


def deliver(total, out_dir, crf=20, lufs=-14.0, check_loud=True):
    chunks = sorted(glob.glob(f'{out_dir}/c[0-9][0-9].mp4'))
    assert chunks, 'no rendered chunks in out/'
    stale = glob.glob(f'{out_dir}/c[0-9][0-9].mp4.lock')
    missing = [l for l in stale if not os.path.exists(l[:-5])]
    assert not missing, f'chunks still rendering or crashed (delete the .lock and re-run runner.py): {missing}'
    lst = f'{out_dir}/chunks.txt'
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(c)}'\n" for c in chunks))
    final = f'{out_dir}/final.mp4'
    ff('-f', 'concat', '-safe', '0', '-i', lst, '-i', f'{out_dir}/mix.wav', '-map', '0:v', '-map', '1:a',
       '-c:v', 'libx264', '-crf', crf, '-preset', 'medium', '-tune', 'film', '-pix_fmt', 'yuv420p', '-r', 30,
       '-c:a', 'aac', '-b:a', '192k', '-ar', 48000, '-t', f'{total:.3f}', '-movflags', '+faststart', final)   # -t, never -shortest
    ff('-i', final, '-frames:v', 1, f'{out_dir}/cover.png')
    dur, w, h, fps = probe(final)
    problems = []
    if abs(dur - total) > 0.1: problems.append(f'duration {dur:.2f}s, timeline says {total:.2f}s')
    if (w, h) != (1080, 1920) or abs(fps - 30) > 0.01: problems.append(f'{w}x{h} at {fps:.2f} fps, expected 1080x1920 at 30')
    if check_loud:
        i, tp = loudness(final)
        if abs(i - lufs) > 1.0: problems.append(f'{i:.1f} LUFS (target {lufs}): change GAIN_DB by {lufs - i:+.1f} dB and re-run audio.py')
        if tp > -1.0: problems.append(f'true peak {tp:.1f} dBTP (max -1.0): lower the limiter ceiling in audio.py')
        print(f'loudness {i:.1f} LUFS, true peak {tp:.1f} dBTP')
    print(f'{final}: {dur:.2f}s {w}x{h} {fps:.0f} fps')
    assert not problems, 'NOT READY: ' + '; '.join(problems)
    print('ready:', final, 'and', f'{out_dir}/cover.png')
    return final


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        d = tempfile.mkdtemp()
        for k, col in enumerate(('red', 'blue')):   # two 1 s chunks, the shape runner.py writes
            ff('-f', 'lavfi', '-i', f'color={col}:s=1080x1920:r=30:d=1', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{d}/c{k:02d}.mp4')
        ff('-f', 'lavfi', '-i', 'sine=frequency=440:duration=2.5', '-ar', 48000, f'{d}/mix.wav')   # audio longer than video
        deliver(2.0, d, check_loud=False)
        assert abs(probe(f'{d}/final.mp4')[0] - 2.0) <= 0.1 and os.path.exists(f'{d}/cover.png')
        open(f'{d}/c02.mp4.lock', 'w').close()
        try: deliver(2.0, d, check_loud=False); raise SystemExit('lock check failed')
        except AssertionError as e: assert 'crashed' in str(e)
        print('deliver selftest ok')
    else:
        T = json.load(open(f'{P}/timeline.json'))
        deliver(T['total'], f'{P}/out')
