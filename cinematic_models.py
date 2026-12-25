"""Original polygonal fantasy-town, dragon, and escape scene meshes.
All coordinates are object-space; no projection or rendered frames here.
"""
from math import sin,cos,tau
import random

AXES=[((0,0,1),(1,0,0),(0,1,0)),((0,0,-1),(1,0,0),(0,-1,0)),((1,0,0),(0,1,0),(0,0,1)),((-1,0,0),(0,1,0),(0,0,-1)),((0,1,0),(0,0,1),(1,0,0)),((0,-1,0),(0,0,1),(-1,0,0))]
def tri(dst,a,b,c):dst.append((a,b,c,c))
def quad(dst,a,b,c,d):dst.append((a,b,c,d))
def box(cx,cy,cz,hx,hy,hz,dst,shade=None,tiles=1):
    dims=(hx,hy,hz);center=(cx,cy,cz)
    for n,u,v in AXES:
        r=next(i for i in range(3) if n[i]);ui=next(i for i in range(3) if u[i]);vi=next(i for i in range(3) if v[i])
        h=dims[r];hu=dims[ui];hv=dims[vi]
        def pt(a,b):return tuple(round(center[i]+h*n[i]+a*u[i]+b*v[i]) for i in range(3))
        for j in range(tiles):
            for k in range(tiles):
                a=-hu+2*hu*k/tiles;b=-hv+2*hv*j/tiles;aa=a+2*hu/tiles;bb=b+2*hv/tiles
                g=shade if shade is not None and ((j+k)%2 or n[1]<0) else dst
                quad(g,pt(a,b),pt(aa,b),pt(aa,bb),pt(a,bb))
def decal(dst,axis,sign,cx,cy,cz,w,h):
    if axis=='z':q=((cx-w,cy-h,cz),(cx-w,cy+h,cz),(cx+w,cy+h,cz),(cx+w,cy-h,cz));reverse=sign>0
    else:q=((cx,cy-h,cz-w),(cx,cy-h,cz+w),(cx,cy+h,cz+w),(cx,cy+h,cz-w));reverse=sign>0
    dst.append(tuple(tuple(round(i) for i in pt) for pt in (q[::-1] if reverse else q)))
def roof(x,y,z,w,d,h,roofGroup,dark):
    a=(x-w,y,z-d);b=(x+w,y,z-d);c=(x+w,y,z+d);e=(x-w,y,z+d)
    p=(x,y+h,z-d);q=(x,y+h,z+d)
    tri(roofGroup,a,p,b);tri(roofGroup,e,c,q)
    quad(roofGroup,a,e,q,p);quad(dark,b,p,q,c)
# Keep the crowd outside the dismount corridor. World-space centers.
TOWN_PEOPLE=((-165,910),(156,960),(-145,1100),(146,1160),(102,1230))

def traveler_head():
    """A single closed convex head shell, split into skin/hair material
    patches. No nested overlapping hair boxes or internal faces."""
    skin=[];hair=[]
    grid=((-21,-16,16,21),(33,51,73,85),(-32,-24,4))
    for normal,u,v in AXES:
        axis=next(i for i in range(3) if normal[i])
        ui=next(i for i in range(3) if u[i])
        vi=next(i for i in range(3) if v[i])
        coords=grid[axis];fixed=coords[-1] if normal[axis]>0 else coords[0]
        ug=grid[ui][::u[ui]];vg=grid[vi][::v[vi]]
        for a,b in zip(ug,ug[1:]):
            for c,d in zip(vg,vg[1:]):
                def pt(x,y):
                    q=[0,0,0];q[axis]=fixed;q[ui]=x;q[vi]=y
                    return tuple(q)
                q=(pt(a,c),pt(b,c),pt(b,d),pt(a,d))
                x,y,z=(sum(p[i] for p in q)/4 for i in range(3))
                # Hairline across the temple/crown, plus sides and back,
                # all part of the same surface. Eyes remain on the face.
                covered=(y>=73 or
                    (y>=51 and ((axis==0 and z>=-24) or
                                (axis==2 and (normal[2]>0 or abs(x)>16)))))
                (hair if covered else skin).append(q)
    return skin,hair

