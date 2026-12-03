import numpy as np,pycolmap,sys
from align import load
import matplotlib;matplotlib.use("Agg");import matplotlib.pyplot as plt
for d in "10":
    A=np.load(f"R{d}.npy");r,P,cams=load(d)
    col=np.array([p.color for p in r.points3D.values() if p.error<1.6 and p.track.length()>=3])/255.
    q=P@A.T;C={k:(-R.T@t)@A.T for k,(R,t) in cams.items()}
    lo,hi=np.percentile(q,[1,99],axis=0);m=(hi-lo)*.12;lo-=m;hi+=m
    fig,ax=plt.subplots(1,3,figsize=(24,11))
    for a,(i,j,n) in zip(ax,[(0,2,"top X/Z"),(2,1,"side Z/Y"),(0,1,"front X/Y")]):
        a.scatter(q[:,i],q[:,j],c=col*.8,s=5)
        for k,c in C.items():
            a.plot(c[i],c[j],'r^' if k[0]=='p' else 'b.',ms=5)
            if k[0]=='p':a.text(c[i],c[j],k[-8:-4],fontsize=7,color='r')
        a.set_xlim(lo[i],hi[i]);a.set_ylim(lo[j],hi[j]);a.set_aspect('equal');a.grid(True,alpha=.4);a.set_title(n);a.xaxis.set_major_locator(plt.MultipleLocator(1));a.yaxis.set_major_locator(plt.MultipleLocator(.5))
    plt.tight_layout();plt.savefig(f"../plot{d}.png",dpi=70)
