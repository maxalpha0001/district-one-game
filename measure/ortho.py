import numpy as np,cv2,pycolmap,glob,sys
from align import load
A=np.load("R1.npy");r,P,cams=load("1")
byname={i.name:i for i in r.images.values()}
def proj(name,X):  # X in aligned coords Nx3 -> pixels, depth
    R,t=cams[name];Xc=(X@A)@R.T+t;cam=r.cameras[byname[name].camera_id];f,cx,cy,k=cam.params
    z=Xc[:,2];x=Xc[:,0]/z;y=Xc[:,1]/z;rr=x*x+y*y;d=1+k*rr
    return np.stack([f*x*d+cx,f*y*d+cy],1),z,cam
def ortho(O,U,V,nu,nv,step,names,out,mode="best"):
    """image with origin O, axes U,V"""
    uu,vv=np.meshgrid(np.arange(nu),np.arange(nv));X=O+uu.reshape(-1,1)*step*U+vv.reshape(-1,1)*step*V
    acc=np.zeros((nv*nu,3));wt=np.zeros(nv*nu);best=np.zeros(nv*nu)
    for n in names:
        p,z,cam=proj(n,X);ok=(z>.15)&(p[:,0]>4)&(p[:,1]>4)&(p[:,0]<cam.width-4)&(p[:,1]<cam.height-4)
        im=cv2.imread("images/"+n)[:,:,::-1].astype(np.float32)
        c=cv2.remap(im,p[:,0].reshape(nv,nu).astype(np.float32),p[:,1].reshape(nv,nu).astype(np.float32),cv2.INTER_LINEAR).reshape(-1,3)
        N=np.cross(U,V);R,t=cams[n];C=(-R.T@t)@A.T;w=np.abs((C-X)@N)/np.linalg.norm(C-X,axis=1)**3*ok
        w*=(3 if n[0]=='p' else 1)
        if mode=="best":
            b=w>best;acc[b]=c[b];best[b]=w[b]
        else: acc+=c*w[:,None];wt+=w
    if mode!="best":acc/=np.maximum(wt,1e-9)[:,None]
    cv2.imwrite(out,acc.reshape(nv,nu,3)[:,:,::-1])
if __name__=="__main__":
    ph=[n for n in cams if n[0]=='p'];al=list(cams)
    fl=-2.085
    ortho(np.array([-3.1,fl,12.]),np.array([1.,0,0]),np.array([0,0,-1.]),600,1900,.01,ph,"../o_floor.jpg")
    ortho(np.array([-3.1,fl,12.]),np.array([1.,0,0]),np.array([0,0,-1.]),600,1900,.01,[n for n in al if n[0]=='v'],"../o_floorv.jpg","avg")
    ortho(np.array([-2.96,2.4,-5.]),np.array([0,0,1.]),np.array([0,-1.,0]),1700,460,.01,ph,"../o_left.jpg")
    ortho(np.array([2.78,2.4,12.]),np.array([0,0,-1.]),np.array([0,-1.,0]),1700,460,.01,ph,"../o_right.jpg")
    ortho(np.array([-3.1,2.4,7.53]),np.array([1.,0,0]),np.array([0,-1.,0]),600,460,.01,["p24_2000/7938.jpg","p14_2000/7937.jpg"],"../o_counter.jpg")
    ortho(np.array([-3.1,2.4,11.6]),np.array([1.,0,0]),np.array([0,-1.,0]),600,460,.01,["p24_2000/7938.jpg"],"../o_back.jpg")
