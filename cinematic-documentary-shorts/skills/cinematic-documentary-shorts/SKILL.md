---
name: cinematic-documentary-shorts
description: Use when making a vertical short-form video (YouTube Shorts, TikTok, Instagram Reels; 9:16, 30-60 seconds) of a narrated story, history, mystery or explainer at cinematic-documentary quality, fully rendered in the cloud workspace. The short-form version of cinematic-documentary-video.
---

# Cinematic documentary Shorts

The vertical, 30-60 second version of the `cinematic-documentary-video` skill. Same engine, same craft, same free cloud tools. The quality bar is the same: the two long videos the user accepted ("The Coat, the Stone & the Head", night and rain silhouettes; "Cahokia: The City That Emptied", warm prairie light with a detective-case device). A Short has to look like a minute cut from one of those, not a slideshow.

If a project's own rules (its CLAUDE.md or project skills) set the voice, music, loudness or where rendering happens, those rules win. Say in one line which project rule replaced which default here.

## Non-negotiable rules
- **Everything runs in the cloud workspace.** Never render, encode or process on the user's PC through the device bridge: it overheated on an earlier video. A Short is small, but the rule doesn't shrink with it. Run `uname -s` first; if it isn't `Linux` in the cloud workspace, stop and say so.
- **No input needed.** Pick the angle, script, look and sound yourself unless the user gives them. Work end to end and deliver a finished vertical .mp4 plus a cover frame.
- **If the user supplies a script, keep their words exactly.** Split it into timed lines and check it word for word against their file with difflib before recording. Their sources file is the fact base.
- **Paid credits:** check before spending (ElevenLabs `account_get_usage`, OpenRadio `account_info`). Their output URLs **cannot be downloaded** into the workspace (blocked host). The free voice below is the default; say in one line that it is used, and why.
- Research and verify every fact with web searches before writing (5+ for a Short). Quote only public-domain or very short source text. No credits roll: the sources go in the description, and illustrations of people or places carry "Reconstruction" on screen while they appear. Label invented chart curves "(schematic)".
- Living researchers' quotes are read by the narrator and shown on a typed quote card with their name, never a synthetic character voice. Show human remains only as abstract marks on a plan, never as bones.

## What changes from the long-form skill

| | Long-form | Shorts (this skill) |
|---|---|---|
| Frame | 1920x1080, 24 fps, 2.0:1 letterbox (`BAR = 54`) | **1080x1920, 30 fps, no letterbox (`BAR = 0`)**, set in `engine/eng.py` |
| Length | 10-11 min, 1,300-1,500 words | **30-58 s, about 65-125 words.** `timeline.py` refuses anything over 58.5 s |
| Opening | ambience lead-in, cold open, 7 s title card | **the hook is the first frame and the first word** (`PRE = 0.15`); the first frame is the cover |
| Structure | chapters with 5.5 s cards, end credits | **no title card, no chapter cards, no credits.** `CH` markers only label beats and add no time |
| Shots | ~6 s, 100+ shots | **1.5-3 s each, 15-25 shots**; a cut, a camera change or a new element every 2 s |
| Captions | soft .srt subtitles | **burned in, 1-3 words at a time** (`scripts/captions.py`), big, centred in the safe area |
| Narrator speed | Kokoro 0.93 / 0.9 | **1.0 / 0.95** (`scripts/tts.py`) |
| Loudness | -16 LUFS | **-14 LUFS integrated, true peak -1 dBTP or lower**, measured with ebur128 |
| Review sheet | 480x270 tiles, 6 across | **270x480 tiles, 8 across** (`render.py sheet`) |
| Render | ~80 s chunks, 2 workers | **~15 s chunks, 2 workers** (`runner.py go` twice); about 3-6 minutes |
| Delivery | chapters + soft subs, CRF 22 | **no chapters, no subtitle track**, CRF 20, `+faststart`, cover PNG |

