"""Run with KiCad 9 python and kicad-cli. Checks the already exported package."""
import subprocess, tempfile, os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
scratch=tempfile.TemporaryDirectory()
xml=str(Path(scratch.name)/'design.xml')
subprocess.run(['kicad-cli','pcb','drc','--schematic-parity','--exit-code-violations','-o',str(Path(scratch.name)/'drc.rpt'),'cct-23.kicad_pcb'],check=True)
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,'cct-23.kicad_sch'],check=True)
import pcbnew as k,collections,math,json,csv,re,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
b=k.LoadBoard('cct-23.kicad_pcb')
table={fp.GetReference():fp for fp in b.GetFootprints()}
net={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber() and p.GetNetname()}
sch={(a.get('ref'),a.get('pin')):n.get('name') for n in ET.parse(xml).findall('./nets/net') for a in n if not n.get('name').startswith('unconnected-')}
assert all(net[pin]==v for pin,v in sch.items())
print('match',len(sch),b.GetCopperLayerCount(),b.GetConnectivity().GetUnconnectedCount(False))
def check(ref,**pins):
 for pin,name in pins.items(): assert net[ref,pin[1:]]==name,(ref,pin,name)
for i in range(1,7):
 prefix='CH%d_'%i
 check('F%d'%(i+1),p1='V24_BUS',p2=prefix+'IN')
 check('U%d'%(i+9),p1=prefix+'IN',p2=prefix+'IN',p5=prefix+'IN',p17=prefix+'VOUT',p18=prefix+'VOUT',p8='GND',p25='GND',p10=prefix+'ILIM',p12=prefix+'EN',p14=prefix+'FLT_N')
 check('RV%d'%i,p1=prefix+'TRIM',p2='GND',p3='GND')
 check('D%d'%(40+i),p1=prefix+'FLT_N',p2='FAULT_N')
 check('J%d'%(i+2),p1=prefix+'VOUT',p2=prefix+'CW_D',p3=prefix+'WW_D')
check('U4',p11='LOAD_ARM',p12='FAULT_N')
check('U21',p1='RUN_OK',p2='BUS_OK',p3='CLR_N',p4='ARM_Q',p5='LOAD_ARM',p6='LOAD_EN')
check('U20',p1='CLR_N',p2='V3P3',p3='LOAD_ARM',p4='V3P3',p5='ARM_Q')
print('L1',[(p.GetNumber(),p.GetNetname()) for p in table['L1'].Pads()])
prod=Path('production')
cpl=list(csv.DictReader(open(prod/'cpl-jlc.csv')))
bom=[r for row in csv.DictReader(open(prod/'bom-jlc.csv')) for r in row['Designator'].split(',')]
assert len(bom)==len(cpl)==len(set(bom))==len({r['Designator'] for r in cpl})==313
assert set(bom)=={r['Designator'] for r in cpl}=={ref for ref in table if not re.fullmatch('(TP|H)[0-9]+',ref)}
print('pads',collections.Counter(p.GetAttribute() for ref in bom for p in table[ref].Pads() if p.GetNumber()))
for r in cpl:
 f=table[r['Designator']]
 assert not f.IsFlipped()
 pos=f.GetPosition()
 if r['Designator']=='J12':pos.y+=1270000
 assert abs(float(r['Mid X'][:-2])-pos.x/1e6)<.001 and abs(float(r['Mid Y'][:-2])+pos.y/1e6)<.001
 assert abs((float(r['Rotation'])-f.GetOrientationDegrees())%360)<.001
print('widths',[(netname,min(k.ToMM(t.GetWidth()) for t in b.GetTracks() if t.GetNetname()==netname and not isinstance(t,k.PCB_VIA))) for netname in ['V24_IN','V24_FUSED','V24_PROT','CH1_VOUT']])
vias=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)]
print('vias',len(vias))
for i in range(10,16):
 ep=table['U%d'%i].FindPadByNumber('25')
 assert len([t for t in vias if ep.HitTest(t.GetPosition()) and t.GetNetname()=='GND'])==4
with zipfile.ZipFile(prod/'cct-23-gerber.zip') as z:
 assert len(z.namelist())==12
 for name in z.namelist():
  data=z.read(name).decode()
  assert data.strip().endswith('M30' if name.endswith('drl') else 'M02*')
  if name.endswith('gm1'):
   coords=re.findall('X(-?[0-9]+)Y(-?[0-9]+)D',data)
   assert set(coords)=={('0','0'),('160000000','0'),('0','-204000000'),('160000000','-204000000')}
