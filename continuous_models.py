"""One continuous low-poly fantasy world, object-space only.
Camera paths are authored 3D keyframes, not projected images. The font
interpreter evaluates geometry, depth slices, clipping and particle motion.
"""
from math import sin,cos,pi,tau
from collections import defaultdict
from cinematic_models import town,houses,dragon,burning_town,escape,quad,tri,box
# t, eye x, eye y, eye z, yaw degrees, pitch degrees, cart z.
# Eye stays INSIDE the cart's 176x292 world footprint until the dismount.
# Before turning it faces across the cart; then it turns forward while seated.
POSES=[(0,-122,44,-920,-90,3,-910),(.07,-122,44,-650,-90,3,-640),(.14,-119,45,-350,-85,2,-340),(.20,-89,53,-85,-45,0,-40),(.25,-60,66,145,-8,1,220),(.32,-53,66,495,0,1,570),(.39,-44,66,810,0,0,890),(.425,-38,66,875,3,-2,930),(.443,-82,65,875,50,-10,930),(.457,-140,62,875,63,-12,930),(.478,-145,-10,875,5,-5,930),(.51,-145,-10,965,9,16,930),(.57,-145,-10,1050,4,15,930),(.60,-144,-9,1115,0,13,930),(.65,-118,-9,1170,-14,13,930),(.70,-105,-10,1220,-15,9,930),(.735,-96,-10,1290,-16,4,930),(.76,-22,-12,1340,-5,-1,930),(.82,0,-9,1480,0,0,930),(.88,4,-11,1740,1,0,930),(.95,0,-10,2210,0,0,930),(1,0,-10,2400,0,-1,930)]
# Monotonic shape-preserving Hermite interpolation prevents overshoot and
# does not stop the camera at every key. Translation bob and glance are small.
def interp(t,j):
    n=len(POSES);d=[(POSES[i+1][j]-POSES[i][j])/(POSES[i+1][0]-POSES[i][0]) for i in range(n-1)]
    m=[d[0]]+[(2*a*b/(a+b) if a*b>0 else 0) for a,b in zip(d,d[1:])]+[d[-1]]
    for i,(a,b) in enumerate(zip(POSES,POSES[1:])):
        if t<=b[0]:
            h=b[0]-a[0];u=max(0,min(1,(t-a[0])/h));u2=u*u;u3=u*u2
            return (2*u3-3*u2+1)*a[j]+(u3-2*u2+u)*h*m[i]+(-2*u3+3*u2)*b[j]+(u3-u2)*h*m[i+1]
    return POSES[-1][j]
def pose(t):
    x,y,z,yaw,pitch,cart=[interp(t,j) for j in range(1,7)]
    # ~2 Hz suspension and footstep bob; smooth ramp between riding and walking.
    y+=1.5*sin(t*tau*67)+(.9 if t>.74 else .25)*sin(t*tau*43)
    yaw+=.6*sin(t*tau*9);pitch+=.6*sin(t*tau*13)
    return tuple(round(q) for q in (x,z,y,64*cos(yaw*pi/180),64*sin(yaw*pi/180),64*cos(pitch*pi/180),64*sin(pitch*pi/180),cart))
