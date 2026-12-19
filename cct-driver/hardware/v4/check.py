"""Screening only. No dynamic or semiconductor SOA model."""
from itertools import product
def trip(a,b,c,d,e,f):
    v=1.8*(1+.02*a)+(.009+400e-9*5200)*b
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

# Screen a hypothetical 4 A ceiling, not a guaranteed peak-current rating.
r_min=2466*1.14/(4*.999)
r_max=2466*.86/(load*1.05*1.001)
print('conditional R bounds in ohms, min/max',r_min,r_max)
assert r_min>r_max

import csv
with open('channels.csv') as f:
    rows=list(csv.reader(f))
nets={r[0]:r[5:] for r in rows}
assert len(nets)==len(rows)
assert nets['R201']==['SAFE','GND'] and nets['R202']==['REARM','GND']
for i in range(1,7):
    pair=i if i%2 else i-1
    ff=nets[f'U{20+pair}']
    gate=nets[f'U{30+pair}']
    inv=nets['U40']
    a,b=[(1,2),(3,4),(5,6),(9,8),(11,10),(13,12)][i-1]
    assert [inv[a-1],inv[b-1]]==[f'REQ{i}',f'IDLE{i}']
    assert nets[f'R{10*i+5}']==[f'CLR{i}','SAFE']
    assert (ff[:6] if i%2 else ff[12:6:-1])==[
        f'CLR{i}',f'IDLE{i}','REARM','V3P3',f'OK{i}',f'TRIP{i}']
    assert (gate[:6] if i%2 else gate[12:6:-1])==[
        f'OK{i}',f'REQ{i}',f'GO{i}',f'GO{i}','SAFE',f'ON{i}']
    for j,key in enumerate(['CS','CLR','ON']):
        assert nets[f'TP{10*i+4+j}']==[key+str(i)]
# Ideal logic only, assumes valid rails, settled inputs and clean edges.
def step(q,safe,trip,req,edge):
    q = safe and not trip and (not req if edge else q)
    return q, q and safe and req
for old,safe,fault,req,edge in product((False,True),repeat=5):
    q,on=step(old,safe,fault,req,edge)
    if not safe or fault or edge and req:
        assert not q and not on
        assert step(q,True,False,True,False)==(False,False)
    if edge:
        assert not on
assert step(False,True,False,False,True)==(True,False)
assert step(True,True,False,True,False)==(True,True)
print('PASS six channel pin maps and 32 ideal logic combinations')

assert nets['Q50']==['PGATE','BUS24','VIN24']
assert nets['Q51']==['BASE','GND','SINK']
assert nets['D50']==nets['R210']==['VIN24','PGATE']
assert nets['U50']=='WIN REF1V8 UV GND REF1V8 OV WIN V5'.split()
assert nets['U52'][:5]=='PERMIT V3P3 MASTER_ARM V3P3 SAFE'.split()
inputs=['RAIL_OK','WD_OK','TEMP_OK','RUN_OK','MASTER_ARM']
for j,name in enumerate(inputs):
    assert nets[f'R{220+j}']==[name,'GND']
pins=nets['U51']
for bits in product((False,True),repeat=7):
    old,edge,*conditions=bits
    values=dict(zip(['WIN']+inputs[:4],conditions))
    for a,b,y in [(1,2,3),(4,5,6),(12,13,11),(9,10,8)]:
        values[pins[y-1]]=values[pins[a-1]] and values[pins[b-1]]
    safe=values['PERMIT'] and (old or edge)
    assert safe==(all(conditions) and (old or edge))
    if not all(conditions):
        assert step(True,safe,False,True,False)==(False,False)
for ratio in (11,14):
    corners=[(1.8*(1+.02*a)+.009*b)*(1+ratio*(1+.001*c)/(1+.001*d))+b*400e-9*ratio*10000*(1+.001*c)
             for a,b,c,d in product((-1,1),repeat=4)]
    print('window V',round(min(corners),3),round(max(corners),3))
print('PASS 128 master latch cases')

assert nets['R230']==['FUSED24','VIN24']
assert nets['U53']=='GND GND V5 FUSED24 VIN24 ISUM'.split()
assert nets['U54']=='WIN ISUM IREF GND IREF ISUM OC_OK V5'.split()
assert nets['U55']=='PERMIT OC_OK GND MAIN_CLR V3P3'.split()
assert nets['U52'][8:]== 'MAIN_EN V3P3 MASTER_ARM V3P3 MAIN_CLR V3P3'.split()
assert nets['R212']==['MAIN_EN','BASE']
assert nets['U56']=='GND HEART RAIL_OK NC FALL_OK WDC2 WDR2 GND HEART V3P3 RAIL_OK NC RISE_OK WDC WDR V3P3'.split()
for i in range(1,7):
    assert nets[f'U{60+i}']==f'ON{i} CWPWM{i} GND WWPWM{i} WWDRV{i} V5 CWDRV{i} ON{i}'.split()
    for j,side in enumerate(('CW','WW')):
        assert nets[f'Q{2*i-1+j}']==[f'{side}G{i}',f'{side}{i}','GND']
        assert nets[f'R{100+2*i+j}']==[f'{side}DRV{i}',f'{side}G{i}']
        assert nets[f'R{300+2*i+j}']==[f'{side}PWM{i}','GND']
for prev,edge,permit,oc_ok in product((False,True),repeat=4):
    main=permit and oc_ok and (edge or prev)
    if not permit or not oc_ok:
        assert not main
# Screening allowance incl. offset & common mode, not a guaranteed spec.
amps=[]
for a,b,c,d,e,f,g in product((-1,1),repeat=7):
    top,bot=10*(1+.001*a),30*(1+.001*b)
    ref=1.8*(1+.02*c)*bot/(top+bot)+(.009+2*400e-9*7510)*d
    amps.append((ref/(50*(1+.01*e))+.0006*f)/(.002*(1+.01*g)))
print('sum current screen A',min(amps),max(amps))
assert 4*3.063<min(amps)<max(amps)<5*load
for t in (100,300,500):
    print('ns, W switching at 70W load',t,0.5*70*t*1e-9*19531.25)
print('PASS R4')
assert nets['U57']=='RISE_OK FALL_OK GND WD_OK V3P3'.split()
assert nets['C258']==['WDC2','WDR2'] and nets['R236']==['V3P3','WDR2']
# Ideal retriggerable timers, including one possible clear-release trigger.
def wd(samples,timeout=149):
    rising,falling=-timeout,-timeout
    prev=None
    for ms,x in enumerate(samples):
        if x!=prev:
            if x: rising=ms
            else: falling=ms
        yield ms-max(rising,falling)<timeout and ms-min(rising,falling)<timeout
        prev=x
for level in (0,1):
    assert not any(wd([level]*500))
    beats=[(n//20)%2 for n in range(400)]
    status=list(wd(beats+[level]*300))
    assert all(status[20:400]) and not any(status[550:])
print('PASS nominal heartbeat startup and stuck level cases')
