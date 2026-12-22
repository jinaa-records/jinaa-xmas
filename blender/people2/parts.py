"""Geometry for one passer-by. Everything is made of numpy grids: garments are wrapped round the real body
(convex slices + ease), then folded, quilted or knitted; hair is a combed sheet growing from a parting."""
from pose import *
from scipy.spatial import ConvexHull, cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SLOTS=['skin','hair','coat','trim','pants','shoe','scarf','hat','dark','bag','lip','white','sole','fur','knit','metal']
SL={n:i for i,n in enumerate(SLOTS)}
BN=['root','hips','spine','head','thigh.L','shin.L','foot.L','upperarm.L','forearm.L','thigh.R','shin.R','foot.R','upperarm.R','forearm.R']
BI={b:i for i,b in enumerate(BN)}
def rigw(W):
    """MakeHuman weights -> the 14 bones of the game rig"""
    o=np.zeros((len(W),len(BN)))
    for k,b in enumerate(WN):
        w=W[:,k]; S='.L' if b.endswith('_l') else '.R'
        if b=='pelvis':o[:,1]+=w
        elif b=='spine_01':o[:,1]+=.6*w;o[:,2]+=.4*w
        elif b=='spine_02':o[:,1]+=.15*w;o[:,2]+=.85*w
        elif b=='spine_03' or b.startswith('clavicle'):o[:,2]+=w
        elif b=='neck_01':o[:,2]+=.55*w;o[:,3]+=.45*w
        elif b=='head':o[:,3]+=w
        elif b.startswith('thigh'):o[:,BI['thigh'+S]]+=w
        elif b.startswith('calf'):o[:,BI['shin'+S]]+=w
        elif b.startswith(('foot','ball')):o[:,BI['foot'+S]]+=w
        elif b.startswith('upperarm'):o[:,BI['upperarm'+S]]+=w
        else:o[:,BI['forearm'+S]]+=w
    return o/o.sum(1,keepdims=True)
def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def noise1(seed,n,sig,wrap=True):
    r=np.random.RandomState(seed).randn(n);r=gaussian_filter1d(r,sig,mode='wrap' if wrap else 'nearest');return r/(np.abs(r).max()+1e-9)
def noise2(seed,shape,sig):
    r=np.random.RandomState(seed).randn(*shape);r=gaussian_filter(r,sig,mode=('nearest','wrap'));return r/(np.abs(r).max()+1e-9)

class P:   # part collector
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.sl=[];s.w=[];s.n=[];s.c=0
    def add(s,v,f,slot,w,n=None,uv=None):
        v=np.asarray(v,float);k=len(v)
        if n is not None:   # winding always agrees with the shading normal
            n=np.asarray(n);f=[q if np.dot(np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]])+(np.cross(v[q[2]]-v[q[0]],v[q[3]]-v[q[0]]) if len(q)>3 else 0),n[list(q)].sum(0))>=0 else list(q)[::-1] for q in f]
        s.v.append(v);s.f+= [[i+s.c for i in q] for q in f];s.sl.append(np.full(k,SL[slot]) if isinstance(slot,str) else slot)
        s.uv.append(np.tile([[.985,.015]],(k,1)) if uv is None else uv)
        s.w.append(np.tile(onehot(w),(k,1)) if isinstance(w,str) else w)
        s.n.append(vnorm(v,f) if n is None else n);s.c+=k
def onehot(b):
    o=np.zeros(len(BN));o[BI[b]]=1;return o
