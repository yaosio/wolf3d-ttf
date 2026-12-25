"""Valid font, ordinary CVT reads/writes well within the declared CVT table."""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program
from array import array
from PIL import ImageFont
from pathlib import Path
import time

def prog(asm):
 p=Program();p.fromAssembly(asm);return p
def rect(asm=None):
 p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((800,0));p.lineTo((800,800));p.lineTo((0,800));p.closePath()
 g=p.glyph()
 if asm:g.program=prog(asm)
 return g
# 15000 * (100*64) / 64 = 1,500,000. No out-of-bounds index.
addr=['PUSHW[ ]','15000','6400','MUL[ ]']
read=['SVTCA[0]','PUSHB[ ]','3']+addr+['RCVT[ ]','SCFS[ ]','PUSHB[ ]','2']+addr+['RCVT[ ]','SCFS[ ]']
write=addr+['PUSHW[ ]','2048','WCVTP[ ]']
fb=FontBuilder(1000,isTTF=True)
fb.setupGlyphOrder(['.notdef','probeA','probeB','control'])
fb.setupCharacterMap({65:'probeA',66:'probeB',67:'control'})
fb.setupGlyf({'.notdef':rect(),'probeA':rect(write+read),'probeB':rect(read),'control':rect()})
fb.setupHorizontalMetrics({x:(1000,0)for x in fb.font.getGlyphOrder()})
fb.setupHorizontalHeader(ascent=1000,descent=0)
fb.setupNameTable({'familyName':'Sadie CVT Probe','styleName':'Regular','uniqueFontIdentifier':'SadieCVTProbe','fullName':'Sadie CVT Probe','psName':'SadieCVTProbe'})
fb.setupOS2(sTypoAscender=1000,sTypoDescender=0,usWinAscent=1000,usWinDescent=0)
fb.setupPost();fb.setupMaxp()
fb.font['maxp'].maxStackElements=16;fb.font['maxp'].maxStorage=0;fb.font['maxp'].maxSizeOfInstructions=64
cvt=newTable('cvt ');cvt.values=array('h',[0])*1500001;cvt.values[-1]=200;fb.font['cvt ']=cvt
fb.save('cvt-probe.ttf')
t=time.perf_counter();f=ImageFont.truetype('cvt-probe.ttf',64);print('font bytes',Path('cvt-probe.ttf').stat().st_size,'CVT entries',len(cvt.values),'loading seconds',time.perf_counter()-t)
def width(ch):
 m=f.getmask(ch,mode='L');return m.size,m.getbbox()
for ch in 'BACBA':print(ch,width(ch))
