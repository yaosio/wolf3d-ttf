"""Original low-poly cart hardware and two draft horses in cart coordinates."""
from math import cos,sin,tau
from cinematic_models import box,quad,tri
HORSE_X=(-76,15)
# Cart wheels rotate around X in the same native transform used for leg hinges.
WHEELS=[(x,-71,z) for x in (-166,104) for z in (-108,108)]
def loft(rings,light,dark,n=8):
    pts=[[(round(x+hx*cos(tau*i/n)),round(y+hy*sin(tau*i/n)),z) for i in range(n)] for x,y,z,hx,hy in rings]
    for a,b in zip(pts,pts[1:]):
        for i in range(n):
            j=(i+1)%n;quad(light if i<n//2 else dark,a[i],a[j],b[j],b[i])
    for ring,xyz,sign in ((pts[0],rings[0],-1),(pts[-1],rings[-1],1)):
        c=tuple(xyz[:3])
        for i in range(n):
            a,b=ring[i],ring[(i+1)%n]
            tri(dark,c,b,a) if sign<0 else tri(light,c,a,b)
def models():
    groups=[]
    def g(name,motion,col):
        q=[];groups.append((name,motion,col,q));return q
    # Near-side boarding gap at z=-55. Rails are visible across both sides.
    # Saddle heights and deck clearance are in world units, not pixels.
    chassis=g('axles','cart','#4B3729');rim=g('wheelRim','cart','#42352C');spokes=g('wheelSpokes','cart','#B58B58')
    for z in (-108,108):box(-31,-71,z,140,5,5,chassis)
    for i,(x,y,z) in enumerate(WHEELS):
        motion=f'wheel:{x}:{y}:{z}:0'
        r=g(f'wheel{i}Rim',motion,'#45372D');s=g(f'wheel{i}Spokes',motion,'#AB8050')
        # Twelve trapezoidal rim segments and six solid spokes, not a disk.
        for k in range(12):
            a=tau*k/12;b=tau*(k+1)/12
            def p(xx,rr,ang):return (xx,round(rr*cos(ang)),round(rr*sin(ang)))
            for xx,sign in ((-4,-1),(4,1)):
                q=(p(xx,25,a),p(xx,25,b),p(xx,19,b),p(xx,19,a))
                r.append(q if sign>0 else q[::-1])
            quad(r,p(-4,25,a),p(4,25,a),p(4,25,b),p(-4,25,b))
            quad(r,p(-4,19,b),p(4,19,b),p(4,19,a),p(-4,19,a))
        for k in range(6):
            a=tau*k/6;dy,dz=cos(a),sin(a);py,pz=-dz*2,dy*2
            q=[(round(-3),round(py),round(pz)),(-3,round(dy*21+py),round(dz*21+pz)),(-3,round(dy*21-py),round(dz*21-pz)),(-3,round(-py),round(-pz))]
            s.append(tuple(q));s.append(tuple(q[::-1]))
        box(0,0,0,7,6,6,s)
    # A drawbar and neck yoke join the cart to both horses.
    harness=g('wagonTongue','cart','#634931')
    box(-30,-41,165,5,5,43,harness);box(-30,-32,206,51,4,4,harness)
    for i,x in enumerate(HORSE_X):
        # A chestnut and a dark bay. Faceted lofts produce actual shoulders,
        # tapered rump, slanted neck, long muzzle and chest.
        coat='#91613E' if i==0 else '#57443C';shadow='#67472F' if i==0 else '#40332D'
        light=g(f'horse{i}Body','cart',coat);dark=g(f'horse{i}Shade','cart',shadow)
        loft([(x,-10,174,15,18),(x,-3,190,26,29),(x,0,223,25,30),(x,4,249,22,27),(x,8,259,15,19)],light,dark)
        loft([(x,12,235,20,22),(x,33,258,15,24),(x,54,279,11,20),(x,56,287,10,14)],light,dark)
        loft([(x,56,275,14,15),(x,57,292,14,15),(x,45,312,11,10),(x,43,320,10,9)],light,dark)
        mane=g(f'horse{i}Mane','cart','#332A28');muzzle=g(f'horse{i}Muzzle','cart','#65544B')
        loft([(x,24,237,7,8),(x,51,253,8,10),(x,73,277,6,7)],mane,mane,n=6)
        loft([(x,43,312,11,11),(x,42,324,10,8)],muzzle,muzzle,n=8)
        for side in (-1,1):
            # Actual triangular ears and raised cheeks.
            a=(x+side*8,67,281);b=(x+side*13,69,289);c=(x+side*10,85,284)
            d=(x+side*4,68,287)
            for q in ((a,b,c),(a,c,d),(b,d,c),(a,d,b)):
                tri(light,*q);tri(dark,q[0],q[2],q[1])
            eye=g(f'horse{i}Eye{side}','cart','#211C1B')
            box(x+side*14,61,290,2,3,3,eye)
            # Fore/hind pairs, hinged in native bytecode around shoulders.
            for fore,z0 in ((0,191),(1,247)):
                pivot=(x+side*14,-16,z0)
                phase=(128*((fore+(side==1)+i)%2))
                motion=f'horseLeg:{pivot[0]}:{pivot[1]}:{pivot[2]}:{phase}'
                leg=g(f'horse{i}Leg{fore}{side}',motion,shadow)
                hoof=g(f'horse{i}Hoof{fore}{side}',motion,'#2F2927')
                # Geometry local to hip. A tapered thigh and cannon bone.
                loft([(0,-17,-9,8,18),(0,-19,5,7,16)],leg,leg,n=6)
                box(0,-40,-1,5,19,6,leg)
                box(0,-64,1,4,10,5,leg);box(0,-75,4,7,5,9,hoof)
        # Hocks and tail; its dark tapered shape is visible from the cart.
        loft([(x,-1,174,6,8),(x,-20,164,6,12),(x,-48,158,3,12)],mane,mane,n=6)
        tack=g(f'horse{i}Tack','cart','#C29C62')
        # Leather harness around the head, chest, and coupling pole.
        box(x,56,302,15,3,3,tack);box(x,18,255,25,3,4,tack)
        for side in (-1,1):box(x+side*24,-17,208,3,25,3,tack)
    return groups