def vnorm(v,f):
    n=np.zeros_like(v)
    for q in f:
        a,b,c=v[q[0]],v[q[1]],v[q[2]];m=np.cross(b-a,c-a)
        if len(q)==4:m=m+np.cross(c-a,v[q[3]]-a)
        for i in q:n[i]+=m
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def grid(fine,step=2,wrap=True,flip=False):
    """fine: (rows, cols, 3) -> decimated grid whose normals come from the fine folds"""
    R0,C0,_=fine.shape
    du=(np.roll(fine,-1,1)-np.roll(fine,1,1)) if wrap else np.gradient(fine,axis=1)
    dv=np.gradient(fine,axis=0);n=np.cross(du,dv);n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-12
    if flip:n=-n
    n=gaussian_filter(n,(step*.35,step*.35,0),mode=('nearest','wrap' if wrap else 'nearest','nearest'))
    ri=np.unique(np.r_[np.arange(0,R0,step),R0-1]);ci=np.arange(0,C0,step) if wrap else np.unique(np.r_[np.arange(0,C0,step),C0-1])
    v=fine[np.ix_(ri,ci)].reshape(-1,3);n=n[np.ix_(ri,ci)].reshape(-1,3);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    nr,nc=len(ri),len(ci);f=[]
    for i in range(nr-1):
        for j in range(nc if wrap else nc-1):
            q=[i*nc+j,i*nc+(j+1)%nc,(i+1)*nc+(j+1)%nc,(i+1)*nc+j];f.append(q[::-1] if flip else q)
    return v,f,n,(nr,nc,ri,ci)

class Body:
    def __init__(s,mix,**k):
        s.v,W,s.J=posed(mix,**k);s.W=W;s.rw=rigw(W)
        s.ids=np.array(sorted({i for f in G['body'] for i in F[f][0]}));s.b=s.v[s.ids];s.bw=s.rw[s.ids]
        s.tree=cKDTree(s.b)
    def near(s,p,k=8):
        d,i=s.tree.query(p,k=k);w=1/(d+.004)**2;w/=w.sum(1,keepdims=True);return (s.bw[i]*w[...,None]).sum(1)
def polar(pts,cen,ang):
    """radius of the convex hull of pts seen from cen along each angle (0 = front, + = her left)"""
    h=pts[ConvexHull(pts).vertices]-cen;d=np.stack([np.sin(ang),-np.cos(ang)],1);a=h;b=np.roll(h,-1,0);e=b-a
    cr=lambda p,q:p[...,0]*q[...,1]-p[...,1]*q[...,0]
    den=cr(d[:,None],e[None]);t=cr(a[None],e[None])/np.where(np.abs(den)<1e-9,1e-9,den);u=cr(a[None],d[:,None])/np.where(np.abs(den)<1e-9,1e-9,den)
    t=np.where((u>=-1e-6)&(u<=1+1e-6)&(t>0),t,0);return t.max(1)

