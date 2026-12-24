"""Quick diagnostic: where does the blind particle filter lose, and what does a guided jump proposal recover?  One model for all arms of a table:
theta_t | theta_{t-1} ~ (1-h) prod_k truncated N(theta_k, q_k^2) + h U(box) (all coordinates jump together), except arm 'coord' (existing: every coordinate jumps by its own coin)."""
import sys, time, json, numpy as np
from multiprocessing import Pool
from scipy.special import ndtr, ndtri, logsumexp
H=.02
def gauss(th,lo,hi,q,rng):
    a=ndtr((lo-th)/q); b=ndtr((hi-th)/q); return np.clip(th+q*ndtri(a+rng.random(th.shape)*(b-a)),lo,hi)
def lhs(M,lo,hi,rng):
    d=len(lo); return np.stack([lo[k]+(hi[k]-lo[k])*(rng.permutation(M)+rng.random(M))/M for k in range(d)],1)
def sysr(w,M,rng): return np.minimum(np.searchsorted(np.cumsum(w),(rng.random()+np.arange(M))/M*(1-1e-12)),len(w)-1)
def birth(ll,M,lo,hi,rng,steps=3):
    """tempered SMC from U(box) to U*L: (particles, log Z, evaluations)"""
    th=lhs(M,lo,hi,rng); l=ll(th); n=M; b=0.; lz=0.; sc=.6
    while b<1:
        f=lambda c:(lambda w:np.exp(2*logsumexp(w)-logsumexp(2*w)))((c-b)*l)
        c=1.
        if f(1.)<M/2:
            x,y=b,1.
            for _ in range(30):
                m=(x+y)/2
                if f(m)<M/2: y=m
                else: x=m
            c=max(x,b+1e-6)
        w=(c-b)*l; lz+=logsumexp(w)-np.log(M); p=np.exp(w-logsumexp(w)); b=c
        i=sysr(p,M,rng); th,l=th[i],l[i]; d=th.shape[1]
        for _ in range(steps):
            # differential-evolution move: scale and direction from the particles themselves, plus a small jitter
            i,j=rng.permutation(M),rng.permutation(M); g=np.where(rng.random((M,1))<.1,1.,sc*2.38/np.sqrt(2*d))
            pr=th+g*(th[i]-th[j])+1e-4*(hi-lo)*rng.standard_normal(th.shape); ok=((pr>=lo)&(pr<=hi)).all(1)
            lp=np.full(M,-np.inf); lp[ok]=ll(pr[ok]); n+=int(ok.sum())
            a=np.log(rng.random(M))<b*(lp-l); th=np.where(a[:,None],pr,th); l=np.where(a,lp,l); sc=np.clip(sc*np.exp(a.mean()-.25),.05,2)
    return th,lz,n