def town(inside=False,include_houses=True):
    groups=[]
    def g(name,motion,color):
        arr=[];groups.append((name,motion,color,arr));return arr
    sky=g('mountain','world','#536B9B');snow=g('snow','world','#DAEDF5')
    grass=g('ground','world','#3B5041');road=g('street','world','#878782')
    stone=g('stone','world','#73818B');stone2=g('stoneShade','world','#56646C')
    wood=g('wood','world','#574035');plaster=g('plaster','world','#B19D83')
    roofs=g('roof','world','#693F42');roofdark=g('roofShade','world','#432C31')
    flag=g('banner','world','#8C383A');gold=g('accent','world','#D1AA65')
    people=g('travelers','world','#536477');faces=g('faces','world','#D6AD86');glass=g('windows','world','#405363');trim=g('timberTrim','world','#46372E');roofline=g('roofRidge','world','#A37758')
    for i in range(9):
        x=-800+i*190;z=1900+(i%2)*100
        tri(sky,(x-200,-90,z),(x,200+i%3*130,z),(x+220,-90,z))
    tri(sky,(-550,-90,1800),(280,780,1800),(850,-90,1800))
    tri(snow,(-30,405,1798),(280,780,1798),(510,440,1798))
    for z in range(-80,1540,100):
        quad(grass,(-420,-94,z),(-420,-94,z+100),(-82,-94,z+100),(-82,-94,z))
        quad(grass,(82,-94,z),(82,-94,z+100),(420,-94,z+100),(420,-94,z))
        for j in range(4):
            x=-80+j*40
            quad(road,(x,-93,z),(x,-93,z+100),(x+40,-93,z+100),(x+40,-93,z))
    # Stone gate and crenellated towers, a genuinely open central arch.
    for side in (-1,1):
        box(side*235,40,520,56,135,60,stone,stone2,3)
        box(side*235,178,520,65,12,68,stone2,stone,2)
        for dx in (-48,0,48):
            for dz in (-50,50):box(side*235+dx,200,520+dz,11,20,10,stone,stone2)
        box(side*345,0,520,62,95,34,stone,stone2,3)
    # Gate upper arch as angled lintel sections leaving central passage.
    box(0,116,520,180,22,34,stone,stone2,3)
    box(-165,71,520,15,32,34,stone2,stone)
    box(165,71,520,15,32,34,stone2,stone)
    for side in (-1,1):
        # Burgundy flags on the approach side.
        box(side*235,95,458,20,45,3,flag)
        box(side*235,90,454,8,12,1,gold)
    # Village houses and square beyond the gate.
    for j in range(4 if include_houses else 0):
        for side in (-1,1):
            x=side*(222+(j%2)*28);z=720+j*175
            box(x,-18,z,57,75,66,plaster,wood,2)
            roof(x,57,z,68,76,58,roofs,roofdark)
            box(x,-47,z-67,18,46,2,wood)
            for dx in (-31,31):
                decal(wood,'z',-1,x+dx,3,z-67,11,15)
                decal(glass,'z',-1,x+dx,3,z-69,7,11)
                decal(trim,'z',-1,x+dx,3,z-71,1,11);decal(trim,'z',-1,x+dx,3,z-71,7,1)
            # Visible timber framing on all four walls and a ridge on the roof.
            for dz in (-66,66):
                decal(trim,'z',1 if dz>0 else -1,x,-69,z+dz*1.03,59,4);decal(trim,'z',1 if dz>0 else -1,x,45,z+dz*1.03,59,4)
                for dx in (-54,54):decal(trim,'z',1 if dz>0 else -1,x+dx,-19,z+dz*1.03,4,74)
            for dx in (-57,57):
                decal(trim,'x',1 if dx>0 else -1,x+dx*1.03,-69,z,67,4);decal(trim,'x',1 if dx>0 else -1,x+dx*1.03,45,z,67,4)
                # Side windows face the street as well as the front.
                decal(wood,'x',1 if dx>0 else -1,x+dx*1.04,8,z,16,17);decal(glass,'x',1 if dx>0 else -1,x+dx*1.09,8,z,11,12)
                decal(trim,'x',1 if dx>0 else -1,x+dx*1.12,8,z,1,12);decal(trim,'x',1 if dx>0 else -1,x+dx*1.12,8,z,11,1)
            box(x,116,z,4,3,77,roofline)
    # Simple figures in the square: original uniform silhouettes, no game assets.
    for i,(x,z) in enumerate(TOWN_PEOPLE):
        box(x,-48,z,12,32,9,people)
        box(x,-9,z,10,11,10,faces)
        box(x-8,-82,z,5,12,6,wood);box(x+8,-82,z,5,12,6,wood)
    return groups