class Coat:
    """torso garment as a polar sheet r(z, a)"""
    def __init__(s,B,zb,zt,ease,flare=0.,NA=112,NZ=110,smooth=3.,cy=.0):
        s.NA,s.NZ=NA,NZ;s.z=np.linspace(zb,zt,NZ);s.a=np.arange(NA)/NA*2*np.pi;arm=B.bw[:,[7,8,12,13]].sum(1);T=B.b[(arm<.45)&(B.bw[:,3]<.9)]
        r=np.zeros((NZ,NA));s.cy=np.zeros(NZ);last=None
        zz=np.arange(.78,zt+.02,.012);rr=[];cc=[]
        for z in zz:
            q=T[np.abs(T[:,2]-z)<.016][:,:2];cc.append((q[:,1].min()+q[:,1].max())/2);rr.append(polar(q,np.array([0,cc[-1]]),s.a))
        rr=gaussian_filter(np.array(rr),(1.4,1.5),mode=('nearest','wrap'));cc=gaussian_filter1d(cc,2)
        for j in range(NA):r[:,j]=np.interp(s.z,zz,rr[:,j])
        s.cy=np.interp(s.z,zz,cc)
        side=np.sin(s.a)**2;cap=(.066+np.clip(1.447-s.z,0,1)[:,None]*(1.0+1.15*side)[None]);r=np.minimum(r,cap)   # trapezius slope
        r=gaussian_filter(r,(1.2,1),mode=('nearest','wrap'));s.r=r+ease(s.z)[:,None]
        below=np.clip(.86-s.z,0,1)[:,None];s.r+=below*flare;s.B=B
        # keep skirts from narrowing between the hips and the hem
        i0=np.argmin(np.abs(s.z-.86))
        for i in range(i0-1,-1,-1):s.r[i]=np.maximum(s.r[i],s.r[i0]+(s.z[i0]-s.z[i])*flare)
    def pts(s,off=0.):
        r=s.r+off;return np.stack([r*np.sin(s.a),s.cy[:,None]-r*np.cos(s.a),np.repeat(s.z[:,None],s.NA,1)],2)
    def at(s,a,z,off=0.):
        """points on the sheet at angle/height arrays, pushed out by off"""
        a,z=np.broadcast_arrays(np.asarray(a,float),np.asarray(z,float));iz=np.interp(z,s.z,np.arange(s.NZ));ia=(a/(2*np.pi)*s.NA)%s.NA
        r=map_coordinates(np.pad(s.r,((0,0),(0,1)),mode='wrap'),[iz,ia],order=1)+off;cy=np.interp(z,s.z,s.cy);return np.stack([r*np.sin(a),cy-r*np.cos(a),z],-1)
    def weights(s,p):
        w=s.B.near(p,12);x,y,z=p.T
        arm=w[:,[7,8,12,13]].sum(1);w[:,2]+=arm*.75;
        for i in(7,8,12,13):w[:,i]*=.25
        lo=z<.9;k=np.clip((.9-z)/.4,0,1);k=ss(0,1,k)*.5;sx=ss(-.07,.07,x)
        c=np.zeros_like(w);c[:,1]=1-k;c[:,4]=k*sx;c[:,9]=k*(1-sx);t=ss(.98,.84,z)[:,None];w=w*(1-t)+c*t
        return w/w.sum(1,keepdims=True)
    def emit(s,out,slot='coat',step=2,inner=True):
        v,f,n,_=grid(s.pts(),step);w=s.weights(v);out.add(v,f,slot,w,n)
        if inner:  # turned-under hem so the garment has thickness
            a=s.pts()[0];cen=np.array([0,s.cy[0],s.z[0]]);b=a+(cen-a)/np.linalg.norm(cen-a,axis=1,keepdims=True)*.02+[0,0,.004];c=b+(cen-b)*.03+[0,0,.09]
            g=np.stack([c,b,a]);v,f,n,_=grid(np.repeat(g,1,0)[:, ::step],1);out.add(v,f,slot,s.weights(v),n)
    def patch(s,out,left,right,z0,z1,off,slot,nu=5,nv=8,edge=.8,wfn=None,bulge=0.):
        """panel lying on the sheet between angle curves left(z)..right(z)"""
        z=np.linspace(z0,z1,nv+2);z=np.r_[z0,z,z1] if False else z;u=np.linspace(0,1,nu+2)
        A=np.array([[left(zz)+(right(zz)-left(zz))*uu for uu in u] for zz in z]);Z=np.repeat(z[:,None],nu+2,1)
        o=np.full(A.shape,off)+bulge*np.sin(u*np.pi)[None];o[:,0]=o[:,-1]=-.004;o[0]=o[-1]=-.004
        # pull the rim columns next to the edge so it reads as a thick, sewn edge
        A[:,1]=A[:,0]+(A[:,1]-A[:,0])*.12;A[:,-2]=A[:,-1]+(A[:,-2]-A[:,-1])*.12;Z[1]=Z[0]+(Z[1]-Z[0])*.12;Z[-2]=Z[-1]+(Z[-2]-Z[-1])*.12
        v,f,n,_=grid(s.at(A,Z,o),1,wrap=False);out.add(v,f,slot,s.weights(v),n)

