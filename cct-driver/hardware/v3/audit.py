"""Run from hardware/v3 with KiCad 9's Python."""
import csv
import pcbnew as k
b=k.LoadBoard('cct-30.kicad_pcb')
print('Unfinished connections',b.GetConnectivity().GetUnconnectedCount(False))
for ref,val,foot,x,y,*pins in csv.reader(open('branches.csv')):
    f=b.FindFootprintByReference(ref)
    assert f.GetValue()==val
    for i,n in enumerate(pins,1):
        assert f.FindPadByNumber(str(i)).GetNetname()==n,(ref,i)
for i in range(12):
    n=f"CH{i//2+1}_{('CW','WW')[i%2]}_G"
    print(n, 'mm to end resistor, then gate',*[round(sum(t.GetLength() for t in b.GetTracks() if t.GetNetname() in names)/1e6,2) for names in [(n,n+'S'),(n+'R',)]])
for lo,hi,unit in [(48.5,61.5,'limit A'),(80,130,'breaker A')]:
    print(unit,lo/(15.6*1.01),hi/(15.6*.99))
for lo,hi,unit in [(70,120,'fault ms'),(3,7,'insertion ms')]:
    print(unit,90*3.85/hi,110*4.15/lo)
print('12A total, 2A per branch, shunt W each',2**2*.0156)
print('26V short, approximate PLIM W per eq7',33000/(1.30e5*.0156)+.00118*26/.0156)
