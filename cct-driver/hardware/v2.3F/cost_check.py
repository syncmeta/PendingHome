"""Check that only trim components and the limit resistors differ from v2.3."""
import csv
from decimal import Decimal
from pathlib import Path
base=Path(__file__).resolve().parent

def read(folder):
    refs={}
    with (base/folder/'production/bom-jlc.csv').open() as f:
        for value,group,package,code in list(csv.reader(f))[1:]:
            for r in group.split(','):
                assert r not in refs
                refs[r]=(value,package,code)
    return refs
a,b=read('../v2.3'),read('.')
assert set(a)-set(b)=={f'RV{i}' for i in range(1,7)}
assert {r for r in b if b[r]!=a[r]}=={f'R{i}0' for i in range(11,17)}
assert all(b[f'R{i}0']==a['R9'] for i in range(11,17))
with (base/'../v2.2/production/cost-5pcs.csv').open(encoding='utf-8-sig') as f:
    rows={r[0]:r for r in csv.reader(f)}
delta=Decimal(0)
for code in ('C116324','C23046','C23186'):
    row=rows[code]
    old,new=[5*sum(v[2]==code for v in table.values()) for table in [a,b]]
    assert int(row[4])==old and new<=int(row[12])
    if new==0:
        delta+=Decimal(row[8])
    print(code,old,new,'existing pack',row[12])
print('Five boards CNY before screening:',delta)