def puffer(c,z0,z1,step,amp=.017,seed=1):
    """down baffles: round between stitch lines, pinched and wrinkled at the seams"""
    wob=.006*noise1(seed,c.NA,9);ph=((c.z[:,None]+wob-z0)/step);t=ph-np.floor(ph);m=(np.abs(np.sin(t*np.pi))**.55)
    pinch=noise2(seed+1,(c.NZ,c.NA),(1.0,1.3))*(1-m)*.012+noise2(seed+2,(c.NZ,c.NA),(4,3))*.006
    k=((c.z>z0)&(c.z<z1))[:,None];c.r+=k*(amp*(m-.35)+pinch)
def folds(c,seed,waist=None,drape=.012):
    """wool drape: vertical folds that open towards the hem, small creases by the waist and the armpits"""
    a=c.a;g=np.clip((.98-c.z)/.45,0,1)[:,None]
    f=sum(np.cos(n*a+p)*w for n,p,w in((5,seed,.5),(8,seed*2.1,.45),(13,seed*.7,.22)));f=np.sign(f)*np.abs(f)**.85
    c.r+=g**1.2*drape*f[None]*(1+.3*noise2(seed,(c.NZ,c.NA),(14,6)))
    c.r+=noise2(seed+5,(c.NZ,c.NA),(5,7))*.0045
    if waist:
        k=np.exp(-((c.z-waist)/.055)**2)[:,None];c.r+=k*(.006*np.cos(17*a+seed)*np.cos(9*a)+noise2(seed+7,(c.NZ,c.NA),(3,1.6))*.005)
    arm=np.exp(-((np.abs(np.sin(a))-1)/.35)**2)[None]*np.exp(-((c.z-1.2)/.06)**2)[:,None];c.r+=arm*.006*np.sin((c.z[:,None]*190+np.cos(a)*9+seed))

def sleeve(B,sd,out,slot,ease=(.022,.018,.014),kind='wool',seed=3,end=None,step=2):
    sg=1 if sd=='L' else -1;sh,el,wr=[SK[n]*[sg,1,1] for n in('sh','el','wr')];wr=wr+(el-wr)*.03 if end is None else wr+(el-wr)*end
    ia=BI['upperarm.'+sd];q=B.b[(B.bw[:,ia]+B.bw[:,ia+1]>.5)&(B.b[:,2]>.87)]
    st=sh+np.array([-sg*.045,0,.022]);ctr=np.array([st,sh+[sg*.004,0,-.012],sh*.6+el*.4,el+[0,.006,0],el*.45+wr*.55,wr]);s0=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ctr,axis=0),axis=1))];L=s0[-1]
    from scipy.interpolate import PchipInterpolator as PI
    NS,NC=72,44;s=np.linspace(0,L,NS);C=PI(s0,ctr)(s);D=np.gradient(C,axis=0);D[:10]=D[:10]*np.linspace(.35,1,10)[:,None]+np.array([sg*.004,0,-.004])*np.linspace(1,0,10)[:,None];D/=np.linalg.norm(D,axis=1,keepdims=True)
    ang=np.arange(NC)/NC*2*np.pi;tr=cKDTree(C);_,idx=tr.query(q);e=np.interp(s/L,[0,.5,1],ease);R=np.zeros((NS,NC))
    fx=np.cross(np.array([0,1.,0]),D);fx/=np.linalg.norm(fx,axis=1,keepdims=True);fy=np.cross(D,fx)
    for i in range(NS):
        p=q[np.abs(idx-i)<=3]-C[i];
        if len(p)<8:R[i]=R[i-1] if i else .05;continue
        R[i]=polar(np.stack([p@fx[i],-(p@fy[i])],1),np.zeros(2),ang)
    R=np.clip(R,.028,.075);R=gaussian_filter(R,(4,2.5),mode=('nearest','wrap'))+e[:,None]
    cap=ss(0,.075,s);R*= (.62+.38*cap)[:,None]
    t=s/L
    if kind=='puffer':
        ph=t*8.;m=np.abs(np.sin(ph*np.pi))**.55;R+=(.012*(m-.3)*ss(0,.12,t))[:,None]+noise2(seed,(NS,NC),(1.2,1.4))*(.008*(1-m)+.003)[:,None]
    else:
        i_=np.cos(ang-np.pi*0)[None];elb=np.exp(-((t-.53)/.1)**2)[:,None];low=np.exp(-((t-.9)/.13)**2)[:,None]
        R+=elb*(.0045*np.sin(t[:,None]*88+2.6*np.sin(ang)[None]+seed+3*noise2(seed+1,(NS,NC),(9,5)))*(1+.6*i_)/1.3)+low*.003*np.sin(t[:,None]*105+2.2*np.cos(ang+seed)[None])+noise2(seed,(NS,NC),(5,4))*.004
    pt=C[:,None]+R[...,None]*(np.sin(ang)[None,:,None]*fx[:,None]*1-np.cos(ang)[None,:,None]*fy[:,None]*-1*-1)
    last=pt[-1];inn=C[-1]+(last-C[-1])*.72;pt=np.concatenate([pt,(C[-1]+(last-C[-1])*.97+D[-1]*.006)[None],(inn+D[-1]*.002)[None],(inn-D[-1]*.05)[None]])
    v,f,n,_=grid(pt,step);
    # outward check
    if ((v-np.repeat(pt[_[2]].mean(1),_[1],0))*n).sum()<0:n=-n;f=[x[::-1] for x in f]
    d=((v-sh)@((el-sh)/np.linalg.norm(el-sh)));U=np.linalg.norm(el-sh);w=np.zeros((len(v),len(BN)));k=ss(U-.045,U+.045,d);g=ss(-.045,.05,d)
    w[:,2]=1-g;w[:,ia]=g*(1-k);w[:,ia+1]=g*k;out.add(v,f,slot,w,n);return dict(C=C,D=D,R=R,wr=wr,fx=fx,fy=fy,ia=ia)

