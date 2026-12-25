"""Check the public cinematic font independently against development glyphs."""
from pathlib import Path
import freetype
from fontTools.ttLib import TTFont
root=Path(__file__).parent
a=freetype.Face(str(root/'dist'/'sadie-demo.ttf'))
b=freetype.Face(str(root/'dist'/'skyrim-cinematic.ttf'))
scenes=(0xe108,0xe109,0xe10f,0xe10e)
assert set(TTFont(root/'dist'/'skyrim-cinematic.ttf').getBestCmap()) == set(scenes)|{ord('@'),ord('#'),ord('$')}|set(range(0xe120,0xe138))
flags=freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_AUTOHINT|freetype.FT_LOAD_PEDANTIC
for f in(a,b):f.set_pixel_sizes(256,256)
for ch in scenes:
  frames=[]
  for i in range(32):
    phase=i/32;results=[]
    for f in(a,b):
      f.set_var_design_coords([phase]);f.load_char(chr(ch),flags);q=f.glyph.bitmap
      assert q.pixel_mode==7
      results.append((q.width,q.rows,f.glyph.bitmap_left,f.glyph.bitmap_top,bytes(q.buffer)))
    assert results[0]==results[1],(ch,phase)
    frames.append(results[1])
  assert len(set(frames))>=(4 if ch==0xe10e else 8)
  print(hex(ch),len(set(frames)),'distinct native frames; full/subset exact matches')
for k in range(24):
  phase=(k+.417)/24;results=[]
  for f in (a,b):
    f.set_var_design_coords([phase]);f.load_char(chr(0xe120+k),flags);q=f.glyph.bitmap
    assert q.pixel_mode==7 and q.width and q.rows,(k,q.pixel_mode)
    results.append((q.width,q.rows,f.glyph.bitmap_left,f.glyph.bitmap_top,bytes(q.buffer)))
  assert results[0]==results[1],k
print('The public subset matches the continuous reference plus all 24 timed draw lists.')
