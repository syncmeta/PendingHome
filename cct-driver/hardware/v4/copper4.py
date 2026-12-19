"""Study routing, millimetres. Requires an unrouted board as input."""
import pcbnew as k,sys,os,csv,hashlib
b=k.LoadBoard(sys.argv[1])
mm=k.FromMM
def p(x,y):return k.VECTOR2I(mm(float(x)),mm(float(y)))
# Test pads positioned in design.py
def pour(net,layer,points):
 z=k.ZONE(b);z.SetLayer(layer);z.SetNet(b.FindNet(net));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
 z.SetLocalClearance(mm(.32));z.SetMinThickness(mm(.25))
 poly=k.SHAPE_POLY_SET();poly.NewOutline()
 for x,y in points:poly.Append(mm(float(x)),mm(float(y)))
 z.SetOutline(poly);poly.thisown=False;b.Add(z)
def plane(n,layer,x,y,u,v):pour(n,layer,[(x,y),(u,y),(u,v),(x,v)])
plane('GND',k.In1_Cu,1,-45,149,124)
plane('BUS24',k.In2_Cu,1,10,149,47)
plane('V3P3',k.In2_Cu,1,-45,149,9)
plane('V5',k.In2_Cu,1,48,149,121)
# Feed converter and logic from the lower V5 plane through a separate B.Cu feeder.
# VIN_RAW, AFUSE, FUSED24 and VIN24 are separate polygons.
pour('VIN_RAW',k.F_Cu,[(6,-38),(25,-38),(25,-32),(17,-32),(14,-29),(14,-23),(6,-23)])
plane('AFUSE',k.F_Cu,12.5,-31,28,-8)
plane('FUSED24',k.F_Cu,1,-15,11.9,6)
plane('VIN24',k.B_Cu,1,1,20,22)
plane('VIN24',k.F_Cu,13,1,20,8)
plane('VIN24',k.F_Cu,1,16,9,23)
plane('BUS24',k.F_Cu,10,10,20,22)
# Replay frozen verified geometry only with matching component placement.
if hashlib.sha256(open('channels.csv','rb').read()).hexdigest()!='8b05ea079e20bf2b870d2151207b82907251fa453a14c37af85ad9e62bc080aa':
 raise SystemExit("Netlist or placement changed. Re-route before replay.")
with open('tracks.csv') as f:
 rows=csv.reader(f)
 next(rows)
 for net,layer,width,x,y,u,v in rows:
  start=k.VECTOR2I(int(x),int(y))
  if layer=='via':
   t=k.PCB_VIA(b)
   t.SetPosition(start)
   t.SetWidth(k.F_Cu,int(width))
   t.SetDrill(mm(.3))
  else:
   t=k.PCB_TRACK(b)
   t.SetLayer({'F.Cu':k.F_Cu,'B.Cu':k.B_Cu}[layer])
   t.SetStart(start)
   t.SetEnd(k.VECTOR2I(int(u),int(v)))
   t.SetWidth(int(width))
  t.SetNet(b.FindNet(net))
  b.Add(t)
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard(sys.argv[2],b)
os._exit(0)
