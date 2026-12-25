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
    return ['NPUSHW[ ]' if len(v)>8 else 'PUSHW[ ]', *map(str, v)]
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
for v,cam in ((x,1556),(z,1557),(y,1558)):f+=set_(v,sub(r(v),r(cam)))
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
# A complete letter city: 6x6 blocks, intersecting roads, thirty-six
# independent towers, alternating 90-degree orientations.
city=[]
alphabet="SADIETEXTCITYSADIECTEXTDAYSCIETYTEXTDAY"
for row in range(6):
    for col in range(6):
        c=alphabet[row*6+col];cx=(col*2-5)*150;cz=(row*2-5)*150
        height=23+((row*3+col*7)%4)*3
        for j,line in enumerate(letters[c]):
            for k,v in enumerate(line):
                if v!='#':continue
                for d in (-24,24):
                    u=(k-2)*20
                    xx,zz=(u,d) if (row+col)%2==0 else (d,u)
                    city.append((cx+xx,105-j*height,cz+zz))
# Intersecting street lane lines, at y=-70. 
for road in (-900,-600,-300,0,300,600,900):
    for q in range(-900,901,60):
        city.append((road-36,-70,q));city.append((q,-70,road-36))
        city.append((road+36,-70,q));city.append((q,-70,road+36))
# Fixed camera track data (position and orientation, never projected pixels).
# A straight approach, a sweeping 90 degree turn, then a cross-town flight.
camera_track=[]
for i in range(256):
    t=i/255
    if t<.4:
        cx=0;cz=-650+510*t/.4; yaw=0
    elif t<.66:
        a=(t-.4)/.26*pi/2;cx=140*(1-cos(a));cz=-140+140*sin(a);yaw=-a
    else:
        cx=140+560*(t-.66)/.34;cz=0;yaw=-pi/2
    height=15+20*sin(t*pi)
    pitch=-.15-.08*sin(t*pi)
    camera_track.append((round(cx),round(cz),round(height),round(64*cos(yaw)),round(64*sin(yaw)),round(64*cos(pitch)),round(64*sin(pitch))))
