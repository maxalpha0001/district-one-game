import pycolmap,numpy as np,sys
from scipy.spatial.transform import Rotation as Rr
def load(d):
    r=pycolmap.Reconstruction("out/"+d);P=np.array([p.xyz for p in r.points3D.values() if p.error<1.6 and p.track.length()>=3])
    cams={}
    for i in r.images.values():
        M=i.cam_from_world().matrix() if callable(i.cam_from_world) else i.cam_from_world.matrix()
        cams[i.name]=(M[:,:3],M[:,3])
    return r,P,cams
def ransac_plane(P,n0=None,it=6000,th=None,ang=8,rng=np.random.default_rng(0)):
    best=(0,None)
    for _ in range(it):
        a,b,c=P[rng.choice(len(P),3,replace=False)];n=np.cross(b-a,c-a);l=np.linalg.norm(n)
        if l<1e-9:continue
        n/=l
        if n0 is not None and abs(n@n0)<np.cos(np.radians(ang)):continue
        k=(abs((P-a)@n)<th).sum()
        if k>best[0]:best=(k,(n,a@n))
    n,d=best[1];In=abs(P@n-d)<th;Q=P[In];c=Q.mean(0);u,s,v=np.linalg.svd(Q-c,full_matrices=False);n=v[2];return n,c@n,In
if __name__=="__main__":
    for d in("0","1"):
        r,P,cams=load(d)
        ext=np.linalg.norm(np.percentile(P,95,0)-np.percentile(P,5,0))
        print("model",d,len(P),"extent",ext)
        # up from mean camera "down": cam y axis in world
        up=-np.mean([R[1] for R,t in cams.values()],0);up/=np.linalg.norm(up);print("up~",up)
        Q=P.copy()
        for k in range(8):
            n,dd,In=ransac_plane(Q,th=ext*.006,it=3000)
            print(f" plane{k} n={np.round(n,3)} d={dd:.3f} count={In.sum()} up·n={n@up:.3f}")
            Q=Q[~In]
