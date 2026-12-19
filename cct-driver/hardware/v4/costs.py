"""Historical retail prices only, no SMT quote."""
from decimal import Decimal
import csv,json,collections
codes=dict(zip(['10k','4k7','KF2EDGV','BZT52C12','SS36B','RLP25FEGR002','UMW 20N06'],
               ['C25804','C23162','C441333','C19077410','C35490','C459679','C2890395']))
codes.update({'100n': 'C14663', '10u 10V': 'C15850', '120p': 'C107035', '18k2': 'C22892', '1u X7R': 'C28323', '200k': 'C25811', '33n': 'C21117', '40k2': 'C12447', '4k75': 'C25972', '590k': 'C23208', 'AMS1117-3.3': 'C6186', 'ESP32-WROOM-32E': 'C701341', 'KF7.62-2P': 'C707824', 'TPS54360B': 'C524806', '33uH_TBD': 'C9400', '22u 16V': 'C309062'})
catalog=json.load(open('cn-history.json'))
groups=collections.defaultdict(list)
for ref,val,fp,*_ in csv.reader(open('channels.csv')):
    if not ref.startswith('TP'):
        groups[val,fp].append(ref)
with open('cn-inquiry.csv','w',encoding='utf-8-sig') as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow('位号 设计值 封装 单板净用量 国内候选编号 品牌 型号 一板买入 一板元 五板买入 五板元 历史来源 历史库存'.split())
    totals=[Decimal(0),Decimal(0)]
    known=0
    for (value,fp),refs in sorted(groups.items()):
        n=len(refs)
        code=codes.get(value,'')
        row=[' '.join(refs),value,fp,n,code]
        if code:
            model,brand,step,prices,url,stock=catalog[code]
            row.extend([brand,model])
            known+=n
            for i,b in enumerate((1,5)):
                qty=((max(n*b,prices[0][0])+step-1)//step)*step
                price=Decimal(max(p for p in prices if p[0]<=qty)[1])
                row.extend([qty,qty*price])
                totals[i]+=qty*price
                if qty>stock:print(code,b,"boards, short",qty-stock)
            row.extend([url,stock])
        w.writerow(row+['']*(13-len(row)))
    print('priced positions, total positions, groups',known,sum(map(len,groups.values())),len(groups))
    print('partial retail CNY',*totals)