## The shape of a Short
1. **0-2 s: hook.** The single most surprising sourced fact, said and shown at once. Strongest image in the film, strong enough to be the cover.
2. **2-20 s: one concrete detail** (a number, an object, a place) that makes the stakes real.
3. **20-45 s: escalate through the narrative device.** One reveal, contradiction or turn.
4. **Last 5-10 s: the open question, or the last reveal.** Nothing after it: no "subscribe", no end card. Let the final shot resolve into a frame that could loop back to the first.

Words: Kokoro at 1.0 speaks about 2.5 words a second, but the gaps between lines take time too, so budget about 2.2 words a second overall: 45 s is about 100 words. `timeline.py` stops at 58.5 s.

## What made the long videos good (keep doing these, compressed)
1. **One strong narrative device, never a list.** It still works in 45 s if it's simple: one exhibit tag, one evidence card that gets stamped, one map that keeps redrawing, one sediment core as the "witness". Introduce it in the first 5 seconds and pay it off at the end.
2. **Distinct art direction for each Short.** 2.5D multiplane silhouettes at real depths so camera moves give true parallax, plus volumetric light: sun glow, god rays, fog bands, smoke, firelight, rim light on the sun side. Grain and a grade per time of day. New palette each time. No letterbox, so the grade and vignette carry the film look.
3. **Hero close-ups use relit height maps** (C `relight`): carved stone, a core, a trench wall, sherds, beads. Close-ups suit the vertical frame better than wide vistas, so use more of them than in long-form.
4. **Documents as evidence:** a title page or newspaper with only the key phrase legible, handwriting that writes itself, typed cards, stamps, quote cards, ink maps. On a phone, keep any document text at 40 px or larger.
5. **Camera never static.** In vertical, tilts and crane moves (up a wall, down a cliff, from sky to ground) and push-ins beat side pans, which reveal very little width.
6. **Double exposure for then and now** (`land(..., ghost=('1100', k))`) is a strong hook frame.
7. **Sound:**
   - **Voices:** the narrator, plus the period-EQ voice for a quoted document.
   - **Score:** one short soundfont cue (one motif, one swell, one sting at the turn), not a full themed score.
   - **Ambience:** one bed for the main place.
   - **Effects:** designed one-shots on every hard cut and reveal (stamp, typing, pen, boom, riser).
8. **Delivery:** H.264 CRF 20 `-preset medium -tune film`, yuv420p, 1080x1920 at 30 fps, AAC 192k 48 kHz, `-movflags +faststart`. Export the first frame as `cover.png`. Measure loudness and adjust `GAIN_DB` until it reads -14 LUFS.

## Vertical composition
- **Safe area:** `eng.SAFE = (60, 192, 930, 1440)`. Keep captions, labels and key faces or objects inside it. The top 10% sits under the status bar and the bottom 25% under the title and buttons; the right 150 px is under the like and share column.
- **Captions** sit at 66% of the height (`captions.Y`), white with a black stroke, shrinking to fit the safe width. Don't place a key object behind them: compose the subject in the top 60% or bottom third of the safe area.
- **Depth stacks top to bottom.** Sky and far layers fill the top half, the subject sits in the middle third, and the foreground is at the bottom. A tall sky with a low horizon is the vertical equivalent of a wide vista: use `Cam(ty=...)`.
- **Set scale:** the Cahokia sets were authored for 1080 px of height (`s_land.py`: `HZ, G, F = 590, 240, 48.0`). For 1920 px, start from `HZ = int(H * 0.56)` (about 1075), `G = 240 * H / 1080` (about 427), and keep `F = 48.0`. That makes people relatively larger in the narrow frame, which suits Shorts. Check on a single `render.py still` before building a whole sequence.
- **Layer widths** from the long-form sets (`LW = 5600`) still work, and they leave room to tilt and crane. Crop each layer to what the 1080-wide frame can see, to save memory and time.

