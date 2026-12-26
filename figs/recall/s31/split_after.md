# v5.31: theta error split by returns and first visits (computed after the run, not a fixed reading)

learn (borrow) against learn m=0 (none), geometric means over streams of the RMSE (two repetitions), ratio with 95 % interval, streams below 1. ret12 / first12: first two batches of a returning / new regime; ret3 / first3: later batches. The opening regime counts only in all.

```
C5 all 24 borrow 0.136 none 0.189 ratio 0.72 [0.66, 0.78] below1 24
C5 ret12 24 borrow 0.094 none 0.291 ratio 0.32 [0.26, 0.40] below1 24
C5 ret3 24 borrow 0.094 none 0.132 ratio 0.71 [0.63, 0.81] below1 24
C5 first12 24 borrow 0.294 none 0.294 ratio 1.00 [0.99, 1.01] below1 12
C5 first3 24 borrow 0.111 none 0.117 ratio 0.95 [0.92, 0.98] below1 17
M5 all 36 borrow 0.195 none 0.210 ratio 0.93 [0.91, 0.95] below1 34
M5 ret12 36 borrow 0.093 none 0.251 ratio 0.37 [0.30, 0.46] below1 36
M5 ret3 36 borrow 0.080 none 0.115 ratio 0.69 [0.60, 0.80] below1 32
M5 first12 36 borrow 0.282 none 0.279 ratio 1.01 [1.00, 1.02] below1 11
M5 first3 36 borrow 0.133 none 0.135 ratio 0.98 [0.92, 1.04] below1 25
M5 drift 36 borrow 0.205 none 0.208 ratio 0.98 [0.97, 0.99] below1 28
I5 all 24 borrow 0.102 none 0.161 ratio 0.63 [0.58, 0.69] below1 24
I5 ret12 24 borrow 0.069 none 0.291 ratio 0.24 [0.19, 0.29] below1 24
I5 ret3 24 borrow 0.057 none 0.089 ratio 0.64 [0.56, 0.73] below1 23
I5 first12 24 borrow 0.224 none 0.223 ratio 1.00 [0.99, 1.02] below1 12
I5 first3 24 borrow 0.071 none 0.074 ratio 0.95 [0.93, 0.98] below1 17
D5 all 24 borrow 0.152 none 0.155 ratio 0.98 [0.97, 0.99] below1 18
D5 drift 24 borrow 0.152 none 0.155 ratio 0.98 [0.97, 0.99] below1 18
```

Script:
```python
import json,glob,numpy as np
from scipy import stats
for c in ('C5','M5','I5','D5'):
    R={}
    for f in sorted(glob.glob(f'figs/recall/s31/ours_{c}_*.json')):
        r=json.load(open(f)); T=np.array(r['truth']); n=len(T)
        pos=np.zeros(n,int); kind=np.zeros(n,int); seen=set()
        for i,(a,l,v) in enumerate(r['segments']):
            pos[a:a+l]=np.arange(l); kind[a:a+l]= 3 if v<0 else (0 if i==0 else (1 if v in seen else 2)); seen.add(v)
        W=dict(all=pos>=0, ret12=(kind==1)&(pos<2), ret3=(kind==1)&(pos>=2), first12=(kind==2)&(pos<2), first3=(kind==2)&(pos>=2), drift=kind==3)
        e={a:np.mean([((np.array(x['theta'])-T)**2).mean(1) for x in r['runs'][a]],0) for a in ('learn','learn m=0')}
        for k,m in W.items():
            if m.any(): R.setdefault(k,[]).append([e[a][m].mean()**.5 for a in e])
    for k,v in R.items():
        v=np.array(v); d=np.log(v[:,0]/v[:,1]); h=stats.t.ppf(.975,len(d)-1)*d.std(ddof=1)/len(d)**.5
        g=np.exp(np.log(v).mean(0)); print(c,k,len(d),'borrow %.3f none %.3f'%tuple(g),'ratio %.2f [%.2f, %.2f]'%tuple(np.exp([d.mean(),d.mean()-h,d.mean()+h])),'below1',(d<0).sum())
```
