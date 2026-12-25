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
# Classic starfield and tunnel: static points in 3D; native camera motion.
import random
rng=random.Random(42)
stars=[(rng.randrange(-230,231),rng.randrange(-190,191),rng.randrange(80,1500)) for _ in range(280)]
star_layers=[stars[::2],stars[1::2]]
tunnel=[(round(140*cos(tau*i/32)),round(140*sin(tau*i/32)),80+120*j) for j in range(10) for i in range(32)]
tunnel_layers=[tunnel[::2],tunnel[1::2]]
objects=[torus,title,city]+torus_layers+title_layers+city_layers+[stars,tunnel]+star_layers+tunnel_layers
for fn,mesh in enumerate(objects,1):
    f+=push(fn)+op('FDEF')
    for i,(x,y,z) in enumerate(mesh):
        f+=push(x,y,z,i*4,0)+op('CALL')
    f+=op('ENDF')
# A procedural 24x24 plasma. The wave sums, palette bin selection and
# raster-cell positions are computed by TrueType instructions for every pixel.
# There is no stored raster image or per-frame palette data.
wrap_fn=len(objects)+1; pixel_fn=wrap_fn+1; plasma_fn=pixel_fn+1
f+=push(wrap_fn)+op('FDEF')
for _ in range(3):f+=op('DUP')+push(256)+op('GTEQ')+op('IF')+push(256)+op('SUB')+op('EIF')
f+=op('ENDF')
def wave(a):return a+push(wrap_fn)+op('CALL')+push(276)+op('ADD')+op('RS')
f+=push(pixel_fn)+op('FDEF')
for i in (8,6,5):f+=wr(i)
v1=wave(add(scale(r(5),9),r(19)))
v2=wave(add(scale(r(6),13),scale(r(19),2)))
v3=wave(add(scale(add(r(5),r(6)),7),r(19)))
f+=set_(9,add(add(add(v1,v2),v3),push(192))+push(383)+op('MIN'))
f+=r(9)+scale(r(17),64)+op('GTEQ')+r(9)+scale(add(r(17),push(1)),64)+op('LT')+op('AND')+op('IF')
f+=set_(16,div(r(4),push(48)))
for i,axis in ((14,5),(15,6)):
    f+=set_(i,add(div(mul(r(4),scale(r(axis),64)),push(24)),r(16)))
f+=op('ELSE')
for i in (14,15,16):f+=set_(i,push(0))
f+=op('EIF')
for ax,center,signs in ((1,14,(-1,1,1,-1)),(0,15,(-1,-1,1,1))):
    f += [f'SVTCA[{ax}]']
    for j,s in enumerate(signs):
        f+=add(r(8),push(j))+(add if s>0 else sub)(r(center),r(16))+op('SCFS')
f+=op('ENDF')
f+=push(plasma_fn)+op('FDEF')
for yy in range(24):
    for xx in range(24):
        f+=push(xx,yy,4*(24*yy+xx),pixel_fn)+op('CALL')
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
def glyph(angle=None,mesh=torus,tilt=.66,camera=0,dynamic=None):
    if angle is None:return placeholder(mesh)
    base='mesh'+str(objects.index(mesh))
    p=TTGlyphPen({base:None})
    p.addComponent(base,(1,0,0,1,0,0))
    g=p.glyph()
    if angle is not None:
        a=push(4,3)+op('INSTCTRL')
        if dynamic is None:
            for i,v in enumerate((cos(angle),sin(angle),cos(tilt),sin(tilt))):
                a+=set_(i,push(round(v*64)))
            a+=set_(17,push(camera))
        else:
            # GETVARIATION is a standard TrueType instruction. The single
            # TIME axis is normalized in F2Dot14. Phase and camera math are
            # performed here, never by the host.
            a+=op('GETVARIATION')+wr(18)
            a+=set_(19,mul(r(18),push(1)))
            a+=set_(19,r(19)+push(255)+op('MIN'))
            if dynamic in ('city','stars','tunnel'):
                for i,v in enumerate((64,0,64,0)):a+=set_(i,push(v))
                a+=set_(17,div(mul(r(18),push(750)),push(16384)))
            else:
                tables=(20,276,532,788) if dynamic=='title' else (20,276,1044,1300)
                for i,base in enumerate(tables):a+=set_(i,add(r(19),push(base))+op('RS'))
                a+=set_(17,push(0))
        a+=set_(4,op('MPPEM'))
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
# 256 angle samples are trigonometric coefficients, not projected frames.
# Single variable glyph per scene, in addition to fixed stand-alone glyphs.
for name,mesh,layers,colors,dynamic in (
    ("liveText",title,title_layers,[0,1,2],"title"),
    ("liveTorus",torus,torus_layers,[3,4,5,6],"torus"),
    ("liveCity",city,city_layers,[7,8,9],"city"),
    ("liveStars",stars,star_layers,[10,11],"stars"),
    ("liveTunnel",tunnel,tunnel_layers,[12,13],"tunnel"),
):
    glyphs[name]=glyph(0,mesh,0,0,dynamic)
    colr[name]=[]
    for j,(layer,color) in enumerate(zip(layers,colors)):
        lname=f"{name}.color{j}"
        glyphs[lname]=glyph(0,layer,0,0,dynamic)
        colr[name].append((lname,color))
