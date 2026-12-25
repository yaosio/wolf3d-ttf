"""Check conservative draw-list glyphs against the complete native scene.
All phases use the very same authored camera coordinates and font program.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
import freetype,time
root=Path(__file__).parent
f=freetype.Face(str(root/'dist'/'sadie-demo.ttf'))
flags=freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_AUTOHINT|freetype.FT_LOAD_PEDANTIC
n=0;times=[0,0]
for size in (160,256,480):
 f.set_pixel_sizes(size,size)
 for k in range(24):
  for off in (0,.37,.9998):
   phase=(k+off)/24
   f.set_var_design_coords([phase]);images=[]
   for i,ch in enumerate((0xe10f,0xe120+k)):
    t=time.monotonic();f.load_char(chr(ch),flags);b=f.glyph.bitmap;times[i]+=time.monotonic()-t
    assert b.pixel_mode==7 and b.width and b.rows,(size,k,off,ch,b.pixel_mode)
    images.append((b.width,b.rows,b.pitch,f.glyph.bitmap_left,f.glyph.bitmap_top,bytes(b.buffer)))
   assert images[0]==images[1],(size,k,off,'culled layer mismatch')
   n+=1
 print(size,'passed all 72 global phase comparisons',flush=True)
print(n,'pixel-identical frames; unsplit vs optimized CPU average ms',*[round(1000*x/n,3) for x in times])
