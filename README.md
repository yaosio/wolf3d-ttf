# Skyrim: Special Font Edition — an unofficial TTF demoscene

An experimental graphics engine executing **native TrueType hinting bytecode**.
Long-term goal: run Wolfenstein 3D game logic and rendering in that bytecode
with only a minimal browser transport. No Wolfenstein game code or assets are
bundled yet.

Unofficial fantasy game parody; not affiliated with Bethesda Game Studios. Original art and native font code. No original game assets, recordings or music. Title lettering derived from the openly licensed DejaVu Serif; see assets/DEJAVU-LICENSE.txt.

## First milestone: host-free demoscene font

[Download the actual .ttf](dist/sadie-demo.ttf). Install it and enter **A–Z**
in any viewer that honors native TrueType hints: it renders different frames
of the 3D word TEXT. **a–z** render a rotating point-cloud torus. **1–9** show the city flythrough (all 32 frames in U+E000…U+E01F). **\*** (starfield), **/** (tunnel) **!** (plasma) and **%** (textured cube) show the native effects at the default TIME axis. **0** is the
unhinted control. Set a large font size (e.g. 120–200 px). Font viewers that
disable hinting will show only the placeholder grid, not the 3D demo.

[See the native-rendered preview](dist/preview.png). The font has no pre-rendered
frames or projected glyph shapes. It stores shared placeholder outlines (TrueType composite glyphs), shared 3D mesh functions, and native instructions which execute rotation, camera translation, clipping, perspective divide, depth dependent point size, and screen-space outline placement. Native COLR/CPAL layers provide object-space material colors. The 84 unique frames plus color layers fit in about 356 KB with additional native effects and variable axes; native geometry functions are shared, never duplicated as pre-rendered frames. Character selection merely supplies rotation parameters. The variable-font TIME axis additionally allows smooth playback of the single glyphs U+E100 (text), U+E101 (torus), U+E102 (city), U+E103 (plasma), U+E104 (stars), U+E105 (tunnel), U+E106 (textured cube), U+E107 (fantasy cart ride parody), U+E108 (studio parody card), U+E109 (title card); native GETVARIATION, trigonometric lookup tables and camera arithmetic calculate geometry. No projected frames are stored. The 24×24 plasma computes wave sums, palette thresholds, and cell geometry within the TrueType VM. The starfield and tunnel perform native camera transforms and perspective. The world city contains 36 letter towers on a street grid and a camera that turns through an intersection. The textured cube projects 384 colored surface texels as solid quads and rejects back-facing polygons inside the font bytecode. The plasma caches 95 separable wave terms per color-layer program rather than evaluating 1,728 sine terms.

The [pure font viewer](https://yaosio.github.io/wolf3d-ttf/dist/native.html) uses text and CSS only. Chromium on the tested cloud browser and Android phone ignored TrueType hints; five native hint test fonts confirmed the issue. The [portable autoplay demo](https://yaosio.github.io/wolf3d-ttf/dist/) therefore uses stock FreeType 2.14.3 compiled to WASM, with an explicitly tiny host in dist/host.mjs. The host chooses frame characters on a clock and copies the FreeType bitmap; it contains no geometry, projection, animation effect or game code. FreeType is pinned to the immutable npm release @zkl2333/freetype-wasm@2.14.3. Portions of this software are copyright © The FreeType Project (www.freetype.org). All rights reserved.
There is no custom host necessary for individual glyph frames. A normal font
renderer is required, as with every TTF. A plain font has no clock or keyboard
API, so it cannot advance frame numbers on its own.

[Download the offline bundle](dist/sadie-demo-offline.zip): unzip and open sadie-demo.html. The HTML contains the pinned standard FreeType WASM interpreter and exact TTF, without network fetches for playback. The bare TTF is included separately.

The opening now features an original low-poly fantasy cart ride parody, with native 3D pine trees, snowy mountain, road, cross-cart view of a seated traveler, and font-themed subtitle, and a native sixteen-level fade-in and per-quad shatter transition. `@` opens its default frame. No game assets or music are used.

## Reproduce

```sh
python -m pip install fonttools freetype-py
python make_demo.py
python verify_demo.py
npm install
npm run benchmark
python make_offline.py
```

Verification uses unmodified FreeType, explicitly enabling native hinting and
pedantic error checking. It asserts all unhinted outlines within an effect
are identical, while the hinted outlines vary. FreeType's ClearType
compatibility opt-out, INSTCTRL selector 3, is used for horizontal point moves.
The first tests were on FreeType 2.13.2; stock native and FreeType-WASM verification passed. Browser and OS hinting policies differ; the pure CSS version is designed to visibly expose this.

See experiments/cvt_probe.py for a separate native CVT addressing experiment
with 1,500,001 entries (about 6 MB of runtime CVT memory; glyph writes are not
persistent between renders).

References: [TrueType instruction set](https://learn.microsoft.com/en-us/typography/opentype/spec/tt_instructions),
[FreeType](https://freetype.org/).

## Native audio proof of concept

[Play the native font test tone](https://yaosio.github.io/wolf3d-ttf/dist/audio-probe.html).
The separate 3,984-byte `audio-probe.ttf` generates 256 signed PCM samples
per glyph invocation. Its TIME axis selects a sample block. The native
oscillator uses an ordinary sine-wave table and fixed-point phase arithmetic.
Unmodified native FreeType and pinned FreeType WASM match the reference samples
exactly, including block 10,000. The browser reads the resulting outline
coordinates, normalizes them and feeds Web Audio; it does not synthesize audio.
The proof emits an original generic test tone, not copyrighted music.
