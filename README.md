# Sadie Demoscene / Wolf3D TTF

An experimental graphics engine executing **native TrueType hinting bytecode**.
Long-term goal: run Wolfenstein 3D game logic and rendering in that bytecode
with only a minimal browser transport. No Wolfenstein game code or assets are
bundled yet.

## First milestone: host-free demoscene font

[Download the actual .ttf](dist/sadie-demo.ttf). Install it and enter **A–Z**
in any viewer that honors native TrueType hints: it renders different frames
of the 3D word TEXT. **a–z** render a rotating point-cloud torus. **0** is the
unhinted control. Set a large font size (e.g. 120–200 px). Font viewers that
disable hinting will show only the placeholder grid, not the 3D demo.

[See the native-rendered preview](dist/preview.png). The font has no pre-rendered
frames or projected glyph shapes. It stores identical placeholder glyph
outlines per effect, a 3D point mesh, and native instructions which execute
rotation, perspective divide, depth dependent point size, and screen-space
outline placement. Character selection merely supplies rotation parameters.

The downloadable HTML proof page uses only text and CSS to display the glyphs,
not JavaScript, WebAssembly, canvas rendering, video, or pre-rendered frames.
There is no custom host necessary for individual glyph frames. A normal font
renderer is required, as with every TTF. A plain font has no clock or keyboard
API, so it cannot advance frame numbers on its own.

## Reproduce

```sh
python -m pip install fonttools freetype-py
python make_demo.py
python verify_demo.py
```

Verification uses unmodified FreeType, explicitly enabling native hinting and
pedantic error checking. It asserts all unhinted outlines within an effect
are identical, while the hinted outlines vary. FreeType's ClearType
compatibility opt-out, INSTCTRL selector 3, is used for horizontal point moves.
The first tests were on FreeType 2.13.2; native browser compatibility is still
to be tested. Browser and OS hinting policies may differ.

See experiments/cvt_probe.py for a separate native CVT addressing experiment
with 1,500,001 entries (about 6 MB of runtime CVT memory; glyph writes are not
persistent between renders).

References: [TrueType instruction set](https://learn.microsoft.com/en-us/typography/opentype/spec/tt_instructions),
[FreeType](https://freetype.org/).
