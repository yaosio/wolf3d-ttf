"""Compare every timed draw-list glyph against an earlier full reference font.
Usage: python verify_culling.py /path/to/reference.ttf
"""
import freetype,sys,time
from pathlib import Path
f=[freetype.Face(p) for p in [sys.argv[1],str(Path(__file__).parent/'dist'/'skyrim-cinematic.ttf')]]
flags=freetype.FT_LOAD_COLOR|freetype.FT_LOAD_RENDER|freetype.FT_LOAD_NO_AUTOHINT|freetype.FT_LOAD_PEDANTIC
n=0;times=[0,0]
for size in (160,256,480):
 for face in f:face.set_pixel_sizes(size,size)
 for k in range(24):
  for off in (.009,.41,.99):
   phase=(k+off)/24;frames=[]
   for i,face in enumerate(f):
    t=time.monotonic();face.set_var_design_coords([phase]);face.load_char(chr(0xe120+k),flags);b=face.glyph.bitmap;times[i]+=time.monotonic()-t
    assert b.pixel_mode==7 and b.width and b.rows,(size,k,off,i,b.pixel_mode)
    frames.append((b.width,b.rows,b.pitch,face.glyph.bitmap_left,face.glyph.bitmap_top,bytes(b.buffer)))
   assert frames[0]==frames[1],(size,k,off)
   n+=1
 print(size,'passed',flush=True)
print(n,'identical frames, CPU milliseconds:',*[round(x*1000/n,2) for x in times])