def ringtube(path,rx,ry,up,NC=10,closed=True,flat=None):
    """tube along a closed path; rx/ry radii per point"""
    N=len(path);T=(np.roll(path,-1,0)-np.roll(path,1,0)) if closed else np.gradient(path,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)
    s=np.cross(T,up);s/=np.linalg.norm(s,axis=1,keepdims=True)+1e-9;u=np.cross(s,T);a=np.arange(NC)/NC*2*np.pi
    return path[:,None]+(np.cos(a)[None]*rx.reshape(N,-1))[...,None]*s[:,None]+(np.sin(a)[None]*ry.reshape(N,-1))[...,None]*u[:,None]
def tubefaces(g,closed):
    N,C=g.shape[:2];f=[]
    for i in range(N if closed else N-1):
        for j in range(C):f.append([i*C+j,i*C+(j+1)%C,((i+1)%N)*C+(j+1)%C,((i+1)%N)*C+j])
    v=g.reshape(-1,3);
    if not closed:f+=[list(range(C))[::-1],[(N-1)*C+j for j in range(C)]]
    n=vnorm(v,f);c=np.repeat(g.mean(1),C,0)
    if ((v-c)*n).sum()<0:f=[q[::-1] for q in f];n=-n
    return v,f,n
def ball(cen,r,ns=12,nr=8,sq=(1,1,1),fn=None):
    th=np.linspace(0,np.pi,nr+1);ph=np.arange(ns)/ns*2*np.pi;g=np.stack([np.sin(th)[:,None]*np.cos(ph),np.sin(th)[:,None]*np.sin(ph),np.cos(th)[:,None]*np.ones(ns)],2)
    k=1 if fn is None else fn(g)[...,None];v=(g*np.array(sq)*r*k+cen).reshape(-1,3);f=[[i*ns+j,(i+1)*ns+j,(i+1)*ns+(j+1)%ns,i*ns+(j+1)%ns] for i in range(nr) for j in range(ns)];return v,f,vnorm(v,f)
