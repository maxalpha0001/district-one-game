import numpy as np
from align import load
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as Rr
def ent(x,b):
    h,_=np.histogram(x,bins=np.arange(x.min(),x.max()+b,b));h=np.convolve(h,[.25,.5,.25]);return (h.astype(float)**2).sum()/len(x)**2
def solve(d,F,U):
    r,P,cams=load(d);c=np.median(P,0);Q=P-c;e=np.percentile(np.linalg.norm(Q,axis=1),85);Q=Q[np.linalg.norm(Q,axis=1)<e*1.3]
    F=F/np.linalg.norm(F);X=np.cross(F,U);X/=np.linalg.norm(X);U=np.cross(X,F);R0=np.array([X,U,F])
    b=e*.012
    best=(1e9,None)
    def cost(v,bb=b):
        A=Rr.from_rotvec(v).as_matrix()@R0;q=Q@A.T;return -sum(ent(q[:,i],bb) for i in range(3))
    rng=np.random.default_rng(1)
    for s in(.35,.12,.04,.015,.005):
        base=best[1] if best[1] is not None else np.zeros(3)
        for k in range(1500):
            v=base+rng.normal(size=3)*s;cc=cost(v)
            if cc<best[0]:best=(cc,v);base=v
        print(d,s,best)
    A=Rr.from_rotvec(best[1]).as_matrix()@R0
    np.save(f"R{d}.npy",A)
    q=P@A.T
    for i,n in enumerate("XYZ"):
        h,ed=np.histogram(q[:,i],bins=160,range=np.percentile(q[:,i],[.5,99.5]));k=np.argsort(-h)[:10]
        print(n,[(round(ed[j],2),int(h[j])) for j in sorted(k)])
    return A
solve("1",np.array([.135,-.223,.966]),np.array([-.04,-.94,-.34]))
solve("0",np.array([-.036,-.215,.976]),np.array([-.09,-.876,-.474]))
