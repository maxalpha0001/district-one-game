import numpy as np
from align import load,ransac_plane
# interior : refine with floor plane
A=np.load("R1.npy");r,P,c=load("1");q=P@A.T
m=(q[:,1]<-1.2);n,d,In=ransac_plane(q[m],n0=np.array([0,1,0.]),th=.04,ang=12);
n*=np.sign(n[1]);print("floor",n,d,In.sum())
F=np.array([0,0,1.]);F-=F@n*n;F/=np.linalg.norm(F);X=np.cross(n,F);B=np.array([X,n,F])
# yaw from counter front
q2=q@B.T;m=(q2[:,1]>np.percentile(q2[:,1],20))&(abs(q2[:,2]-np.median(q2[(abs(q2[:,0])<2)&(abs(q[:,2]-7.6)<.2),2]))<.3)&(abs(q2[:,0])<2.2)
n2,d2,In=ransac_plane(q2[m],n0=np.array([0,0,1.]),th=.04,ang=10);print("counter",n2,d2,In.sum())
A1=B@A;np.save("R1.npy",A1)
q=P@A1.T
for lab,ax,rg in(("Y",1,None),("X",0,None),("Z",2,None)):
    h,ed=np.histogram(q[:,ax],bins=220,range=np.percentile(q[:,ax],[.5,99.5]));k=sorted(np.argsort(-h)[:14]);print(lab,[(round(ed[j],2),int(h[j])) for j in k])
X=np.array([.996,-.083,-.023]);U=-np.array([.087,.876,.474]);U/=np.linalg.norm(U);X-=X@U*U;X/=np.linalg.norm(X);F=np.cross(U,X);F=-np.cross(X,U)
if F[2]<0:F=-F
R0=np.array([X,U,F]);print("det",np.linalg.det(R0));np.save("R0.npy",R0)
