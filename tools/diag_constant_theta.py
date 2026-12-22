# diagnostic: constant theta inside a (known) segment, grid posterior, on the comparison's R4/P20/PAPER streams
import sys,json,glob,numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'tools')
import tools.compare_brpc_plantsim as C
from calib.recall import dim_screen as D
L=[]; _i=D.ThetaPF.__init__
def init(self,*a,**k): _i(self,*a,**k); L.append(self)
D.ThetaPF.__init__=init
arm=sys.argv[1]; out={}
for f in sorted(glob.glob(f'figs/recall/s13/brpc_compare/runs/ours_{arm}_*.json')):
    d=json.load(open(f)); L.clear()
    r=C.run_ours(arm,d['seed'],d['split_id']); assert r['theta']==d['theta']
    pf=[p for p in L if len(p.data)==len(d['truth'])][0]
    st=C.rebuilt(arm,d['seed'],d['split_id']); z,s=st.fam.err_zero,st.fam.err_scale
    g=np.linspace(pf.lo[0],pf.hi[0],1201)[:,None]; gm=z+s*g[:,0]
    LL=np.array([pf.loglik(t,g) for t in range(len(d['truth']))])
    def nz(l): l=l-l.max(); w=np.exp(l); return w/w.sum()
    tr=np.array(d['truth']); T=len(tr); est={k:np.empty(T) for k in('cflat','clast','cpool')}
    U=np.ones(len(gm))/len(gm); segs=d['segments']; hist={}
    for sg in segs:
        a,b,lv=sg['tau'],sg['tau']+sg['len'],sg['reg']
        pr={'cflat':U,'clast':U,'cpool':U}
        if lv in hist:
            pr['clast']=.25*U+.75*nz(hist[lv][-1]); pr['cpool']=.25*U+.75*nz(sum(hist[lv]))
        for t in range(a,b):
            l=LL[a:t+1].sum(0)
            for k in est:
                w=nz(l+np.log(pr[k]+1e-300)); est[k][t]=w@gm
        hist.setdefault(lv,[]).append(LL[a:b].sum(0))
    est.update({k:np.array(v) for k,v in d['theta'].items()})
    out[f]=dict(truth=d['truth'],segments=segs,est={k:v.tolist() for k,v in est.items()})
json.dump(out,open(f'{sys.argv[2]}/{arm}.json','w'))
