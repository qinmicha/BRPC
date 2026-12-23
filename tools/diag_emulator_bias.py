"""Quick diagnostic (2026-12-22, unreviewed): is the PlantSim emulator's bias its own fitting error?  Residuals of the frozen NN and of a Gaussian process fitted to the same
1,600 simulator training rows, on simulator rows and on physical mode-1 rows by level.  Run: PYTHONPATH=. python tools/diag_emulator_bias.py"""
import numpy as np, pandas as pd, warnings, time; warnings.filterwarnings('ignore')
from sklearn.model_selection import train_test_split
from sklearn.gaussian_process import GaussianProcessRegressor as GP
from sklearn.gaussian_process.kernels import RBF, Matern, WhiteKernel, ConstantKernel as CK
from sklearn.ensemble import ExtraTreesRegressor
z=np.load('factory_aggregated.npz',allow_pickle=True); X,y,t=z['X'].astype(float),z['y'].astype(float),z['theta'].astype(float)
p=pd.read_csv('physical_data.csv'); m=p[p['mode']==1]; C=['W','R','M1','M2','Q']; Xp=m[C].values.astype(float); tp=m.CustomerLbd_min.values.astype(float)
from calib.recall import dim_real as D
E=D.emulator(); ys=E.y_s(y); yp=E.y_s(m.NetRevenue.values)
nn=lambda X,t: np.array([E.y_sim(E.x_s(X[k:k+1]),E.theta_s([t[k]]))[0,0] for k in range(len(t))])
I=lambda X,t: np.c_[X, t, 100/t, X[:,0]/X[:,2]/t*10, X[:,0]/X[:,3]/t*10]
tr,te=train_test_split(np.arange(len(y)),test_size=.2,random_state=0)
mu,sd=I(X,t)[tr].mean(0),I(X,t)[tr].std(0); Z=lambda X,t:(I(X,t)-mu)/sd
t0=time.time(); g=GP(CK(1.)*Matern(np.ones(9)*3,nu=2.5)+WhiteKernel(1e-3),normalize_y=True,n_restarts_optimizer=0).fit(Z(X[tr],t[tr]),ys[tr]); print('gp',time.time()-t0,g.kernel_)
box=(X[:,0]<=15)&(X[:,1]<=100)&(X[:,4]<=100)
for nm,f in [('NN',nn),('GP',lambda X,t:g.predict(Z(X,t)))]:
    r=ys-f(X,t); q=yp-f(Xp,tp)
    print(nm,'sim test rmse %.4f'%np.sqrt((r[te]**2).mean()),'| test theta>=17 mean %.4f rmse %.4f'%(r[te][t[te]>=17].mean(),np.sqrt((r[te][t[te]>=17]**2).mean())),'| in-box all sim rows, theta>=17: n %d mean %.4f'%((box&(t>=17)).sum(),r[box&(t>=17)].mean()))
    for L in (5,10,15,20,25,30):
        k=tp==L; s=(f(Xp[k],tp[k]+.5)-f(Xp[k],tp[k]-.5)).mean(); w=box&(abs(t-L)<=2)
        print('  phys %2d mean resid %+.4f sd %.4f slope/min %+.4f -> theta shift %+.2f min | sim rows in box |theta-L|<=2: n %d mean %+.4f'%(L,q[k].mean(),q[k].std(),s,q[k].mean()/s,w.sum(),r[w].mean()))

# Whole-level SSE minimiser over [1, 30] min (consultation 39: the shift above divides mean residual by mean slope and misleads at 5 min)
G = np.linspace(1, 30, 581)
for nm, f in [('NN', nn), ('GP', lambda X, t: g.predict(Z(X, t)))]:
    out = []
    for L in (5, 10, 15, 20, 25, 30):
        k = np.flatnonzero(tp == L); XL, yL = Xp[k], yp[k]
        if nm == 'NN':
            S = ((yL[None] - E.y_sim(E.x_s(XL), E.theta_s(G))) ** 2).sum(1)
        else:
            S = np.array([((yL - f(XL, np.full(len(k), v))) ** 2).sum() for v in G])
        out.append((L, round(G[S.argmin()] - L, 2)))
    print(nm, 'SSE-minimising theta minus truth, min:', out)
