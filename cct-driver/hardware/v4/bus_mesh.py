"""Estimate DC resistance of BUS24 on In2 only. Ideal via contacts and uniform copper."""
import subprocess,json,numpy as np
from scipy.sparse import csr_matrix,csgraph
from scipy.sparse.linalg import spsolve
src="""
import pcbnew as k,json
b=k.LoadBoard('power4.kicad_pcb')
z=next(z for z in b.Zones() if z.GetLayer()==k.In2_Cu and z.GetNetname()=='BUS24')
pts=[list(t.GetPosition()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()=='BUS24']
for step in (250000,200000):
 x=range(1000000,149000001,step)
 y=range(10000000,47000001,step)
 print(json.dumps((step,pts,[[z.HitTestFilledArea(k.In2_Cu,k.VECTOR2I(i,j)) for i in x] for j in y])))
"""
for line in subprocess.check_output(['/usr/bin/python3','-c',src],text=True).splitlines():
 step,pts,data=json.loads(line)
 live=np.array(data,dtype=bool)
 y,x=np.indices(live.shape)*step
 x+=1000000
 y+=10000000
 nodes=np.arange(live.size).reshape(live.shape)
 a=[];b=[]
 for axis in [0,1]:
  q=np.moveaxis(live,axis,0)
  p=np.moveaxis(nodes,axis,0)
  ok=q[:-1]&q[1:]
  a.extend(p[:-1][ok]);b.extend(p[1:][ok])
 adj=csr_matrix((np.ones(len(a)),(a,b)),shape=(live.size,)*2)
 adj=adj+adj.T
 _,components=csgraph.connected_components(adj)
 contacts=[]
 for i in range(7):
  target=np.zeros_like(live)
  for u,v in pts:
   if (i==0 and v<23000000) or (i>0 and 42e6<v<44e6 and abs(u-(12.8+(i-1)*24)*1e6)<2e6):
    target|=((x-u)**2+(y-v)**2<325000**2)&live
  assert target.any()
  contacts.append(target.ravel())
 high=contacts[0]
 current=np.zeros(live.size)
 for pad in contacts[1:]:current[pad]=2/pad.sum()
 keep=(components==components[np.where(high)[0][0]]) & ~high
 assert np.isclose(current[keep].sum(),12)
 lap=csgraph.laplacian(adj).tocsr()
 voltage=np.zeros(live.size)
 voltage[keep]=spsolve(lap[keep][:,keep],current[keep])
 for foil in [18,35]:
  sheet=1.724e-8*(1+.00393*60)/(foil*1e-6)
  print('grid mm',step/1e6,'copper um',foil,'80C, drops mV',*[round(voltage[q].mean()*sheet*1000,2) for q in contacts[1:]],'W',round(voltage@current*sheet,3))
