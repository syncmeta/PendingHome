"""Export uncorrected orientation data to be reviewed before domestic assembly."""
from pathlib import Path
import csv,sys,zipfile
tmp=Path(sys.argv[1])
d=Path('review')
parts=list(csv.DictReader(open('cn-inquiry.csv',encoding='utf-8-sig')))
idx={ref:r for r in parts for ref in r['位号'].split()}
assert len(idx)==292
manual={ref for ref in idx if ref.startswith('J') or ref=='F80'}
smd=set(idx)-manual
pos={r['Ref']:r for r in csv.DictReader((tmp/'pos.csv').open())}
assert set(idx)<=pos.keys()
for ref in idx:
 assert pos[ref]['Val']==idx[ref]['设计值'],ref
for group,name in [(smd,'smt'),(manual,'manual')]:
 with (d/(name+'-bom-review.csv')).open('w',encoding='utf-8-sig') as f:
  w=csv.writer(f,lineterminator='\n')
  w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
  for r in parts:
   refs=sorted(group.intersection(r['位号'].split()))
   if refs:w.writerow([r['型号'] or r['设计值'].replace('SGM48524AXS8G_TR','SGM48524AXS8G/TR'),','.join(refs),r['封装'],r['国内候选编号']])
with (d/'smt-cpl-review.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
 for ref in sorted(smd):
  r=pos[ref]
  assert r['Side']=='top'
  w.writerow([ref,r['PosX']+'mm',r['PosY']+'mm','Top',r['Rot']])
files=[p for p in tmp.iterdir() if p.name!='pos.csv']
print(len(smd),'SMT',len(manual),'manual',len(files),'plots/drills')
print([p.name for p in files])
assert any(p.suffix=='.drl' for p in files)
assert len(files)>=12
with zipfile.ZipFile(d/'CCT4-DFM-ONLY.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(files):z.write(p,p.name)
