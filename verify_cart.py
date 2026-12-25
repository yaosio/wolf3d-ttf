"""Conservative box checks for the actual native interpolation control samples."""
from math import hypot
from continuous_models import pose
from cart_horses import HORSE_X,WHEELS
samples=[pose(i/256) for i in range(257)]
# Wagon stops at z=930 and x offset 46 before the dismount. Eye crosses
# near-side rail only through the open slot z=-90..-24 (world 840..906).
min_wheel=1e9;min_horse=1e9;min_cart=1e9;cross=0
for i,(a,b) in enumerate(zip(samples,samples[1:])):
    if (i+1)/256<.425:continue
    xl,xh=sorted((a[0],b[0]));zl,zh=sorted((a[1],b[1]));yl,yh=sorted((a[2],b[2]))
    xl-=2;xh+=2;zl-=2;zh+=2;yl-=2;yh+=2
    # If the near-side rail plane is crossed, it must be in the open slot.
    if xl<=-93 and xh>=-111 and zl<1076 and zh>784:
        assert zl>=840+4 and zh<=906-4,(i,a,b)
        assert yl>=34,(i,a,b)
        cross+=1
    if i/256>=.478:
        assert xh<=-115 or zl>=1084,(i,a,b,'wagon deck collision')
        min_cart=min(min_cart,hypot(max(0,-107-xh,xl-131),max(0,784-zh,zl-1076)))
        for x,y,z in WHEELS:
            x+=46;z+=930
            gap=hypot(max(0,x-8-xh,xl-(x+8)),max(0,z-29-zh,zl-(z+29)))
            assert gap>=10,(i,x,z,gap)
            min_wheel=min(min_wheel,gap)
    for x in HORSE_X:
        x+=46
        gap=hypot(max(0,x-29-xh,xl-(x+29)),max(0,1084-zh,zl-1255))
        assert gap>=8,(i,x,gap)
        min_horse=min(min_horse,gap)
assert cross>0
print('Crosses the near-side doorway only through its opening, above deck height.')
print('Conservative camera clearance after dismount: wagon %.1f, wheels %.1f, horses %.1f world units.'%(min_cart,min_wheel,min_horse))
