"""Cross-check board pinout and ESPHome allocation before any bench tests."""
from pathlib import Path
import csv,re
parts={line[0]:line for line in csv.reader(open('channels.csv'))}
nets={k:v[5:] for k,v in parts.items()}
fw=Path('../../firmware')
src=(fw/'driver-v4.h').read_text()
cfg=(fw/'cct-driver-v4.yaml').read_text()
chip=nets['U83']
pins=[int(x) for x in re.search(r'pins\[12\]=\{([0-9,]+)\}',src)[1].split(',')]
io={n:chip[i-1] for n,i in zip([4,13,14,16,17,18,19,21,22,23,25,15,26,27,32,33,34,35,36,39],
                               [26,15,13,27,28,30,31,33,36,37,10,23,11,12,8,9,6,7,4,5])}
assert len(pins)==len(set(pins))==12
assert io[26]=='HEART' and io[27]=='RUN_CMD'
assert io[32]=='SDA' and io[33]=='SCL'
assert [io[p] for p in [34,35,36,39]]==nets['J82'][1:]
assert nets['U82'][3:9]==['REQ'+str(i) for i in range(1,7)]
assert nets['U82'][12:20]==['TRIP'+str(i) for i in range(1,7)]+['SAFE','MAIN_EN']
assert nets['U85']==['RUN_IN','POR_OK','GND','RUN_OK','V3P3']
assert nets['J84']==['RUN_CMD','RUN_IN']
for j,g in enumerate(pins):
 i=j//2+1
 name=('CW','WW')[j%2]
 assert io[g]==f'{name}PWM{i}'
 assert 'controller.set('+str(j)+',state)' in cfg
 assert nets['U'+str(60+i)][(1,3)[j%2]]==io[g]
 assert nets['U'+str(60+i)][(6,4)[j%2]]==name+'DRV'+str(i)
 assert nets['R'+str(i*10+4)]==['ON'+str(i),'GND']
 assert parts['R'+str(i*10+4)][1]=='2k2'
assert cfg.count('restore_mode: ALWAYS_OFF')==6
assert nets['J80']==['VIN_RAW','GND']
assert nets['F80']==['VIN_RAW','AFUSE']
assert nets['Q80']==['REV_G','AFUSE','FUSED24']
assert nets['U80']==['BOOT5','FUSED24','EN5','RT5','FB5','COMP5','GND','SW5','GND']
assert nets['U81']==['GND','V3P3','V5']
print('PASS R6 input path, expander, safety and 12 PWM pin maps')
print('5 V nominal',0.8*(1+97.6/18.2))

# The 23 former placeholders and the linked regulator change.
import csv
with open('channels.csv') as f:
    values={r[0]:r[1].replace('_TR','/TR') for r in csv.reader(f)}
seen=set()
with open('selection.csv') as f:
    for row in csv.DictReader(f):
        for ref in row['位号'].split():
            assert ref not in seen and values[ref]==row['设计值'],ref
            seen.add(ref)
assert len(seen)==24 and 'U81' in seen
assert not any('TBD' in v for v in values.values())
assert values['C504']==values['C505']==values['C509']
print('PASS selection vs design (not procurement approval)')
