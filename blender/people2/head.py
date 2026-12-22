from parts import *
import cv2
AT=1024; TF=(0,0,512,640); TM=(512,0,512,640); TH=(0,640,768,256); TE=(768,640,256,256)
def au(t,u,v):  # tile-local (0..1, v up) -> atlas uv
    x,y,w,h=t;px=x+4+np.clip(u,0,1)*(w-8);py=y+4+(1-np.clip(v,0,1))*(h-8);return np.stack([px/AT,1-py/AT],-1)
YC=-.035;AMAX=1.95;ZR=(1.415,1.705)
REF,RW,_=posed(FEM);
def mhmask(n):
    im=cv2.imread(R+f'textures/mpfb_{n}.jpg',0);vt=np.full((len(V),2),-1.)
    for a,b in F:
        for i,j in zip(a,b):vt[i]=VT[j]
    return im[np.clip(((1-vt[:,1])*2047).astype(int),0,2047),np.clip((vt[:,0]*2047).astype(int),0,2047)]/255.,vt
LIPM,VTX=mhmask('lips');EARM,_=mhmask('ears')
_h=[WN.index('head'),WN.index('neck_01')]
HF=[]
for f in G['body']:
    q,u=F[f];c=VT[u].mean(0)
    if (c[0]<.2 and .5<c[1]<.66) or (c[0]>.74 and c[1]<.16):continue   # eye sockets, inside of the mouth
    if RW[q][:,_h].sum(1).mean()>.25 and REF[q][:,2].min()>1.40 and not (np.hypot(REF[q][:,0],REF[q][:,1]).max()>.082 and REF[q][:,2].min()<1.452):HF.append(q)
HV=np.array(sorted({i for q in HF for i in q}));CYL=np.stack([np.arctan2(REF[:,0],-(REF[:,1]-YC)),REF[:,2]],1)
EYE={s:REF[sorted({i for f in G[f'helper-{s}-eye'] for i in F[f][0]})] for s in 'lr'}
EC=EYE['l'].mean(0);ER=np.linalg.norm(EYE['l']-EC,axis=1).mean()

def decimate(v,f,ratio,prot):
    me=bpy.data.meshes.new('d');me.from_pydata(v.tolist(),[],f);o=bpy.data.objects.new('d',me);bpy.context.scene.collection.objects.link(o);g=o.vertex_groups.new(name='p')
    for i,w in enumerate(prot):g.add([i],float(w),'REPLACE')
    m=o.modifiers.new('m','DECIMATE');m.ratio=ratio;m.vertex_group='p';m.invert_vertex_group=True;m.vertex_group_factor=1.;m.use_symmetry=False
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m2=e.to_mesh();vv=np.array([x.co[:] for x in m2.vertices]);ff=[list(p.vertices) for p in m2.polygons];e.to_mesh_clear();bpy.data.objects.remove(o);return vv,ff
def interp(tr,p,*arr,k=3):
    d,i=tr.query(p,k=k);w=1/(d+1e-5);w/=w.sum(1,keepdims=True);return [(a[i]*(w[...,None] if a.ndim>1 else w)).sum(1) for a in arr]
