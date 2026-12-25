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
f+=set_(13,sub(add(r(12),push(320)),r(17)))
f+=r(13)+push(70)+op('GT')+op('IF')
# ratio x/z then convert to 26.6 pixel coordinate with focal length .82 em.
# Q12 normalized ratio minimizes rounding.
def project(v):
    ratio=div(scale(r(v),64),r(13))
    return add(scale(r(4),32),mul(mul(ratio,r(4)),push(52)))
f+=set_(14,project(9))
f+=set_(15,project(11))
# Size varies with depth. Raw 26.6 half-size approx 1 pixel at 64ppem.
f+=set_(16,mul(div(scale(r(4),260),r(13)),push(1)))
# Clip centers against the glyph viewport; invalid/near-camera points collapse.
f+=r(14)+push(0)+op('GTEQ')+r(14)+scale(r(4),64)+op('LTEQ')+op('AND')
f+=r(15)+push(0)+op('GTEQ')+op('AND')+r(15)+scale(r(4),64)+op('LTEQ')+op('AND')+op('NOT')+op('IF')
for i in (14,15,16):f+=set_(i,push(0))
f+=op('EIF')+op('ELSE')
for i in (14,15,16):f+=set_(i,push(0))
f+=op('EIF')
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
# City of extruded capital letters, along an avenue. Static 3D points,
# the camera position is applied by native bytecode before projection.
letters.update({
 'A':[".###.","#...#","#...#","#####","#...#","#...#","#...#"],
 'I':["#####","..#..","..#..","..#..","..#..","..#..","#####"],
 'D':["####.","#...#","#...#","#...#","#...#","#...#","####."],
 'S':[".####","#....","#....",".###.","....#","....#","####."],
 'C':[".####","#....","#....","#....","#....","#....",".####"],
 'Y':["#...#","#...#",".#.#.","..#..","..#..","..#..","..#.."],
})
city=[]
for j in range(7):
    for side,word in ((-1,"SADIECT"),(1,"TEXTDAY")):
        c=word[j]
        for row,line in enumerate(letters[c]):
            for col,v in enumerate(line):
                if v=="#":
                    for depth in (0,18,36):
                        city.append((side*(120+(j%2)*36)+(col-2)*15,95-row*21,80+j*130+depth))
# Road lane markers and perspective grid.
for z in range(20,1080,18):
    for x in (-85,-3,3,85):
        city.append((x,-70,z))
# Put each object's projections into one shared native TrueType subroutine.
# Frame glyphs contain only camera/rotation inputs, not duplicate geometry code.
# Material colors are native COLR palette layers. Geometry stays in bytecode.
# The five bands are object-space/material assignments, not rendered frames.
torus_layers=[[q for i,q in enumerate(torus) if (i//32)%4==j] for j in range(4)]
title_layers=[[q for q in title if q[2] in depths] for depths in ((24,12),(0,),(-12,-24))]
city_layers=[[q for q in city if q[1]==-70],[q for q in city if q[1]!=-70 and q[0]<0],[q for q in city if q[1]!=-70 and q[0]>0]]
objects=[torus,title,city]+torus_layers+title_layers+city_layers
for fn,mesh in enumerate(objects,1):
    f+=push(fn)+op('FDEF')
    for i,(x,y,z) in enumerate(mesh):
        f+=push(x,y,z,i*4,0)+op('CALL')
    f+=op('ENDF')
def placeholder(mesh):
    N=len(mesh)
    p=TTGlyphPen(None)
    # Deliberately regular checkerboard placeholders, NOT a precomputed frame.
    # Corner anchors preserve the original font's em bounding box.
    for i in range(N):
        x=20+(i%64)*15; y=20+(i//64)*15
        p.moveTo((x,y)); p.lineTo((x+8,y)); p.lineTo((x+8,y+8)); p.lineTo((x,y+8)); p.closePath()
    return p.glyph()
def glyph(angle=None,mesh=torus,tilt=.66,camera=0):
    if angle is None:return placeholder(mesh)
    base='mesh'+str(objects.index(mesh))
    p=TTGlyphPen({base:None})
    p.addComponent(base,(1,0,0,1,0,0))
    g=p.glyph()
    if angle is not None:
        a=push(4,3)+op('INSTCTRL')
        for i,v in enumerate((cos(angle),sin(angle),cos(tilt),sin(tilt))):
            a+=set_(i,push(round(v*64)))
        a+=set_(4,op('MPPEM'))
        a+=set_(17,push(camera))
        a+=push(objects.index(mesh)+1)+op('CALL')
        g.program=make_program(a)
    return g
chars="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
frames={}
for i,c in enumerate(chars):
    angle=tau*(i%26)/26
    frames['frame'+c]=(angle,title,.17*sin(angle),0,title_layers,[0,1,2]) if i<26 else (angle,torus,.68+.55*sin(angle),0,torus_layers,[3,4,5,6])
for i in range(32):
    frames[f"city{i}"]=(0,city,0,round(i*750/31),city_layers,[7,8,9])
glyphs={'.notdef':TTGlyphPen(None).glyph(),'space':TTGlyphPen(None).glyph(),'control':glyph(),**{f'mesh{i}':placeholder(m) for i,m in enumerate(objects)}}
colr={}
for name,(angle,mesh,tilt,camera,layers,colors) in frames.items():
    glyphs[name]=glyph(angle,mesh,tilt,camera)
    colr[name]=[]
    for j,(layer,color) in enumerate(zip(layers,colors)):
        lname=f"{name}.color{j}"
        glyphs[lname]=glyph(angle,layer,tilt,camera)
        colr[name].append((lname,color))
names=list(glyphs)
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(names)
fb.setupCharacterMap({32:'space',48:'control',**{ord(c):'frame'+c for c in chars},**{0xE000+i:f'city{i}' for i in range(32)},**{ord(str(i)):f'city{round((i-1)*31/8)}' for i in range(1,10)}})
fb.setupGlyf(glyphs)
from fontTools.colorLib.builder import buildCOLR,buildCPAL
fb.font['COLR']=buildCOLR(colr,version=0,glyphMap=fb.font.getReverseGlyphMap())
palette=['#2D569A','#6CA8EB','#C9FAFF','#EE60C5','#7544ED','#61ABFF','#66FFE0','#41C9F9','#FFB34D','#F35A9E']
def rgba(h):return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))+(1,)
fb.font['CPAL']=buildCPAL([[rgba(h) for h in palette]])
fb.setupHorizontalMetrics({n:(1024,0) for n in names})
fb.setupHorizontalHeader(ascent=1024,descent=0)
fb.setupNameTable({'familyName':'Sadie Demoscene','styleName':'Regular','uniqueFontIdentifier':'SadieDemosceneNative1','fullName':'Sadie Demoscene','psName':'SadieDemoscene'})
fb.setupOS2(sTypoAscender=1024,sTypoDescender=0,usWinAscent=1024,usWinDescent=0)
fb.setupPost()
fb.setupMaxp()
fp=newTable('fpgm');fp.program=make_program(f);fb.font['fpgm']=fp
maxp=fb.font['maxp'];maxp.maxStackElements=32;maxp.maxStorage=18;maxp.maxFunctionDefs=1+len(objects);maxp.maxSizeOfInstructions=8192
# Grid fitting on for all font sizes.
from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p
gasp=newTable('gasp');gasp.gaspRange={65535:0x000F};fb.font['gasp']=gasp
fb.save(OUT/'sadie-demo.ttf')
print(OUT/'sadie-demo.ttf', (OUT/'sadie-demo.ttf').stat().st_size)
