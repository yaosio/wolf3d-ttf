"""Conservative object-space acceleration table for the font's continuous shot.
No projected frames, camera decisions, or rasterization in the player. A glyph
selects a static list of possible material/depth layers for a clock interval.
Interval arithmetic encloses every native interpolated camera pose; omitting
an impossible layer cannot change the rendering.
"""
from math import floor,ceil
from continuous_models import pose
from functools import lru_cache
CHUNKS=24
SAMPLES=[pose(min(i,256)/256) for i in range(258)]
def plus(a,b):return (a[0]+b[0],a[1]+b[1])
def minus(a,b):return (a[0]-b[1],a[1]-b[0])
def mult(a,b):
    v=[x*y for x in a for y in b]
    # TrueType MUL rounds to an integer; margin covers either rounding mode.
    return (floor(min(v)/64)-1,ceil(max(v)/64)+1)
def visibility_intervals(quads,k,motion):
    mins=[min(v[j] for q in quads for v in q) for j in range(3)]
    maxs=[max(v[j] for q in quads for v in q) for j in range(3)]
    box=list(zip(mins,maxs));rs=[]
    radius=max(abs(x) for x in mins+maxs)+5
    lo=max(0,floor(k*256/CHUNKS)-1);hi=min(256,ceil((k+1)*256/CHUNKS)+1)
    for t in range(lo,hi+1):
        a,b=SAMPLES[t:t+2];p=[(min(x,y)-1,max(x,y)+1) for x,y in zip(a,b)]
        qbox=box
        tlo=t*64-2;thi=(t+1)*64+2
        raw=(tlo,thi)
        if motion=='cart':
            # Native lateral displacement follows the cart to a stop.
            xa=max(0,min(46,(tlo-5400)*3/64));xb=max(0,min(46,(thi-5400)*3/64))
            qbox=[plus(box[0],(floor(xa)-2,ceil(xb)+2)),box[1],plus(box[2],p[7])]
        elif motion.startswith(('horseLeg:','wheel:')):
            _,xx,yy,zz,phase=motion.split(':');xx,yy,zz,phase=map(int,(xx,yy,zz,phase))
            xa=max(0,min(46,(tlo-5400)*3/64));xb=max(0,min(46,(thi-5400)*3/64))
            rr=ceil(max((v[1]**2+v[2]**2)**.5 for q in quads for v in q)*1.06)+5
            qbox=[plus(box[0],(xx+floor(xa)-2,xx+ceil(xb)+2)),plus((-rr,rr),(yy,yy)),plus((-rr,rr),plus((zz,zz),p[7]))]
        elif motion in ('dragon','wingL','wingR'):
            xx=(floor((tlo-7373)*540/5407-270)-4,ceil((thi-7373)*540/5407-270)+4)
            zz=(floor(1660-(thi-7373)*85/5407)-4,ceil(1660-(tlo-7373)*85/5407)+4)
            if motion.startswith('wing'):
                # x/y rotation about the dragon's origin; enclose any angle.
                rr=ceil(max((v[0]**2+v[1]**2)**.5 for q in quads for v in q)*1.06)+5
                qbox=[plus((-rr,rr),xx),plus((-rr,rr),(207,243)),plus(box[2],zz)]
            else:qbox=[plus(box[0],xx),plus(box[1],(207,243)),plus(box[2],zz)]
        elif motion.startswith('particle'):
            i=int(motion[8:]);birth=round((.515+i*(.0625/24))*16384)
            boxes=[]
            for cycle in range(5):
                spawn=birth+1024*cycle
                if spawn>round(.705*16384)+2 or spawn>thi or spawn+1024<tlo:continue
                age0=max(0,(tlo-spawn)*3/1024);age1=min(3,(thi-spawn)*3/1024)
                if age0>age1:continue
                # Native integer evaluation has generous rounding margins.
                va=(i%7-3)*14;vz=36+i%4*9
                xx=(spawn-7373)*540/5407-270
                zz=1530-(spawn-7373)*85/5407
                x0=xx+min(age0*va,age1*va);x1=xx+max(age0*va,age1*va)
                y0=max(-75,223-14*age1-28*age1**2-19);y1=max(-75,231-14*age0-28*age0**2+19)
                z0=zz-age1*vz;z1=zz-age0*vz
                rr=ceil(radius*2)+12
                boxes.append(((floor(x0)-rr,ceil(x1)+rr),(floor(y0)-rr,ceil(y1)+rr),(floor(z0)-rr,ceil(z1)+rr)))
            if not boxes:continue
            qbox=[(min(b[j][0] for b in boxes),max(b[j][1] for b in boxes)) for j in range(3)]
        elif motion=='caption':return [(0,6000)]
        x,y,z=minus(qbox[0],p[0]),minus(qbox[1],p[2]),minus(qbox[2],p[1]);c,s,cp,sp=p[3:7]
        xx=plus(mult(x,c),mult(z,s));zz=minus(mult(z,c),mult(x,s));yy=minus(mult(y,cp),mult(zz,sp));dd=plus(mult(y,sp),mult(zz,cp))
        kf=mult(dd,(40,40))[1]
        if xx[0]>kf+4 or xx[1]<-kf-4 or yy[0]>kf+4 or yy[1]<-kf-4:continue
        rs.append(dd)
    return rs
def possible(g,k,near,far,cache):
    name,motion,color,quads,lo,hi=g
    begin=k/CHUNKS;end=(k+1)/CHUNKS
    if end+1/16384<lo or begin-1/16384>hi:return False
    if motion=='caption':return True
    key=(name,k)
    if key not in cache:cache[key]=visibility_intervals(quads,k,motion)
    return any(b>=near-2 and a<=far+2 for a,b in cache[key])
