import sys
from arena import daytrade_lab as L
from arena.indicator_lab import simulate,range_filter,volsys,ema_cross,psar
q=L.load(sys.argv[1]); d={k:[] for k in "tohlc"}; last=None
for i,t in enumerate(q["t"]):
    k=t//3600000
    if k!=last:
        last=k
        for a,v in (("t",k*3600000),("o",q["o"][i]),("h",q["h"][i]),("l",q["l"][i]),("c",q["c"][i])): d[a].append(v)
    else: d["h"][-1]=max(d["h"][-1],q["h"][i]); d["l"][-1]=min(d["l"][-1],q["l"][i]); d["c"][-1]=q["c"][i]
n=len(d["t"]); e=[300]+[n*k//4 for k in (1,2,3,4)]; none=lambda i,s:True
def show(name,s): print(f"{name:26s}"," | ".join(f"Y{y+1} {r['net']:+6.0f} PF{r['pf']:.2f} w{100*r['win']:.0f}% dd{r['dd']:.0f}" for y in range(4) for r in [simulate(d,s,none,e[y],e[y+1])]))
print("gold hold"," | ".join(f"Y{y+1} {d['c'][e[y+1]-1]-d['c'][e[y]]:+6.0f}" for y in range(4)))
for p in ((50,2.),(50,3.),(50,4.),(100,2.),(100,3.),(100,4.)): show(f"RangeFilter1H{p}",range_filter(d,*p))
show("EMA20/100",ema_cross(d,20,100)); show("PSAR",psar(d,.01,.2)); show("VolSys",volsys(d,3,3.))
