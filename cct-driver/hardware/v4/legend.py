"""Add connector legend to a freshly routed study board."""
import sys,pcbnew as k
b=k.LoadBoard(sys.argv[1])
def label(text,x,y,size=1):
 t=k.PCB_TEXT(b)
 t.SetLayer(k.F_SilkS)
 t.SetText(text)
 t.SetTextSize(k.VECTOR2I(k.FromMM(float(size)),k.FromMM(float(size))))
 t.SetTextThickness(k.FromMM(.14))
 t.SetPosition(k.VECTOR2I(k.FromMM(float(x)),k.FromMM(float(y))))
 b.Add(t)
for j in range(6):
 x=15+j*24
 for dx,name in [(-3.81,'+'),(0,'CW'),(3.81,'WW')]:
  label(name,x+dx,117.1)
 label(f'CH {j+1}',x+9,111,.85)
 label(f'F{j+1}',x-6,45,.85)
label('GND',14,-31.6,.8)
label('+24',22,-31.6,.8)
label('CCT V4.1  |  EVT ONLY',57,-42,1.4)
label('NO MAINS',81,-42,1)
label('WALL',90,-38)
for j,t in enumerate(['G','1','2','3','4']):label(t,94,-42+2.54*j,.8)
for j,t in enumerate(['G','TX','RX','IO0','EN']):label(t,145,-39+2.54*j,.8)
for j,t in enumerate(['3V3','ARM','CLR']):label(t,148,-17+2.54*j,.8)
label('STOP',144,-.5,.84)
k.SaveBoard('power4.kicad_pcb',b)