## Tools (all free, all cloud)
- **Narration:** Kokoro ONNX (`af_heart` at 1.0 as narrator, `bm_george` at 0.95 for quoted documents). Spell numbers as words in the spoken text and keep digits in the shown text, which is what the captions display. **Fix names at the phoneme level:** `ph = k.tokenizer.phonemize(text, lang)`, replace the bad phoneme string, then `k.create(ph, ..., is_phonemes=True)`. For example, `kæhˈoʊkiə` → `kəhˈoʊkiə` (see `example2-cahokia/tts.py`).
- **Captions:** `scripts/captions.py`. Kokoro gives no word timings, so each line's time is shared out by spoken length, with digits weighted as the words they're read as. Split a line in `script.py` if a word must land exactly on a cut. Captions are centred on the frame. Self-check: `python scripts/captions.py --selftest`.
- **Score:** GeneralUser GS soundfont through `tinysoundfont`; reverb and EQ through `pedalboard`; filters through `scipy`.
- **Drawing:** `cairocffi`, numpy and OpenCV, and the C library `fx.c` (blend, radial god rays, grade, relight).
- **Fonts:** Cinzel, Cormorant Garamond, Playfair Display, Special Elite, Homemade Apple, Old Standard TT, UnifrakturMaguntia, Courier Prime, Noto Sans Runic, and **Montserrat** (captions).
- **Map data:** Natural Earth land, lakes, state lines, rivers and coastline, all fetched by setup.sh.