def head(B,out,fem,ratio=.42):
    mp={o:i for i,o in enumerate(HV)};v0=B.v[HV];f0=[[mp[i] for i in q] for q in HF];n0=vnorm(v0,f0);cy=CYL[HV]
    face=(np.abs(cy[:,0])<1.0)&(cy[:,1]>1.485)&(cy[:,1]<1.625);ear=EARM[HV]>.4;prot=np.where(face,.75,np.where(ear,.12,.05))
    v,f=decimate(v0,f0,ratio,prot);tr=cKDTree(v0);w,n,c2=interp(tr,v,B.rw[HV],n0,np.stack([np.sin(cy[:,0]),np.cos(cy[:,0]),cy[:,1]],1));n/=np.linalg.norm(n,axis=1,keepdims=True)
    a=np.arctan2(c2[:,0],c2[:,1]);uv=au(TF if fem else TM,a/(2*AMAX)+.5,(c2[:,2]-ZR[0])/(ZR[1]-ZR[0]))
    back=np.array([max(abs(a[i]) for i in q)>AMAX*.97 for q in f])
    up=np.array([v[q][:,2].mean()>EC[2]-.045 for q in f])
    for sel,u,slot in((~back,uv,'skin'),(back&up,None,'hair'),(back&~up,None,'skin')):   # scalp under the hair is hair-coloured
        fs=[q for q,s in zip(f,sel) if s]
        if not fs:continue
        us=sorted({i for q in fs for i in q});m={o:i for i,o in enumerate(us)};out.add(v[us],[[m[i] for i in q] for q in fs],slot,w[us],n[us],None if u is None else u[us])
    # eyeballs with a painted iris, and lash strips
    for s in 'lr':
        ids=sorted({i for f_ in G[f'helper-{s}-eye'] for i in F[f_][0]});e=B.v[ids];cen=(e.max(0)+e.min(0))/2;r=(e.max(0)-e.min(0))[0]/2
        th=np.linspace(0,1.25,7);ph=np.arange(14)/14*2*np.pi;rr=r*1.004
        g=np.stack([np.sin(th)[:,None]*np.cos(ph)*rr,-np.cos(th)[:,None]*np.ones(14)*rr*(1),np.sin(th)[:,None]*np.sin(ph)*rr],2)+cen
        vv,ff,nn=tubefaces(g,False);nn=(vv-cen)/np.linalg.norm(vv-cen,axis=1,keepdims=True);q=(vv-cen)/rr;uu=au(TE,q[:,0]*.5+.5,q[:,2]*.5+.5);out.add(vv,ff[:-2]+[ff[-2]],'white',np.tile(onehot('head'),(len(vv),1)),nn,uu)
def hand(B,out,sd,slot='skin',ratio=.34,fat=0.):
    s=sd.lower();ids=[WN.index(b) for b in WN if b.endswith('_'+s) and b.startswith(('hand','index','middle','ring','pinky','thumb'))]
    fs=[F[f][0] for f in G['body'] if B.W[F[f][0]][:,ids].sum(1).mean()>.35];us=np.array(sorted({i for q in fs for i in q}));mp={o:i for i,o in enumerate(us)};v0=B.v[us].copy();f0=[[mp[i] for i in q] for q in fs];n0=vnorm(v0,f0)
    if fat:v0=v0+n0*fat
    v,f=decimate(v0,f0,ratio,np.zeros(len(v0)));n,=interp(cKDTree(v0),v,n0);n/=np.linalg.norm(n,axis=1,keepdims=True);out.add(v,f,slot,'forearm.'+sd,n)
def mitten(B,out,sd):
    s=sd.lower();ids=[WN.index(b) for b in WN if b.endswith('_'+s) and b.startswith(('hand','index','middle','ring','pinky'))];p=B.v[B.W[:,ids].sum(1)>.6];p=p[p[:,2]<SK['wr'][2]+.01]
    z=np.linspace(p[:,2].max(),p[:,2].min()-.006,14);an=np.arange(20)/20*2*np.pi;rows=[]
    c0=np.array([np.median(p[:,0]),np.median(p[:,1])])
    for zz in z:
        q=p[np.abs(p[:,2]-zz)<.013][:,:2];q=q if len(q)>6 else p[np.argsort(np.abs(p[:,2]-zz))[:20]][:,:2];c=q.mean(0);rows.append(np.r_[c,polar(q,c,an)+.006])
    rows=gaussian_filter1d(np.array(rows),1.2,axis=0);k=np.sqrt(np.clip(1-((np.arange(14)-10)/3.4).clip(0)**2,0.02,1));r=rows[:,2:]*k[:,None]
    g=np.stack([rows[:,:1]+r*np.sin(an),rows[:,1:2]-r*np.cos(an),np.repeat(z[:,None],20,1)],2);v,f,n=tubefaces(g,False);out.add(v,f,'knit','forearm.'+sd,n)
    t=[WN.index(b) for b in WN if b.startswith('thumb') and b.endswith('_'+s)];q=B.v[B.W[:,t].sum(1)>.6];a=q[q[:,2].argmax()];b=q[q[:,2].argmin()];pth=np.linspace(a,b,7);rr=np.array([.012,.0155,.0165,.016,.015,.012,.004]);v,f,n=tubefaces(ringtube(pth,rr,rr,np.array([1.,.2,0]),8,False),False);out.add(v,f,'knit','forearm.'+sd,n)

