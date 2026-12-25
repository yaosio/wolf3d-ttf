"""Exact object-space audit: every house has all six outward-facing walls."""
from cinematic_models import houses
from collections import Counter
models=houses();tags={n[:7] for n,_,_,_ in models if n.endswith('frontBack')}
for tag in sorted(tags):
    faces=[q for n,_,_,qs in models if n in (tag+'frontBack',tag+'sideWalls') for q in qs]
    assert len(faces)==6,tag
    edges=Counter(tuple(sorted((a,b))) for q in faces for a,b in zip(q,q[1:]+q[:1]))
    assert len(edges)==12 and set(edges.values())=={2},tag
    center=[sum(p[j] for q in faces for p in q)/24 for j in range(3)]
    for a,b,c,_ in faces:
        u=[b[j]-a[j] for j in range(3)];v=[c[j]-a[j] for j in range(3)]
        normal=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        assert sum(normal[j]*(a[j]-center[j]) for j in range(3))>0,tag
print('All',len(tags),'houses have six closed, consistently wound wall faces.')