def houses():
    """Closed, individually ordered houses. No material-wide checkerboard
    wall layers shared by different buildings. Thin trim has outward normals
    and cannot show through a wall viewed from behind."""
    groups=[]
    for j in reversed(range(4)):
        for side in (-1,1):
            x=side*(222+(j%2)*28);z=720+j*175;tag=f'house{j}{"L" if side<0 else "R"}'
            def g(part,col):
                q=[];groups.append((tag+part,'world',col,q));return q
            # Body is an actual closed convex box. Use distinct material
            # only for the different outward normals, not checker fragments.
            foundation=g('foundation','#6D706B');box(x,-85,z,59,10,68,foundation)
            face=g('frontBack','#C1AD90' if j%2==0 else '#B5AC95');sidewall=g('sideWalls','#A59176' if j%2==0 else '#9D9983')
            body=[];box(x,-16,z,57,72,66,body)
            for q in body:
                (sidewall if len({v[0] for v in q})==1 else face).append(q)
            rooflight=g('roof','#754B45' if j%2==0 else '#65534B');roofshade=g('roofShade','#4B3434')
            roof(x,56,z,68,77,58,rooflight,roofshade)
            ridge=g('ridge','#A37C5B');box(x,114,z,4,3,78,ridge)
            beams=g('beams','#544239');door=g('door','#6C4E36');window=g('windows','#405A72');mullion=g('mullions','#3C302A')
            for sign in (-1,1):
                zb=z+sign*67
                for yy in (-70,9,49):decal(beams,'z',sign,x,yy,zb,57,3)
                for dx in (-54,0,54):decal(beams,'z',sign,x+dx,-16,zb,3,72)
                # Entrance on the forward-facing facade, contrasting lintel.
                decal(door,'z',sign,x,-48,zb+sign*2,16,39)
                decal(mullion,'z',sign,x,-10,zb+sign*3,18,3)
                for dx in (-33,33):
                    decal(beams,'z',sign,x+dx,17,zb+sign*2,12,16)
                    decal(window,'z',sign,x+dx,17,zb+sign*4,9,12)
                    decal(mullion,'z',sign,x+dx,17,zb+sign*5,1,12);decal(mullion,'z',sign,x+dx,17,zb+sign*5,9,1)
                xb=x+sign*58
                for yy in (-70,9,49):decal(beams,'x',sign,xb,yy,z,66,3)
                for dz in (-63,0,63):decal(beams,'x',sign,xb,-16,z+dz,3,72)
                for dz in (-29,29):
                    decal(beams,'x',sign,xb+sign*2,17,z+dz,15,16)
                    decal(window,'x',sign,xb+sign*4,17,z+dz,11,12)
                    decal(mullion,'x',sign,xb+sign*5,17,z+dz,1,12);decal(mullion,'x',sign,xb+sign*5,17,z+dz,11,1)
    return groups
def dragon():
    groups=[]
    def g(name,motion,color):
        arr=[];groups.append((name,motion,color,arr));return arr
    dark=g('dragonBody','dragon','#392E37');scale=g('dragonScale','dragon','#745258')
    horns=g('horns','dragon','#DBC6A1');eye=g('eyes','dragon','#F7AE4F')
    wl=g('wingLeft','wingL','#703542');wr=g('wingRight','wingR','#8C4350')
    ribsL=g('leftRibs','wingL','#30262E');ribsR=g('rightRibs','wingR','#30262E')
    fire=g('fire','fire','#F67A24');core=g('fireCore','fire','#FFDE7A')
    # Long stylized dragon: body, head, snout, tapered tail, four feet.
    box(0,0,0,40,24,60,dark,scale,2)
    box(0,10,-65,21,20,28,scale,dark,2)
    box(0,18,-98,26,16,23,dark,scale,2)
    box(0,7,-125,24,8,17,scale,dark)
    for side in (-1,1):
        tri(horns,(side*17,28,-89),(side*29,61,-75),(side*7,28,-76))
        box(side*18,22,-111,4,4,2,eye)
        for z in (-35,35):box(side*33,-30,z,8,20,10,dark)
    for j in range(5):
        z=66+j*29
        box(j*3,3-j*2,z,max(5,22-j*4),max(4,12-j*2),18,dark,scale)
    # Membrane triangles and angular bone-like ribs, both wings flap natively.
    for side,dst,ribs in ((-1,wl,ribsL),(1,wr,ribsR)):
        a=(side*25,12,-38);b=(side*96,60,-55);c=(side*180,18,-14);d=(side*124,-10,43);e=(side*68,5,56)
        for tri_ in ((a,b,c),(a,c,d),(a,d,e)):
            # Explicit two-sided polygon since a wing membrane is translucent thin mesh.
            tri(dst,*tri_);tri(dst,tri_[0],tri_[2],tri_[1])
        for x,y,z0 in ((side*60,28,-45),(side*100,44,-35),(side*140,24,-20)):
            box(x,y,z0,22,3,4,ribs)
    # Splayed flame wedges aimed down and forward; native time controls size.
    for j in range(14):
        xx=((j*29)%43)-21;zz=-125-j*9;yy=-5-j*6
        tri(fire,(xx-12,yy,zz),(xx,yy-24,zz-35),(xx+12,yy,zz))
        tri(fire,(xx-12,yy,zz),(xx+12,yy,zz),(xx,yy-24,zz-35))
        if j<7:
            tri(core,(xx-7,yy,zz-3),(xx,yy-17,zz-25),(xx+7,yy,zz-3))
            tri(core,(xx-7,yy,zz-3),(xx+7,yy,zz-3),(xx,yy-17,zz-25))
    return groups