glyphs['meshPlasma']=placeholder([(0,0,0)]*(24*24))
def plasma_glyph(layer):
    p=TTGlyphPen({'meshPlasma':None});p.addComponent('meshPlasma',(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=set_(19,mul(r(18),push(1))+push(255)+op('MIN'))
    a+=set_(4,op('MPPEM'))+set_(17,push(layer))+push(plasma_fn)+op('CALL')
    g.program=make_program(a);return g
glyphs['livePlasma']=plasma_glyph(2);colr['livePlasma']=[]
for i in range(6):
    name=f'livePlasma.color{i}';glyphs[name]=plasma_glyph(i);colr['livePlasma'].append((name,14+i))
names=list(glyphs)
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(names)
fb.setupCharacterMap({32:'space',48:'control',**{ord(c):'frame'+c for c in chars},**{0xE000+i:f'city{i}' for i in range(32)},**{ord(str(i)):f'city{round((i-1)*31/8)}' for i in range(1,10)},0xE100:'liveText',0xE101:'liveTorus',0xE102:'liveCity',0xE104:'liveStars',0xE105:'liveTunnel',ord('*'):'liveStars',ord('/'):'liveTunnel',0xE103:'livePlasma',ord('!'):'livePlasma'})
fb.setupGlyf(glyphs)
from fontTools.colorLib.builder import buildCOLR,buildCPAL
fb.font['COLR']=buildCOLR(colr,version=0,glyphMap=fb.font.getReverseGlyphMap())
palette=['#2D569A','#6CA8EB','#C9FAFF','#EE60C5','#7544ED','#61ABFF','#66FFE0','#41C9F9','#FFB34D','#F35A9E','#D8EBFF','#80A8FC','#C192FF','#45FFCC','#1C0D44','#4B28A6','#B83EAE','#F66F73','#FFD071','#FFFAAB']
def rgba(h):return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))+(1,)
fb.font['CPAL']=buildCPAL([[rgba(h) for h in palette]])
fb.setupHorizontalMetrics({n:(1024,0) for n in names})
fb.setupHorizontalHeader(ascent=1024,descent=0)
fb.setupNameTable({'familyName':'Sadie Demoscene','styleName':'Regular','uniqueFontIdentifier':'SadieDemosceneNative1','fullName':'Sadie Demoscene','psName':'SadieDemoscene'})
fb.setupOS2(sTypoAscender=1024,sTypoDescender=0,usWinAscent=1024,usWinDescent=0)
fb.setupPost()
fb.setupFvar(axes=[('TIME',0,0,1,'Time')],instances=[])
# Valid variable font with zero outline deltas: geometry is code, not gvar.
fb.setupGvar({})
pr=[]
for i in range(256):
    a=tau*i/256
    t=.17*sin(a);u=.68+.55*sin(a)
    for base,v in zip((20,276,532,788,1044,1300),(cos(a),sin(a),cos(t),sin(t),cos(u),sin(u))):
        pr+=set_(base+i,push(round(v*64)))
prep=newTable('prep');prep.program=make_program(pr);fb.font['prep']=prep
fb.setupMaxp()
fp=newTable('fpgm');fp.program=make_program(f);fb.font['fpgm']=fp
maxp=fb.font['maxp'];maxp.maxStackElements=32;maxp.maxStorage=1556;maxp.maxFunctionDefs=plasma_fn+1;maxp.maxSizeOfInstructions=8192
# Grid fitting on for all font sizes.
from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p
gasp=newTable('gasp');gasp.gaspRange={65535:0x000F};fb.font['gasp']=gasp
fb.save(OUT/'sadie-demo.ttf')
print(OUT/'sadie-demo.ttf', (OUT/'sadie-demo.ttf').stat().st_size)
