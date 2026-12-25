# How a TrueType font became a graphics card and sound card

**Skyrim: Special Font Edition** is an unofficial, original low-poly parody, built as a demoscene experiment. It is a 63-second cinematic composed of two title cards, a 48-second continuous 3D take, and a final illustrated card. The surprising part isn't the parody: the 3D renderer and the audio synthesizer are actual executable TrueType hinting programs.

[Watch the demo](https://yaosio.github.io/wolf3d-ttf/dist/index.html?v=19&cinematic=1) • [Source code](https://github.com/yaosio/wolf3d-ttf) • [Graphics font](dist/skyrim-cinematic.ttf) • [Audio font](dist/soundtrack.ttf) • [Self-contained offline ZIP](dist/sadie-demo-offline.zip)

## The short version

An ordinary TrueType font contains outlines and a small virtual machine for adjusting those outlines to the pixel grid. Its instruction set is much more capable than simply moving a serif a fraction of a pixel.

We give that virtual machine a clock, a set of 3D objects, and an audio score. It computes 3D camera transforms, clipping, perspective, depth-dependent color contours, horse and wheel animation, and fire trajectories. A second TrueType font calculates the actual audio samples from oscillators, note events, envelopes and noise filters.

The browser is the clock, display and speaker. It is **not** the 3D engine or music synthesizer.

```text
                      host clock / audio clock
                                |
                   normalized TIME variation axis
                          /              \
                 graphics.ttf           soundtrack.ttf
                 native TT VM           native TT VM
                 model transforms       oscillators + filters
                 poly clipping          amplitude envelopes
                 projection             fixed-point mixing
                 glyph contours         Y-coordinate samples
                          |              |
               stock FreeType bitmap     raw PCM
                          |              |
                       canvas          Web Audio
```

## Why this is possible

TrueType fonts have a stack-based, fixed-point instruction set. Normal typography uses it for hinting: keeping thin strokes legible at small sizes. But the instructions also include:

| Instruction | Ordinary meaning | Our unconventional use |
|---|---|---|
| `PUSHW` | Push integer operands | Coordinates, constants, note parameters |
| `RS` / `WS` | Read/write storage | Variables, transformed geometry, oscillator state |
| `ADD`, `SUB`, `MUL`, `DIV` | Fixed-point arithmetic | Projection, interpolation, physics, audio mixing |
| `IF`, `ELSE`, `EIF` | Conditional execution | Clipping, bounds tests, phase transitions |
| `FDEF`, `CALL`, `LOOPCALL` | Define/call procedures | Reusable mesh, transform, and mixer routines |
| `SCFS` | Set a point's coordinate | Output projected vertices or PCM samples |
| `GETVARIATION` | Read variable-font axes | Receive the clock or sample-block number |

The font is not an operating system or a self-running executable. It only executes when a font renderer asks it to produce a glyph. It cannot get a wall clock, read a keyboard, speak to the audio device or create itself a window. A host must provide those services.

## 1. Graphics: a font is the renderer

### Authoring versus execution

The Python authoring files describe meshes as actual 3D vertices: houses, mountain, forest, cart, passenger, horses, wagon wheels, dragon, fire emitters and ruins. Those are compiled into TrueType procedures in the font's `fpgm` table. The objects are not stored as a sequence of screenshots. The camera route is authored in world space as control samples; the font interpolates those samples at playback time.

When a character representing the current scene is requested:

1. The font reads its **TIME** variation-axis value.
2. It interpolates the camera position and orientation and applies object transformations.
3. It rotates the wheel spokes and horse leg hinges based on distance travelled, and moves the dragon and fire emitters with native arithmetic.
4. It rejects geometry outside the view and clips remaining polygons against the near/far planes and four sides of the frustum.
5. It projects the resulting vertices into the glyph's outline coordinates, using `SCFS`.
6. FreeType fills those outlines and returns the resulting glyph bitmap.

The basic perspective operation is `screen_x = center_x + focal * camera_x / camera_z`, with a corresponding Y coordinate. All of that arithmetic is in TrueType bytecode, not in JavaScript.

### How a font can display color

An OpenType color font can use **COLR** layers and a **CPAL** palette. We use separate material-colored layers for the polygons, ordered far to near. This lets a glyph act like a little display made from vector contours rather than monochrome characters.

The renderer subdivides the view into eleven depth slabs and clips each polygon into the relevant slab. In each slab, colored polygons are drawn in an authored object/material order. This is much better than simply painting all objects in source order, but it is **not a true per-pixel Z-buffer**. Polygons within the same slab can occasionally have imperfect occlusion.

### Animation and performance

The one-take scene has a single global time axis. No camera cut is used to conceal a change of geometry. The principal optimizations are:

- Shared native functions for camera and projection, rather than duplicating bytecode for every polygon.
- Conservative sphere/frustum checks before expensive clipping.
- A fast path when a face is already fully inside a depth slab and viewport.
- 24 time-indexed character codes with conservatively filtered draw lists. Each holds only layers that could be visible during that time interval. The complete unfiltered scene character remains available as a reference; the draw-list characters use the same world model and clock, not prerendered frames.

The full-versus-filtered rendering was tested at 72 global phases and three resolutions (160, 256 and 480 px): **all 216 sampled outputs matched pixel for pixel**. The visual tests also check the closed passenger and house geometry and the actual camera's clearance from the wagon and people.

The opening text/title and ending painting are intentionally authored vector/color artwork. The ending card started as an original generated still illustration and was converted into actual layered font outlines. It is a *still card*, not evidence that 3D geometry was prerendered.

## 2. Sound: a different font is the synthesizer

A TrueType font has no audio API. However, there is nothing that prevents it from doing arithmetic whose result happens to be audio.

The second font, `soundtrack.ttf`, uses a special glyph U+E200 with 512 points. Each point's vertical coordinate is a signed PCM audio sample in the approximate range -4096 to +4096. With the font at 128 ppem, the browser asks for a sample block using TIME, then reads the Y coordinates straight out of the resulting FreeType outline. The host divides by 4096 to get normalized PCM and sends it to Web Audio.

There are no prerecorded musical samples, game music, MIDI playback or JavaScript oscillators. The native font's program generates:

- An original modal fantasy score: bass, two strings, horn melody, plucked ostinato and low percussion.
- Hoof/footstep impacts, cart rumble, dragon rumble, and fire's rushing/crackling air.
- Fixed-point phase accumulation and oscillator-wave table lookups for the six music voices.
- Modulo-based pseudorandom noise and native low-pass filters for the environmental effects.
- Gain interpolation and final mixing, with amplitude bounds.

The music authoring code defines note and envelope parameters. That is comparable to a score, **not a precomputed recording**. Wave tables describe the shape of an oscillator cycle, not the final 63-second audio waveform. Every sample is calculated by the TrueType interpreter.

The audio bank is separate because updating its sample clock at 512-sample intervals needlessly rerunning the graphics font's preparation program would be expensive. The two fonts cooperate through the host's timeline. At 22,050 samples per second for 63 seconds, the audio font generates **1,389,150 samples** in 2,714 glyph blocks. The last block is truncated to the exact duration.

At 30.6 seconds, as the dragon arrives, the original score switches from a comparatively calm travel rhythm to faster accented compound-meter battle music. The newer sound effects use filtered noise instead of harsh repeating tones.

## 3. What the host actually does

The portable viewer's JavaScript is intentionally small. It:

- Loads the two TTF files and stock, unmodified FreeType 2.14.3 compiled as WebAssembly.
- Chooses a scene character and provides normalized time on the variable-font axis.
- Requests a native glyph, copies its bitmap to an HTML canvas, and schedules the next draw.
- On a user gesture, requests all audio blocks, copies the resulting outline coordinates into a mono Web Audio buffer, and plays them.
- Synchronizes the visual clock to the audio playback clock.

The fact that FreeType is packaged as WebAssembly deserves explicit clarification: **there is no custom WebAssembly 3D or audio engine**. The WASM is the generic font interpreter. The programs it executes are stored inside the `.ttf` files. A standalone native FreeType installation can execute them too. Browsers that run the native TrueType hinting instructions can use the [pure CSS graphics viewer](dist/native.html), but some browsers use automatic hinting or cache glyphs in ways that prevent this animation from running correctly. There is no font-only audio playback because fonts cannot make audio-system calls.

The downloaded offline ZIP contains a self-contained HTML player, the stock interpreter, and both fonts. It needs neither a server nor network access for playback. The ZIP also contains this explanation and the bundled font-renderer/typeface credits.

## 4. Verify it yourself

The project is open to inspection. Open the real files in a font dump utility such as FontTools' TTX (they are ordinary TrueType/OpenType containers with executable hinting programs).

```sh
# From the repository root:
python -m pip install fonttools pillow freetype-py
npm install

# Inspect executable font program tables directly:
ttx -t fpgm -t prep -t fvar -o graphics-program.xml dist/skyrim-cinematic.ttf
ttx -t fpgm -t prep -t fvar -o audio-program.xml dist/soundtrack.ttf

# Rebuild from authoring source:
python make_demo.py
python make_cinematic.py
python make_soundtrack.py

# Validate real raster output, not just source inspection:
python verify_cinematic.py
python verify_visibility.py
python verify_houses.py
python verify_passenger.py
python verify_cart.py
node experiments/verify_soundtrack.mjs dist/soundtrack.ttf

# Rebuild the pure browser and portable offline editions:
python make_page.py
python make_offline.py
```

The audio verifier reads every point of every block directly from stock FreeType WASM. It checks for clipping, silence, and identical results when individual blocks are sought out of order. On the cloud test machine the latest complete 63-second native waveform took about 6.7 seconds to synthesize. Phone performance will vary.

The v19 graphics and audio fonts used for the cinematic have these SHA-256 hashes:

```text
skyrim-cinematic.ttf  7edac61478b5a10f977a7e5b7e96875d283c16e8b54e24f7f0cffa77247d938b
soundtrack.ttf        1d7567833596e08f93bebcd55f67b78d53325ea7db6c7b9888642cdf03ddd5fe
```

If the source or assets are revised, the hashes will change. This records the version used for the original video export.

### Source map

| File | What it does |
|---|---|
| [`make_demo.py`](make_demo.py) | Assembler/compiler, native programs, palette, title and ending outlines |
| [`native_clip.py`](native_clip.py) | Native camera-space transforms, clipping, projection, visibility |
| [`continuous_models.py`](continuous_models.py) | Camera route, world and object grouping |
| [`cinematic_models.py`](cinematic_models.py) | Town, terrain, dragon and ruins |
| [`cart_horses.py`](cart_horses.py) | Model geometry for horses, harness and wheels |
| [`visibility.py`](visibility.py) | Conservative time-interval draw-list compilation |
| [`make_cinematic.py`](make_cinematic.py) | Extracts the public cinematic font |
| [`make_soundtrack.py`](make_soundtrack.py) | Original score/compiler and native audio synth |
| [`dist/host.mjs`](dist/host.mjs) | Generic playback, bitmap and PCM transport |
| [`experiments/render_cinematic_segment.mjs`](experiments/render_cinematic_segment.mjs) | Reproducible video export from the actual native glyphs |
| [`experiments/verify_soundtrack.mjs`](experiments/verify_soundtrack.mjs) | Whole-waveform validation and deterministic seek test |

### Export the same cinematic to video

The video is not used by the live demo. It is generated separately by asking
stock FreeType to rasterize the actual font at 30 frame timestamps per second.
The same audio verifier can write the native samples as raw PCM. FFmpeg merely
scales the 540-pixel-square bitmap to 1080 pixels with a black 16:9 matte, encodes
the frames, scales the sample values, and muxes the soundtrack. Reproduce the
63-second YouTube-ready export (requires FFmpeg):

```sh
node experiments/verify_soundtrack.mjs dist/soundtrack.ttf audio.pcm
node experiments/render_cinematic_segment.mjs dist/skyrim-cinematic.ttf 0 1890 silent.mp4 540 30
ffmpeg -i silent.mp4 -f s16le -ar 22050 -ac 1 -i audio.pcm \
  -map 0:v:0 -map 1:a:0 -c:v copy -af volume=8,aresample=48000 \
  -c:a aac -b:a 192k -movflags +faststart cinematic.mp4
```

The delivered export used six independently rendered frame ranges for speed,
then concatenated them in order without re-encoding the image track.
It is 1920×1080, 30 fps, 1,890 frames, exactly 63 seconds, H.264 with AAC audio.

## 5. What this is, and what it is not

This is an exercise in an unconventional execution environment. It is not a port of Skyrim, a playable game, a voice-cloning system or a claim that a font can autonomously run applications. No Bethesda game assets, recordings or game soundtrack are included. The score is original, and the game-related presentation is clearly unofficial parody.

There is prior work on TrueType as a computing environment, including the [TTF-DOOM raycaster](https://github.com/4RH1T3CT0R7/ttf-doom). This experiment explores a different combination: colored 3D polygon rendering, a continuous animated cinematic, simulated particles, and a native font-based PCM synthesizer in the same project. We do not claim an independently established world first.

The point is simply: **the actual graphics and audio computation is in the fonts.** The rest of the application is input, output, clock and standard font rendering.
