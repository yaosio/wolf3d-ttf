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
for chars in ('ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz',''.join(chr(0xe000+i) for i in range(32))):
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
for ch in ("\ue100","\ue101","\ue102","\ue103","\ue104","\ue105","\ue106","\ue107"):
    frames=[]
    for i in range(20):
        f.set_var_design_coords([i/20])
        if ch in ("\ue106","\ue107"):
            f.load_char(ch,native|freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER)
            b=f.glyph.bitmap
            frames.append((b.width,b.rows,bytes(b.buffer)))
        else:frames.append(coords(ch,native))
    assert len(set(frames))>=10 if ch in ("\ue106","\ue107") else len(set(frames))==20
    print(hex(ord(ch)),len(set(frames)),"distinct TIME-axis samples")
f.set_var_design_coords([0])
for ch in "Aa1!*/%@"+chr(0xe01f):
    f.load_char(ch,native|freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER)
    assert f.glyph.bitmap.pixel_mode==7, 'Expected native COLR bitmap'
print("Native TrueType verified; sha256",hashlib.sha256(P.read_bytes()).hexdigest())
for ch in ("\ue108","\ue109"):
    light=[]
    for phase in (0,.1,.5,.9,.999):
        f.set_var_design_coords([phase])
        f.load_char(ch,native|freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER)
        b=f.glyph.bitmap
        assert b.pixel_mode==7
        light.append(sum(v for i,v in enumerate(b.buffer) if i%4!=3))
    assert light[0] < light[1] < light[2] and light[4] < light[3] < light[2]
    print(hex(ord(ch)),"native fade in / fade out verified")
