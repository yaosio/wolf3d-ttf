"""Generate a real TrueType bytecode graphics demo, no runtime host required.

The source mesh is static. Every visible position is rotated, projected, and
written to the glyph outline by the native TrueType interpreter on glyph load.
"""
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program
from math import sin, cos, tau, pi
from pathlib import Path

OUT = Path(__file__).parent / "dist"
OUT.mkdir(exist_ok=True)
def make_program(asm):
    p=Program(); p.fromAssembly(asm); return p
def push(*v):
    return ['PUSHW[ ]', *map(str, v)]
def op(name): return [name+'[ ]']
def rd(i): return push(i)+op('RS')
def wr(i): return push(i)+op('SWAP')+op('WS')
def set_(i, expr): return expr+wr(i)
def add(a,b): return a+b+op('ADD')
def sub(a,b): return a+b+op('SUB')
def mul(a,b): return a+b+op('MUL')
def div(a,b): return a+b+op('DIV')
def scale(a,b): return mul(a,push(b*64))
# storage 0..3 rotation coefficients (Q6), 4 ppem, 5..8 input, 9..13 temporary,
# 14..16 pixel coordinates and dot radius
def r(i):return rd(i)
x,y,z,p=5,6,7,8
# FDEF 0: (x y z firstPoint --). Rotation + perspective + square point raster.
f=push(0)+op('FDEF')
for i in (p,z,y,x): f+=wr(i)
f+=set_(9,add(mul(r(x),r(0)),mul(r(z),r(1))))
f+=set_(10,sub(mul(r(z),r(0)),mul(r(x),r(1))))
f+=set_(11,sub(mul(r(y),r(2)),mul(r(10),r(3))))
f+=set_(12,add(mul(r(y),r(3)),mul(r(10),r(2))))
f+=set_(13,add(r(12),push(320)))
# ratio x/z then convert to 26.6 pixel coordinate with focal length .82 em.
# Q12 normalized ratio minimizes rounding.
def project(v):
    ratio=div(scale(r(v),64),r(13))
    return add(scale(r(4),32),mul(mul(ratio,r(4)),push(52)))
f+=set_(14,project(9))
f+=set_(15,project(11))
# Size varies with depth. Raw 26.6 half-size approx 1 pixel at 64ppem.
f+=set_(16,mul(div(scale(r(4),260),r(13)),push(1)))
# Write each corner via native SCFS. SVTCA selects both projection/freedom axes.
for axis, center, signs in ((1,14,(-1,1,1,-1)),(0,15,(-1,-1,1,1))):
    f += [f'SVTCA[{axis}]']
    for j,s in enumerate(signs):
        index=add(r(p),push(j))
        coord=(add if s>0 else sub)(r(center),r(16))
        f+=index+coord+op('SCFS')
f+=op('ENDF')

# 3D torus point cloud, 32x8 sample points. The mesh is 3D, not projected.
mesh=[]
for j in range(8):
    v=tau*j/8
    for i in range(32):
        u=tau*i/32
        mesh.append(tuple(round(q) for q in ((88+33*cos(v))*cos(u),33*sin(v),(88+33*cos(v))*sin(u))))
torus=mesh
# Original 5x7 lettering with 3D depth. A single set of object-space points
# feeds all frames; nothing is projected in Python.
letters={
 'T':["#####","..#..","..#..","..#..","..#..","..#..","..#.."],
 'E':["#####","#....","#....","####.","#....","#....","#####"],
 'X':["#...#","#...#",".#.#.","..#..",".#.#.","#...#","#...#"],
}
title=[]
for i,c in enumerate("TEXT"):
    for j,line in enumerate(letters[c]):
        for k,cell in enumerate(line):
            if cell=="#":
                for d in (-24,-12,0,12,24):
                    title.append(((i*6+k-11)*11,(3-j)*16,d))
def glyph(angle=None,mesh=torus,tilt=.66):
    N=len(mesh)
    p=TTGlyphPen(None)
    # Deliberately regular checkerboard placeholders, NOT a precomputed frame.
    # Corner anchors preserve the original font's em bounding box.
    for i in range(N):
        x=20+(i%32)*30; y=20+(i//32)*30
        p.moveTo((x,y)); p.lineTo((x+8,y)); p.lineTo((x+8,y+8)); p.lineTo((x,y+8)); p.closePath()
    g=p.glyph()
    if angle is not None:
        a=push(4,3)+op('INSTCTRL')
        for i,v in enumerate((cos(angle),sin(angle),cos(tilt),sin(tilt))):
            a+=set_(i,push(round(v*64)))
        a+=set_(4,op('MPPEM'))
        for i,(x,y,z) in enumerate(mesh):
            a+=push(x,y,z,i*4,0)+op('CALL')
        g.program=make_program(a)
    return g
chars="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
names=['.notdef','space','control']+['frame'+c for c in chars]
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(names)
fb.setupCharacterMap({32:'space',48:'control',**{ord(c):'frame'+c for c in chars}})
fb.setupGlyf({'.notdef':TTGlyphPen(None).glyph(),'space':TTGlyphPen(None).glyph(),'control':glyph(),**{'frame'+c:(glyph(tau*i/26,title,.17*sin(tau*i/26)) if i<26 else glyph(tau*(i-26)/26,torus,.68+.55*sin(tau*(i-26)/26))) for i,c in enumerate(chars)}})
fb.setupHorizontalMetrics({n:(1024,0) for n in names})
fb.setupHorizontalHeader(ascent=1024,descent=0)
fb.setupNameTable({'familyName':'Sadie Demoscene','styleName':'Regular','uniqueFontIdentifier':'SadieDemosceneNative1','fullName':'Sadie Demoscene','psName':'SadieDemoscene'})
fb.setupOS2(sTypoAscender=1024,sTypoDescender=0,usWinAscent=1024,usWinDescent=0)
fb.setupPost()
fb.setupMaxp()
fp=newTable('fpgm');fp.program=make_program(f);fb.font['fpgm']=fp
maxp=fb.font['maxp'];maxp.maxStackElements=32;maxp.maxStorage=17;maxp.maxFunctionDefs=1;maxp.maxSizeOfInstructions=8192
# Grid fitting on for all font sizes.
from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p
gasp=newTable('gasp');gasp.gaspRange={65535:0x000F};fb.font['gasp']=gasp
fb.save(OUT/'sadie-demo.ttf')
print(OUT/'sadie-demo.ttf', (OUT/'sadie-demo.ttf').stat().st_size)
