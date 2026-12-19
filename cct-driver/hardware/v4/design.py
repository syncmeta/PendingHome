"""Generate a standalone design study. Run in a scratch copy, overwrites placement."""
import pcbnew as k,os,re,uuid,csv,gc
from pathlib import Path
gc.disable()
board=k.BOARD()
board.SetCopperLayerCount(4)
mm=k.FromMM
def vector(x,y):
    return k.VECTOR2I(mm(float(x)),mm(float(y)))
def net(name):
    item=board.FindNet(name)
    if not item:
        item=k.NETINFO_ITEM(board,name)
        board.Add(item)
    return item
def uid():
    return str(uuid.uuid4())
libs={}
instances=[]
rows=[]
G='GND'
V='V3P3'
res='Resistor_SMD:R_0603_1608Metric'
cap='Capacitor_SMD:C_0603_1608Metric'
tp='TestPoint:TestPoint_Pad_D1.5mm'
so='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
def prop(name,val,x,y):
    return f'(property "{name}" "{val}" (at {x} {y} 0) (effects (font (size 1.1 1.1))))'
def add(ref,val,foot,x,y,nets,sx,sy,names=None):
    assert all(row[0]!=ref for row in rows),ref
    x,y={"TP118":(22,7),"TP120":(32,4),"TP121":(34,12),"TP122":(44,13),"TP123":(99,13),"TP124":(87,18),"TP111":(126,15)}.get(ref,(x,y))
    lib,fn=foot.split(':')
    fp=k.FootprintLoad(str(Path('Board.pretty').resolve()) if lib=='Board' else str(Path('../kicad-lib/cct.pretty').resolve()) if lib=='cct' else '/usr/share/kicad/footprints/'+lib+'.pretty',fn)
    assert fp,foot
    fp.SetFPID(k.LIB_ID(lib,fn))
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(vector(x,y))
    if ref=='J80':fp.SetOrientationDegrees(180)
    board.Add(fp)
    if ref.startswith("TP"):fp.SetExcludedFromBOM(False)
    fp.Reference().SetTextSize(vector(.68,.68))
    fp.Reference().SetTextThickness(mm(.11))
    fp.Reference().SetLayer(k.F_Fab)
    fp.Value().SetVisible(False)
    numbers=set()
    for pad in fp.Pads():
        if pad.GetNumber():
            i=int(pad.GetNumber())
            numbers.add(i)
            if nets[i-1]:
                pad.SetNet(net(nets[i-1]))
    assert numbers==set(range(1,len(nets)+1)),ref
    names=names or [str(i+1) for i in range(len(nets))]
    kind=re.sub('[0-9]','',ref)+str(len(nets))+'_'+re.sub('[^a-zA-Z0-9]','',val)
    key='PH:NEW'+kind
    half=(len(nets)+1)//2
    height=half*2.54
    symbol=[f'(symbol "{key}" (in_bom yes) (on_board yes)',prop('Reference',kind,0,3),prop('Value',val,0,-height),f'(symbol "NEW{kind}_1_1" (rectangle (start -8 1.27) (end 8 {-height+1.27}) (stroke (width 0.25) (type default)) (fill (type background)))']
    inst_id=uid()
    inst=[f'(symbol (lib_id "{key}") (at {sx} {sy} 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{inst_id}")',prop('Reference',ref,sx,sy-2.7),prop('Value',val,sx,sy+height+.25),f'(property "Footprint" "{foot}" (at {sx} {sy} 0) (effects (font (size 1 1)) hide))']
    for i,(name,node) in enumerate(zip(names,nets)):
        left=i<half
        dx=-10.16 if left else 10.16
        dy=(i if left else i-half)*2.54
        symbol.append(f'(pin passive line (at {dx} {-dy} {0 if left else 180}) (length 2.54) (name "{name}" (effects (font (size 0.85 0.85)))) (number "{i+1}" (effects (font (size 0.8 0.8)))))')
        inst.append(f'(pin "{i+1}" (uuid "{uid()}"))')
        pos=f'{sx+dx:.2f} {sy+dy:.2f}'
        if node:
            instances.append(f'(global_label "{node}" (shape passive) (at {pos} {180 if left else 0}) (effects (font (size 1 1)) (justify left)) (uuid "{uid()}"))')
        else:
            instances.append(f'(no_connect (at {pos}) (uuid "{uid()}"))')
    libs[key]='\n'.join(symbol)+'))'
    instances.append('\n'.join(inst)+')')
    rows.append([ref,val,foot,x,y,*[s or 'NC' for s in nets]])
for a,b in zip([(0,-46),(150,-46),(150,125),(0,125)],[(150,-46),(150,125),(0,125),(0,-46)]):
 t=k.PCB_SHAPE(board);t.SetShape(k.SHAPE_T_SEGMENT);t.SetLayer(k.Edge_Cuts);t.SetStart(vector(*a));t.SetEnd(vector(*b));t.SetWidth(50000);board.Add(t)