# ---------------- hair ----------------
class Skull:
    def __init__(s,B):
        ear=EARM>.25;fs=[q for q in HF if not ear[q].any() and B.v[q][:,2].min()>1.44];us=sorted({i for q in fs for i in q});m={o:i for i,o in enumerate(us)}
        s.t=BVHTree.FromPolygons(B.v[us].tolist(),[[m[i] for i in q] for q in fs]);p=B.v[HV];top=p[:,2].max();s.top=top;s.C=np.array([0,-.018+(p[p[:,2]>1.6][:,1].mean()+.018)*.7,top-.105]);s.B=B
        s.ez=(B.v[sorted({i for f in G['helper-l-eye'] for i in F[f][0]})][:,2]).mean()
        s.nth,s.nph=46,90;T_=np.linspace(0,np.pi*.86,s.nth);A_=np.arange(s.nph)/s.nph*2*np.pi;r=np.full((s.nth,s.nph),np.nan)
        for i,t in enumerate(T_):
            for j,a in enumerate(A_):
                h=s.t.ray_cast(Vector(s.C),Vector((np.sin(t)*np.sin(a),-np.sin(t)*np.cos(a),np.cos(t))))
                if h[0]is not None and h[3]<.2:r[i,j]=h[3]
        m=np.isfinite(r);w=gaussian_filter(m.astype(float),(2,2.5),mode=('nearest','wrap'));g=gaussian_filter(np.where(m,r,0),(2,2.5),mode=('nearest','wrap'))/np.maximum(w,1e-6);s.r=np.where(w>.02,g,.09);s.tm=np.pi*.86
    def rad(s,d):
        t=np.arccos(np.clip(d[...,2],-1,1));a=np.arctan2(d[...,0],-d[...,1])%(2*np.pi);return map_coordinates(np.pad(s.r,((0,0),(0,1)),mode='wrap'),[t/s.tm*(s.nth-1),a/(2*np.pi)*s.nph],order=1,mode='nearest')