def rbox(cen,size,R=np.eye(3),b=.18):
    """soft box: superellipsoid-like"""
    ns,nr=16,8;th=np.linspace(-np.pi/2,np.pi/2,nr+1);ph=np.arange(ns)/ns*2*np.pi;p=lambda x,e:np.sign(x)*np.abs(x)**e
    x=p(np.cos(th),b)[:,None]*p(np.cos(ph),b);y=p(np.cos(th),b)[:,None]*p(np.sin(ph),b);z=p(np.sin(th),b)[:,None]*np.ones(ns)
    v=(np.stack([x,y,z],2)*np.array(size)/2).reshape(-1,3)@R.T+cen;f=[[i*ns+j,i*ns+(j+1)%ns,(i+1)*ns+(j+1)%ns,(i+1)*ns+j] for i in range(nr) for j in range(ns)];return v,f,vnorm(v,f)

def trousers(B,out,kind,fem,seed=5,tuck=0):
    for sd,sg in(('L',1),('R',-1)):
        ia=BI['thigh.'+sd];q=B.b[(B.bw[:,ia]+B.bw[:,ia+1]+B.bw[:,ia+2]>.5)&(B.b[:,0]*sg>0)];NS,NC=60,32;zt,zb={'tights':(.9,.09),'jeans':(.9,.045),'slacks':(.9,.05)}[kind];z=np.linspace(zt,zb,NS);ang=np.arange(NC)/NC*2*np.pi
        cx=np.interp(z,[.074,.478,.885],[.1,.098,.092])*sg;cy=np.interp(z,[.074,.478,.885],[.012,-.004,0]);R=[]
        for i,zz in enumerate(z):
            p=q[np.abs(q[:,2]-np.clip(zz,.1,.8))<.02][:,:2];R.append(polar(p,np.array([cx[i],cy[i]]),ang) if len(p)>8 else R[-1])
        R=gaussian_filter(np.array(R),(3,1.5),mode=('nearest','wrap'));low=np.clip((.42-z)/.35,0,1)[:,None]
        if kind=='tights':R+=.003
        else:
            m={'jeans':.052,'slacks':.055}[kind]*(.92 if fem else 1.06);R=R+.009+.004*low;R=np.maximum(R,(m+.004*np.cos(ang*2))[None]*np.ones((NS,1))*(1-.0*low))
            kn=np.exp(-((z-.47)/.06)**2)[:,None];st=np.exp(-((z-.09)/.06)**2)[:,None]
            R+=kn*.004*np.sin(z[:,None]*150+2*np.sin(ang)+seed)+st*.0065*np.sin(z[:,None]*140+1.6*np.cos(ang*1+seed+sg))+noise2(seed+(sg>0),(NS,NC),(6,3))*.004
            if kind=='slacks':R+=.004*np.exp(-(np.angle(np.exp(1j*ang))/.16)**2)[None]*np.clip((.8-z)/.2,0,1)[:,None]
        if tuck:R=np.where(z[:,None]<tuck,np.minimum(R,.036),R);R=gaussian_filter(R,(.8,0),mode='nearest')
        g=np.stack([cx[:,None]+R*np.sin(ang),cy[:,None]-R*np.cos(ang),np.repeat(z[:,None],NC,1)],2);v,f,n,_=grid(g,2,flip=True)
        w=np.zeros((len(v),len(BN)));zz=v[:,2];t=ss(.94,.8,zz);k=ss(.53,.425,zz);w[:,1]=1-t;w[:,ia]=t*(1-k);w[:,ia+1]=t*k;out.add(v,f,'pants',w,n)

