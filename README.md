# Skyrim: Special Font Edition

**Unofficial fantasy game parody. Not affiliated with Bethesda Game Studios.**
All artwork, models, native font programs and the parody title design are
original (with openly licensed DejaVu Serif for lettering). No original game
assets, screenshots, or game soundtrack are included.

[Watch the 63-second one-take opening cinematic](https://yaosio.github.io/wolf3d-ttf/dist/index.html?v=19) ·
[Download the actual native TrueType font](dist/skyrim-cinematic.ttf) ·
[Download the offline ZIP](dist/sadie-demo-offline.zip) (unzip and open the HTML)

The sequence: original studio/title cards with a distressed “NOW WITH OPTIMIZATION!” ink stamp, cross-cart ride, snowy peak, a continuous turn towards and through the Helgen gate, dismounting the cart,
flying dragon and ballistic flames, escape through the ruined
alley, and a retro parody end card: **Buy Skyrim please**. No player controls.

[Technical explainer: how the graphics and sound run inside TrueType](HOW-IT-WORKS.md)

## What really runs inside the font

The public cinematic TTF contains title cards, the full 48-second 3D scene, 24 equivalent timed draw-list glyphs, the ending painting, and three static previews. All moving 3D geometry, camera motion, native variable Time-axis
animation, wing flapping, ballistic fire (native velocity, gravity, recycled emitters, lifetime and ground contact), perspective, camera-space polygon clipping against near/far and all four frustum sides, depth-band occlusion, back-face culling, and fades are computed by the native TrueType virtual machine. COLR/CPAL
palette layers rasterize the output quads. The original generated ending
illustration is stored in the TTF as 64 static color-outline layers with
native fade-in, not a PNG or screenshot fetched by the player.

Most tested Chromium/Firefox configurations ignore native font instructions
for ordinary web text. The portable player therefore uses unmodified,
version-pinned FreeType 2.14.3 WASM solely to execute and rasterize the native
TTF program. Its tiny host supplies the scene glyph and normalized Time axis,
then copies returned pixels. It contains no game geometry, shader, renderer
math, or pre-rendered frames. The [pure CSS viewer](dist/native.html) needs
only a browser that enables hints. The standalone offline HTML bundles the
actual font and standard interpreter, with no network dependencies for playback.

## Reproduce and inspect

```sh
python -m pip install fonttools freetype-py pillow
python make_demo.py
python make_cinematic.py
python verify_cinematic.py
python verify_visibility.py
python verify_houses.py
npm install
python make_offline.py
```

`make_demo.py` builds the development research font, including the earlier
experiments (text/torus/city/plasma/stars/tunnel/cube), and the separate
`make_cinematic.py` extracts only the cinematic characters and required
color layers. The previous research demo is preserved in Git history.
`cinematic_models.py` contains object-space 3D meshes, never projected frames. `continuous_models.py` connects all the action in one coordinate system with a continuous shape-preserving native-interpolated camera track. The camera stays inside the cart until the dismount. The village houses are closed convex bodies, with separately ordered house-local roof, siding, windows, and trim materials rather than global checker-shaded wall layers. The road extends through the gate.

`native_clip.py` implements a native camera-space polygon clipper: a quad is clipped against all six view/depth planes, then projected. Eleven far-to-near depth bands are computed by the font, reducing incorrect painter's-order overlaps. This is depth-slab rendering, not a full per-pixel Z-buffer; faces within the same slab can still overlap approximately. `visibility.py` creates a conservative object-space visibility index: the 24 draw-list characters omit only layers bounded outside the camera frustum/depth interval. All use the **same uninterrupted global Time axis**; choosing the next draw-list character does not change the scene, camera or pixel calculations. The full unfiltered glyph U+E10F is available as an independent reference. Native bounding-sphere rejection and a fast-path for unclipped faces reduce the interpreter work. A shared camera setup function uses a pose cache in the native prep program, with a safe native-interpolation fallback if the Time axis changes. `verify_visibility.py` checks draw-list output against the full native scene.
`verify_cinematic.py` independently checks pixel-identical native FreeType
renders of the development font and public subset at many Time-axis values.

Title lettering derives from DejaVu Serif; the stamp lettering from DejaVu Sans Bold. See assets/DEJAVU-LICENSE.txt. The distressed stamp border and ink gaps are deterministic native vector outlines.
Ending art is an original generated parody illustration, vectorized into font
outlines from assets/ending-art-indexed.png.

The earlier one-take edition (before native view clipping and depth bands) averaged 29.43 ms at 160 px, 30.61 ms at 256 px, and 40.85 ms at 480 px in stock FreeType WASM on the cloud test CPU. The new renderer performs considerably more work for correct perspective and occlusion, and uses a conservative visibility index, native bounding-sphere culling and a clipping fast path to keep rendering tractable. The new optimized native renderer matched all 216 tested frames (72 per resolution at 160, 256 and 480 px) pixel-for-pixel against the unoptimized depth-band implementation. Mean native CPU time in that comparison fell from 91.34 ms to 55.57 ms. The seven-band v14 edition averaged 43.28 ms at 160 px, 51.20 ms at 256 px and 79.63 ms at 480 px, on the cloud test CPU, excluding bitmap transport. The eleven-band v16 town has eight separately ordered houses; `verify_houses.py` checked all 12 edges of each six-face body and their outward winding. The new shared camera implementation matched 216 render comparisons pixel-for-pixel and reduced the v16 font from 1,548,492 to 1,295,536 bytes. The final v16 continuous scene averages 52.81 ms at 160 px, 61.03 ms at 256 px, and 97.14 ms at 480 px in the same stock WASM benchmark; actual mobile speed varies. Each projectile follows native velocity and gravitational acceleration, grows with age, and shrinks to an ember on contacting the ground. This is analytical particle motion, not a general rigid-body collision engine.

Previous multi-scene edition performance: 840 stock FreeType WASM scene loads across 160, 256 and 480 px (40 phase values for each of seven scenes at each resolution) had zero rejected glyphs. At 256 px on the cloud runtime the moving scenes took about 9–24 ms per glyph, while the 64-layer still end card was about 47 ms. The player displays each of the sixteen native fade steps once, then retains the actual rendered end-card bitmap, avoiding unnecessary repeated rasterization. This is clock scheduling and display caching only; the font computes all fades. See experiments/benchmark_cinematic_wasm.mjs.

## Native audio proof of concept

[Play the font-synthesized test tone](https://yaosio.github.io/wolf3d-ttf/dist/audio-probe.html).
The separate 3,984-byte audio-probe.ttf generates 256 signed PCM samples per
glyph invocation using native hinting instructions. Its Time axis selects a
sample block, and native FreeType and WASM FreeType reproduced the reference
waveform exactly. The host only reads the coordinates and sends them to Web
Audio. The test is an original generic tone, not music from the game.

References: [Microsoft TrueType instruction set](https://learn.microsoft.com/en-us/typography/opentype/spec/tt_instructions),
[FreeType](https://freetype.org/), pinned [FreeType WASM 2.14.3](https://www.npmjs.com/package/@zkl2333/freetype-wasm/v/2.14.3).

### v17: fixed passenger, clear dismount and native soundtrack

The passenger now has a single closed, outward-facing head shell with separately
colored hair and skin patches. This avoids intersecting hair boxes that could
paint on top of the face. The town crowd has been moved out of the dismount
route. `python verify_passenger.py` checks every edge of the head and the
continuous native camera's conservative clearance from all five town figures
(at least 48 world units). The full/optimized renderer still matches all 216
sampled frames at three resolutions.

The original 63-second score and sound effects are compiled into
[`soundtrack.ttf`](dist/soundtrack.ttf), a separate native TrueType audio bank.
The authoring code supplies original notes, oscillator shapes, and effect
envelopes; the font itself computes every PCM sample using fixed-point
oscillator phase, gain ramps and mixing. No recorded audio, JavaScript sound
synthesis or external music is used. The separate bank keeps its audio clock
from invalidating the graphics interpreter's camera state. Tap **Play with
sound** to unlock browser audio and restart on the shared audio playback clock.
The host reads outline coordinates, transports mono PCM (22,050 Hz), and
requests the corresponding native visual glyph. The first full stock FreeType
WASM test synthesized 1,389,150 samples in 3.32 seconds on the cloud CPU,
without leaving the amplitude range or clipping. Device speed varies.
The offline HTML/ZIP embeds both exact fonts and stock FreeType.

### v18: softer native effects, unchanged score

Replaced the soundtrack's harsh pitched impacts and repeating noise wavetable
with two native modular pseudorandom generators, a native three-stage
low-pass filter, and softer irregular hoofbeat/footstep envelopes. Dragon noise
has a low rumbling body and a filtered air component; fire is filtered rushing
air. The native generator warms each block's filter from earlier PRNG state,
so arbitrary audio-block seeking remains deterministic. The original music
was independently rendered in isolation before and after the revision:
all 1,389,150 PCM samples matched exactly. The effects-only RMS fell from
587.5 to 224.8 during the dragon sequence; the fire's energy above 2.5 kHz
fell from 77.5% to 28.2%. These are signal measurements, not a claim that
every listener will prefer the result. The final mixed buffer remains
clipping-free and passes random-seek equality tests.

### v19: horse-drawn wagon, authentic dismount, and battle scoring

Two original polygonal draft horses, leather harnesses, a drawbar, wheels with
spokes, and a matching near-side rail are modeled in the same world as the
wagon and town. Native hint instructions now rotate around the X axis for the
horse leg hinges and wagon wheels; the wagon's actual travel distance drives
their gait and rotation, so the legs stop with the wagon. Rail sections are
built around a physical doorway, not removed on a timer. The camera exits
through that opening at deck height, drops to the ground on the outside, and
walks past the wheels and horses before returning to the street. 
`verify_cart.py` conservatively checks the native interpolation intervals:
doorway-only crossing, 36 world units from the wagon after dismount, 15 from
wheels, 38.5 from horses. Crowd clearance remains at least 62 world units.

The native sound bank now contains an original, more rhythmic heroic modal
theme, a string/pluck ostinato, accented bass and low percussion. The travel
section uses compound meter with a 0.45-second eighth note; the dragon appears
at 30.6 seconds and the tempo rises to 0.28 seconds per eighth, with forceful
chord stabs and percussion. The score settles back into a calmer reprise on
the ending card. No game melody, game soundtrack or recorded audio is used;
all six musical voices and two filtered environmental voices are synthesized
inside the TrueType program. The revised sound bank renders every one of
1,389,150 samples at 22,050 Hz and passes random seeks with no clipping.
