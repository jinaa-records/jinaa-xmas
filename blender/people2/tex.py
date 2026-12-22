from head import *
from scipy.interpolate import LinearNDInterpolator
def facetex(fem,seed):
    W_,H_=512,640;x,y,w,h=TF;px=(np.arange(W_)+.5-4)/(W_-8);py=1-(np.arange(H_)+.5-4)/(H_-8);A,Z=np.meshgrid((px-.5)*2*AMAX,py*(ZR[1]-ZR[0])+ZR[0])
    cy=CYL[HV];vals=np.c_[REF[HV],LIPM[HV],EARM[HV]]
    LF=LinearNDInterpolator(cy*[1,8],vals);q=LF(np.c_[A.ravel(),Z.ravel()*8]).reshape(H_,W_,5);bad=~np.isfinite(q[...,0]);q[bad]=0;X,Y=q[...,0],q[...,1];X=np.where(bad,np.sin(A)*.08,X);lip=q[...,3];ear=q[...,4]
    rs=np.random.RandomState(seed);N=lambda s:(lambda r:r/np.abs(r).max())(gaussian_filter(rs.randn(H_,W_),s))
    c=np.ones((H_,W_,3));c*=(1+.05*N(2)+.06*N(9)+.05*N(30))[...,None]
    G_=lambda cx,cz,sx,sz:np.exp(-((np.abs(X)-cx)/sx)**2-((Z-cz)/sz)**2)
    def tint(m,col):  # multiply towards col by mask m
        nonlocal c;m=np.clip(m,0,1)[...,None];c=c*(1-m)+c*np.array(col)*m
    ez=EC[2];ex=EC[0];mz=REF[HV][LIPM[HV]>.6][:,2].mean();nzz=ez-.043
    tint(.55*G_(.048,ez-.042,.024,.02),(1.02,.74,.72) if fem else (.98,.82,.79));tint(.5*G_(0,nzz+.008,.015,.014),(1.0,.76,.73));tint(.6*ear,(1,.78,.75));tint(.35*G_(0,mz-.045,.03,.02),(.98,.86,.84))
    tint(.5*G_(ex,ez-.013,.019,.007),(.78,.68,.7));tint((.5 if fem else .35)*G_(ex+.002,ez+.0125,.02,.0065),(.72,.55,.52));tint(.35*G_(.012,ez+.002,.007,.014),(.75,.64,.62));tint(.6*G_(.0085,nzz-.006,.0045,.0025),(.35,.22,.2));tint(.35*G_(0,mz-.0145,.018,.004),(.72,.6,.58));tint(.3*np.exp(-((np.abs(X)-.026-(nzz-Z)*.35)/.0035)**2)*((Z<nzz+.004)&(Z>mz)),(.8,.7,.68))
    # lips: colour, dark parting line, soft highlight
    l=gaussian_filter(np.clip((lip-.25)*2,0,1),1.2);tint(l*.9,(.92,.4,.43) if fem else (.86,.6,.58));tint(l*np.exp(-((Z-mz-.0005)/.0013)**2)*.9,(.35,.25,.25));tint(l*.5*np.exp(-((Z-mz+.0055)/.002)**2)*(np.abs(X)<.011),(1.35,1.4,1.4))
    # lash line where the lid meets the eyeball
    for sg in(-1,1):
        e=np.array([ex*sg,EC[1],ez]);d=np.sqrt((q[...,0]-e[0])**2+(Y-e[1])**2+(q[...,2]-ez)**2);d=np.where(bad,1,d);near=np.exp(-(np.clip(d-ER*1.0,0,1)/.0016)**2);up=ss(-.004,.003,Z-ez-.0)
        tint(near*(.35+.65*up)*(1. if fem else .75),(.14,.1,.1))
        wing=np.exp(-((X*sg-(ex+.0165))/.003)**2-((Z-ez-.001)/.0016)**2);tint(wing*(.8 if fem else .3),(.2,.15,.15))
    # brows: individual hairs
    S=4;lay=np.zeros((H_*S,W_*S),np.uint8)
    def P_(x0,z0):
        a=np.arcsin(np.clip(x0/.0875,-1,1));return int(((a/(2*AMAX)+.5)*(W_-8)+4)*S*8),int(((1-(z0-ZR[0])/(ZR[1]-ZR[0]))*(H_-8)+4)*S*8)
    for sg in(-1,1):
        for k in range(170 if fem else 260):
            t=rs.rand();bx=.0115+t*.038;bz=ez+.0205+.0052*np.sin(min(t/.68,1)*np.pi/2)-.0065*max(0,t-.66)/.34+(rs.rand()-.5)*(.0042 if fem else .0066)*(1-.65*t)*(1 if t>.08 else .6)
            an_=np.interp(t,[0,.25,1],[1.25,.6,-.15])+rs.randn()*.18;ln=.0042+.002*rs.rand();cv2.line(lay,P_(sg*bx,bz),P_(sg*(bx+np.cos(an_)*ln),bz+np.sin(an_)*ln*.7),int(120+100*rs.rand()),S//2+1,cv2.LINE_AA,3)
    br=cv2.resize(gaussian_filter(lay.astype(np.float32),1.2),(W_,H_),interpolation=cv2.INTER_AREA)/255;br=np.clip(br*1.35+.25*gaussian_filter(br,2.5),0,.93 if not fem else .82);tint(br,(.13,.1,.09))
    if not fem:
        jaw=ss(1.575,1.545,Z)*ss(1.44,1.475,Z)*ss(1.5,1.0,np.abs(A));mus=np.exp(-((Z-(mz+.0145))/.007)**2-(X/.026)**4);tint((.32*jaw+.25*mus)*(1-l)*(.8+.5*N(.8)),(.62,.62,.68))
    # soft root shadow under the hairline so hair never looks glued on
    hl=np.interp(np.abs(A),[0,.5,.8,1.0,1.2,1.5,1.95],[ez+.082,ez+.076,ez+.058,ez+.03,ez+.0,ez-.0,ez-.05]);m=ss(-.006,.012,Z-hl+.004*N(1.2));m=np.where(ear>.3,0,m);tint(m*.85,(.2,.16,.15));edge=ss(.95*AMAX,.8*AMAX,np.abs(A))[...,None];c=1+(c-1)*edge
    return c
def build(path='atlas.png'):
    T=np.ones((AT,AT,3))
    for t,f in((TF,1),(TM,0)):T[t[1]:t[1]+t[3],t[0]:t[0]+t[2]]=facetex(f,3+f)
    x,y,w,h=TH;rs=np.random.RandomState(5);n=rs.randn(h,w);st=gaussian_filter(n,(60,.8));st/=st.std();st2=gaussian_filter(rs.randn(h,w),(90,3.5));st2/=st2.std();v=np.linspace(0,1,h)[:,None];k=1+.2*st+.16*st2;k=k*(1.0+.28*np.exp(-((v-.33)/.1)**2)+.1*(1-v))*np.interp(v,[0,.05,.9,1],[.72,.95,1.05,.9]);T[y:y+h,x:x+w]=np.clip(k,.25,1.9)[...,None]*np.array([1.03,1.,.97])
    x,y,w,h=TE;yy,xx=np.mgrid[0:h,0:w];X=(xx+.5-w/2)/((w-8)/2);Y=(yy+.5-h/2)/((h-8)/2);r=np.hypot(X,Y);an=np.arctan2(Y,X);e=np.ones((h,w,3))*np.array([.93,.9,.88]);e*=(1-.4*ss(.5,1.,r))[...,None];ir=.43;m=ss(ir+.02,ir-.02,r)[...,None];fib=gaussian_filter1d(rs.randn(360),1,mode='wrap')[((an+np.pi)/(2*np.pi)*359).astype(int)];col=np.array([.105,.05,.026])*(1+.45*fib*ss(.15,.3,r)+.9*ss(.4,.2,r))[...,None]*(1-.75*ss(.33,.42,r))[...,None];e=e*(1-m)+np.clip(col,0,1)*m;p=ss(.19,.165,r)[...,None];e=e*(1-p)+.006*p;e*=(1-.45*ss(-.12,-.55,Y))[...,None];g=np.exp(-(((X+.14)/.06)**2+((Y+.17)/.06)**2))[...,None];e=e+g*1.;T[y:y+h,x:x+w]=e
    T=np.clip(T,0,1.99)/2;im=(np.sqrt(T)*255+.5).astype(np.uint8);cv2.imwrite(path,im[...,::-1])   # sqrt-coded: value = (t*t)*2
    return im
if __name__=='__main__':build()