def shoe(out,kind,sd,fem):
    """a last with heel, waist, ball and toe box; separate sole with a heel step"""
    sg=1 if sd=='L' else -1;L=.262 if not fem else .24;y0=.068;NS,NC=30,28;t=np.linspace(0,1,NS);ang=np.arange(NC)/NC*2*np.pi
    hw=np.interp(t,[0,.04,.12,.3,.5,.68,.82,.93,.985,1],[.008,.022,.031,.032,.036,.044,.041,.03,.014,.004])*(.92 if fem else 1.04)*(1.08 if kind=='sneaker' else 1)
    top=np.interp(t,[0,.05,.2,.36,.5,.68,.85,.95,1],[.07,.088,.098,.094,.076,.054,.045,.034,.018]);bot=np.full(NS,.016)
    if kind=='boot':top=np.interp(t,[0,.05,.2,.36,.5,.68,.85,.95,1],[.09,.115,.13,.12,.088,.06,.05,.038,.02])
    hw=gaussian_filter1d(hw,1);top=gaussian_filter1d(top,1.2);bend=.008*np.sin(np.clip((t-.2)/.8,0,1)*np.pi)*-sg
    cx=.1*sg+bend+np.interp(t,[0,.3,1],[0,0,.008])*sg;y=y0-L*t;c=np.sign(np.cos(ang))*np.abs(np.cos(ang))**.85;s=np.sin(ang)
    H=(top-bot)/2;mid=(top+bot)/2;pw=np.where(s>0,.95,.45);S=np.sign(s)*np.abs(s)**pw
    g=np.stack([cx[:,None]+hw[:,None]*c*(1-.18*np.clip(s,0,1)),np.repeat(y[:,None],NC,1),mid[:,None]+H[:,None]*S],2)
    cr=np.exp(-((t-.64)/.05)**2)[:,None]*np.clip(s,0,1);g[...,2]-=cr*.0025*np.sin(t[:,None]*260)
    v,f,n=tubefaces(g[::1,::2],False);n=vnorm(v,f);ia=BI['foot.'+sd];w=onehot('foot.'+sd);out.add(v,f,'shoe',np.tile(w,(len(v),1)),n)
    k=1.07;th={'sneaker':.026,'boot':.02,'leather':.012}[kind];ol=np.stack([np.r_[cx+hw*k,(cx-hw*k)[::-1]],np.r_[y,y[::-1]]],1);ol[:,1]=(ol[:,1]-(y0-L/2))*1.03+y0-L/2;ol=ol[::2]
    N=len(ol);zs=[0,th];ring=[np.c_[ol,np.full(N,z)] for z in zs];v=np.concatenate(ring+[np.r_[ol.mean(0),th][None]]);f=[[j,(j+1)%N,N+(j+1)%N,N+j] for j in range(N)]+[[N+j,N+(j+1)%N,2*N] for j in range(N)]
    n=vnorm(v,f);
    if ((v[:N]-v[:N].mean(0))*n[:N]).sum()<0:f=[q[::-1] for q in f];n=-n
    heel=(v[:,1]>y0-L*.33);
    out.add(v,f,'white' if kind=='sneaker' else 'sole',np.tile(w,(len(v),1)),n)
    if kind=='boot':
        z=np.linspace(.05,.27 if fem else .2,16);an=np.arange(24)/24*2*np.pi;r=np.interp(z,[.05,.1,.16,.27],[.046,.044,.047,.056])[:,None]*(1+.05*np.cos(2*an))+.0028*np.sin(z[:,None]*170+1.5*np.cos(an+1));cxx=.1*sg;cyy=np.interp(z,[.05,.12,.27],[.018,.014,.006])[:,None]
        g=np.stack([cxx+r*np.sin(an),cyy-r*1.08*np.cos(an),np.repeat(z[:,None],24,1)],2);g=np.concatenate([g,g[-1:]*[1,1,1]+[0,0,.004]]);v,f,n,_=grid(g,2);w2=np.zeros((len(v),len(BN)));tt=ss(.07,.12,v[:,2]);w2[:,ia]=1-tt;w2[:,ia-1]=tt;out.add(v,f,'shoe',w2,n)
        if fem:
            zt=z[-1];a2=np.arange(20)/20*2*np.pi;pa=np.stack([cxx+.055*np.sin(a2),.006-.059*np.cos(a2),np.full(20,zt)],1);rr=.011+.003*np.random.RandomState(4).rand(20,8);v,f,n=tubefaces(ringtube(pa,rr,rr*1.3,np.array([0,0,1.]),8),True);out.add(v,f,'fur',np.tile(onehot('shin.'+sd),(len(v),1)),n)