def sheet(K,pole,zend,vol,coat=None,seed=1,NA=128,NS=44,clump=.006,jag=.18,sweep=0.,fall=1.35,curl=0.,tilt=0.,out0=.0,tip=.35,waves=0.,stepg=(2,3),Lmax=.6,pad=.03,neckr=0.,cs=1.7,twist=0.):
    """comb hair from `pole` (azimuth, polar) in all directions down to height zend(azimuth)"""
    pa,pt=pole;ax=np.array([np.sin(pt)*np.sin(pa),-np.sin(pt)*np.cos(pa),np.cos(pt)]);e1=np.cross([1.,0,0],ax);e1/=np.linalg.norm(e1);e1=e1 if e1[1]<0 else -e1;e2=np.cross(ax,e1);e2=e2 if e2[0]>0 else -e2
    ph=np.arange(NA)/NA*2*np.pi;n=360;ds=Lmax/n;th=np.zeros(NA);p=np.zeros((n+1,NA,3));phs=ph.copy();falling=np.zeros(NA,bool);
    d=np.tile(ax,(NA,1));ju=noise1(seed+3,NA,1.6)*jag+noise1(seed+4,NA,5)*jag*.6
    cur=K.C+d*(K.rad(d)[:,None]);p[0]=cur;L=np.full(NA,n);fr=np.angle(np.exp(1j*ph))
    for i in range(1,n+1):
        s=i*ds;sw=sweep*np.sign(fr)*np.exp(-(np.abs(fr)/.75)**2)*np.clip(s/.16,0,1);ps=ph+sw+twist*np.exp(-(np.abs(fr)/1.3)**4)*np.clip(s/.14,0,1)
        dd=np.cos(th)[:,None]*ax+np.sin(th)[:,None]*(np.cos(ps)[:,None]*e1+np.sin(ps)[:,None]*e2)
        R0=K.rad(dd);th=th+np.where(falling,0,ds/np.maximum(R0+.01,.05));az=np.arctan2(dd[:,0],-dd[:,1]);vv=vol(az)*ss(0,.05,s)
        q=K.C+dd*(R0+np.maximum(vv,.006))[:,None];falling|=(dd[:,2]<np.cos(fall))
        go=np.where(falling[:,None],cur+np.array([0,0,-ds]),q)
        if falling.any():
            rho=np.hypot(go[:,0],go[:,1]-.005);a=np.arctan2(go[:,0],-(go[:,1]-.005));mr=np.full(NA,.0)
            if coat is not None:
                zz=go[:,2];cr=coat.at(a%(2*np.pi),np.clip(zz,coat.z[0],coat.z[-1]));mr=np.where(zz<coat.z[-1]-.0,np.hypot(cr[:,0],cr[:,1]-.005)+pad,0);mr=np.minimum(mr,.15);mr=np.maximum(mr,np.where((zz<1.475)&(zz>1.36),neckr,0))
            nr=np.maximum(rho,np.minimum(mr,rho+ds*1.6));nr=np.where(mr>0,nr,rho-curl*ds);go=np.where(falling[:,None],np.stack([nr*np.sin(a),.005-nr*np.cos(a),go[:,2]],1),go)
        az2=np.arctan2(go[:,0],-(go[:,1]-YC));cur=go;p[i]=cur;ze=zend(az2)+ju*.06*(.3+.7*front(az2,1.2))
        L=np.where((L==n)&(cur[:,2]<ze)&(s>.012),i,L)
    # resample every lock to its own length
    t=np.linspace(0,1,NS);idx=t[:,None]*L[None];g=np.stack([np.stack([np.interp(idx[:,j],np.arange(n+1),p[:,j,k]) for j in range(NA)],1) for k in range(3)],2)
    cl=noise1(seed,NA,cs);cl2=noise1(seed+1,NA,4.5);rel=g-K.C;rel[...,2]*=np.where(rel[...,2]<0,.15,1);rn=rel/np.linalg.norm(rel,axis=2,keepdims=True)
    len_=(L*ds)[None];amt=clump*(np.sign(cl)*np.abs(cl)**.7*.75+cl2*.6)[None]*ss(.08,.7,t)[:,None]+out0
    if waves:amt=amt+waves*np.sin(t[:,None]*len_*42+cl2[None]*3)*ss(.35,.8,t)[:,None]
    end=ss(1-tip,1,t)[:,None]**2;g=g+rn*(amt-end*(np.maximum(vol(np.arctan2(g[...,0],-(g[...,1]-YC)))*.75-.004,0)))[...,None]
    gg=g;v,f,nn,(nr,nc,ri,ci)=grid(gg,1,flip=True)
    # keep it light: every stepg-th row / column with fine normals
    R_=np.unique(np.r_[np.arange(0,NS,stepg[1]),NS-1]);Cc=np.arange(0,NA,stepg[0]);sel=(R_[:,None]*NA+Cc[None]).ravel();a,b=len(R_),len(Cc);v,nn=v[sel],nn[sel]
    f=[[i*b+j,(i+1)*b+j,(i+1)*b+(j+1)%b,i*b+(j+1)%b] for i in range(a-1) for j in range(b)]
    if ((v-K.C)*nn).sum()<0:nn=-nn
    u=((Cc/NA*4)%1.0);u=np.abs(((Cc/NA*6)%2)-1);uv=au(TH,np.repeat(u[None],a,0).ravel(),np.repeat((1-t[R_])[:,None],b,1).ravel());return v,f,nn,uv
def flat_len(x):return x
def hw(v):  # hair: head, but the part lying on the shoulders follows the chest
    t=ss(1.47,1.36,v[:,2]);return np.outer(1-t,onehot('head'))+np.outer(t,onehot('spine'))