## Files in this skill
- `scripts/setup.sh [projdir]`: checks for ffmpeg, gcc and fontconfig (it stops if any is missing), installs the Python packages, copies the engine, rewrites `/home/claude/proj` to your project dir, and builds `fx.so`. Run it first.
- `engine/eng.py`: already vertical (`W, H, FPS = 1080, 1920, 30`, `BAR = 0`, `SAFE`, and quarter-resolution bloom and rays at the frame's own aspect). Also `Frame`, `Cam(...ty)`, `finish()`, `LOOKS`, `look()`, `relight()`, `Writer`.
- `engine/art.py`, `engine/art2.py`: unchanged from long-form (people, buildings, trees, grass, corn, palisade, smoke, textures).
- `scripts/`:
  - `tts.py`: Shorts speeds.
  - `timeline.py`: hook at 0.15 s, no cards, 58.5 s limit.
  - `render.py`: `sheet` makes vertical tiles; `still`; `full`, which burns captions after the grade.
  - `runner.py`: ~15 s chunks.
  - `captions.py`: new.
  - `audio.py`: the `sfx_*` generators, `narration()` and `mix()` (ducking, compressor, `GAIN_DB`, limiter). Its `score()` and `sfx()` are the long-form example placements: read them, don't call them.
  - **`sound.py`, which you write per Short:** `score()`, `sfx()` and optionally `ambience()`, each returning an `audio.buf()` array built from the generators. `audio.py` mixes them.
  - `deliver.py`, new: joins the chunks, re-encodes, muxes `out/mix.wav` with `-t` (never `-shortest`), and exports `cover.png`. It then **fails unless** the duration matches the timeline, the frame is 1080x1920 at 30 fps, loudness is -14 ±1 LUFS and true peak is -1 dBTP or lower. It prints the `GAIN_DB` change needed. Self-check: `python scripts/deliver.py --selftest`.
- `example/` and `example2-cahokia/`: the two accepted long-form videos, **landscape**. `setup.sh` doesn't copy them, so copy the set files you need (`cp $SK/example/s_alca*.py $P/`) and sed `/home/claude/cahokia` to your project.
  - **Rescaling rule for any landscape set:**
    - Redraw backgrounds that were authored about 1000-1250 px tall (skies, rooms, close-up plates) at **2000 px or taller**. Scaling them up leaves soft images or black bands.
    - Recompose wide rooms around `Cam(ty=...)`, so a tilt shows the height.
    - Change every screen-space label and caption call that uses fixed landscape coordinates (`x=150, y=860/900`) to positions inside `SAFE`.
    - Pass horizon arguments as `int(H * 0.56)`.

## Contracts between the files
- **`script.py`** holds `S`, a list of `(id, voice, gap_after_s, shown_text, spoken_text_or_None)`, where voice is `'N'` (narrator) or `'Q'` (quoted document). Beat markers are `(CH, name, music_cue, '', '')`, with `CH = "CHAPTER"`.
- **`seq.py`** defines `SH`, a list of `(t0, t1, fn, unique_name)` with `fn(fr, local_t, shot_dur, global_t)`, plus `TOTAL` from `timeline.json`. It should do `from art import *`, which brings in the engine. `example/seq.py` is the full reference.
- **Name fixes:** `scripts/tts.py` has no phoneme hook. Port the `FIX` list from `example2-cahokia/tts.py` when Kokoro mispronounces a name.

## Workflow
1. Research and verify (5+ searches), or take the user's script and sources. Write `script.py`: 6-12 lines with a gap after each (0.2-0.5 s; 0.8 s only before the turn), with spoken and shown text.
2. Run `setup.sh`, then `tts.py` (seconds for a Short), then `timeline.py`, which checks the 58.5 s limit.
3. Build the sets at the vertical scale. Test each on single stills and fix composition, especially the safe area and the caption band, before moving on.
4. Write `seq.py` so every shot starts on a narration line or a caption group. Run `render.py sheet` and review **every** shot at full size too: vertical crops reveal edges that a 16:9 sheet hid. The sheet samples each shot at 60%, so also check `render.py still 0.1 cover_test.png`: frame one is the cover. Expect two rounds.
5. While the render runs (`runner.py go` twice), write `sound.py` (one score cue, one ambience bed, effects on the cuts) and run `audio.py`.
6. Run `deliver.py`. If it reports loudness, set `GAIN_DB` as it says, re-run `audio.py`, then `deliver.py` again. `audio.py` caches `out/nar.npy`, `vo.npy` and `mus.npy`: **delete `out/*.npy` after changing the narration or `sound.py`**, or it mixes the old ones. Check stills at 0.1 s (the cover), at the turn, and at the end.

## Pitfalls already hit (don't repeat)
**Engine and code**
- `to_np()` must **copy** the cairo buffer.
- cairocffi `text_extents()` returns a tuple; the advance is `[4]`.
- `art.text()` ends with `new_path()`.
- `mask_of(fn)` only works if `fn` calls `fill()`.
- `from module import *` skips names that start with `_`.
- Camera centring: `cam.x = wx * z`, and the same for y.
- Use local shot time for object motion.
- Anything sized from `480x270`, `1920` or `1080` in copied example code is landscape: rescale it from `W` and `H`.

**Render**
- A crashed `runner.py` worker leaves `out/cNN.mp4.lock` with no video, and every worker then skips that chunk. `deliver.py` refuses to run while one exists. Delete the lock and run `runner.py go` again.

**Mux and audio**
- Never use `-shortest`.
- pedalboard `Limiter` adds make-up gain, so use the numpy limiter.
- RMS is not LUFS, and the limiter's sample peak is not true peak: `deliver.py` measures both with ebur128.

**Encoding**
- Grain adds bitrate, so do the final CRF re-encode.

**Content**
- No anachronisms in period scenes.

**Composition (from Cahokia, still true vertically)**
- Zooming a mid-distance layer makes it soft, so build full-resolution close-up sets.
- Dark silhouettes vanish against dark ground: lower the camera and let walkers cross the bright sky.
- Fog bands need a vertical falloff.
- Trees branch upward with merged leaf clumps; grass uses `grass_img(depth=...)`; crops sit darker than dry ground; fields come close to the camera.
- Labels near frame edges get cut off: put them in screen space inside `SAFE`.
- A glow centred on a building reads as an orb or eyes.
- Smooth symmetric mounds read as UFOs.

**Shorts-specific**
- **A title or end card wastes the most valuable seconds.** The hook is frame one.
- **Captions over the subject:** plan the caption band (about y 1170-1370) into every composition.
- **Wide pans look empty at 1080 wide:** use tilts, cranes and push-ins.
- **Small document text is unreadable on a phone:** 40 px minimum, and show only the key phrase.