print('passed')
check('U23',p1='GND',p2='GND',p3='GND',p11='LOAD_EN',p12='CLR_N',p14='I2C_SCL',p15='I2C_SDA',p16='V3P3')
for i,pin in enumerate([4,5,6,7,9,10],1):
 gate='U24' if i<=3 else 'U25'
 a,en,out=[(1,2,3),(4,5,6),(9,10,8)][(i-1)%3]
 assert net['U23',str(pin)]==net[gate,str(a)]==net[f'R{209+i}','1']==f'REQ{i}'
 assert net[f'R{209+i}','2']=='GND' and net[gate,str(en)]=='LOAD_EN'
 assert net[gate,str(out)]==net[f'R{101+i*10}','2']==f'SWITCH{i}'
 assert net[f'R{101+i*10}','1']==f'CH{i}_EN'
assert not any(t.GetNetname()=='SW_NODE' and (isinstance(t,k.PCB_VIA) or t.GetLayer()!=k.F_Cu) for t in b.GetTracks())
p=k
pads=[a for a in b.GetPads() if a.GetAttribute()==p.PAD_ATTRIB_SMD and a.GetNumber()]
rows=[]
holes=[(t,t.GetDrillValue(),'via') for t in b.GetTracks() if isinstance(t,p.PCB_VIA)]+[(a,a.GetDrillSize().x,'PTH') for a in b.GetPads() if a.GetAttribute()==p.PAD_ATTRIB_PTH]
for t,d,k in holes:
 v=t.GetPosition()
 for a in pads:
  if (a.GetPosition()-v).EuclideanNorm()>6e6:continue
  if a.HitTest(v):rows.append([a.GetParentFootprint().GetReference(),a.GetNumber(),a.GetNetname(),*tuple(round(i/1e6,5) for i in (v.x,v.y)),d/1e6,k])
with open('production/pad-drills.csv') as f:
 assert sorted(rows)==sorted([r[:3]+list(map(float,r[3:6]))+[r[6]] for r in list(csv.reader(f))[1:]])
z=zipfile.ZipFile('production/cct-23-gerber.zip')
d={}
for l in z.read(next(n for n in z.namelist() if n.endswith('-PTH.drl'))).decode().splitlines():
 if re.fullmatch('T[0-9]+',l):t=l
 if m:=re.fullmatch('X([.0-9]+)Y-([.0-9]+)',l):d[(float(m[1]),float(m[2]))]=t
c=collections.Counter()
for r in list(csv.reader(open('production/pad-drills.csv')))[1:]:
 p=(float(r[3]),float(r[4]))
 dist,x=min((math.dist(p,x),x) for x in d)
 assert dist<0.001,(p,x)
 c[d[x]]+=1
print(c)
assert c=={'T1':27,'T2':4}
print('Verified six branch gates, feedback pins, SW layer, and drill list.')

# v2.3 regression tests. Match each driver, both series resistors and its MOS.
import pcbnew as pcb
lengths=[]
for i in range(12):
 name=f"CH{i//2+1}_{('CW','WW')[i%2]}_G"
 driver=table['U6' if i<8 else 'U7']
 assert sum(a.GetNetname()==name+'S' for a in driver.Pads())==1
 src='R'+str(220+i)
 end='R'+str(16+6*(i//2)+i%2)
 check(src,p1=name+'S',p2=name)
 check(end,p1=name,p2=name+'R')
 check('Q'+str(7+i),p1=name+'R')
 for ref in (src,end):
  assert table[ref].GetValue()=='RC0603FR-0747RL'
  assert any(r['Comment']==table[ref].GetValue() and ref in r['Designator'].split(',') for r in csv.DictReader(open(prod/'bom-jlc.csv')))
 tracks=[t for t in b.GetTracks() if t.GetNetname()==name+'S']
 assert all(t.GetLayer()==pcb.F_Cu and not isinstance(t,pcb.PCB_VIA) for t in tracks)
 lengths.append(sum(t.GetLength() for t in tracks)/1e6)
assert max(lengths)<10
print('Driver to first resistor (mm)',[round(x,2) for x in lengths])
assert not any(r[0].startswith('Q') for r in rows)
for name,y,w in [('V24_IN',173,7),('V24_FUSED',167,6),('V24_PROT',73.5,4)]:
 z=next(z for z in b.Zones() if z.GetNetname()==name)
 covered=sum(z.HitTestFilledArea(z.GetLayer(),pcb.VECTOR2I(x*100000,int(y*1e6))) for x in range(1010,1300))/10
 print(name, 'sampled fill (mm) at y=', y, covered)
 assert covered>=w
