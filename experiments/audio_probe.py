"""Native TrueType PCM proof: glyph outlines encode synthesized sine samples.
No sampled recording or music; this is a generic test tone.
"""
from pathlib import Path
from math import sin,tau
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program
ROOT=Path(__file__).parent.parent
def push(*v):return ['PUSHW[ ]',*map(str,v)]
def op(s):return [s+'[ ]']
def rd(i):return push(i)+op('RS')
def wr(i):return push(i)+op('SWAP')+op('WS')
def set_(i,e):return e+wr(i)
def program(a):
 p=Program();p.fromAssembly(a);return p
# Prep stores a 100-sample sine lookup table; this is oscillator data, not a
# pre-recorded audio stream. The glyph computes each sample's oscillator phase.
prep=[]
for i in range(100):prep+=set_(10+i,push(round(4096*sin(tau*i/100))))
f=push(0)+op('FDEF')+wr(1)
# block*256 + sampleIndex
f+=set_(2,rd(0)+push(16384)+op('MUL')+rd(1)+op('ADD'))
# modulo 100, correcting rounded fixed-point division near boundary
f+=set_(3,rd(2)+rd(2)+push(100)+op('DIV')+op('FLOOR')+push(100)+op('MUL')+op('SUB'))
f+=rd(3)+push(0)+op('LT')+op('IF')+set_(3,rd(3)+push(100)+op('ADD'))+op('EIF')
f+=rd(1)+rd(3)+push(10)+op('ADD')+op('RS')+op('SCFS')+op('ENDF')
p=TTGlyphPen(None)
for i in range(64):
 x=(i%16)*50;y=(i//16)*50
 p.moveTo((x,y));p.lineTo((x+1,y));p.lineTo((x+1,y+1));p.lineTo((x,y+1));p.closePath()
g=p.glyph()
a=['SVTCA[0]']+op('GETVARIATION')+wr(0)
for i in range(256):a+=push(i,0)+op('CALL')
g.program=program(a)
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(['.notdef','pcm']);fb.setupCharacterMap({0xE200:'pcm'})
fb.setupGlyf({'.notdef':TTGlyphPen(None).glyph(),'pcm':g})
fb.setupHorizontalMetrics({'.notdef':(1024,0),'pcm':(1024,0)})
fb.setupHorizontalHeader(ascent=1024,descent=-1024)
fb.setupNameTable({'familyName':'Sadie Native PCM Probe','styleName':'Regular'})
fb.setupOS2();fb.setupPost();fb.setupFvar(axes=[('TIME',0,0,1,'Sample block')],instances=[]);fb.setupGvar({})
for tag,asm in [('fpgm',f),('prep',prep)]:
 t=newTable(tag);t.program=program(asm);fb.font[tag]=t
fb.font['maxp'].maxStackElements=20;fb.font['maxp'].maxStorage=110;fb.font['maxp'].maxFunctionDefs=1;fb.font['maxp'].maxSizeOfInstructions=4096
fb.font.recalcTimestamp=False;fb.font['head'].created=fb.font['head'].modified=3880992000
out=ROOT/'dist'/'audio-probe.ttf';fb.save(out);print(out,out.stat().st_size)