t14='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
for i in range(1,7):
 x=15+24*(i-1)
 sy=25.4
 def put(ref,val,foot,dx,y,nodes,pins=None):
  global sy
  nodes=[s.replace('@',str(i)) for s in nodes.split()]
  add(ref,val,foot,x+dx,y,nodes,76.2+127*(i-1),sy,pins.split() if pins else None)
  sy+=30.48 if len(nodes)>4 else 12.7
 put(f'F{i}','DC_FUSE_TBD','Fuse:Fuse_1812_4532Metric',0,45,'BUS24 F@')
 put(f'U{i}','TPS42S40BQ-TSAR-S','Package_SO:TSSOP-14-1EP_4.4x5mm_P0.65mm',0,55,'GND GND ON@ GND OUT@ OUT@ OUT@ F@ F@ F@ GND ON@ ICL@ CS@ GND','NC GND IN NC OUT OUT OUT VS VS VS NC DEN ICL CS EP')
 put(f'C{i}','100n 100V','Capacitor_SMD:C_0805_2012Metric',5.7,56,'F@ GND')
 put(f'D{i}','SS36B','Diode_SMD:D_SMB',-4,61.5,'OUT@ GND')
 for j,(val,dx,y,nodes) in enumerate([('706R 0.1%',6,53,'ICL@ GND'),('510R 1%',6,50,'CS@ GND'),('10k 0.1%',6,60,'CS@ MON@'),('10k 0.1%',6,62,'MON@ GND'),('2k2',-6,53,'ON@ GND'),('10k',-6,65,'CLR@ SAFE'),('10k',-6,68,'REQ@ GND')]):
  put(f'R{i*10+j}',val,res,dx,y,nodes)
 for j,side in enumerate(('CW','WW')):
  dx=5.6*(2*j-1)
  put(f'Q{2*i-1+j}','UMW 20N06','Package_TO_SOT_SMD:TO-252-2',dx,97,f'{side}G@ {side}@ GND','G D S')
  put(f'R{100+2*i+j}','22R',res,dx,88,f'{side}DRV@ {side}G@')
  put(f'R{120+2*i+j}','10k',res,dx,90,f'{side}G@ GND')
  put(f'D{10+2*i+j}','SS36B','Diode_SMD:D_SMB',dx,104,f'OUT@ {side}@')
 put(f'U{60+i}','SGM48524AXS8G_TR','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',0,81,'ON@ CWPWM@ GND WWPWM@ WWDRV@ V5 CWDRV@ ON@','ENA INA GND INB OUTB VDD OUTA ENB')
 put(f'C{260+i}','1u X7R','Capacitor_SMD:C_0805_2012Metric',6,80,'V5 GND')
 for j,side in enumerate(('CW','WW')):
  put(f'R{300+2*i+j}','10k',res,-6,76+3*j,f'{side}PWM@ GND')
 put(f'J{i}','KF2EDGV','cct:CONN-TH_3P-P3.81_KF2EDGV-3.81-3P',0,112,'OUT@ CW@ WW@')
 if i%2:
  j=i+1
  put(f'U{10+i}','LM393_5V_TBD','Package_SO:TSSOP-8_3x3mm_P0.65mm',12,65,f'CLR@ MON@ REF1V8 GND REF1V8 MON{j} CLR{j} V5','O1 M1 P1 GND P2 M2 O2 VCC')
  put(f'U{20+i}','74HC74',t14,12,74,f'CLR@ IDLE@ REARM V3P3 OK@ TRIP@ GND TRIP{j} OK{j} V3P3 REARM IDLE{j} CLR{j} V3P3','CLR1 D1 CLK1 PRE1 Q1 NQ1 GND NQ2 Q2 PRE2 CLK2 D2 CLR2 VCC')
  put(f'U{30+i}','74LVC08',t14,12,82,f'OK@ REQ@ GO@ GO@ SAFE ON@ GND ON{j} SAFE GO{j} GO{j} REQ{j} OK{j} V3P3','A1 B1 Y1 A2 B2 Y2 GND Y3 A3 B3 Y4 A4 B4 VCC')
  for m,y in enumerate([65,74,82]):
   put(f'C{10*i+m}','100n',cap,12 if m==0 else 18,61 if m==0 else y,('V5' if m==0 else 'V3P3')+' GND')
 for j,node in enumerate(['CWPWM','WWPWM','TRIP','REQ']):
  put(f'TP{10*i+j}',node,tp,4*j-6,38,node+'@')
 for j,node in enumerate(['CS','CLR','ON']):
  put(f'TP{10*i+4+j}',node,tp,4*j-4,41.4,node+'@')