def front(az,w):return np.exp(-(np.abs(az)/w)**4)
def hair(K,out,style,coat,hat=None,seed=1,nr=0.):
    ez=K.ez;low=.55 if hat in('beanie','beret') else 1.
    A=lambda *a,**k:(lambda r:out.add(r[0],r[1],'hair',hw(r[0]),r[2],r[3]))(sheet(K,*a,**k))
    if style=='two':     # soft two-block cut with a textured fringe
        vol=lambda a:.003+low*(.006+.019*np.clip(np.cos(a),0,1)**.5+.010*np.clip(-np.cos(a),0,1)**.6)
        ze=lambda a:np.interp(np.abs(a),[0,.55,.95,1.35,1.75,2.2,3.15],[ez+.043,ez+.04,ez+.024,ez+.032,ez+.024,ez-.05,ez-.08])
        A((.55,.4),ze,vol,seed=seed,clump=.013,jag=.42,twist=.55,tip=.35,fall=2.7,cs=1.15);A((.55,.4),lambda a:ze(a)+.002,lambda a:vol(a)*.4,seed=seed+9,clump=.004,jag=.2,NA=96,stepg=(3,4),fall=2.7)
    elif style=='crop':  # short, brushed to one side
        vol=lambda a:np.maximum(low*(.009+.012*np.clip(np.cos(a*.8),0,1)),.008);ze=lambda a:np.interp(np.abs(a),[0,.6,.9,1.35,1.8,2.2,3.15],[ez+.06,ez+.052,ez+.02,ez+.022,ez+.018,ez-.05,ez-.075])
        A((-.9,.5),ze,vol,seed=seed,clump=.0085,jag=.25,twist=-.5,tip=.35,fall=2.7,cs=1.1)
    elif style=='long':  # centre parting: combed from the hairline to the sides, lengths down the back
        vol=lambda a:low*(.010+.006*np.clip(-np.cos(a),0,1));ze=lambda a:np.interp(np.abs(a),[0,.4,.62,.8,.95,2.05,2.45],[ez+.066,ez+.052,ez+.022,ez-.015,1.475,1.465,1.25])
        A((0,.70),ze,vol,coat,seed=seed,clump=.007,jag=.12,fall=1.5,waves=.006,tip=.25,NS=60,Lmax=.62,neckr=nr,pad=.024,cs=1.3);A((0,.70),lambda a:np.interp(np.abs(a),[0,.6,.85,1.0,2.05,2.45],[ez+.08,ez+.05,ez+.01,1.49,1.48,1.31]),lambda a:vol(a)*.5,coat,seed=seed+9,clump=.003,jag=.1,fall=1.5,NA=96,stepg=(3,4),Lmax=.55,neckr=nr*.93,pad=.018)
    elif style=='bob':
        vol=lambda a:max(low,.8)*(.014+.006*np.clip(-np.cos(a),0,1))+.011*np.exp(-((np.abs(a)-1.65)/.42)**2);ze=lambda a:np.interp(np.abs(a),[0,.5,.68,.85,1.2,2.2,3.15],[ez+.022,ez+.018,ez-.0,1.505,1.485,1.47,1.462])
        A((0,.22),ze,vol,None,seed=seed,clump=.0045,jag=.12,fall=1.5,curl=.22,tip=.2,NS=54);A((0,.22),lambda a:ze(a)+.004,lambda a:vol(a)*.45,None,seed=seed+9,clump=.002,jag=.06,fall=1.45,curl=.3,NA=96,stepg=(3,4))
    elif style in('bun','pony'):
        vol=lambda a:.0045+.004*np.clip(-np.cos(a),0,1);ze=lambda a:np.interp(np.abs(a),[0,.5,.8,1.15,1.6,2.2,3.15],[ez+.063,ez+.05,ez+.02,ez+.012,ez-.02,ez-.055,ez-.07])
        A((0,.62),ze,vol,seed=seed,clump=.004,jag=.05,tip=.2,fall=2.7,cs=1.2)
        # loose strands by the temples
        for sg in(-1,1):
            pth=np.array([[sg*.066,-.085,ez+.045],[sg*.079,-.078,ez+.01],[sg*.083,-.07,ez-.035],[sg*.076,-.07,ez-.075]]);r=np.array([.004,.006,.005,.001]);v,f,n=tubefaces(ringtube(pth,r,r*.5,np.array([0,1.,0]),6,False),False);out.add(v,f,'hair','head',n,au(TH,np.full(len(v),.3),(v[:,2]-ez+.08)*6))
        c=K.C+np.array([0,.112,-.012])
        tw=lambda g:1+.07*np.sin(5*np.arctan2(g[...,1],g[...,0])+6*g[...,2]);
        if style=='bun':v,f,n=ball(np.zeros(3),.04,22,12,(1.05,1,.85),tw);Rm=axang(np.array([1.,0,0]),1.2);v=v@Rm.T+c+[0,.012,.0];n=n@Rm.T;out.add(v,f,'hair','head',n,au(TH,np.abs(((np.arange(len(v))%22)/22*4)%2-1),np.linspace(1,0,len(v))))
        else:
            s=np.linspace(0,1,14);pth=np.stack([.012*np.sin(s*4),c[1]+.0+.045*np.sin(s*2.2)-.02*s,c[2]+.02-.235*s**1.15],1);r=np.interp(s,[0,.08,.35,.8,1],[.014,.024,.031,.022,.003]);an=np.arange(16)/16*2*np.pi;rr=r[:,None]*(1+.1*np.cos(an*5)[None]+.05*np.cos(an*3+s[:,None]*5));v,f,n=tubefaces(ringtube(pth,rr,rr*.8,np.array([0,1.,0]),16,False),False);out.add(v,f,'hair',hw(v),n,au(TH,np.abs(((np.arange(len(v))%16)/16*4)%2-1),1-np.repeat(s,16)))
            v,f,n=tubefaces(ringtube(np.stack([.017*np.cos(an),c[1]+.018+0*an,c[2]+.012+.017*np.sin(an)],1),np.full(16,.006),np.full(16,.006),np.array([0,1.,0]),6),True);out.add(v,f,'scarf','head',n)
