"""KiCad 9 Python. Generate a quote-only option, never modify production."""
import csv
from pathlib import Path
import pcbnew as k
folder=Path(__file__).resolve().parent
board=k.LoadBoard(str(folder.parent/'cct-23.kicad_pcb'))
with open(folder.parent/'production/bom-jlc.csv') as stream:
    rows=list(csv.reader(stream))
row,=[r for r in rows if r[3]=='C1850276']
assert row[0]=='TPS26630RGER' and row[1].split(',')==[f'U{i}' for i in range(10,16)]
for i,ref in enumerate(row[1].split(','),1):
    fp=board.FindFootprintByReference(ref)
    nets={int(p.GetNumber()):p.GetNetname() for p in fp.Pads() if p.GetNumber()}
    prefix=f'CH{i}_'
    expected=['IN','IN','','','IN','GND','GND','GND','DV','ILIM','','EN','IMON','FLT_N','GND','','VOUT','VOUT']+['']*6+['GND']
    assert nets=={j:(prefix+n if n not in ('','GND') else n) for j,n in enumerate(expected,1)},ref
row[0],row[3]='TPS26632RGER','C1850278'
refs=[ref for r in rows[1:] for ref in r[1].split(',')]
assert len(refs)==len(set(refs))==313
with open(folder/'QUOTE-ONLY-26632.csv','w',newline='') as out:
    csv.writer(out,lineterminator='\n').writerows(rows)
print('Six pin maps checked, 313 references, quote only')
