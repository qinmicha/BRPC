"""Quick diagnostic (2026-12-23, unreviewed, exploratory): how much does the revenue curve (mean of v5.21's 100 frozen E networks) change with theta near 5 min at the plant's inputs?
Run: PYTHONPATH=. python tools/diag_low_theta_curve.py"""
import json, numpy as np
from calib.recall import dim_real as R
from tools.recall_emulator import data as D
from tools.recall_nine import networks as N
e=R.emulator(); A=D.training()
s=D.Scale.fit(A.y); y=s.of(A.y)
fz=json.load(open("figs/recall/s21/freeze.json"))["networks"]
em=N.Emulators([N.load(f"figs/recall/s21/{k}.npz",v["sha256"]) for k,v in fz.items() if v["kind"]=="nine"])
# curve of revenue in theta at the plant's inputs, mean of 100
d=R.plant_frame(1); d=d[0] if isinstance(d,tuple) else d
X=d[["W","R","M1","M2","Q"]].to_numpy(float); XS=e.x_s(X); G=np.array([1,2,3,4,5,6,7,8,9,10,12,15,20,25,30.])
c=em.at(XS,e.theta_s(G)); M=np.mean([c[k] for k in c if k[0]=="E"],0); S=np.std([c[k] for k in c if k[0]=="E"],0,ddof=1)
i5=4
print("theta  mean|curve(theta)-curve(5)| over the 1,200 plant inputs (RMS), share of inputs with |diff|<0.05, sd between ensembles (RMS)")
for j,g in enumerate(G): print(f"{g:5.0f}  {np.sqrt(((M[j]-M[i5])**2).mean()):.3f}   {np.mean(abs(M[j]-M[i5])<.05):.2f}   {np.sqrt((S[j]**2).mean()):.4f}")
# raw simulator rows: how much of y's variance at fixed theta-level is explained; nearest-input pairs with different low theta
b=D.in_box(A.X); print("simulator rows in the plant's box by theta 1..8:",[int((b&(A.theta==t)).sum()) for t in range(1,9)])
Z=(A.X-A.X.mean(0))/A.X.std(0)
for lo,hi in ((1,3),(3,5),(4,6),(5,7),(6,8),(8,10),(14,16)):
    p=np.where(A.theta==lo)[0]; q=np.where(A.theta==hi)[0]; dist=((Z[p][:,None]-Z[q][None])**2).sum(-1)**.5
    j=dist.argmin(1); k=dist[np.arange(len(p)),j]<.7
    print(lo,hi,"close pairs",k.sum(),"mean dy",(y[q[j]]-y[p])[k].mean().round(3) if k.any() else None,"median |dy|",np.median(abs(y[q[j]]-y[p])[k]).round(3) if k.any() else None)