# Put each object's projections into one shared native TrueType subroutine.
# Frame glyphs contain only camera/rotation inputs, not duplicate geometry code.
# Material colors are native COLR palette layers. Geometry stays in bytecode.
# The five bands are object-space/material assignments, not rendered frames.
torus_layers=[[q for i,q in enumerate(torus) if (i//32)%4==j] for j in range(4)]
title_layers=[[q for q in title if q[2] in depths] for depths in ((24,12),(0,),(-12,-24))]
city_layers=[[q for q in city if q[1]==-70],[q for q in city if q[1]!=-70 and (q[0]+q[2])<0],[q for q in city if q[1]!=-70 and (q[0]+q[2])>=0]]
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
v1=add(r(5),push(3400))+op('RS')
v2=add(r(6),push(3424))+op('RS')
v3=add(add(r(5),r(6)),push(3448))+op('RS')
f+=set_(9,add(add(add(v1,v2),v3),push(192))+push(383)+op('MIN'))
f+=r(9)+scale(r(17),64)+op('GTEQ')+r(9)+scale(add(r(17),push(1)),64)+op('LT')+op('AND')+op('IF')
f+=set_(16,div(r(4),push(48)))
for i,axis in ((14,5),(15,6)):
    f+=set_(i,add(div(mul(r(4),scale(r(axis),64)),push(24)),r(16)))
for ax,center,signs in ((1,14,(-1,1,1,-1)),(0,15,(-1,-1,1,1))):
    f += [f'SVTCA[{ax}]']
    for j,s in enumerate(signs):
        f+=add(r(8),push(j))+(add if s>0 else sub)(r(center),r(16))+op('SCFS')
f+=op('EIF')+op('ENDF')
f+=push(plasma_fn)+op('FDEF')
for yy in range(24):
    for xx in range(24):
        f+=push(xx,yy,4*(24*yy+xx),pixel_fn)+op('CALL')
f+=op('ENDF')
# Textured cube: each texel is a native-projected 3D surface quad.
# Back-face rejection is calculated from projected winding, not in Python.
proj_fn=plasma_fn+1;quad_fn=proj_fn+1
x,y,z=5,6,7
f+=push(proj_fn)+op('FDEF')
for i in (z,y,x): f+=wr(i)
f+=r(3510)+op('IF')
for v in (x,y,z):f+=set_(v,mul(r(v),r(3516)))
f+=set_(3517,sub(mul(r(x),r(3511)),mul(r(y),r(3512))))
f+=set_(y,add(mul(r(x),r(3512)),mul(r(y),r(3511))))
f+=set_(x,r(3517))
for v,offset in ((x,3513),(y,3514),(z,3515)):f+=set_(v,add(r(v),r(offset)))
f+=op('EIF')
for v,frag in ((x,3496),(y,3497),(z,3498)):f+=set_(v,add(r(v),r(frag)))
for v,cam in ((x,1556),(z,1557),(y,1558)):f+=set_(v,sub(r(v),r(cam)))
f+=set_(9,add(mul(r(x),r(0)),mul(r(z),r(1))))
f+=set_(10,sub(mul(r(z),r(0)),mul(r(x),r(1))))
f+=set_(11,sub(mul(r(y),r(2)),mul(r(10),r(3))))
f+=set_(12,add(mul(r(y),r(3)),mul(r(10),r(2))))
f+=set_(13,sub(add(r(12),push(320)),r(17)))
f+=r(13)+push(70)+op('GT')+op('IF')
for i,axis in ((14,9),(15,11)):
    f+=set_(i,project(axis)+push(0)+op('MAX')+scale(r(4),64)+op('MIN'))
f+=op('ELSE')
f+=set_(1559,push(0))
for i in (14,15):f+=set_(i,push(0))
f+=op('EIF')+op('ENDF')
f+=push(quad_fn)+op('FDEF')+wr(1560)+set_(1559,push(1))
# Every quad acquires a distinct displacement when shattering. The index is
# deterministic, and displacement is zero during normal rendering.
fragIndex=mul(r(1560),push(16))
f+=r(3495)+push(0)+op('GT')+op('IF')
# Native modulo 256 via quotient plus correction for fixed-point rounding.
def fragHash(a):
    a=a+wr(3499)
    a+=set_(3500,sub(r(3499),scale(mul(r(3499),push(16))+op('FLOOR'),4)))
    a+=r(3500)+push(0)+op('LT')+op('IF')+set_(3500,add(r(3500),push(256)))+op('EIF')
    return a+r(3500)
f+=set_(3496,mul(sub(fragHash(add(scale(fragIndex,37),push(19))),push(128)),r(3495)))
f+=set_(3497,mul(sub(fragHash(add(scale(fragIndex,71),push(83))),push(128)),r(3495)))
f+=set_(3498,add(scale(mul(r(3495),r(3495)),6),mul(fragHash(scale(fragIndex,13)),r(3495))))
f+=op('ELSE')
for slot in (3496,3497,3498):f+=set_(slot,push(0))
f+=op('EIF')
for i in reversed(range(4)):
    f+=push(proj_fn)+op('CALL')+set_(1561+2*i,r(14))+set_(1562+2*i,r(15))
dx1=sub(r(1563),r(1561));dy1=sub(r(1564),r(1562))
dx2=sub(r(1565),r(1561));dy2=sub(r(1566),r(1562))
cross=sub(mul(dx1,dy2),mul(dy1,dx2))
f+=cross+push(0)+op('LT')+r(1559)+op('AND')+op('IF')
for axis,j in ((1,1561),(0,1562)):
    f+=[f'SVTCA[{axis}]']
    for i in range(4):f+=add(r(1560),push(i))+r(j+2*i)+op('SCFS')
f+=op('EIF')+op('ENDF')
# Oppositely oriented faces have different 8x8 cyan/magenta/gold patterns.
cube_layers=[[] for _ in range(6)]
axes=[((0,0,1),(1,0,0),(0,1,0),0),((0,0,-1),(1,0,0),(0,-1,0),0),((1,0,0),(0,1,0),(0,0,1),2),((-1,0,0),(0,1,0),(0,0,-1),2),((0,1,0),(0,0,1),(1,0,0),4),((0,-1,0),(0,0,1),(-1,0,0),4)]
for n,u,v,color in axes:
    def pos(a,b):return tuple(88*n[i]+a*u[i]+b*v[i] for i in range(3))
    for yy in range(8):
        for xx in range(8):
            a=-88+22*xx;b=-88+22*yy
            # UV texel color from the actual checker texture, projected at runtime.
            k=color+(xx+yy)%2
            cube_layers[k].append((pos(a,b),pos(a+22,b),pos(a+22,b+22),pos(a,b+22)))
for i,quads in enumerate(cube_layers):
    f+=push(quad_fn+1+i)+op('FDEF')
    for j,q in enumerate(quads):
        f+=push(*[c for p in q for c in p],4*j,quad_fn)+op('CALL')
    f+=op('ENDF')
# Original low-poly fantasy cart ride parody. All vertices below are
# object-space models, not rendered images or screenshots from a game.
# Palette groups express materials and their world/camera attachment.
cart_groups=[]
def group(name,motion):
    cart_groups.append((name,motion,[]));return cart_groups[-1][2]
mountain=group("mountain","world");snow=group("snow","world");snowShade=group("snowShade","world");grass=group("grass","world");road=group("road","world")
bark=group("bark","world");pineDark=group("pineDark","world");pineLight=group("pineLight","world")
woodDark=group("woodDark","cart");woodLight=group("woodLight","cart");iron=group("iron","cart")
coat=group("coat","cart");coatLight=group("coatLight","cart");skin=group("skin","cart")
hair=group("hair","cart");eyes=group("eyes","cart");caption=group("caption","cart")
def quad_to(dst,a,b,c,d):dst.append((a,b,c,d))
def box(cx,cy,cz,hx,hy,hz,dst,shade=None,tiles=1):
    dims=(hx,hy,hz);center=(cx,cy,cz)
    for n,u,v,_ in axes:
        r=next(i for i in range(3) if n[i]);ui=next(i for i in range(3) if u[i]);vi=next(i for i in range(3) if v[i])
        h=dims[r];hu=dims[ui];hv=dims[vi]
        def pt(a,b):return tuple(round(center[i]+h*n[i]+a*u[i]+b*v[i]) for i in range(3))
        for j in range(tiles):
            for k in range(tiles):
                a=-hu+2*hu*k/tiles;b=-hv+2*hv*j/tiles;aa=a+2*hu/tiles;bb=b+2*hv/tiles
                g=shade if shade is not None and ((j+k)%2 or n[1]<0) else dst
                quad_to(g,pt(a,b),pt(aa,b),pt(aa,bb),pt(a,bb))
# Dominant original, stylized snowy mountain behind the crossed cart,
# evoking a tall fantasy peak without using any original game assets.
for i in range(13):
    x=-900+i*190;z=1800+(i%3)*45;top=160+((i*73)%230)
    quad_to(mountain,(x-180,-100,z),(x-30,top,z),(x+185,-100,z),(x+185,-100,z))
z=1550
quad_to(mountain,(-500,-90,z),(40,740,z),(690,-90,z),(690,-90,z))
quad_to(snowShade,(-180,395,z-2),(40,740,z-2),(210,460,z-2),(155,490,z-2))
quad_to(snow, (40,740,z-3),(360,360,z-3),(120,510,z-3),(20,500,z-3))
# Cart travels along world X: road and trees slide laterally behind the man.
for x0 in range(-900,1440,120):
    x1=x0+120
    for a,b,dst in ((-300,-75,grass),(-75,75,road),(75,750,grass)):
        quad_to(dst,(x0,-94,a),(x0,-94,b),(x1,-94,b),(x1,-94,a))
rr=random.Random(1337)
for j in range(17):
    for row in range(2):
        xx=-840+j*130+rr.randrange(-20,21);zz=220+row*240+rr.randrange(-25,26);h=rr.randrange(100,175)
        box(xx,-65,zz,8,30,8,bark)
        for lev in range(3):
            y=-55+lev*h//4;w=48-lev*10;apex=(xx,y+h//2,zz)
            corners=[(xx-w,y,zz-w),(xx+w,y,zz-w),(xx+w,y,zz+w),(xx-w,y,zz+w)]
            for k in range(4):
                dst=pineDark if (k+lev)%2 else pineLight
                quad_to(dst,corners[k],apex,corners[(k+1)%4],corners[(k+1)%4])
# Sideways view across the cart: the long plank rails run left to right.
box(0,-99,-25,146,8,88,woodDark,woodLight,3)
# Long opposite bench and rail behind the traveler.
box(0,-58,48,135,8,25,woodDark,woodLight,3)
for yy in (-46,-16):
    box(0,yy,66,144,6,5,woodDark,woodLight,3)
for xx in (-138,-70,70,138):
    box(xx,-47,66,7,40,7,woodDark)
# Matching near-side railing, divided around the boarding opening.
box(0,-92,-110,146,8,5,woodLight,woodDark,3)
for a,b in ((-144,24),(90,144)):
    for yy in (-46,-16):
        box((a+b)/2,yy,-110,(b-a)/2,6,5,woodDark,woodLight,2)
for xx in (-138,-70,0,24,90,138):
    box(xx,-47,-110,6,40,6,woodDark)
for side in (-1,1):
    box(side*142,-48,-25,6,12,88,woodDark,woodLight,2)
    box(side*142,-21,-25,5,6,88,woodLight)
# A seated low-poly traveler facing the viewer, with simple hands and boots.
box(0,-5,-15,29,36,15,coat,coatLight,2)
box(-21,-53,-36,13,17,30,coat)
box(21,-53,-36,13,17,30,coat)
box(-22,-77,-75,14,10,22,iron)
box(22,-77,-75,14,10,22,iron)
box(-36,-16,-20,10,24,11,coatLight)
box(36,-16,-20,10,24,11,coatLight)
box(-36,-35,-31,9,9,10,skin)
box(36,-35,-31,9,9,10,skin)
box(0,35,-15,8,9,8,skin)
from cinematic_models import traveler_head
face_shell,hair_shell=traveler_head()
skin.extend(face_shell);hair.extend(hair_shell)
box(-8,60,-34,4,2,1,eyes);box(8,60,-34,4,2,1,eyes)
box(0,45,-34,7,2,1,eyes)
# Seat the traveler across the cart, facing the viewer.
for dst in (coat,coatLight,skin,hair,eyes,iron):
    for i,q in enumerate(dst):
        dst[i]=tuple((x+12,y,z+38) for x,y,z in q)
# Original subtitle as small quad lettering included in the font geometry.
letters.update({
'H':["#...#","#...#","#...#","#####","#...#","#...#","#...#"],
'F':["#####","#....","#....","####.","#....","#....","#...."],
'N':["#...#","##..#","#.#.#","#..##","#...#","#...#","#...#"],
'L':["#....","#....","#....","#....","#....","#....","#####"],
'O':[".###.","#...#","#...#","#...#","#...#","#...#",".###."],
'U':["#...#","#...#","#...#","#...#","#...#","#...#",".###."],
'R':["####.","#...#","#...#","####.","#.#..","#..#.","#...#"],
})
letters.update({
",":[".....",".....",".....",".....",".....","..#..",".#..."],
"'":["..#..","..#..",".#...",".....",".....",".....","....."],
".":[".....",".....",".....",".....",".....",".....","..#.."],
})
for msg,step,baseY in (("HEY YOU,",1.6,-49),("YOU'RE FINALLY A FONT...",1.15,-66)):
    for i,ch in enumerate(msg):
        if ch==' ':continue
        for j,line in enumerate(letters[ch]):
            for k,cell in enumerate(line):
                if cell=='#':
                    a=round((i*6+k-(len(msg)*6-1)/2)*step);b=round(baseY+(6-j)*step)
                    w=max(1,round(step))
                    quad_to(caption,(a,b,-150),(a,b+w,-150),(a+w,b+w,-150),(a+w,b,-150))
cart_first=quad_fn+7
for i,(_,_,quads) in enumerate(cart_groups):
    f+=push(cart_first+i)+op('FDEF')
    for j,q in enumerate(quads):f+=push(*[c for pp in q for c in pp],4*j,quad_fn)+op('CALL')
    f+=op('ENDF')
# A scripted cinematic using the exact same native polygon projector.
from cinematic_models import town,dragon,burning_town,escape
town_models=town()
cinematic_scenes={"liveHelgen":town_models,"liveDragon":town_models+burning_town()+dragon(),"liveEscape":escape()}
from continuous_models import continuous,pose as continuous_pose
cart_palette=['#536B9B','#ECF4FF','#B5CCD8','#304D3D','#97866D','#684D32','#274F3E','#518D5A','#573B26','#A77B4C','#37343E','#4C586C','#758DA2','#E1B78C','#705037','#302C31','#FFF7CB']
continuous_groups=continuous(cart_groups,cart_palette)
cinematic_scenes['liveContinuous']=[g[:4] for g in continuous_groups]
scene_first=cart_first+len(cart_groups)
from native_clip import build_clipper
clipcode,clipquad_fn,clipfuncs=build_clipper(scene_first,push,op,rd,wr,set_,add,sub,mul,div,scale,project)
f+=clipcode;scene_first+=clipfuncs
scene_meshes={};scene_defs=[]
for scene,models in cinematic_scenes.items():
    for name,motion,color,quads in models:
        key=(scene=="liveContinuous",tuple(quads))
        if key in scene_meshes:continue
        fn=scene_first+len(scene_defs);scene_meshes[key]=fn;scene_defs.append((fn,quads,key[0]))
        f+=push(fn)+op('FDEF')
        for j,q in enumerate(quads):
            if key[0]:
                from math import ceil,sqrt
                c=[round(sum(p[axis] for p in q)/4) for axis in range(3)]
                radius=ceil(1.10*max(sqrt(sum((p[axis]-c[axis])**2 for axis in range(3))) for p in q))+5
                f+=push(*c,radius,clipquad_fn+3)+op('CALL')+op('IF')
            f+=push(*[c for pp in q for c in pp],(10 if key[0] else 4)*j,clipquad_fn if key[0] else quad_fn)+op('CALL')
            if key[0]:f+=op('EIF')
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
        for slot in (1556,1557,1558):a+=set_(slot,push(0))
        if dynamic is None:
            for i,v in enumerate((cos(angle),sin(angle),cos(tilt),sin(tilt))):
                a+=set_(i,push(round(v*64)))
            a+=set_(17,push(camera))
        else:
            # GETVARIATION is a standard TrueType instruction. The single
            # TIME axis is normalized in F2Dot14. Phase and camera math are
            # performed here, never by the host.
            if dynamic=='worldstatic':
                a+=set_(19,push(camera))
            else:
                a+=op('GETVARIATION')+wr(18)
                a+=set_(19,mul(r(18),push(1)))
                a+=set_(19,r(19)+push(255)+op('MIN'))
            if dynamic in ('worldcity','worldstatic'):
                for slot,base in zip((1556,1557,1558,0,1,2,3),(1600,1856,2112,2368,2624,2880,3136)):
                    a+=set_(slot,add(r(19),push(base))+op('RS'))
                a+=set_(17,push(320))
            elif dynamic in ('city','stars','tunnel'):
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
    frames[f"city{i}"]=(0,city,0,round(i*255/31),city_layers,[7,8,9])
glyphs={'.notdef':TTGlyphPen(None).glyph(),'space':TTGlyphPen(None).glyph(),'control':glyph(),**{f'mesh{i}':placeholder(m) for i,m in enumerate(objects)}}
colr={}
for name,(angle,mesh,tilt,camera,layers,colors) in frames.items():
    scene='worldstatic' if name.startswith('city') else None
    glyphs[name]=glyph(angle,mesh,tilt,camera,scene)
    colr[name]=[]
    for j,(layer,color) in enumerate(zip(layers,colors)):
        lname=f"{name}.color{j}"
        glyphs[lname]=glyph(angle,layer,tilt,camera,scene)
        colr[name].append((lname,color))
# 256 angle samples are trigonometric coefficients, not projected frames.
# Single variable glyph per scene, in addition to fixed stand-alone glyphs.
for name,mesh,layers,colors,dynamic in (
    ("liveText",title,title_layers,[0,1,2],"title"),
    ("liveTorus",torus,torus_layers,[3,4,5,6],"torus"),
    ("liveCity",city,city_layers,[7,8,9],"worldcity"),
    ("liveStars",stars,star_layers,[10,11],"stars"),
    ("liveTunnel",tunnel,tunnel_layers,[12,13],"tunnel"),
):
    glyphs[name]=glyph(0,mesh,0,0,dynamic)
    colr[name]=[]
    for j,(layer,color) in enumerate(zip(layers,colors)):
        lname=f"{name}.color{j}"
        glyphs[lname]=glyph(0,layer,0,0,dynamic)
        colr[name].append((lname,color))
p=TTGlyphPen(None)
for i in range(24*24):
    p.moveTo((20,20));p.lineTo((21,20));p.lineTo((21,21));p.lineTo((20,21));p.closePath()
glyphs['meshPlasma']=p.glyph()
def plasma_glyph(layer):
    p=TTGlyphPen({'meshPlasma':None});p.addComponent('meshPlasma',(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=set_(19,mul(r(18),push(1))+push(255)+op('MIN'))
    # Separate the 2D wave into x, y, and diagonal terms; compute each
    # of 95 reusable values only once per layer rather than 1728 times.
    for i in range(24):
        a+=set_(3400+i,wave(add(push(i*9),r(19))))
        a+=set_(3424+i,wave(add(push(i*13),scale(r(19),2))))
    for i in range(47):a+=set_(3448+i,wave(add(push(i*7),r(19))))
    a+=set_(4,op('MPPEM'))+set_(17,push(layer))+push(plasma_fn)+op('CALL')
    g.program=make_program(a);return g
glyphs['livePlasma']=plasma_glyph(2);colr['livePlasma']=[]
for i in range(6):
    name=f'livePlasma.color{i}';glyphs[name]=plasma_glyph(i);colr['livePlasma'].append((name,14+i))
def cube_glyph(layer):
    base=f'meshCube{layer}';p=TTGlyphPen({base:None});p.addComponent(base,(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=set_(19,mul(r(18),push(1))+push(255)+op('MIN'))
    for i,base in enumerate((20,276,1044,1300)):a+=set_(i,add(r(19),push(base))+op('RS'))
    for i in (17,1556,1557,1558,3495,3510):a+=set_(i,push(0))
    a+=set_(4,op('MPPEM'))+push(quad_fn+1+layer)+op('CALL')
    g.program=make_program(a);return g
for i,quads in enumerate(cube_layers):
    p=TTGlyphPen(None)
    for q in quads:
        p.moveTo((20,20));p.lineTo((21,20));p.lineTo((21,21));p.lineTo((20,21));p.closePath()
    glyphs[f'meshCube{i}']=p.glyph()
glyphs['liveCube']=cube_glyph(0);colr['liveCube']=[]
for i in range(6):
    name=f'liveCube.color{i}';glyphs[name]=cube_glyph(i);colr['liveCube'].append((name,20+i))
def cart_glyph(i):
    name,motion,quads=cart_groups[i]
    base=f'meshCart{i}';p=TTGlyphPen({base:None});p.addComponent(base,(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=set_(19,mul(r(18),push(1))+push(255)+op('MIN'))
    for j,v in enumerate((64,0,64,0)):a+=set_(j,push(v))
    a+=set_(1556,sub(push(0),div(mul(r(18),push(620)),push(16384))) if motion=='world' else push(0))
    a+=set_(1557,push(0))
    a+=set_(1558,mul(add(r(19),push(276))+op('RS'),push(5)))
    # First part moves toward the forest. At t≈0.73 the colored quads fly outward/deep.
    a+=set_(3495,mul(sub(r(18),push(11960))+push(0)+op('MAX'),push(5)))+set_(3510,push(0))
    a+=set_(17,push(0))
    a+=set_(4,op('MPPEM'))+push(cart_first+i)+op('CALL')
    g.program=make_program(a);return g
for i,(_,_,quads) in enumerate(cart_groups):
    p=TTGlyphPen(None)
    for q in quads:
        p.moveTo((20,20));p.lineTo((21,20));p.lineTo((21,21));p.lineTo((20,21));p.closePath()
    glyphs[f'meshCart{i}']=p.glyph()
glyphs['liveCart']=cart_glyph(next(i for i,g in enumerate(cart_groups) if g[0]=='coat'));colr['liveCart']=[]
for i in range(len(cart_groups)):
    name=f'liveCart.color{i}';glyphs[name]=cart_glyph(i);colr['liveCart'].append((name,26+i))
# Native fade-in via 16 opacity layers. A layer's alpha is a normal CPAL
# color; its native hint program activates the full-screen quad only during
# its own time interval. It is the font, not the host, doing the fade.
glyphs['cartPreview']=cart_glyph(next(i for i,g in enumerate(cart_groups) if g[0]=='coat'));colr['cartPreview']=list(colr['liveCart'])
for j in range(16):
    p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((1,0));p.lineTo((1,1));p.lineTo((0,1));p.closePath()
    g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)+set_(4,op('MPPEM'))
    low=round(16384*.17*j/16);high=round(16384*.17*(j+1)/16)
    a+=r(18)+push(low)+op('GTEQ')+r(18)+push(high)+op('LT')+op('AND')+op('IF')
    for i,signs in ((1,(0,1,1,0)),(0,(0,0,1,1))):
        a+=[f'SVTCA[{i}]']
        for k,sign in enumerate(signs):a+=push(k)+(scale(r(4),64) if sign else push(0))+op('SCFS')
    a+=op('EIF');g.program=make_program(a)
    name=f'fade{j}';glyphs[name]=g;colr['liveCart'].append((name,26+len(cart_groups)+j))
# Original cinematic parody title cards, with open-license serif lettering.
# No game logo, texture, soundtrack, or other game asset is imported.
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
src=TTFont(Path(__file__).parent/'assets'/'title-typeface.ttf')
sg=src.getGlyphSet();cmap=src.getBestCmap();metrics=src['hmtx'].metrics
def type_to(p,text,width,y,dx=0,dy=0,tracking=0):
    seq=[cmap[ord(c)] for c in text]
    adv=sum(metrics[g][0] for g in seq)+tracking*(len(seq)-1)
    scale_=width/adv;left=(1024-width)/2+dx
    for gn in seq:
        rec=DecomposingRecordingPen(sg);sg[gn].draw(rec)
        rec.replay(TransformPen(p,(scale_,0,0,scale_,left,y+dy)))
        left+=scale_*(metrics[gn][0]+tracking)
def polygon(p,*q):
    p.moveTo(q[0])
    for xy in q[1:]:p.lineTo(xy)
    p.closePath()
def rule(p,x0,x1,y,t):
    polygon(p,(x0,y),(x1,y),(x1,y+t),(x0,y+t))
def studio_text():
    p=TTGlyphPen(None);type_to(p,"BETHESDA",740,570,tracking=100);type_to(p,"GAME STUDIOS",660,430,tracking=180);type_to(p,"PRESENTS",380,305,tracking=240);type_to(p,"UNOFFICIAL FONT PARODY",440,165,tracking=130)
    return p.glyph()
def studio_lines():
    p=TTGlyphPen(None);rule(p,170,854,510,3);rule(p,273,751,375,2)
    for x in (157,867):polygon(p,(x,510),(x+9,519),(x+18,510),(x+9,501))
    return p.glyph()
def special_title(shadow=False):
    p=TTGlyphPen(None);type_to(p,"SKYRIM",860,405,dx=5 if shadow else 0,dy=-7 if shadow else 0,tracking=120);return p.glyph()
def special_subtitle():
    p=TTGlyphPen(None);type_to(p,"SPECIAL FONT EDITION",850,275,tracking=160)
    rule(p,210,814,341,4);rule(p,315,709,244,2)
    for x in (195,814):polygon(p,(x,342),(x+7,351),(x+14,342),(x+7,333))
    return p.glyph()
def crest_dark():
    p=TTGlyphPen(None)
    # Ornamental diamond shield surrounding an original mountain emblem.
    polygon(p,(512,925),(674,765),(512,605),(350,765))
    polygon(p,(512,890),(384,765),(512,638),(640,765))
    return p.glyph()
def crest_metal():
    p=TTGlyphPen(None)
    polygon(p,(512,919),(664,765),(512,611),(360,765))
    polygon(p,(512,900),(380,765),(512,630),(644,765))
    return p.glyph()
def crest_peak():
    p=TTGlyphPen(None)
    polygon(p,(407,711),(485,841),(509,806),(543,862),(620,711))
    polygon(p,(485,841),(507,807),(496,814),(485,805),(473,816))
    polygon(p,(543,862),(581,791),(561,806),(549,794),(532,818))
    for x in (420,600):polygon(p,(x,693),(x+12,693),(x+6,706))
    return p.glyph()
# Crooked, dry rubber-ink stamp on the parody title card. Actual native
# outline glyphs, not an image or DOM overlay; negative distress dots and
# irregular interrupted borders give the impression of an under-inked stamp.
def optimization_stamp():
    import random,math
    p=TTGlyphPen(None);holes=TTGlyphPen(None);rng=random.Random(31337)
    angle=math.radians(11);co=math.cos(angle);si=math.sin(angle)
    transform=(co,si,-si,co,685,124)
    ink=TransformPen(p,transform);dry=TransformPen(holes,transform)
    stampface=TTFont(Path(__file__).parent/'assets'/'stamp-typeface.ttf');ss=stampface.getGlyphSet();cm=stampface.getBestCmap();met=stampface['hmtx'].metrics
    def stamp_text(text,width,y):
        seq=[cm[ord(c)] for c in text];track=35;total=sum(met[g][0] for g in seq)+track*(len(seq)-1);sc=width/total;left=-width/2
        for gn in seq:
            rec=DecomposingRecordingPen(ss);ss[gn].draw(rec);rec.replay(TransformPen(ink,(sc,0,0,sc,left,y)))
            left+=sc*(met[gn][0]+track)
    stamp_text('NOW WITH',220,14);stamp_text('OPTIMIZATION!',405,-43)
    # Irregular runs of ink along each edge. The right side is light and
    # frayed, with short ghosts and imperfect corners instead of a clean box.
    for x0,y0,x1,y1 in ((-232,-64,232,-64),(232,-64,232,64),(232,64,-232,64),(-232,64,-232,-64)):
        dx=x1-x0;dy=y1-y0;length=math.hypot(dx,dy);nx=-dy/length;ny=dx/length;u=0
        while u<length:
            run=min(length-u,rng.uniform(10,30));v=u+run;xx=x0+dx*(u+run/2)/length
            fade=.65+(.7 if xx<90 else -.25)*(1-abs(xx)/500)
            if rng.random()<max(.30,min(.96,fade)):
                w=rng.uniform(3,9)*(1 if xx<90 else .55);j0=rng.uniform(-2.4,2.4);j1=rng.uniform(-2.4,2.4)
                a=(x0+dx*u/length,y0+dy*u/length);b=(x0+dx*v/length,y0+dy*v/length)
                polygon(ink,(a[0]+nx*j0,a[1]+ny*j0),(b[0]+nx*j1,b[1]+ny*j1),(b[0]+nx*(j1+w),b[1]+ny*(j1+w)),(a[0]+nx*(j0+w*.7),a[1]+ny*(j0+w*.7)))
            u=v+rng.uniform(.6,4.5 if xx<90 else 8)
    # Fine scattered flecks and short dry-brush strokes at the trailing edge.
    for j in range(92):
        x=rng.uniform(-237,242);edge=rng.choice((-1,1));y=edge*(65+rng.uniform(-3,8));w=rng.uniform(1.4,7);h=rng.uniform(.6,2.7)
        polygon(ink,(x,y),(x+w,y+.7),(x+w*.7,y+h),(x+.6,y+h*.8))
    # Distress the ink with irregular tiny black paper gaps. Kept in the
    # stamp's own black title-card region, never over the main title.
    for j in range(210):
        x=rng.uniform(-223,223);y=rng.uniform(-63,63);w=rng.uniform(1.5,6.5)*(1.4 if x>80 else .8);h=rng.uniform(.7,3.2)
        polygon(dry,(x,y),(x+w,y+rng.uniform(-1,1)),(x+w*.8,y+h),(x+.7,y+h*.6))
    return p.glyph(),holes.glyph()
stamp,stamp_dry=optimization_stamp();glyphs['optimizationStamp']=stamp;glyphs['optimizationStampDry']=stamp_dry
glyphs.update({"studioText":studio_text(),"studioLines":studio_lines(),
 "titleShadow":special_title(True),"titleMain":special_title(False),
 "titleSubtitle":special_subtitle(),"crestDark":crest_dark(),"crestMetal":crest_metal(),"crestPeak":crest_peak()})
title_base=26+len(cart_groups)+16
studio_layers=[("studioText",title_base),("studioLines",title_base+2)]
skyrim_layers=[("crestDark",title_base+1),("crestMetal",title_base+2),("crestPeak",title_base),("titleShadow",title_base+1),("titleMain",title_base),("titleSubtitle",title_base+3),("optimizationStamp",title_base+4),("optimizationStampDry",title_base+5)]
for name,layers in (("liveStudio",studio_layers),("liveSkyrim",skyrim_layers),("studioPreview",studio_layers),("skyrimPreview",skyrim_layers)):
    glyphs[name]=TTGlyphPen(None).glyph();colr[name]=list(layers)
# A pulse fade in and out for both title cards. Reuse the cart's palette alpha.
for j in range(16):
    p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((1,0));p.lineTo((1,1));p.lineTo((0,1));p.closePath();g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)+set_(4,op('MPPEM'))
    a+=set_(18,r(18)+sub(push(16384),r(18))+op('MIN'))
    low=round(16384*.24*j/16);high=round(16384*.24*(j+1)/16)
    a+=r(18)+push(low)+op('GTEQ')+r(18)+push(high)+op('LT')+op('AND')+op('IF')
    for i,signs in ((1,(0,1,1,0)),(0,(0,0,1,1))):
        a+=[f'SVTCA[{i}]']
        for k,sign in enumerate(signs):a+=push(k)+(scale(r(4),64) if sign else push(0))+op('SCFS')
    a+=op('EIF');g.program=make_program(a);name=f'titleFade{j}';glyphs[name]=g
    for target in ("liveStudio","liveSkyrim"):colr[target].append((name,26+len(cart_groups)+j))
# Both the attack and approach share the original town mesh functions.
screen_palette=[];new_colors={}
scene_color_base=26+len(cart_groups)+16+6
for fn,quads,clipped in scene_defs:
    if clipped:
        from fontTools.ttLib.tables._g_l_y_f import Glyph,GlyphCoordinates
        from array import array
        g=Glyph();g.numberOfContours=len(quads);g.coordinates=GlyphCoordinates([(0,0)]*(10*len(quads)));g.endPtsOfContours=[10*i+9 for i in range(len(quads))];g.flags=array('B',[1]*(10*len(quads)));g.program=make_program([])
        glyphs[f'meshScene{fn}']=g
    else:
        p=TTGlyphPen(None)
        for q in quads:
            p.moveTo((20,20));p.lineTo((21,20));p.lineTo((21,21));p.lineTo((20,21));p.closePath()
        glyphs[f'meshScene{fn}']=p.glyph()
# Shared native interpolation. Eight channels of 258 world-space control values.
pose_base=4112;pose_stride=258
pose_fn=scene_first+len(scene_defs)
f+=push(pose_fn)+op('FDEF')+wr(6190)
f+=set_(6191,add(r(6190),r(19)))
f+=set_(6192,add(r(19),push(1))+r(6190)+op('ADD'))
f+=add(r(6191)+op('RS'),mul(sub(r(6192)+op('RS'),r(6191)+op('RS')),r(6193)))+op('ENDF')
def pose_value(i):return push(pose_base+pose_stride*i,pose_fn)+op('CALL')
# One shared camera setup routine, entered only for a live layer. This
# replaces duplicated setup instructions in thousands of material glyphs.
camera_fn=pose_fn+1
f+=push(camera_fn)+op('FDEF')+set_(19,mul(r(18)+op('FLOOR'),push(1)))+set_(6193,sub(r(18),r(18)+op('FLOOR')))
pose_slots=((1556,0),(1557,1),(1558,2),(0,3),(1,4),(2,5),(3,6),(6199,7))
f+=r(6380)+r(18)+op('EQ')+op('IF')
for i,j in pose_slots:f+=set_(i,r(6381+j))
f+=op('ELSE')
for i,j in pose_slots:f+=set_(i,pose_value(j))
f+=op('EIF')+set_(17,push(320))+set_(3495,push(0))+set_(3510,push(0))+op('ENDF')
# Invisible placeholder for the caption, even after native dialogue ends.
from fontTools.ttLib.tables._g_l_y_f import Glyph,GlyphCoordinates
from array import array
capN=len(next(g[2] for g in cart_groups if g[0]=='caption'))
g=Glyph();g.numberOfContours=capN;g.coordinates=GlyphCoordinates([(0,0)]*(4*capN));g.endPtsOfContours=[4*i+3 for i in range(capN)];g.flags=array('B',[1]*(4*capN));g.program=make_program([]);glyphs['meshContinuousCaption']=g
def continuous_glyph(motion,quads,lo,hi,near=28,far=6000):
    if motion=='caption':
        idx=next(i for i,g in enumerate(cart_groups) if g[0]=='caption');fn=cart_first+idx;base='meshContinuousCaption'
    else:fn=scene_meshes[True,tuple(quads)];base=f'meshScene{fn}'
    p=TTGlyphPen({base:None});p.addComponent(base,(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=r(18)+push(round(lo*16384))+op('GTEQ')+r(18)+push(round(hi*16384))+op('LTEQ')+op('AND')+op('IF')
    a+=push(camera_fn)+op('CALL')+set_(6221,push(near))+set_(6222,push(far))
    if motion=='caption':
        for i,v in ((1556,0),(1557,0),(1558,0),(0,64),(1,0),(2,64),(3,0),(17,0)):a+=set_(i,push(v))
    if motion=='cart':
        for i,v in ((3510,1),(3511,64),(3512,0),(3513,0),(3514,0),(3516,64)):a+=set_(i,push(v))
        a+=set_(3515,r(6199))+set_(3513,mul(sub(r(18),push(5400))+push(0)+op('MAX'),push(3))+push(46)+op('MIN'))
    if motion.startswith(('horseLeg:','wheel:')):
        kind,xx,yy,zz,phase=motion.split(':');xx,yy,zz,phase=map(int,(xx,yy,zz,phase))
        for i,v in ((3510,2),(3514,yy),(3516,64)):a+=set_(i,push(v))
        shift=mul(sub(r(18),push(5400))+push(0)+op('MAX'),push(3))+push(46)+op('MIN')
        a+=set_(3513,add(push(xx),shift))+set_(3515,add(push(zz),r(6199)))
        # The distance travelled turns wheel spokes and drives the horse gait.
        stride=80 if kind=='horseLeg' else 157
        a+=set_(6370,add(div(mul(add(r(6199),push(910)),push(256)),push(stride)),push(phase)))
        a+=set_(6370,sub(r(6370),mul(div(r(6370),push(256))+op('FLOOR'),push(256))))
        a+=r(6370)+push(0)+op('LT')+op('IF')+set_(6370,add(r(6370),push(256)))+op('EIF')
        a+=set_(3512,add(r(6370),push(276))+op('RS'))
        if kind=='horseLeg':
            a+=set_(3512,mul(r(3512),push(16)))
            a+=r(18)+push(round(.425*16384))+op('GTEQ')+op('IF')+set_(3512,push(0))+op('EIF')
            a+=set_(3511,sub(push(64),mul(mul(r(3512),r(3512)),push(32))))
        else:a+=set_(3511,add(r(6370),push(20))+op('RS'))
    if motion in ('dragon','wingL','wingR'):
        for i,v in ((3510,1),(3511,64),(3512,0),(3516,64)):a+=set_(i,push(v))
        # Fly overhead left to right; native time controls position and wing rotation.
        a+=set_(3513,sub(div(mul(sub(r(18),push(7373)),push(540)),push(5407)),push(270)))
        a+=set_(3514,add(push(225),mul(wave(scale(r(19),2)),push(14))))
        a+=set_(3515,sub(push(1660),div(mul(sub(r(18),push(7373)),push(85)),push(5407))))
        if motion in ('wingL','wingR'):
            a+=set_(3511,add(r(19),push(3600))+op('RS'))+set_(3512,add(r(19),push(3856))+op('RS')+(op('NEG') if motion=='wingR' else []))
    if motion.startswith('particle'):
        i=int(motion[8:]);birth=round((.515+i*(.0625/24))*16384)
        # 24 emitter lanes are recycled every three seconds. The native
        # interpreter finds the true spawn time and the moving dragon's mouth.
        # Each lane integrates an independent ballistic trajectory; emissions
        # cease after the attack rather than being abruptly deleted midflight.
        a+=set_(6196,add(push(birth),scale(div(sub(r(18),push(birth)),push(1024))+op('FLOOR'),16)))
        a+=r(6196)+r(18)+op('GT')+op('IF')+set_(6196,sub(r(6196),push(1024)))+op('EIF')
        a+=set_(6194,div(mul(sub(r(18),r(6196)),push(3072)),push(16384)))
        a+=set_(6195,mul(r(6194),r(6194)))
        a+=r(6196)+push(round(.705*16384))+op('LTEQ')+r(6194)+push(192)+op('LTEQ')+op('AND')+op('IF')
        for j,v in ((3510,1),(3511,64),(3512,0),(3516,64)):a+=set_(j,push(v))
        a+=set_(6197,sub(div(mul(sub(r(6196),push(7373)),push(540)),push(5407)),push(270)))
        a+=set_(6198,sub(push(1530),div(mul(sub(r(6196),push(7373)),push(85)),push(5407))))
        a+=set_(3513,add(r(6197),mul(r(6194),push((i%7-3)*14))))
        a+=set_(3514,sub(sub(add(push(227),mul(wave(scale(mul(r(6196)+op('FLOOR'),push(1)),2)),push(14))),mul(r(6194),push(14))),mul(r(6195),push(28)))+push(-75)+op('MAX'))
        a+=set_(3515,sub(r(6198),mul(r(6194),push(36+i%4*9))))
        a+=set_(3516,add(push(36),mul(r(6194),push(14)))+push(78)+op('MIN'))
        # Contact with the street: shrink to a hot ember at ground level.
        a+=r(3514)+push(-75)+op('LTEQ')+op('IF')+set_(3516,push(24))+op('EIF')
    # Conservative camera-space sphere/frustum rejection. No time-based
    # disappearance of static objects; world geometry stays in the font.
    from math import ceil,sqrt
    mins=[min(v[j] for q in quads for v in q) for j in range(3)]
    maxs=[max(v[j] for q in quads for v in q) for j in range(3)]
    center=[round((u+v)/2) for u,v in zip(mins,maxs)]
    rad=ceil(sqrt(sum(max(abs(u-c),abs(v-c))**2 for u,v,c in zip(mins,maxs,center))))+6
    if motion.startswith('particle'):rad=rad*2
    a+=push(*center,clipquad_fn-5)+op('CALL')
    a+=add(r(13),push(rad))+push(near)+op('GTEQ')+sub(r(13),push(rad))+push(far)+op('LTEQ')+op('AND')
    for j in (9,11):a+=r(j)+op('ABS')+add(mul(r(13),push(40)),push(round(rad*1.7)))+op('LTEQ')+op('AND')
    a+=op('IF')+set_(4,op('MPPEM'))+push(fn)+op('CALL')+op('EIF')
    if motion.startswith('particle'):a+=op('EIF')
    a+=op('EIF');g.program=make_program(a);return g
def scene_glyph(scene,motion,quads):
    fn=scene_meshes[False,tuple(quads)];base=f'meshScene{fn}';p=TTGlyphPen({base:None});p.addComponent(base,(1,0,0,1,0,0));g=p.glyph()
    a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)
    a+=set_(19,mul(r(18),push(1))+push(255)+op('MIN'))
    for i,v in enumerate((64,0,64,0)):a+=set_(i,push(v))
    for i in (1556,1557,3495,3510):a+=set_(i,push(0))
    a+=set_(1558,mul(add(r(19),push(276))+op('RS'),push(4)))
    if scene=='liveHelgen':
        a+=set_(17,div(mul(r(18),push(1100)),push(16384)))
    elif scene=='liveEscape':
        a+=set_(17,div(mul(r(18),push(1150)),push(16384)))
        a+=set_(1556,mul(add(r(19),push(276))+op('RS'),push(12)))
    else: # Dragon attack in the square. Camera looks slightly upward.
        a+=set_(17,push(950))+set_(3,push(10))
        a+=r(18)+push(5700)+op('GT')+op('IF')
        a+=set_(1556,mul(wave(scale(r(19),3)),push(14)))+set_(1558,mul(wave(scale(r(19),2)),push(9)))+op('EIF')
        if motion in ('dragon','wingL','wingR','fire'):
            a+=set_(3510,push(1))+set_(3511,push(64))+set_(3512,push(0))+set_(3516,push(64))
            a+=set_(3513,sub(div(mul(r(18),push(450)),push(16384)),push(225)))
            a+=set_(3514,add(push(190),mul(add(r(19),push(276))+op('RS'),push(24))))
            a+=set_(3515,sub(push(1250),div(mul(r(18),push(160)),push(16384))))
            if motion in ('wingL','wingR'):
                a+=set_(3511,add(r(19),push(3600))+op('RS'))
                a+=set_(3512,add(r(19),push(3856))+op('RS')+(op('NEG') if motion=='wingR' else []))
            if motion=='fire':
                # Native time-limited flame growth and decay.
                lo=mul(sub(r(18),push(4200))+push(0)+op('MAX'),push(1))
                hi=mul(sub(push(13700),r(18))+push(0)+op('MAX'),push(1))
                a+=set_(3516,lo+hi+op('MIN')+push(64)+op('MIN'))
    a+=set_(4,op('MPPEM'))
    if motion=='burning':a+=r(18)+push(6200)+op('GT')+op('IF')+push(fn)+op('CALL')+op('EIF')
    else:a+=push(fn)+op('CALL')
    g.program=make_program(a);return g
for scene,models in cinematic_scenes.items():
    if scene=='liveContinuous':
        glyphs[scene]=TTGlyphPen(None).glyph();colr[scene]=[]
        from visibility import possible,CHUNKS
        visibility_cache={};visibility_layers=[]
        # Background gradient and true polygon depth slices. All geometry and
        # slice classification take place in the interpreter, not the player.
        skycolors=['#A4B4BB','#97A9B9','#899DB5','#7B92AE','#7187A6','#687DA0','#607397','#576990']
        for i,color in enumerate(skycolors):
            if color not in new_colors:new_colors[color]=scene_color_base+len(screen_palette);screen_palette.append(color)
            p=TTGlyphPen(None);polygon(p,(0,i*128),(1024,i*128),(1024,(i+1)*128),(0,(i+1)*128));name=f'continuousSky{i}';glyphs[name]=p.glyph();colr[scene].append((name,new_colors[color]))
        background=[g for g in continuous_groups if g[1]=='background'];solid=[g for g in continuous_groups if g[1] not in ('background','caption')];captions=[g for g in continuous_groups if g[1]=='caption']
        def layer(g,near,far,tag):
            name,motion,color,quads,lo,hi=g
            if color not in new_colors:new_colors[color]=scene_color_base+len(screen_palette);screen_palette.append(color)
            lname=f'{scene}.{tag}.{name}';glyphs[lname]=continuous_glyph(motion,quads,lo,hi,near,far);colr[scene].append((lname,new_colors[color]));visibility_layers.append((g,near,far,(lname,new_colors[color])))
        for i,g in enumerate(background):layer(g,28,6000,f'background{i}')
        bounds=[28,60,105,165,240,340,470,660,930,1400,2200,6000]
        for z in reversed(range(len(bounds)-1)):
            for i,g in enumerate(solid):layer(g,bounds[z],bounds[z+1]+3,f'z{z}_{i}')
        for i,g in enumerate(captions):layer(g,28,6000,f'caption{i}')
        for j in range(16):
            # Native open/close fade on the continuous take, not a scene cut.
            p=TTGlyphPen(None);p.moveTo((0,0));p.lineTo((1,0));p.lineTo((1,1));p.lineTo((0,1));p.closePath();g=p.glyph()
            a=push(4,3)+op('INSTCTRL')+op('GETVARIATION')+wr(18)+set_(4,op('MPPEM'))
            a+=set_(18,r(18)+sub(push(16384),r(18))+op('MIN'))
            low=round(16384*.065*j/16);high=round(16384*.065*(j+1)/16)
            a+=r(18)+push(low)+op('GTEQ')+r(18)+push(high)+op('LT')+op('AND')+op('IF')
            for axis,signs in ((1,(0,1,1,0)),(0,(0,0,1,1))):
                a+=[f'SVTCA[{axis}]']
                for k,sign in enumerate(signs):a+=push(k)+(scale(r(4),64) if sign else push(0))+op('SCFS')
            a+=op('EIF');g.program=make_program(a);name=f'continuousFade{j}';glyphs[name]=g;colr[scene].append((name,26+len(cart_groups)+j))
        # The full unsplit reference remains available as E10F. Playback uses
        # equivalent conservative draw lists, always with the SAME global phase.
        for k in range(CHUNKS):
            name=f'liveContinuousChunk{k}';glyphs[name]=TTGlyphPen(None).glyph()
            colr[name]=colr[scene][:8]+[layer for g,near,far,layer in visibility_layers if possible(g,k,near,far,visibility_cache)]+colr[scene][-16:]
        print('layers full',len(colr[scene]),'chunk range',min(len(colr[f'liveContinuousChunk{k}']) for k in range(CHUNKS)),max(len(colr[f'liveContinuousChunk{k}']) for k in range(CHUNKS)))
        continue
    glyphs[scene]=scene_glyph(scene,models[0][1],models[0][3]);colr[scene]=[]
    for i,(name,motion,color,quads) in enumerate(models):
        if color not in new_colors:
            new_colors[color]=scene_color_base+len(screen_palette);screen_palette.append(color)
        lname=f'{scene}.color{i}';glyphs[lname]=scene_glyph(scene,motion,quads);colr[scene].append((lname,new_colors[color]))
    for j in range(16):colr[scene].append((f'titleFade{j}',26+len(cart_groups)+j))
# A still end card specifically requested by the user. Original generated
# pixel-art parody is quantized to indexed colors, then vectorized into actual
# TrueType contours in COLR palette layers. The host never loads this image.
from PIL import Image
art=Image.open(Path(__file__).parent/'assets'/'ending-art-indexed.png')
assert art.mode=='P'
aw,ah=art.size;px=art.load();rgb=art.getpalette()
end_palette=[];end_layers=[]
end_base=scene_color_base+len(screen_palette)
def merge_runs(color):
    active={};rects=[]
    for yy in range(ah):
        spans=[];x=0
        while x<aw:
            if px[x,yy]!=color:x+=1;continue
            start=x
            while x<aw and px[x,yy]==color:x+=1
            spans.append((start,x))
        present=set(spans)
        for span in list(active):
            if span not in present:
                rects.append((span[0],active.pop(span),span[1],yy))
        for span in spans:
            if span not in active:active[span]=yy
    for span,y0 in active.items():rects.append((span[0],y0,span[1],ah))
    return rects
for color in sorted({v for _,v in art.getcolors()}):
    p=TTGlyphPen(None)
    for x0,y0,x1,y1 in merge_runs(color):
        X0=max(0,round(x0*1024/aw)-1);X1=min(1024,round(x1*1024/aw)+1)
        Y0=max(0,round((ah-y1)*1024/ah)-1);Y1=min(1024,round((ah-y0)*1024/ah)+1)
        polygon(p,(X0,Y0),(X1,Y0),(X1,Y1),(X0,Y1))
    name=f'endColor{color}';glyphs[name]=p.glyph()
    end_layers.append((name,end_base+len(end_palette)))
    end_palette.append(tuple(rgb[3*color+i]/255 for i in range(3))+(1,))
# Caption is ordinary vector typography in the same font, not a bitmap overlay.
for name,x,y,color in (('endingShadow',112,920,title_base+1),('endingText',110,924,title_base)):
    p=TTGlyphPen(None);type_to(p,"Buy Skyrim please",660,y,dx=x,tracking=60);glyphs[name]=p.glyph();end_layers.append((name,color))
glyphs['liveEnding']=TTGlyphPen(None).glyph();colr['liveEnding']=end_layers+[(f'fade{j}',26+len(cart_groups)+j) for j in range(16)]
names=list(glyphs)
fb=FontBuilder(1024,isTTF=True)
fb.setupGlyphOrder(names)
fb.setupCharacterMap({32:'space',48:'control',**{ord(c):'frame'+c for c in chars},**{0xE000+i:f'city{i}' for i in range(32)},**{ord(str(i)):f'city{round((i-1)*31/8)}' for i in range(1,10)},0xE100:'liveText',0xE101:'liveTorus',0xE102:'liveCity',0xE104:'liveStars',0xE105:'liveTunnel',ord('*'):'liveStars',ord('/'):'liveTunnel',0xE103:'livePlasma',ord('!'):'livePlasma',0xE106:'liveCube',ord('%'):'liveCube',0xE107:'liveCart',ord('@'):'cartPreview',0xE108:'liveStudio',0xE109:'liveSkyrim',ord('#'):'studioPreview',ord('$'):'skyrimPreview',0xE10B:'liveHelgen',0xE10C:'liveDragon',0xE10D:'liveEscape',0xE10E:'liveEnding',0xE10F:'liveContinuous',**{0xE120+k:f'liveContinuousChunk{k}' for k in range(24)}})
fb.setupGlyf(glyphs)
from fontTools.colorLib.builder import buildCOLR,buildCPAL
fb.font['COLR']=buildCOLR(colr,version=0,glyphMap=fb.font.getReverseGlyphMap())
palette=['#2D569A','#6CA8EB','#C9FAFF','#EE60C5','#7544ED','#61ABFF','#66FFE0','#41C9F9','#FFB34D','#F35A9E','#D8EBFF','#80A8FC','#C192FF','#45FFCC','#1C0D44','#4B28A6','#B83EAE','#F66F73','#FFD071','#FFFAAB','#0E5782','#7CF4F5','#9C1979','#FF98D8','#AF6E0E','#FFDA75','#536B9B','#ECF4FF','#B5CCD8','#304D3D','#97866D','#684D32','#274F3E','#518D5A','#573B26','#A77B4C','#37343E','#4C586C','#758DA2','#E1B78C','#705037','#302C31','#FFF7CB']
def rgba(h):return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))+(1,)
fb.font['CPAL']=buildCPAL([[rgba(h) for h in palette]+[(0,0,0,1-j/16) for j in range(16)]+[rgba(h) for h in ('#E5F1F7','#273142','#B1C8DC','#E4BE77','#C05D49','#000000')]+[rgba(h) for h in screen_palette]+end_palette])
fixed={n for n in ("studioText","studioLines","titleShadow","titleMain","titleSubtitle","crestDark","crestMetal","crestPeak","optimizationStamp","optimizationStampDry")}
fb.setupHorizontalMetrics({n:(1024,fb.font['glyf'][n].xMin if n in fixed or n.startswith('endColor') or n in ('endingShadow','endingText') else 0) for n in names})
fb.setupHorizontalHeader(ascent=1024,descent=0)
fb.setupNameTable({'familyName':'Sadie Demoscene','styleName':'Regular','uniqueFontIdentifier':'SadieDemosceneNative1','fullName':'Sadie Demoscene','psName':'SadieDemoscene','copyright':'Title lettering derived from DejaVu Serif, copyright (c) 2003 Bitstream, Inc. DejaVu changes public domain. See DEJAVU-LICENSE.txt.','licenseDescription':(Path(__file__).parent/'assets'/'DEJAVU-LICENSE.txt').read_text().split('Files: debian/*')[0]})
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
for i,pose in enumerate(camera_track):
    for base,v in zip((1600,1856,2112,2368,2624,2880,3136),pose):
        pr+=set_(base+i,push(v))
for i in range(256):
    a=.65*sin(tau*3*i/256)
    pr+=set_(3600+i,push(round(64*cos(a))))+set_(3856+i,push(round(64*sin(a))))
for i in range(258):
    for j,v in enumerate(continuous_pose(min(i,256)/256)):pr+=set_(pose_base+pose_stride*j+i,push(v))
# Cache camera pose once when the native interpreter prepares the font at
# the new Time axis. Reuse across hundreds of native color layers.
pr+=op('GETVARIATION')+wr(6380)+set_(19,mul(r(6380)+op('FLOOR'),push(1)))+set_(6193,sub(r(6380),r(6380)+op('FLOOR')))
for j in range(8):pr+=set_(6381+j,pose_value(j))
prep=newTable('prep');prep.program=make_program(pr);fb.font['prep']=prep
fb.setupMaxp()
fp=newTable('fpgm');fp.program=make_program(f);fb.font['fpgm']=fp
maxp=fb.font['maxp'];maxp.maxStackElements=128;maxp.maxStorage=6400;maxp.maxFunctionDefs=scene_first+len(scene_defs)+2;maxp.maxSizeOfInstructions=8192
# Grid fitting on for all font sizes.
from fontTools.ttLib.tables._g_a_s_p import table__g_a_s_p
gasp=newTable('gasp');gasp.gaspRange={65535:0x000F};fb.font['gasp']=gasp
fb.font.recalcTimestamp=False
fb.font['head'].created=fb.font['head'].modified=3880992000
fb.save(OUT/'sadie-demo.ttf')
print(OUT/'sadie-demo.ttf', (OUT/'sadie-demo.ttf').stat().st_size)