def run(arm,lls,lo,hi,resets,rng):
    kind,M=arm[0],arm[1]; q=.05*(hi-lo)/3; out=[]; ev=0; th=None
    for t,ll in enumerate(lls):
        if t in resets or th is None:
            if kind=='birth': th,_,n=birth(ll,M,lo,hi,rng); w=np.full(M,1/M); ev+=n
            else: th=lhs(M,lo,hi,rng); l=ll(th); ev+=M; w=np.exp(l-logsumexp(l))
        else:
            th=gauss(th[sysr(w,M,rng)],lo,hi,q,rng)
            if kind=='coord':
                j=rng.random(th.shape)<H; th=np.where(j,lo+(hi-lo)*rng.random(th.shape),th); l=ll(th); ev+=M
            elif kind=='blind':
                j=rng.random((M,1))<H; th=np.where(j,lo+(hi-lo)*rng.random(th.shape),th); l=ll(th); ev+=M
            elif kind in('strat','alloc'):
                p=H if kind=='strat' else arm[2]; k=int(np.floor(M*p+rng.random())) if kind=='strat' else int(M*p)
                i=rng.permutation(M)[:k]; th[i]=lhs(k,lo,hi,rng); l=ll(th); ev+=M
                if kind=='alloc': z=np.full(M,np.log((1-H)/(1-p))); z[i]=np.log(H/p); l=l+z
            elif kind=='birth':
                l=ll(th); ev+=M; nb,zb,n=birth(ll,M//2,lo,hi,rng); ev+=n
                l=np.r_[l+np.log((1-H)/M),np.full(M//2,np.log(H)+zb-np.log(M//2))]; th=np.r_[th,nb]
            w=np.exp(l-logsumexp(l))
        out.append(w@th)
    return np.array(out),ev/len(lls)
def grid(lls,lo,hi,resets,n=1201):
    x=np.linspace(lo[0],hi[0],n); q=.05*(hi-lo)[0]/3; c=np.ones(n); c[0]=c[-1]=.5; T=np.exp(-.5*((x[:,None]-x)/q)**2)*c; T/=T.sum(1,keepdims=True); u=c/c.sum(); out=[]; p=None
    for t,ll in enumerate(lls):
        p=u if (t in resets or p is None) else (1-H)*(p@T)+H*u
        l=ll(x[:,None]); p=p*np.exp(l-l.max()); p/=p.sum(); out.append([p@x])
    return np.array(out)
def make_syn(d,seed,noise=.2,N=20,dx=6,segs=8,L=12):
    from calib.recall.dim_screen import AddSinFamily
    f=AddSinFamily(dx,d); rng=np.random.default_rng([524,seed,d]); lls=[];tr=[]; th=np.repeat(rng.uniform(.3,2.7,(segs,d)),L,0)
    for t in range(segs*L):
        X=rng.random((N,dx)); y=f.ysim(X,th[t][None])[0]+noise*rng.standard_normal(N)
        lls.append(lambda T,X=X,y=y:-.5*((y-f.ysim(X,T))**2).sum(1)/noise**2)
    return lls,th,np.zeros(d),np.full(d,3.),[L*i for i in range(segs)]
def make_plant(part,seed):
    from tools.recall_grid import gen_v517 as G, arms as A
    st=getattr(G,part)(seed); sh=A.Shared(st.batches); sh.arrive(len(st.batches)-1); p=sh.prob
    lls=[(lambda T,t=t:sh.lik.loglik(t,T)) for t in range(len(st.batches))]
    z,u=p.err_zero,p.err_scale
    return lls,(np.asarray(st.theta)[:,None]-z)/u,np.asarray(p.lo,float).reshape(-1),np.asarray(p.hi,float).reshape(-1),[0]+list(st.changes),u
def job(a):
    part,seed=a; t0=time.time(); res={}
    if part!='drift' and part[0]=='d':
        d=int(part[1:]); lls,th,lo,hi,ch=make_syn(d,seed); u=1.
        arms=[('coord',4096),('blind',4096),('blind',32768),('strat',4096),('alloc',4096,.5),('birth',1024),('birth',4096)]
    else:
        lls,th,lo,hi,ch,u=make_plant(part,seed); d=1
        arms=[('blind',1024),('blind',4096),('blind',16384),('strat',1024),('alloc',1024,.25),('alloc',1024,.5),('birth',512)]
    conds={'true':ch,'none':[0]} if len(ch)>1 else {'none':[0]}
    for c,r in conds.items():
        r=set(r); lag=np.array([t-max(x for x in ch if x<=t) for t in range(len(lls))]); k=np.arange(len(lls))>=(ch[1] if len(ch)>1 else 0)
        def sc(m): e=((m-th)**2).mean(1)*u*u; return [float(e[k].mean()),float(e[k&(lag<2)].mean()),float(e[k&(lag>=2)].mean())]
        if d==1: res[c,'grid']=sc(grid(lls,lo,hi,r))+[1201,0]
        for a_ in arms:
            v=[]; s=time.time()
            for rep in range(2):
                m,ev=run(a_,lls,lo,hi,r,np.random.default_rng([seed,rep,len(r)])); v.append(sc(m)+[ev])
            res[c,' '.join(map(str,a_))]=list(np.mean(v,0))+[(time.time()-s)/2]
    return part,seed,{f'{a}|{b}':v for (a,b),v in res.items()},time.time()-t0
if __name__=='__main__':
    parts=sys.argv[1].split(','); n=int(sys.argv[2]); jobs=[(p,9600+i) for i in range(n) for p in parts]; R={}
    with Pool(3) as P:
        for p,s,r,t in P.imap_unordered(job,jobs):
            for k,v in r.items(): R.setdefault((p,k),[]).append(v)
    for p in parts:
        print('\n'+p,'  RMSE all | first two batches after a change | later | likelihood evaluations per batch | seconds per stream')
        for (q,k),v in sorted(R.items()):
            if q==p: m=np.mean(v,0); print(f'  {k:24s} {m[0]**.5:.4f} | {m[1]**.5:.4f} | {m[2]**.5:.4f} | {m[3]:9.0f} | {m[4]:.1f}')
