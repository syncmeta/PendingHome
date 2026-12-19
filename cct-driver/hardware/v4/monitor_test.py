"""R5 ideal static checks with screening assumptions, not device qualification."""
from itertools import product
from math import log
import csv
with open('channels.csv') as f:
    parts={r[0]:r for r in csv.reader(f)}
net={ref:r[5:] for ref,r in parts.items()}
def resistor(ref):
    s=parts['R'+str(ref)][1].split()[0]
    return float(s.replace('k','.'))*1000 if 'k' in s else float(s.rstrip('R'))
def corners(n):
    return product((-1,1),repeat=n)
def tol(x,sign):
    return x*(1+.001*sign)
def band(values):
    return min(values),max(values)

for j,k in enumerate(['RAIL_OK','TEMP_OK']):
    assert net['R'+str(400+j)]==['V3P3',k]
    assert net['R'+str(220+2*j)]==[k,'GND']
    assert resistor(220+2*j)/(resistor(220+2*j)+resistor(400+j))>.7
    pins=net['U'+str(70+j)]
    assert all(pins[i]==k for i in (0,1,12,13))
    assert pins[2]=='V3P3' and pins[11]=='GND'
for j,key in enumerate(['S5','S33','S18L','S18H']):
    vals=[((1.24+.015*a)+.009*b)*(1+tol(resistor(410+j*2),c)/tol(resistor(411+j*2),d))+b*400e-9*tol(resistor(410+j*2),c)
          for a,b,c,d in corners(4)]
    print(key,'V',*band(vals))
    assert (max(vals)<[4.8355,3.3,1.764][j] if j<3 else min(vals)>1.836)
def thermal(open_limit):
    temps=[]
    for a,b,c,d,e,f,g,h in corners(8):
        x,y,z=[tol(resistor(420+k),sign) for k,sign in enumerate((a,b,c))]
        # Two loads at each NTC and threshold. Bound ladder coupling by its driving impedance.
        rth=(x*(y+z) if open_limit else (x+y)*z)/(x+y+z)
        error=.009+400e-9*(2*tol(resistor(423),f)+4*rth)
        frac=((y+z) if open_limit else z)/(x+y+z)+d*error/((1.24+.015*e))
        assert 0<frac<1
        r=tol(resistor(423),f)*frac/(1-frac)
        temps.append(1/(1/298.15+log(r/(10000*(1+.01*g)))/(3950*(1+.01*h)))-273.15)
    return band(temps)
for flag in (False,True):
    print('cold/open' if flag else 'hot','C',*thermal(flag))
def good(u,values):
    pins=net[u]
    return all(values[pins[i]]<values[pins[i+1]] for i in (3,5,7,9))
def rail(v5,v33,ref,mon):
    d={'VMON':mon}
    for j,v in enumerate((v5,v33,ref,ref)):
        top=410+j*2
        n=net['R'+str(top)][1]
        assert net['R'+str(top+1)]==[n,'GND']
        d[n]=v*resistor(top+1)/(resistor(top)+resistor(top+1))
    return good('U70',d)
assert rail(5,3.3,1.8,1.24)
for fault in [(4.4,3.3,1.8,1.24),(5,3,1.8,1.24),(5,3.3,0,1.24),(5,3.3,2,1.24),(5,3.3,1.8,0),(5,3.3,1.8,3.3)]:
    assert not rail(*fault)
for a,b in product((0,.2,.82,1),repeat=2):
    assert good('U71',dict(TMAIN=a,TBANK=b,THOT=8200/19602,TOPEN=19200/19602))==(a==b==.82)
print('PASS powered ideal comparator states')

# REF1V8 error allocation, including feedback input current.
assert net['U72']==['VMON','VMON','GND']
assert net['U73']==['FB18','REF1V8','GND']
assert net['R418']==['REF1V8','FB18'] and net['R419']==['FB18','GND']
for j,node in enumerate(('TMAIN','TBANK')):
    assert net['TH'+str(j+1)]==[node,'GND']
    assert net['R'+str(423+j)]==['VMON',node]
ref_limits=band([(1.24+.015*a)*(1+tol(resistor(418),b)/tol(resistor(419),c))
                 +d*0.5e-6*tol(resistor(418),b) for a,b,c,d in corners(4)])
print('conditional REF1V8 range V',*ref_limits)
assert 1.764<=ref_limits[0]<=ref_limits[1]<=1.836
# Upon a rail/thermal failure, the permit chain must drop even with both clocks asserted.
def latch(rails,temp,q,clock):
    p=net['U51']
    v=dict(RAIL_OK=rails,TEMP_OK=temp,WD_OK=True,WIN=True,RUN_OK=True)
    for a,b,y in ((1,2,3),(4,5,6),(12,13,11),(9,10,8)):
        v[p[y-1]]=v[p[a-1]] and v[p[b-1]]
    return v['PERMIT'] and (q or clock)
for rails,temp in ((False,True),(True,False),(False,False)):
    q=latch(rails,temp,True,True)
    assert not q and not latch(True,True,q,False) and latch(True,True,q,True)
print('PASS conditional reference budget and permit recovery')
# Simultaneous no-nuisance and guaranteed gate-drive feasibility.
# Example supply 5.09 V +/-5%, actual VGS loss must be validated.
max_ratio=(4.8355/(1.255+.009+.003)-1)*.999/1.001
best_uv=(1.225-.009-.003)*(1+max_ratio*.999/1.001)
print('maximum gate loss V at 4.8355 V min supply, best ratio',best_uv-4.5)
print('current ratio static VGS allowance V',
      (1.225-.009-.003)*(1+resistor(410)/resistor(411)*.999/1.001)-4.5)
for loss in (.05,.10,.15):
    min_ratio=((4.5+loss)/(1.225-.009-.003)-1)*1.001/.999
    print('loss V, lower/upper resistor ratio, feasible',loss,min_ratio,max_ratio,min_ratio<max_ratio)