def continuous(cart_groups,palette):
    groups=[]
    def add(name,motion,color,quads,lo=0,hi=1):
        if quads:groups.append((name,motion,color,quads,lo,hi))
    rot=lambda q:tuple((z,y,-x) for x,y,z in q)
    centroid=lambda q,i:sum(v[i] for v in q)/4
    def chunks(qs,key):
        chunks=defaultdict(list)
        for q in qs:chunks[key(q)].append(q)
        return sorted(chunks.items(),key=lambda i:i[0],reverse=True)
    # Draw far terrain first, exactly clipped by the font. Distant snow is
    # opaque geometry, not an overlay from a different scene.
    for i,(name,motion,qs) in enumerate(cart_groups):
        if name in ('mountain','snow','snowShade'):
            add('forest'+name,'background',palette[i],[rot(q) for q in qs])
    for name,motion,col,qs in town(include_houses=False):
        if name in ('mountain','snow'):
            add('town'+name,'background',col,[tuple((x,y,z+1350) for x,y,z in q) for q in qs])
    hills=[]
    tri(hills,(-800,-94,3700),(-350,360,3700),(130,-94,3700));tri(hills,(-180,-94,3650),(410,430,3650),(900,-94,3650))
    add('exitHills','background','#617F6C',hills)
    # Continuous broad ground on both sides; road stretches beyond the cart
    # and through the gate. Clip any polygon crossing the eye plane instead
    # of rejecting it. Small road segments provide visible texture/perspective.
    for idx,(x0,x1,col) in enumerate(((-1450,-113,'#435B46'),(-113,113,'#958F80'),(113,1450,'#435B46'))):
        for section,z0 in enumerate(range(-1550,3100,450)):
            qs=[];alt=[]
            for j,z in enumerate(range(z0,z0+450,75)):
                quad(qs if j%2==0 or idx!=1 else alt,(x0,-96,z),(x0,-96,z+75),(x1,-96,z+75),(x1,-96,z))
            add(f'ground{idx}-{section}','background',col,qs)
            add(f'roadTint{idx}-{section}','background','#8A8579',alt)
    # Divide trees and masonry into spatial groups to make native conservative
    # frustum culling tight. No time gate deletes static terrain or props.
    for i,(name,motion,qs) in enumerate(cart_groups):
        if name in ('bark','pineDark','pineLight'):
            for k,q in chunks([rot(q) for q in qs],lambda q:(int(centroid(q,0)//180),int(centroid(q,2)//850))):
                add(f'forest{name}-{k[0]}-{k[1]}','world',palette[i],q)
    # Buildings have closed convex wall bodies, and all materials are grouped
    # together per house in stable far-to-near object order within each slice.
    # This prevents a far house's shadow/trim layer painting over a near wall.
    for name,motion,col,qs in houses():add(name,motion,col,qs)
    # Gate and people are separate objects. Draw the gate after distant houses
    # at equal depth, never as interleaved global town materials.
    for name,motion,col,qs in town(include_houses=False):
        if name in ('mountain','snow','ground','street'):continue
        for k,q in chunks(qs,lambda q:(int(centroid(q,2)//510),0)):
            add(f'town{name}-{k[0]}-{k[1]}','world',col,q)
    # Ruined path physically follows the far street, ending in open country.
    for name,motion,col,qs in escape():
        if name in ('exitSky','hills','floor'):continue
        offset=1550
        shifted=[tuple((x,y,z+offset) for x,y,z in q) for q in qs]
        for k,q in chunks(shifted,lambda q:(int(centroid(q,2)//690),0)):
            add(f'escape{name}-{k[0]}-{k[1]}','world',col,q,.69 if name in ('ember','hot') else 0,1)
    for name,motion,col,qs in burning_town():
        add(name,'world',col,qs,.61,1)
    # Cart, traveler, and rails share the moving world transform. A camera-space
    # caption appears only as dialogue, not as a separate scene.
    for i,(name,motion,qs) in enumerate(cart_groups):
        if motion!='cart':continue
        if name=='caption':add('caption','caption',palette[i],qs,0,.145)
        else:add('cart'+name,'cart',palette[i],[tuple((round(x*1.35),y+22,z) for x,y,z in rot(q)) for q in qs])
    from cart_horses import models as cart_hardware
    for name,motion,col,qs in cart_hardware():add(name,motion,col,qs)
    for name,motion,col,qs in dragon():
        if motion!='fire':add(name,motion,col,qs,.45,.85)
    # Staggered fire emission over 9 seconds, with independent native projectile
    # positions. A wide, bright plume lets viewers follow the falling arc.
    for i in range(24):
        q=[];w=10+i%3*3
        a=(-w,0,0);b=(w,0,0);c=(0,w*2,-9);d=(0,0,17)
        for f in ((a,b,c),(a,d,b),(a,c,d),(b,d,c)):tri(q,*f);tri(q,f[0],f[2],f[1])
        birth=.515+i*(.0625/24)
        add(f'fireParticle{i}',f'particle{i}','#FFD56E' if i%3==0 else '#FF792A',q,birth,.79)
    return groups
