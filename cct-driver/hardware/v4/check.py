"""Screening only. No dynamic or semiconductor SOA model."""
from itertools import product
def trip(a,b,c,d,e,f):
    v=1.8*(1+.01*a)+.005*b
    top,bot=10000*(1+.001*c),10000*(1+.001*d)
    return v*500*((1+top/bot)/(510*(1+.01*e))+1/bot)/(1+.03*f)
t=[trip(*p) for p in product((-1,1),repeat=6)]
lim=1.233*2000/706
low,high=lim*.86/1.001,lim*1.14/.999
load=70/24
print('ICL conditional A',round(low,3),round(lim,3),round(high,3))
print('CS static trip A',round(min(t),3),round(trip(*[0]*6),3),round(max(t),3))
print('70W A, +5% current A, six A',*(round(x,3) for x in (load,load*1.05,6*load)))
for duty in (2/load,1):
    w=load**2*duty*.166
    print('duty, W/channel, W/board switches, rise K',*(round(x,3) for x in (duty,w,6*w,w*32.95)))
assert load<low<load*1.05 and low<min(t)<max(t)<high