def burning_town():
    groups=[]
    orange=[];yellow=[];smoke=[]
    groups.extend([('burningRoofs','burning','#DE5529',orange),('roofFlameCore','burning','#FFD070',yellow),('smoke','burning','#776E74',smoke)])
    for side in (-1,1):
        for j in range(3):
            xx=side*(155+j%2*35);zz=900+j*150
            for i in range(3):
                x=xx+(i-1)*27;y=100+(i%2)*18;z=zz+i*8
                tri(orange,(x-22,y,z),(x+7,y+85,z),(x+22,y,z))
                tri(yellow,(x-10,y,z-1),(x+2,y+43,z-1),(x+10,y,z-1))
            for i in range(3):
                yy=180+i*45;w=28+i*9
                tri(smoke,(xx-w,yy,zz+4),(xx+6*(i+1),yy+70,zz+4),(xx+w,yy,zz+4))
    return groups
def escape():
    groups=[]
    def g(name,motion,color):
        arr=[];groups.append((name,motion,color,arr));return arr
    floor=g('floor','escape','#555C59');wall=g('wall','escape','#6C706B')
    wallDark=g('wallShade','escape','#414B4A');timber=g('timber','escape','#5D4434')
    rubble=g('rubble','escape','#969188');ember=g('ember','escape','#D96A25');core=g('hot','escape','#FFCE76')
    exitSky=g('exitSky','escape','#9CC6D7');hill=g('hills','escape','#5E826C')
    # Broken walls on each side and a distant blue exit.
    quad(exitSky,(-225,-90,1450),(-225,320,1450),(225,320,1450),(225,-90,1450))
    tri(hill,(-250,-90,1448),(-30,170,1448),(180,-90,1448));tri(hill,(-70,-90,1447),(155,130,1447),(320,-90,1447))
    for j in range(8):
        z=120+j*155
        quad(floor,(-105,-96,z-80),(-105,-96,z+80),(105,-96,z+80),(105,-96,z-80))
        for side in (-1,1):
            x=side*132
            h=70+(j*47)%105
            box(x,-94+h/2,z,28,round(h/2),72,wall,wallDark,2)
            if j%2==0:box(x,10,z,34,6,76,timber)
    rr=random.Random(876)
    for j in range(22):
        x=rr.randrange(-88,89);z=rr.randrange(150,1240)
        w=rr.randrange(7,18);box(x,-88+w//2,z,w,w//2,w,rubble,wallDark)
    for side in (-1,1):
        for j in range(9):
            z=220+j*125;x=side*(93+j%2*11)
            tri(ember,(x-18,-94,z),(x,-20-j%3*8,z),(x+18,-94,z))
            tri(ember,(x+18,-94,z),(x,-20-j%3*8,z),(x-18,-94,z))
            tri(core,(x-7,-94,z-2),(x,-52,z-2),(x+7,-94,z-2))
            tri(core,(x+7,-94,z-2),(x,-52,z-2),(x-7,-94,z-2))
    return groups
