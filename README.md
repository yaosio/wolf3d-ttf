# Skyrim: Special Font Edition

**Unofficial fantasy game parody. Not affiliated with Bethesda Game Studios.**
All artwork, models, native font programs and the parody title design are
original (with openly licensed DejaVu Serif for lettering). No original game
assets, screenshots, or game soundtrack are included.

[Watch the 63-second one-take opening cinematic](https://yaosio.github.io/wolf3d-ttf/dist/index.html?v=13) ·
[Download the actual native TrueType font](dist/skyrim-cinematic.ttf) ·
[Download the offline ZIP](dist/sadie-demo-offline.zip) (unzip and open the HTML)

The sequence: original studio/title cards, cross-cart ride, snowy peak, a continuous turn towards and through the Helgen gate, dismounting the cart,
flying dragon and ballistic flames, escape through the ruined
alley, and a retro parody end card: **Buy Skyrim please**. No player controls.

## What really runs inside the font

The public cinematic TTF contains only the four scene glyphs and three
static previews. All moving 3D geometry, camera motion, native variable Time-axis
animation, wing flapping, ballistic fire (native velocity, gravity, and lifetime), perspective, back-face culling,
and fades are computed by the native TrueType virtual machine. COLR/CPAL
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
npm install
python make_offline.py
```

`make_demo.py` builds the development research font, including the earlier
experiments (text/torus/city/plasma/stars/tunnel/cube), and the separate
`make_cinematic.py` extracts only the cinematic characters and required
color layers. The previous research demo is preserved in Git history.
`cinematic_models.py` contains object-space 3D meshes, never projected frames. `continuous_models.py` connects all the action in one coordinate system with a continuous native-interpolated camera track; no scene-code switch occurs during the 48-second 3D shot.
`verify_cinematic.py` independently checks pixel-identical native FreeType
renders of the development font and public subset at many Time-axis values.

Title lettering derives from DejaVu Serif; see assets/DEJAVU-LICENSE.txt.
Ending art is an original generated parody illustration, vectorized into font
outlines from assets/ending-art-indexed.png.

Current one-take edition: 480 stock FreeType WASM loads at three resolutions had zero errors. The continuous shot averaged 29.43 ms at 160 px, 30.61 ms at 256 px, and 40.85 ms at 480 px on the cloud test CPU (excluding browser display). Each projectile follows native velocity and gravitational acceleration, grows with age, and has a finite lifetime and ground clamp. This is analytical particle motion, not a rigid-body collision engine.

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
