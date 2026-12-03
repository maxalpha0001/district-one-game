import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
f=868;pp=np.array([450,600.])
def proj(p,X):
    M=R.from_euler('xyz',p[3:6]).as_matrix()
    # camera basis looking +y : right=x, down=-z, fwd=y
    d=(X-p[:3])@M.T
    return np.stack([f*d[:,0]/d[:,1]+pp[0],pp[1]-f*d[:,2]/d[:,1]],1)
def res(v):
    p=v[:6];wl,wr,ys,zt,ft,tr,rs=v[6:13]
    X=np.array([[-1.77,-3.1,ft],[1.61,-3.1,ft],[-1.77,-3.1,tr],[1.61,-3.1,tr],[-.42,-3.1,ft-.2],[.666,-3.1,ft-.2],
                [wl,ys-.32,zt-2*rs],[wr,ys-.32,zt-2*rs],[wr,ys,zt],[wl,ys,zt]])
    uv=np.array([[350,524],[596,521],[350,547],[596,543],[437,535],[527,533],[246,808],[664,822],[664,783],[248,778]])
    e=(proj(p,X)-uv).ravel()
    return np.r_[e,(wl+2.35)*8,(wr-2.35)*15,(ys+5.6)*4,(zt+.3)*40,p[4]*100,(p[3])*150,(p[2]-.85)*60,(ft-2.7)*30,(tr-2.09)*30,(rs-.16)*200]
s=least_squares(res,[0,-14.8,.9,0,0,0,-2.35,2.35,-5.6,-.3,2.7,2.1,.16])
print(np.round(s.x,3));print(np.round(s.fun.reshape(-1)[:20].reshape(-1,2),1));np.save("pnp.npy",s.x)
p=s.x[:6]
def atdepth(u,v,y):
    M=R.from_euler('xyz',p[3:6]).as_matrix();d=np.array([(u-pp[0])/f,1,-(v-pp[1])/f])@M;return p[:3]+d*((y-p[1])/d[1])
for n,u,v,y in(("signTL",316,379,-3.9),("signBR",615,455,-3.9),("boxTL",360,388,-3.95),("boxBR",568,444,-3.95),("awnFL",256,487,-5.3),("awnFLbot",256,516,-5.3),("awnFR",648,487,-5.3),("awnTopL",318,458,-3.6),("vsignT",667,424,-5.9),("vsignB",694,556,-5.9),("pillarTop",657,430,-5.8),("whitewall TR",880,528,-5.7),("roofline",400,190,-3.6),("parapet",400,66,-3.6),("shutT",100,515,-4.2),("shutR",308,700,-4.2),("carT",830,658,-9),("bin",628,680,-5.2),("binb",628,765,-5.2)):print(n,np.round(atdepth(u,v,y),2))
