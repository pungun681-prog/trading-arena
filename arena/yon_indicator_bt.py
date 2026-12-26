# Python copy of pine/yon_zones.pine (default inputs) -> win rate per setup over 2 years
import json, sys
P=dict(k=3,look=300,zw=0.8,qmin=2,qmax=6,maxTouch=int(sys.argv[2]) if len(sys.argv)>2 else 2,trend=True,body=True,buf=0.3,minTp=1.0,tpAtr=2.5)
COST=0.35  # spread+slippage in $ per oz
cd=json.load(open(sys.argv[1])); n=len(cd)
o=[x["o"] for x in cd];h=[x["h"] for x in cd];l=[x["l"] for x in cd];c=[x["c"] for x in cd];t=[x["t"] for x in cd]
tr=[h[0]-l[0]]+[max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1])) for i in range(1,n)]
atr=[None]*n; a=sum(tr[:14])/14; atr[13]=a
for i in range(14,n): a=(a*13+tr[i])/14; atr[i]=a
k=P["k"]; hiP=[];loP=[]; pos=0; trades=[]
def visits(lo,hi,last,i):
    v=0;inside=False
    for b in range(last+k+1,i):
        now=l[b]<=hi and h[b]>=lo
        if now and not inside: v+=1
        inside=now
    return v
for i in range(n):
    j=i-k
    if j>=k:
        if h[j]==max(h[j-k:i+1]): hiP.append((j,h[j]))
        if l[j]==min(l[j-k:i+1]): loP.append((j,l[j]))
    while hiP and hiP[0][0]<i-P["look"]: hiP.pop(0)
    while loP and loP[0][0]<i-P["look"]: loP.pop(0)
    A=atr[i]
    if A is None: continue
    if pos:
        hs=l[i]<=stop if pos==1 else h[i]>=stop
        ht=h[i]>=tp if pos==1 else l[i]<=tp
        if hs or ht:
            win=ht and not hs; ex=tp if win else stop
            pnl=(ex-entry)*pos-COST; risk=abs(entry-stop)
            trades.append(dict(t=t[i0],b=b0,win=win,R=pnl/risk,usd=pnl)); pos=0
        continue
    if len(hiP)<2 or len(loP)<2: continue
    up=loP[-1][1]>loP[-2][1] or c[i]>hiP[-1][1]
    dn=hiP[-1][1]<hiP[-2][1] or c[i]<loP[-1][1]
    pts=sorted(hiP+loP,key=lambda x:x[1]); W=P["zw"]*A; zones=[]; g=[pts[0]]
    for q in pts[1:]+[None]:
        if q is None or q[1]-g[0][1]>W:
            zones.append((g[0][1],g[-1][1],len(g),max(x[0] for x in g)))
            if q is not None: g=[q]
        else: g.append(q)
    for lo,hi,cnt,last in zones:
        if not(P["qmin"]<=cnt<=P["qmax"]): continue
        pad=0.1*A
        L=l[i]<=hi+pad and c[i]>hi and (not P["body"] or c[i]>o[i]) and (up or not P["trend"])
        S=h[i]>=lo-pad and c[i]<lo and (not P["body"] or c[i]<o[i]) and (dn or not P["trend"])
        if not(L or S): continue
        v=visits(lo,hi,last,i)
        if v>=P["maxTouch"]: continue
        entry=c[i]; i0=i; b0=(min(v+1,3),min(cnt,4))
        if L:
            ab=[p for _,p in hiP if p>c[i]+P["minTp"]*A]; tp=min(ab) if ab else c[i]+P["tpAtr"]*A; stop=lo-P["buf"]*A; pos=1
        else:
            bl=[p for _,p in loP if p<c[i]-P["minTp"]*A]; tp=max(bl) if bl else c[i]-P["tpAtr"]*A; stop=hi+P["buf"]*A; pos=-1
        break
mid=t[0]+(t[-1]-t[0])//2
def show(ts,name):
    if not ts: print(name,"-"); return
    w=sum(x["win"] for x in ts); R=sum(x["R"] for x in ts)/len(ts); usd=sum(x["usd"] for x in ts)
    print(f"{name:12s} n={len(ts):5d} win={100*w/len(ts):5.1f}% avgR={R:+.3f} net(1oz)=${usd:+8.1f}")
print("==",sys.argv[1].split('/')[-1],"maxTouch",P["maxTouch"])
show(trades,"ALL"); show([x for x in trades if x["t"]<mid],"year1"); show([x for x in trades if x["t"]>=mid],"year2")
for b in sorted({x["b"] for x in trades}):
    y1=[x for x in trades if x["b"]==b and x["t"]<mid]; y2=[x for x in trades if x["b"]==b and x["t"]>=mid]
    f=lambda ts:f"{100*sum(x['win'] for x in ts)/len(ts):4.0f}% R{sum(x['R'] for x in ts)/len(ts):+.2f} (n{len(ts)})" if ts else "-"
    print(f"  touch#{b[0]} x{b[1]}: year1 {f(y1):24s} year2 {f(y2)}")
