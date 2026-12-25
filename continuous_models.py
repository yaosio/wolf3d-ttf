"""Object-space assets and authored camera path for a single continuous take.
No projected frame data: native TrueType code interpolates pose and renders it.
"""
from math import sin,cos,pi,tau
from cinematic_models import town,dragon,burning_town,escape,quad,tri,box
# Time, actual eye X Y Z, yaw (degrees), pitch (degrees), cart Z.
POSES=[(0,-320,3,-925,-90,0,-925),(.12,-320,3,-590,-90,0,-590),(.19,-302,4,-380,-73,0,-285),(.26,-164,4,-150,-32,0,115),(.32,0,3,140,0,0,460),(.40,0,3,555,0,0,875),(.45,0,3,680,0,0,960),(.49,-115,-31,850,-22,-4,960),(.53,-72,-25,975,0,2,960),(.59,-40,-25,1100,0,16,960),(.64,-35,-20,1090,-5,24,960),(.70,-26,-22,1160,12,11,960),(.76,-18,-24,1300,3,1,960),(.83,0,-22,1460,0,0,960),(.91,10,-18,1730,0,0,960),(.97,0,-12,1970,0,0,960),(1,0,-12,2000,0,-2,960)]
# Smooth interpolation of authored 3D keys (native stage subsequently interpolates
# between these control points at 14-bit time precision).
def pose(t):
    for a,b in zip(POSES,POSES[1:]):
        if t<=b[0]:
            u=(t-a[0])/(b[0]-a[0]); u=max(0,min(1,u)); w=u*u*(3-2*u)
            v=[a[i]+(b[i]-a[i])*w for i in range(1,7)]
            x,y,z,yaw,pitch,cart=v
            bob=0 if t<.45 else 2*sin(t*2*pi*64)
            return tuple(round(q) for q in (x,z,y+bob,64*cos(yaw*pi/180),64*sin(yaw*pi/180),64*cos(pitch*pi/180),64*sin(pitch*pi/180),cart))
    return pose(1)
def continuous(cart_groups,palette):
    groups=[]
    def add(name,motion,color,quads,lo=0,hi=1):
        if quads:groups.append((name,motion,color,quads,lo,hi))
    # The route really is one road. Forest models from the previous cart scene
    # are placed in that world (a right-handed 90-degree rotation).
    rot=lambda q:tuple((z,y,-x) for x,y,z in q)
    for i,(name,motion,qs) in enumerate(cart_groups):
        if name in ('mountain','snow','snowShade','bark','pineDark','pineLight'):
            add('forest'+name,'world',palette[i],[rot(q) for q in qs],0,.34)
    sky=[];grass=[];road=[]
    for z in range(-1500,2350,55):
        for x0,x1,g in ((-500,-80,grass),(-80,80,road),(80,500,grass)):
            quad(g,(x0,-96,z),(x0,-96,z+55),(x1,-96,z+55),(x1,-96,z))
    for part,(g,col) in enumerate(((grass,'#344A3F'),(road,'#888278'))):
        for k,(zmin,zmax,lo,hi) in enumerate(((-1500,-300,0,.29),(-300,500,0,.47),(500,1350,.14,.80),(1350,2350,.30,1))):
            add(f'ground{part}_{k}','world',col,[q for q in g if zmin<=q[0][2]<zmax],lo,hi)
    # Distant town mountain, gate, houses, people are in the same coordinate frame.
    for name,motion,col,qs in town():
        if name in ('ground','street'):continue
        if name in ('mountain','snow'):add('town'+name,'world',col,[tuple((x,y,z+850) for x,y,z in q) for q in qs],.14,1)
        else:add('town'+name,'world',col,qs,.14,.93)
    # Escape passage continues the street; no teleport or scene switch.
    for name,motion,col,qs in escape():
        if name in ('exitSky','hills','floor'):continue
        add('escape'+name,'world',col,[tuple((x,y,z+1310) for x,y,z in q) for q in qs],.37 if name not in ('ember','hot') else .64,1)
    hills=[]
    tri(hills,(-600,-96,2800),(-240,420,2800),(140,-96,2800));tri(hills,(0,-96,2900),(450,370,2900),(750,-96,2900))
    groups.insert(0,('exitHills','world','#668772',hills,.28,1))
    for name,motion,col,qs in burning_town():add(name,'world',col,qs,.64,.95)
    for i,(name,motion,qs) in enumerate(cart_groups):
        if motion!='cart':continue
        if name=='caption':add('caption','caption',palette[i],qs,0,.14)
        else:add('cart'+name,'cart',palette[i],[rot(q) for q in qs],0,.70)
    for name,motion,col,qs in dragon():
        if motion!='fire':add(name,motion,col,qs,.54,.86)
    # Individual native ballistic particles. Object-space flame tetrahedra;
    # each layer is a separate time-staggered projectile with finite lifetime.
    for i in range(14):
        q=[];w=18+i%3*5
        a=(-w,0,0);b=(w,0,0);c=(0,w*2,-9);d=(0,0,17)
        for f in ((a,b,c),(a,d,b),(a,c,d),(b,d,c)):tri(q,*f);tri(q,f[0],f[2],f[1])
        add(f'fireParticle{i}',f'particle{i}','#FFCB61' if i%3==0 else '#F47628',q,.60+i*.004,.78)
    # Painter order: all distant mountains before grass, road, trees and buildings.
    far=[g for g in groups if g[0] in ('exitHills','forestmountain','forestsnow','forestsnowShade','townmountain','townsnow')]
    return far+[g for g in groups if g not in far]