def headwear(K,out,hat,seed=2):
    ez=K.ez
    if hat=='beanie':
        NA,NS=120,30;an=np.arange(NA)/NA*2*np.pi;zb=ez+.05-.022*(1-np.cos(an))/2*1.0-.012*np.abs(np.sin(an));t=np.linspace(0,1,NS);g=np.zeros((NS,NA,3));
        for i,tt in enumerate(t):
            zc=(zb-K.C[2]);
            thm=np.arccos(np.clip(zc/.105,-1,1))*tt;d=np.stack([np.sin(thm)*np.sin(an),-np.sin(thm)*np.cos(an),np.cos(thm)],1);slouch=.022+.02*np.exp(-(tt/.35)**2);r=K.rad(d)+slouch*(1)+.0022*np.cos(an*30)*ss(.12,.4,tt)+.004*np.sin(tt*20+np.cos(an)*2)*(1-ss(.5,.9,tt));g[i]=K.C+d*r[:,None]
        v,f,n,_=grid(g,1,flip=True);sel=np.arange(len(v));uv=None
        k=2;idx=(np.arange(0,NS,k)[:,None]*NA+np.arange(0,NA,k)[None]).ravel();a,b=len(range(0,NS,k)),NA//k;out.add(v[idx],[[i*b+j,(i+1)*b+j,(i+1)*b+(j+1)%b,i*b+(j+1)%b] for i in range(a-1) for j in range(b)],'hat','head',n[idx]*(1 if ((v-K.C)*n).sum()>0 else -1))
        rim=g[-1];cen=rim.mean(0);o=(rim-cen)/np.linalg.norm(rim-cen,axis=1,keepdims=True);rows=[(-.004,-.004),(.004,-.008),(.0115,-.004),(.0125,.012),(.0125,.034),(.009,.042),(-.002,.044)]
        h=np.stack([rim+o*(dx+.0022*np.cos(an*30)[:,None]*(0<i<6)-max(0,dz)*.12)+[0,0,dz] for i,(dx,dz) in enumerate(rows)]);v,f,n,_=grid(h[:, ::2],1);
        if ((v-cen)*n)[:, :2].sum()<0:n=-n;f=[q[::-1] for q in f]
        out.add(v,f,'hat','head',n)
        if seed%2:return
        rs=np.random.RandomState(3);top=g[0,0]+[0,0,.024];v,f,n=ball(top,.034,16,10,(1,1,.95),lambda q:1+.12*(rs.rand(*q.shape[:2])-.5));out.add(v,f,'fur','head',n)
    elif hat=='beret':
        an=np.arange(56)/56*2*np.pi;prof=[(.0,.052),(.045,.05),(.085,.038),(.112,.016),(.117,-.002),(.106,-.016),(.092,-.02),(.088,-.026),(.086,-.036),(.081,-.036)];nz=noise1(5,56,3);fine=np.array([gaussian_filter1d(np.interp(np.linspace(0,9,28),range(10),[q[k] for q in prof]),.8) for k in(0,1)]).T
        g=np.stack([np.stack([r*np.sin(an)*(1+.03*nz*(r>.09)),-r*np.cos(an)*1.07*(1+.02*nz),z+.004*nz*(r>.05)],1) for r,z in fine]);Rm=axang(np.array([1.,0,0]),.24)@axang(np.array([0,1.,0]),.2);g=g@Rm.T+np.array([.006,K.C[1]+.004,ez+.095])
        v,f,n,_=grid(g,1,flip=True);cen=g.reshape(-1,3).mean(0)
        if ((v-cen)*n).sum()<0:n=-n
        out.add(v,f,'hat','head',n);v,f,n=ball(g[0,0]+[0,0,.006],.006,6,4,(1,1,1.6));out.add(v,f,'hat','head',n)
    elif hat=='muff':
        an=np.linspace(-1.62,1.62,22);d=np.stack([np.sin(an),np.zeros(22),np.cos(an)],1);r=K.rad(d)+.024;pth=K.C+d*r[:,None]+[0,.012,0];v,f,n=tubefaces(ringtube(pth,np.full(22,.011),np.full(22,.0035),np.array([0,1.,0]),8,False),False);out.add(v,f,'trim','head',n);rs=np.random.RandomState(8)
        for sg in(-1,1):v,f,n=ball(np.array([sg*(abs(pth[0,0])+.004),pth[0,1],ez-.012]),.045,18,12,(.52,1,1.02),lambda q:1+.07*(rs.rand(*q.shape[:2])-.5));out.add(v,f,'fur','head',n)
