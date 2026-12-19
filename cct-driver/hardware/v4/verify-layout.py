"""KiCad 9 Python. Cross-check physical pad nodes against pin table and trace snapshot."""
import pcbnew as k,csv,collections
b=k.LoadBoard('power4.kicad_pcb')
with open('channels.csv') as f: rows={r[0]:r for r in csv.reader(f)}
fps={fp.GetReference():fp for fp in b.GetFootprints()}
assert len(fps)==len(rows)+4
for ref,(_,value,_,x,y,*nodes) in rows.items():
 fp=fps[ref]
 assert value==fp.GetValue(),ref
 assert abs(float(x)-k.ToMM(fp.GetPosition().x))<.00001 and abs(float(y)-k.ToMM(fp.GetPosition().y))<.00001,ref
 for pad in fp.Pads():
  if pad.GetNumber():
   want=nodes[int(pad.GetNumber())-1]
   if want!='NC':assert pad.GetNetname()==want,(ref,pad.GetNumber(),want)
tracks=[]
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):
  assert t.GetDrillValue()==300000
  row=[t.GetNetname(),'via',t.GetWidth(k.F_Cu),*t.GetPosition(),'','']
 else:row=[t.GetNetname(),t.GetLayerName(),t.GetWidth(),*t.GetStart(),*t.GetEnd()]
 tracks.append(tuple(map(str,row)))
with open('tracks.csv') as f:
 r=csv.reader(f)
 next(r)
 assert collections.Counter(tracks)==collections.Counter(map(tuple,r))
print('PASS board positions, assigned pads, widths, vias and track endpoints')
