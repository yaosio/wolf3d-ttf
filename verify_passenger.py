"""Audit the passenger shell and camera clearance against static town people."""
from cinematic_models import traveler_head,TOWN_PEOPLE
from continuous_models import pose
from collections import Counter
from math import hypot
skin,hair=traveler_head()
faces=skin+hair
edges=Counter(tuple(sorted((a,b))) for q in faces for a,b in zip(q,q[1:]+q[:1]))
assert set(edges.values())=={2},edges
assert len(set(faces))==len(faces)
for q in faces:
    a,b,c,_=q;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    assert sum(n[i]*(a[i]-(0,59,-14)[i]) for i in range(3))>0,q
print(f'Passenger shell: {len(skin)} skin / {len(hair)} hair patches, {len(edges)} closed outward edges.')
# Native interpolation uses the 257 samples and lies in their bounding boxes
# (allow 2 world units for fixed-point rounding). Each figure's furthest foot
# edge is x +/-13, body depth z +/-10. Require 24 units extra clearance.
poses=[pose(i/256) for i in range(257)]
closest=1e9
for a,b in zip(poses,poses[1:]):
    x0,x1=sorted((a[0],b[0]));z0,z1=sorted((a[1],b[1]))
    x0-=2;x1+=2;z0-=2;z1+=2
    for x,z in TOWN_PEOPLE:
        dx=max(0,x-13-x1,x0-(x+13));dz=max(0,z-10-z1,z0-(z+10))
        gap=hypot(dx,dz);closest=min(closest,gap)
        assert gap>=24,(a,b,x,z,gap)
print(f'Full camera route has at least {closest:.1f} world units of conservative clearance from every town figure.')
