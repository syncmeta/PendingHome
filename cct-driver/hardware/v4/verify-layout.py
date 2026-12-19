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
assert b.GetCopperLayerCount()==4
assert {(p.x,p.y) for s in b.GetDrawings() if s.GetLayer()==k.Edge_Cuts
        for p in (s.GetStart(),s.GetEnd())}=={(k.FromMM(x),k.FromMM(y)) for x in (0,150) for y in (-46,118)}
for j,(x,y) in enumerate([(4,-41),(146,-23),(4,114),(146,114)],1):
    fp=fps['H'+str(j)]
    assert tuple(fp.GetPosition())==(k.FromMM(x),k.FromMM(y))
    assert tuple(next(iter(fp.Pads())).GetDrillSize())==(3200000,3200000)
for i in range(1,7):
    assert rows[f'F{i}'][1:3]==['0451004.MRL','Board:Nano2']
    assert rows[f'F{i}'][5:]==['BUS24',f'F{i}']
    for n in ('BUS24',f'F{i}'):
        assert sum(r[0]==n and r[1]=='via' and abs(int(r[3])-k.FromMM(15+24*(i-1)))<4000000
                   and 43000000<=int(r[4])<=47000000 for r in tracks)==3
print('PASS 150 x 164 mm, M3 pattern and six fuse feeds')