def scarf(c,out,kind,seed=3,slot='scarf'):
    N=48;a=np.arange(N)/N*2*np.pi;rs=[]
    for k,(rx,ry,z,tl,w,h) in enumerate(((.086,.083,1.405,.028,.036,.030),(.079,.078,1.442,.03,.031,.029))):
        nz=noise1(seed+k,N,4);p=np.stack([rx*np.sin(a),.006-ry*np.cos(a)*1.05,z-tl*np.cos(a)*(.9)+.006*nz],1);sec=np.arange(14)/14*2*np.pi
        sh=1+.13*np.cos(4*sec[None]+a[:,None]*2*(1 if k else -1)+seed)+.07*np.cos(7*sec[None]-a[:,None]*3);X=(w*(1+.12*nz))[:,None]*sh;Y=(h*(1-.08*nz))[:,None]*sh;v,f,n=tubefaces(ringtube(p,X*.72,Y,np.array([0,0,1.]),14),True)
        out.add(v,f,slot,np.tile(.8*onehot('spine')+.2*onehot('head'),(len(v),1)),n)
    if kind=='tail':
        for off,z0,wd in((.30,1.10,.21),(-.05,1.17,.2)):
            z=np.linspace(1.415,z0,26);u=np.linspace(-1,1,15);wob=.05*np.sin(z*14+off*9);A=off+wob[:,None]+u[None]*wd*np.interp(z,[z0,1.36,1.42],[1,.85,.6])[:,None];Z=np.repeat(z[:,None],15,1);O=.018+.006*np.cos(u*5+z[:,None]*9+off)+.004*np.sin(z[:,None]*40+u*3)-.02*np.abs(u)**6+(.012 if off>0 else 0)
            v,f,n,_=grid(c.at(A,Z,O),1,wrap=False)
            if (n[:,1]).sum()>0:n=-n
            out.add(v,f,slot,c.weights(v),n)
            for j in range(10):
                aa=off+wob[-1]+(-.9+j*.2)*wd;q=c.at(np.array([aa-.012,aa+.012,aa+.008,aa-.008]),np.array([z0+.004,z0+.004,z0-.032,z0-.032]),.016);out.add(q,[[0,1,2,3]],slot,c.weights(q),np.tile([[np.sin(aa),-np.cos(aa),0]],(4,1)))
