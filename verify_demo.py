"""Native interpreter regression checks. pip install freetype-py."""
import hashlib, time
from pathlib import Path
import freetype
from fontTools.ttLib import TTFont
P=Path(__file__).parent/'dist'/'sadie-demo.ttf'
font=TTFont(P)
f=freetype.Face(str(P))
f.set_pixel_sizes(160,160)
native=freetype.FT_LOAD_DEFAULT|freetype.FT_LOAD_NO_AUTOHINT|freetype.FT_LOAD_PEDANTIC
raw=native|freetype.FT_LOAD_NO_HINTING

def coords(ch,flags):
    f.load_char(ch,flags)
    return tuple(f.glyph.outline.points)
for chars in ('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'):
    placeholders={coords(ch,raw) for ch in chars}
    assert len(placeholders)==1, "unhinted frames must contain identical geometry"
    t=time.perf_counter()
    renders={coords(ch,native) for ch in chars}
    print(len(chars),"glyphs,",len(renders),"distinct native frames,",
          round((time.perf_counter()-t)*1000,2),"ms")
    assert len(renders)>20
    assert renders.isdisjoint(placeholders)
    for ch in chars:
        f.load_char(ch,native)
        assert f.glyph.outline.n_points>0
        assert f.glyph.advance.x>0
    first=chars[0]
    assert coords(first,native)==coords(first,native)
print("Native TrueType verified; sha256",hashlib.sha256(P.read_bytes()).hexdigest())