add('U40','74HC14',t14,102,27,'REQ1 IDLE1 REQ2 IDLE2 REQ3 IDLE3 GND IDLE4 REQ4 IDLE5 REQ5 IDLE6 REQ6 V3P3'.split(),330.2,660.4,'A1 Y1 A2 Y2 A3 Y3 GND Y4 A4 Y5 A5 Y6 A6 VCC'.split())
add('C40','100n',cap,108,24,['V3P3','GND'],431.8,660.4)
for j,node in enumerate(['SAFE','REARM']):
 add(f'R{201+j}','10k',res,60+5*j,27,[node,'GND'],76.2+101.6*j,660.4)
for i,node in enumerate(['SAFE','REARM','REF1V8','V3P3','V5','GND','BUS24']):
 add(f'TP{100+i}',node,tp,60+i*5,31,[node],76.2+101.6*i,635.0)
#MASTER
# Master cutoff, VIN24 is downstream of external fuse and surge protection.
def master(ref,value,foot,x,y,nodes,pins=None):
 idx=len(rows)-base
 add(ref,value,foot,x,y,nodes.split(' '),812.8+76.2*(idx%5),25.4+33.02*(idx//5),pins.split() if pins else None)
base=len(rows)
master('Q50','PMOS60V_TBD','Package_TO_SOT_SMD:TO-263-2',13,16,'PGATE BUS24 VIN24','G D S')
master('Q51','NPN60V_TBD','Package_TO_SOT_SMD:SOT-23',37,18,'BASE GND SINK','B E C')
master('D50','BZT52C12','Diode_SMD:D_SOD-123',24,10,'VIN24 PGATE','K A')
master('R210','4k7',res,24,14,'VIN24 PGATE')
master('R211','2k2 1W','Resistor_SMD:R_2512_6332Metric',27,19,'PGATE SINK')
master('R212','2k2',res,38,13,'MAIN_EN BASE')
master('R213','47k',res,38,23,'BASE GND')
master('U50','LM393_5V_TBD','Package_SO:TSSOP-8_3x3mm_P0.65mm',51,14,'WIN REF1V8 UV GND REF1V8 OV WIN V5','O1 M1 P1 GND P2 M2 O2 VCC')
for j,(v,ns) in enumerate([('110k','VIN24 UV'),('10k','UV GND'),('140k','VIN24 OV'),('10k','OV GND')]):
 master('R'+str(214+j),v+' 0.1%',res,46+5*(j%2),5+3*(j//2),ns)
master('R218','10k',res,51,21,'WIN V3P3')
master('U51','74LVC08',t14,66,13,'WIN RAIL_OK PWR_OK WD_OK TEMP_OK ENV_OK GND PERMIT RUN_OK READY READY ENV_OK PWR_OK V3P3','A1 B1 Y1 A2 B2 Y2 GND Y3 A3 B3 Y4 A4 B4 VCC')
master('U52','74HC74',t14,82,13,'PERMIT V3P3 MASTER_ARM V3P3 SAFE  GND  MAIN_EN V3P3 MASTER_ARM V3P3 MAIN_CLR V3P3','CLR1 D1 CLK1 PRE1 Q1 NQ1 GND NQ2 Q2 PRE2 CLK2 D2 CLR2 VCC')
for j,x in enumerate([56,72,88]):
 master('C'+str(250+j),'100n',cap,x,10,('V5' if not j else 'V3P3')+' GND')
for j,node in enumerate(['RAIL_OK','WD_OK','TEMP_OK','RUN_OK','MASTER_ARM','WIN','PERMIT','VIN24','PGATE']):
 x=60+5*j
 master('TP'+str(110+j),node,tp,x,4,node)
 if j<5: master('R'+str(220+j),'10k',res,x,21,node+' GND')
# Input shunt, high-side current amplifier, dual comparator & independent clear
master('R230','RLP25FEGR002','Resistor_SMD:R_2512_6332Metric',13,4,'FUSED24 VIN24')
master('U53','TPA191A2-SC6R','Package_TO_SOT_SMD:SOT-363_SC-70-6',25,4,'GND GND V5 FUSED24 VIN24 ISUM','REF GND VS INP INM OUT')
master('C253','100n',cap,29,4,'V5 GND')
master('U54','LM393_5V_TBD','Package_SO:TSSOP-8_3x3mm_P0.65mm',37,6,'WIN ISUM IREF GND IREF ISUM OC_OK V5','O1 M1 P1 GND P2 M2 O2 VCC')
master('C254','100n',cap,42,5,'V5 GND')
master('R231','10k 0.1%',res,32,9,'REF1V8 IREF')
master('R232','30k 0.1%',res,37,10,'IREF GND')
master('R233','10k',res,43,10,'OC_OK V3P3')
master('U55','74LVC1G08','Package_TO_SOT_SMD:SOT-23-5',94,13,'PERMIT OC_OK GND MAIN_CLR V3P3','A B GND Y VCC')
master('C255','100n',cap,94,9,'V3P3 GND')
# Retriggerable watchdog, positive edge, hold in reset until rails valid
master('U56','74HC123','Package_SO:TSSOP-16_4.4x5mm_P0.65mm',117,13,'GND HEART RAIL_OK  FALL_OK WDC2 WDR2 GND HEART V3P3 RAIL_OK  RISE_OK WDC WDR V3P3','A1 B1 CLR1 NQ1 Q2 C2 RC2 GND A2 B2 CLR2 NQ2 Q1 C1 RC1 VCC')
master('C256','100n',cap,123,10,'V3P3 GND')
master('C257','1u X7R','Capacitor_SMD:C_0805_2012Metric',123,14,'WDC WDR')
master('R234','330k',res,123,17,'V3P3 WDR')
master('R235','10k',res,111,12,'HEART GND')
master('C258','1u X7R','Capacitor_SMD:C_0805_2012Metric',111,14,'WDC2 WDR2')
master('R236','330k',res,111,17,'V3P3 WDR2')
master('U57','74LVC1G08','Package_TO_SOT_SMD:SOT-23-5',131,13,'RISE_OK FALL_OK GND WD_OK V3P3','A B GND Y VCC')
master('C259','100n',cap,131,9,'V3P3 GND')
for j,key in enumerate(['ISUM','IREF','OC_OK','MAIN_CLR','MAIN_EN','HEART']):
 master('TP'+str(120+j),key,tp,105+5*j,4,key)
#R5
# Low-voltage quad open-drain comparators. Outputs share a pull-up at the source.
quad='O2 O1 VCC M1 P1 M2 P2 M3 P3 M4 P4 GND O4 O3'
master('U70','LMV339_3V3_TBD',t14,120,28,
       'RAIL_OK RAIL_OK V3P3 VMON S5 VMON S33 VMON S18L S18H VMON GND RAIL_OK RAIL_OK',quad)
master('U71','LMV339_3V3_TBD',t14,37,30,
       'TEMP_OK TEMP_OK V3P3 THOT TMAIN TMAIN TOPEN THOT TBANK TBANK TOPEN GND TEMP_OK TEMP_OK',quad)
for j,(x,y,node) in enumerate([(126,26,'RAIL_OK'),(43,28,'TEMP_OK')]):
 master('C'+str(270+j),'100n',cap,x,y,'V3P3 GND')
 master('R'+str(400+j),'2k2',res,x,y+3,'V3P3 '+node)
# Separate monitor reference and adjustable 1.8 V shunt.
for j,(x,y,cathode,a) in enumerate([(24,28,'VMON','VMON'),(142,26,'REF1V8','FB18')]):
 master('U'+str(72+j),'SHUNT_1V24_TBD','Package_TO_SOT_SMD:SOT-23',x,y,a+' GND '+cathode,'REF A K')
 master('R'+str(402+j),'680R',res,x,y-4,'V3P3 '+cathode)
for j,(top,rail,key) in enumerate([('27k4','V5','S5'),('15k','V3P3','S33'),('3k83','REF1V8','S18L'),('5k23','REF1V8','S18H'),('4k53','REF1V8','FB18')]):
 x=128+4*j
 master('R'+str(410+2*j),top+' 0.1%',res,x,32,rail+' '+key)
 master('R'+str(411+2*j),'10k 0.1%',res,x,35,key+' GND')
for j,(v,ns) in enumerate([('402R','VMON TOPEN'),('11k','TOPEN THOT'),('8k2','THOT GND')]):
 master('R'+str(420+j),v+' 0.1%',res,48,26+3*j,ns)
for j,(x,y,node) in enumerate([(21,20,'TMAIN'),(75,49.5,'TBANK')]):
 master('TH'+str(j+1),'NTC10k_B3950_1%',res,x,y,node+' GND')
 master('R'+str(423+j),'2k2 0.1%',res,30,28+3*j,'VMON '+node)
for j,node in enumerate(['TMAIN','TBANK','THOT','TOPEN','VMON']):
 master('TP'+str(130+j),node,tp,8+4*j,34,node)
exec(Path('control.py').read_text())
with open('channels.csv' ,'w') as f:csv.writer(f,lineterminator='\n').writerows(rows)
lib='\n'.join(libs.values())
Path('PH.kicad_sym').write_text('(kicad_symbol_lib (version 20231120) (generator "PH")\n'+lib.replace('"PH:','"')+')')
Path('power4.kicad_sch').write_text('(kicad_sch (version 20231120) (generator "PH") (uuid "'+uid()+'") (paper "A0") (lib_symbols '+lib+')\n'+'\n'.join(instances)+')')
k.SaveBoard("blank.kicad_pcb",board)
os._exit(0)
