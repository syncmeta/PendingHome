"""Historical retail prices only, no SMT quote."""
from decimal import Decimal
import csv,json,collections
codes=dict(zip(['10k','4k7','KF2EDGV','BZT52C12','SS36B','RLP25FEGR002','UMW 20N06'],
               ['C25804','C23162','C441333','C19077410','C35490','C459679','C2890395']))
catalog=json.load(open('cn-history.json'))
groups=collections.defaultdict(list)
for ref,val,fp,*_ in csv.reader(open('channels.csv')):
    if not ref.startswith('TP'):
        groups[val,fp].append(ref)
with open('cn-inquiry.csv','w',encoding='utf-8-sig') as f:
    w=csv.writer(f)
    w.writerow('位号 设计值 封装 单板净用量 国内候选编号 品牌 型号 一板买入 一板元 五板买入 五板元 历史来源'.split())
    totals=[Decimal(0),Decimal(0)]
    known=0
    for (value,fp),refs in sorted(groups.items()):
        n=len(refs)
        code=codes.get(value,'')
        row=[' '.join(refs),value,fp,n,code]
        if code:
            model,brand,step,prices,url=catalog[code]
            row.extend([brand,model])
            known+=n
            for i,b in enumerate((1,5)):
                qty=((max(n*b,prices[0][0])+step-1)//step)*step
                price=Decimal(max(p for p in prices if p[0]<=qty)[1])
                row.extend([qty,qty*price])
                totals[i]+=qty*price
            row.append(url)
        w.writerow(row+['']*(12-len(row)))
    print('priced positions, total positions, groups',known,sum(map(len,groups.values())),len(groups))
    print('partial retail CNY',*totals)
