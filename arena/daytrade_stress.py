import sys
from itertools import product
from arena import daytrade_lab as L
d=L.load(sys.argv[1]); T=d["t"]; t0,t1=T[0],T[-1]; cut=[t0+(t1-t0)*k//4 for k in (1,2,3)]
yr=lambda i: sum(T[i]>=c for c in cut)
def line(tr):
    return " | ".join(f"Y{y+1} {s['net']:+6.0f} PF{s['pf']:.2f} w{100*s['win']:.0f}%" for y in range(4) for s in [L.stats([x for x in tr if yr(x[0])==y])])
P={"asia_drift":(22,13),"vol_break":(.5,1.0),"rsi2":(10,4.0,1.0)}
sig={k:L.FAMILIES[k][0](d,*p) for k,p in P.items()}
print("== cost stress")
for k in P:
    for c in (.35,.6,1.0):
        L.COST=c; tr=L.trades(d,sig[k]); s=L.stats(tr); print(f"{k:10s} cost{c}: all net{s['net']:+6.0f} PF{s['pf']:.2f} win{100*s['win']:.0f}% t{s['t']:+.1f} | {line(tr)}")
L.COST=.35
print("== every setting")
for k in P:
    fn,g=L.FAMILIES[k]
    for c in product(*g.values()):
        tr=L.trades(d,fn(d,*c)); print(k,c,line(tr))
print("== long / short split"); 
for k in P:
    tr=L.trades(d,sig[k])
    for s in (1,-1):
        z=[x for x in tr if sig[k][x[0]][0]==s]
        if z: print(k,"BUY " if s>0 else "SELL",len(z),line(z))
print("== portfolio of 3 (0.01 lot each)")
allt=sorted((x for k in P for x in L.trades(d,sig[k])),key=lambda x:x[0]); s=L.stats(allt); print(s,line(allt))
m={}
for x in allt: m[T[x[0]]//(30*86400000)]=m.get(T[x[0]]//(30*86400000),0)+x[1]
print("months up",sum(v>0 for v in m.values()),"of",len(m),"worst",round(min(m.values())))
r=[x for x in L.trades(d,sig["rsi2"])]; w=[x[1] for x in r if x[1]>0]; q=[-x[1] for x in r if x[1]<=0]
print("rsi2 avg win",round(sum(w)/len(w),2),"avg loss",round(sum(q)/len(q),2),"trades/yr",len(r)//4)
