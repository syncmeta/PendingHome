"""Run with python3 (numpy, scipy) from this directory. KiCad 9 system Python extracts fills."""
import json
import subprocess
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

extract = """
import pcbnew as k,json
b=k.LoadBoard('cct-23.kicad_pcb')
for z in b.Zones():
 n=z.GetNetname()
 if n not in ('V24_IN','V24_FUSED','V24_PROT'):continue
 pads=[]
 for f in b.GetFootprints():
  for p in f.Pads():
   if p.GetNetname()==n and f.GetReference() in ('J1','F1','Q1','Q2','RS1'):
    pads.append((f.GetReference(),*[v/1e6 for v in p.GetPosition()],*[v/1e6 for v in p.GetSize()]))
 box=z.GetBoundingBox()
 for step in (250000,200000):
  xs=range(box.GetX(),box.GetX()+box.GetWidth(),step)
  ys=range(box.GetY(),box.GetY()+box.GetHeight(),step)
  print(json.dumps([n,pads,list(xs),list(ys),[[z.HitTestFilledArea(z.GetLayer(),k.VECTOR2I(x,y)) for x in xs] for y in ys]]))
"""
def solve(mask, high, low):
    # Unit sheet resistance, fixed pad potentials. Discard disconnected islands.
    nodes = np.arange(mask.size).reshape(mask.shape)
    edges = []
    for axis in (0,1):
        a,b = np.moveaxis(nodes,axis,0), np.moveaxis(mask,axis,0)
        live = b[1:] & b[:-1]
        edges.append((a[:-1][live],a[1:][live]))
    i,j = np.hstack(edges)
    adj = sparse.csr_matrix((np.ones(len(i)),(i,j)),shape=(mask.size,)*2)
    adj = adj + adj.T
    _,labels = sparse.csgraph.connected_components(adj)
    lap = sparse.csgraph.laplacian(adj).tocsr()
    v = high.ravel().astype(float)
    free = np.isin(labels,np.unique(labels[high.ravel()])) & ~(high|low).ravel()
    v[free] = spsolve(lap[free][:,free],-(lap@v)[free])
    conductance = np.sum((v[i]-v[j])**2)
    assert conductance > 0.01
    return 1 / conductance

print('net grid_mm mOhm20 mV12A20 W12A20 mV12A80')
for line in subprocess.check_output(['/usr/bin/python3','-c',extract],text=True).splitlines():
    name,pads,x,y,fill = json.loads(line)
    X,Y = np.meshgrid(np.array(x)/1e6,np.array(y)/1e6)
    mask = np.array(fill)
    high,low = np.zeros_like(mask),np.zeros_like(mask)
    for ref,u,v,w,h in pads:
        # Idealized plated barrel contact or rotated rectangular SMD pad.
        if ref in ('F1','J1'):
            pad = np.hypot(X-u,Y-v) <= (0.9 if ref=='F1' else 0.8)
        else:
            pad = (abs(X-u)<=h/2) & (abs(Y-v)<=w/2)
        if ref[0] == dict(V24_IN='J',V24_FUSED='F',V24_PROT='Q')[name]:
            high |= pad
        else:
            low |= pad
    r = solve(mask,high & mask,low & mask)*1.724e-8/35e-6
    print(name,(x[1]-x[0])/1e6,*[round(a,4) for a in (r*1000,r*12000,r*144,r*12000*(1+0.00393*60))])
