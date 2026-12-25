"""Native TT camera-space polygon clipping. No host computations or pixels.
Clip against the near/far depth planes and all four frustum sides before projection.
A convex quad retains at most ten vertices after six half-plane clips.
"""
def build_clipper(start,push,op,rd,wr,set_,add,sub,mul,div,scale,project):
    r=rd
    transform,distance,append,step,plane,quad,projectvertex,classify,cull=start,start+1,start+2,start+3,start+4,start+5,start+6,start+7,start+8
    x,y,z=5,6,7
    # Slots 6200+ independent of old renderer and pose interpolation.
    IN,OUT,N,NN,CUR,PREV,DP,DC,PLANE,IDX,TEMP,FRAC=6200,6201,6202,6203,6204,6205,6206,6207,6208,6209,6210,6211
    PX,PY,PZ,CX,CY,CZ,OX,OY,OZ=6212,6213,6214,6215,6216,6217,6218,6219,6220
    BUF0,BUF1=6240,6272
    def dyn(addr):return addr+op('RS')
    def store(addr,v):return addr+v+op('WS')
    def addr(base,i,off=0):return add(add(r(base),scale(i,3)),push(off))
    def define(fn,a):return push(fn)+op('FDEF')+a+op('ENDF')
    a=[]
    for i in (z,y,x):a+=wr(i)
    a+=r(3510)+op('IF')
    for v in (x,y,z):a+=set_(v,mul(r(v),r(3516)))
    a+=r(3510)+push(2)+op('EQ')+op('IF')
    a+=set_(3517,sub(mul(r(y),r(3511)),mul(r(z),r(3512))))
    a+=set_(z,add(mul(r(y),r(3512)),mul(r(z),r(3511))))+set_(y,r(3517))
    a+=op('ELSE')
    a+=set_(3517,sub(mul(r(x),r(3511)),mul(r(y),r(3512))))
    a+=set_(y,add(mul(r(x),r(3512)),mul(r(y),r(3511))))+set_(x,r(3517))+op('EIF')
    for v,offset in ((x,3513),(y,3514),(z,3515)):a+=set_(v,add(r(v),r(offset)))
    a+=op('EIF')
    for v,cam in ((x,1556),(z,1557),(y,1558)):a+=set_(v,sub(r(v),r(cam)))
    a+=set_(9,add(mul(r(x),r(0)),mul(r(z),r(1))))
    a+=set_(10,sub(mul(r(z),r(0)),mul(r(x),r(1))))
    a+=set_(11,sub(mul(r(y),r(2)),mul(r(10),r(3))))
    a+=set_(12,add(mul(r(y),r(3)),mul(r(10),r(2))))
    a+=set_(13,sub(add(r(12),push(320)),r(17)))
    f=define(transform,a)
    # Signed camera-space distance (integer coordinates; frustum margin .625 z).
    a=wr(z)+wr(y)+wr(x)
    exprs=[sub(r(z),r(6221)),sub(r(6222),r(z)),add(mul(r(z),push(40)),r(x)),sub(mul(r(z),push(40)),r(x)),add(mul(r(z),push(40)),r(y)),sub(mul(r(z),push(40)),r(y))]
    for i,e in enumerate(exprs[:-1]):a+=r(PLANE)+push(i)+op('EQ')+op('IF')+e+op('ELSE')
    a+=exprs[-1]+op('EIF')*5;f+=define(distance,a)
    a=[]
    for j,slot in enumerate((OX,OY,OZ)):a+=store(addr(OUT,r(NN),j),r(slot))
    a+=set_(NN,add(r(NN),push(1)));f+=define(append,a)
    a=[]
    for j,slot in enumerate((CX,CY,CZ)):a+=set_(slot,dyn(addr(IN,r(IDX),j)))
    a+=set_(DC,r(CX)+r(CY)+r(CZ)+push(distance)+op('CALL'))
    a+=r(DP)+push(0)+op('GTEQ')+r(DC)+push(0)+op('GTEQ')+op('NEQ')+op('IF')
    a+=set_(FRAC,div(scale(r(DP),64),sub(r(DP),r(DC))))
    for p,c,o in zip((PX,PY,PZ),(CX,CY,CZ),(OX,OY,OZ)):
        a+=set_(o,add(r(p),mul(mul(sub(r(c),r(p)),r(FRAC)),push(1))))
    a+=push(append)+op('CALL')+op('EIF')
    a+=r(DC)+push(0)+op('GTEQ')+op('IF')
    for c,o in zip((CX,CY,CZ),(OX,OY,OZ)):a+=set_(o,r(c))
    a+=push(append)+op('CALL')+op('EIF')
    for c,p in zip((CX,CY,CZ,DC),(PX,PY,PZ,DP)):a+=set_(p,r(c))
    a+=set_(IDX,add(r(IDX),push(1)));f+=define(step,a)
    # Fast plane classification: if every point is inside, don't copy it;
    # if every point is outside, discard the polygon without intersections.
    a=[]
    a+=set_(DC,dyn(addr(IN,r(IDX),0))+dyn(addr(IN,r(IDX),1))+dyn(addr(IN,r(IDX),2))+push(distance)+op('CALL'))
    a+=set_(6223,r(6223)+r(DC)+op('MIN'))+set_(6224,r(6224)+r(DC)+op('MAX'))+set_(IDX,add(r(IDX),push(1)))
    f+=define(classify,a)
    a=wr(PLANE)+r(N)+push(0)+op('GT')+op('IF')+set_(IDX,push(0))+set_(6223,push(32767))+set_(6224,push(-32768))
    a+=r(N)+push(classify)+op('LOOPCALL')
    a+=r(6224)+push(0)+op('LT')+op('IF')+set_(N,push(0))+op('ELSE')
    a+=r(6223)+push(0)+op('LT')+op('IF')+set_(NN,push(0))+set_(IDX,push(0))
    for j,slot in enumerate((PX,PY,PZ)):a+=set_(slot,dyn(addr(IN,sub(r(N),push(1)),j)))
    a+=set_(DP,r(PX)+r(PY)+r(PZ)+push(distance)+op('CALL'))
    a+=r(N)+push(step)+op('LOOPCALL')
    a+=set_(N,r(NN))+set_(TEMP,r(IN))+set_(IN,r(OUT))+set_(OUT,r(TEMP))+op('EIF')+op('EIF')+op('EIF');f+=define(plane,a)
    # Only project actual output vertices; repeat the last pixel coordinates
    # for the unused slots instead of recomputing perspective division.
    a=[]
    for j,slot in enumerate((9,11,13)):a+=set_(slot,dyn(addr(IN,r(IDX),j)))
    a+=set_(13,r(13)+push(27)+op('MAX'))
    for axis,slot,out in ((1,9,14),(0,11,15)):
        a+=set_(out,project(slot)+push(0)+op('MAX')+scale(r(4),64)+op('MIN'))
        a+=[f'SVTCA[{axis}]']+add(r(1560),r(IDX))+r(out)+op('SCFS')
    a+=set_(IDX,add(r(IDX),push(1)));f+=define(projectvertex,a)
    a=wr(1560)+set_(IN,push(BUF0))+set_(OUT,push(BUF1))+set_(N,push(4))
    for i in reversed(range(4)):
        a+=push(transform)+op('CALL')
        for j,slot in enumerate((9,11,13)):a+=set_(BUF0+3*i+j,r(slot))
    # Original homogeneous camera-space determinant: backface test remains
    # valid even when vertices are behind the eye. Double-sided meshes use
    # reversed copies where necessary. Rounding preserves practical winding.
    v=lambda i,j:r(BUF0+3*i+j)
    # Use differences before cross products, preserving small face normals.
    d=lambda i,j:sub(v(i,j),v(0,j))
    cross=lambda j,k:sub(mul(scale(d(1,j),64),d(2,k)),mul(scale(d(1,k),64),d(2,j)))
    det=add(add(mul(v(0,0),cross(1,2)),mul(v(0,1),cross(2,0))),mul(v(0,2),cross(0,1)))
    a+=det+push(0)+op('LT')+op('IF')
    # Common case: every vertex is fully inside the depth slab and viewport.
    # A conservative AABB test proves this with a few MIN/MAX operations.
    low=v(0,2);high=v(0,2)
    for i in range(1,4):low+=v(i,2)+op('MIN');high+=v(i,2)+op('MAX')
    a+=set_(6225,low)+set_(6226,high)
    bound=v(0,0)+op('ABS')
    for i,j in [(0,1)]+[(i,j) for i in range(1,4) for j in (0,1)]:bound+=v(i,j)+op('ABS')+op('MAX')
    a+=r(6225)+r(6221)+op('GTEQ')+r(6226)+r(6222)+op('LTEQ')+op('AND')+bound+mul(r(6225),push(40))+op('LTEQ')+op('AND')+op('NOT')+op('IF')
    for i in range(6):a+=push(i,plane)+op('CALL')
    a+=op('EIF')+r(N)+push(3)+op('GTEQ')+op('IF')
    a+=set_(IDX,push(0))+r(N)+push(projectvertex)+op('LOOPCALL')
    for i in range(10):
        a+=r(N)+push(i)+op('LTEQ')+op('IF')
        for axis,out in ((1,14),(0,15)):a+=[f'SVTCA[{axis}]']+add(r(1560),push(i))+r(out)+op('SCFS')
        a+=op('EIF')
    a+=op('EIF')+op('EIF');f+=define(quad,a)
    # Fast conservative per-polygon bounding sphere reject (one transform,
    # not four). Large or boundary-crossing polygons proceed to exact clipping.
    a=wr(6230)+push(transform)+op('CALL')
    a+=r(3510)+op('IF')+set_(6230,mul(r(6230),r(3516)+push(64)+op('MAX'))+push(4)+op('ADD'))+op('EIF')
    a+=add(r(13),r(6230))+r(6221)+op('GTEQ')+sub(r(13),r(6230))+r(6222)+op('LTEQ')+op('AND')
    for j in (9,11):a+=r(j)+op('ABS')+add(mul(r(13),push(40)),mul(r(6230),push(112)))+op('LTEQ')+op('AND')
    f+=define(cull,a)
    return f,quad,9
