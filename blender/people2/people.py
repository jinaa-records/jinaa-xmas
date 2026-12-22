import sys
from tex import *
import rend
r0=lambda a:a%(2*np.pi)
def lapel_coat(c,out,db,trim='coat',zb=1.15,seed=0):
    """notched collar and lapels, front edge, buttons, flap pockets"""
    ov=.33 if db else .13   # overlap angle of the front
    zt=1.40
    c.patch(out,lambda z:np.interp(z,[c.z[0],zb],[-ov*.6,-ov]),lambda z:np.interp(z,[c.z[0],zb],[.55,.5]),c.z[0]+.002,zb,.0075,'coat',4,16)
    for s in(1,-1):
        inner=lambda z,s=s:s*np.interp(z,[zb,1.33,zt],[-ov*.55 if s>0 else .02,.33,.62]);outer=lambda z,s=s:s*np.interp(z,[zb,1.30,1.32,1.35,zt],[ov*.6+.02,.80,.85,.82,.88])
        l,r=(inner,outer) if s>0 else (outer,inner);c.patch(out,l,r,zb+.003,1.35,.013 if s>0 else .011,'coat',4,9,bulge=.004)
        ci=lambda z,s=s:s*np.interp(z,[1.352,1.44],[.40,.62]);co=lambda z,s=s:s*np.interp(z,[1.352,1.38,1.44],[.86,1.0,1.75]);l,r=(ci,co) if s>0 else (co,ci);c.patch(out,l,r,1.354,1.44,.014,'coat',5,6,bulge=.003)
    # opening between the lapels shows a dark jumper
    c.patch(out,lambda z:-np.interp(z,[zb,1.33,zt],[.0,.33,.6]),lambda z:np.interp(z,[zb,1.33,zt],[.01,.33,.6]),zb,1.425,.002,'knit',5,6)
    an=np.linspace(0,2*np.pi,48,endpoint=False);w=(np.abs(np.angle(np.exp(1j*an)))>.95);
    p=np.stack([.079*np.sin(an),.012-.079*np.cos(an),1.425+.018*(-np.cos(an)*-1<0)],1)
    for z in ([1.13,1.02,.91] if db else [1.13,1.0,.87]):
        for a in((ov*.62,-ov*.5) if db else (.0,)):button(c,out,a,z,.011)
    for s in(1,-1):c.patch(out,lambda z,s=s:s*1.0-.36+(z-.86)*0,lambda z,s=s:s*1.0+.36,.845,.90,.012,'coat',4,3)
def button(c,out,a,z,r,slot='trim'):
    p=c.at(np.array([a]),np.array([z]),.012)[0];d=np.array([np.sin(a),-np.cos(a),0]);v,f,n=ball(np.zeros(3),r,10,4,(1,1,.4));Rm=rotab(np.array([0,0,1.]),d);v=v@Rm.T+p;out.add(v,f,slot,c.weights(v),n@Rm.T)
def zipper(c,out,z0,z1,w=.05):c.patch(out,lambda z:-w,lambda z:w,z0,z1,.007,'coat',2,14);c.patch(out,lambda z:w*.2,lambda z:w*.62,z0,z1-.01,.0105,'metal',1,10)
def belt(c,out,z,h=.042,slot='coat'):
    a=np.arange(56)/56*2*np.pi;rows=[(-h/2,-.002),(-h/2+.002,.0085),(-h/4,.0115),(h/4,.0115),(h/2-.002,.0085),(h/2,-.002)];g=np.stack([c.at(a,np.full(56,z+dz),o) for dz,o in rows]);v,f,n,_=grid(g,1);out.add(v,f,slot,c.weights(v),n);p=c.at(np.array([.12]),np.array([z]),.014)[0];v,f,n=rbox(p,(.05,.016,h*1.25),b=.3);out.add(v,f,slot,c.weights(v),n)
    c.patch(out,lambda y:.2+(z-y)*.35,lambda y:.42+(z-y)*.35,z-.2,z-.01,.016,slot,3,6)
def collar(c,out,z0,z1,r0_,r1_,slot,th=.012,seed=1,puff=False,opening=0.):
    an=np.arange(72)/72*2*np.pi;t=np.linspace(0,1,14);nz=noise1(seed,72,5);cy=.008;rr=lambda tt:np.interp(tt,[0,1],[r0_,r1_]);k=lambda tt:1+.05*nz+(.05*np.abs(np.sin(tt*np.pi*2))if puff else .012*np.sin(tt*9+3*np.cos(an)))
    Z=lambda tt:z0+(z1-z0)*tt-.022*np.cos(an)*(.35+.65*tt);o=[np.stack([rr(tt)*k(tt)*np.sin(an),cy-rr(tt)*k(tt)*1.04*np.cos(an),Z(tt)],1) for tt in t];top=[np.stack([(rr(1)*k(1)-d)*np.sin(an),cy-(rr(1)*k(1)-d)*1.04*np.cos(an),Z(1)+e],1) for d,e in((th*.3,.005),(th*.8,.004),(th,-.006),(th*1.1,-.05))];g=np.array(o+top);v,f,n,_=grid(g,2);out.add(v,f,slot,np.tile(.85*onehot('spine')+.15*onehot('head'),(len(v),1)),n)
def hood(c,out,seed=2):
    """a hood lying on the back with a fur rim"""
    an=np.linspace(-2.25,2.25,30);t=np.linspace(0,1,10);g=[]
    for tt in t:
        r=.098+.055*np.sin(tt*np.pi*.8);z=1.365+.105*tt-.05*(1-np.abs(an)/2.25)*np.sin(tt*np.pi);g.append(np.stack([r*np.sin(an)*(1.05),.03+r*np.cos(an)*1.05,z+.006*np.sin(an*4+tt*5)-.01*np.abs(an)**2*tt*.3],1))
    g=np.array(g);v,f,n,_=grid(g,1,wrap=False);cen=np.array([0,.03,1.40]);
    if ((v-cen)*n).sum()<0:n=-n
    w=np.tile(.9*onehot('spine')+.1*onehot('head'),(len(v),1));out.add(v,f,'coat',w,n);rs=np.random.RandomState(1);rr=.02*(1+.25*(rs.rand(30,10)-.5));rr[0]*=.5;rr[-1]*=.5;v,f,n=tubefaces(ringtube(g[-1],rr,rr,np.array([0,0,1.]),10,False),False);out.add(v,f,'fur',np.tile(.85*onehot('spine')+.15*onehot('head'),(len(v),1)),n)
def bag(c,out,kind,S):
    if kind=='tote':
        w=S['R']['wr'];o=w+np.array([-.02,-.03,-.10]);v,f,n=rbox(o+[0,0,-.22],(.085,.27,.27),b=.12);out.add(v,f,'bag','forearm.R',n);v,f,n=rbox(o+[-.044,0,-.22],(.004,.09,.09),b=.1);out.add(v,f,'scarf','forearm.R',n)
        for dx in(-.03,.03):
            t=np.linspace(0,np.pi,12);p=np.stack([o[0]+dx*np.sin(t)*0+dx*(1-np.sin(t)),o[1]+.07*np.cos(t),o[2]-.09+.09*np.sin(t)],1);v,f,n=tubefaces(ringtube(p,np.full(12,.004),np.full(12,.004),np.array([1.,0,0]),6,False),False);out.add(v,f,'dark','forearm.R',n)
    elif kind=='cup':
        w=S['L']['wr'];hd=w+np.array([-.005,-.048,-.075]);A=axang(np.array([1.,0,0]),.78);  # upright once the forearm is lifted
        an=np.arange(18)/18*2*np.pi
        for slot,prof in(('white',[(.0,-.055),(.027,-.055),(.029,-.03),(.036,.045)]),('bag',[(.0305,-.028),(.0325,-.026),(.0355,.022),(.034,.023)]),('sole',[(.0385,.045),(.0395,.05),(.0385,.057),(.034,.06),(.033,.064),(.0,.064)])):
            g=np.stack([np.stack([r*np.sin(an),-r*np.cos(an),np.full(18,z)],1) for r,z in prof]);v,f,n=g.reshape(-1,3),*[None]*2;v2,f,n,_=grid(np.repeat(g,1,0),1);out.add(v2@A.T+hd,f,slot,'forearm.L',n@A.T)
    elif kind=='shoulder':
        a=-1.45;p=c.at(np.array([a]),np.array([.93]),.05)[0]+[-.02,0,0];v,f,n=rbox(p,(.085,.25,.19),b=.22);out.add(v,f,'bag',c.weights(v),n);v,f,n=rbox(p+[-.018,0,.035],(.075,.256,.12),b=.22);out.add(v,f,'bag',c.weights(v),n);v,f,n=rbox(p+[-.057,0,-.018],(.008,.03,.022),b=.3);out.add(v,f,'metal',c.weights(v),n)
        aa=np.concatenate([np.linspace(-1.2,1.0,16),np.linspace(1.35,4.7,20)]);zz=np.concatenate([np.linspace(1.0,1.385,16),np.interp(np.linspace(0,1,20),[0,.12,1],[1.40,1.39,1.0])]);strap(c,out,aa,zz,.011)
    elif kind=='backpack':
        v,f,n=rbox(np.array([0,.205,1.13]),(.29,.15,.42),axang(np.array([1.,0,0]),-.06),b=.32);out.add(v,f,'bag',c.weights(v),n);v,f,n=rbox(np.array([0,.283,1.045]),(.21,.05,.17),b=.3);out.add(v,f,'bag',c.weights(v),n);v,f,n=rbox(np.array([0,.21,1.325]),(.27,.16,.07),b=.4);out.add(v,f,'trim',c.weights(v),n);v,f,n=rbox(np.array([0,.306,1.1]),(.17,.012,.012),b=.4);out.add(v,f,'metal',c.weights(v),n)
        for s in(1,-1):strap(c,out,np.concatenate([np.linspace(np.pi-.42,np.pi-.6,5)[:0],[2.35,1.75,1.1,.78,.72,.78,.95,1.3]])*s,np.array([1.36,1.405,1.375,1.31,1.22,1.12,1.03,.99]),.02,16)
def strap(c,out,a,z,hw_,n=None,lift=.02):
    n=n or len(a);t=np.linspace(0,1,len(a));tt=np.linspace(0,1,n);a=np.interp(tt,t,a);z=np.interp(tt,t,z);p=c.at(a,z,lift);p=gaussian_filter1d(p,.8,axis=0,mode='nearest');d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);o=np.stack([np.sin(a),-np.cos(a),np.where(z>1.36,1.2,0)],1);o/=np.linalg.norm(o,axis=1,keepdims=True);s=np.cross(d,o);s/=np.linalg.norm(s,axis=1,keepdims=True);g=np.stack([p-s*hw_-o*.012,p-s*hw_+o*.003,p+s*hw_+o*.003,p+s*hw_-o*.012],1);v,f,n_,_=grid(g,1,wrap=False)
    if (n_*np.repeat(o,4,0)).sum()<0:n_=-n_
    out.add(v,f,'trim',c.weights(v),n_)

AF,CF,AM,CM='macrodetails/asian-female-young','macrodetails/caucasian-female-young','macrodetails/asian-male-young','macrodetails/caucasian-male-young'
UF,UFm='macrodetails/universal-female-young-averagemuscle-averageweight','macrodetails/universal-female-young-averagemuscle-minweight';UM,UMm,UMx='macrodetails/universal-male-young-averagemuscle-averageweight','macrodetails/universal-male-young-averagemuscle-minweight','macrodetails/universal-male-young-averagemuscle-maxweight'
VAR={
 'w_long':dict(fem=1,mix={AF:.85,CF:.15,UF:.6,UFm:.4,'head/head-oval':.5},hair='long',hat=None,coat='wool',db=0,belt=1,len=.44,scarf='tail',legs='tights',shoe='boot',bag='shoulder',seed=1),
 'm_puffer':dict(fem=0,mix={AM:.8,CM:.2,UM:.6,UMm:.4},hair='two',hat='beanie',coat='puffer',legs='jeans',shoe='sneaker',bag='backpack',seed=2),
 'w_puffer':dict(fem=1,mix={AF:.6,CF:.4,UF:1,'head/head-round':.5},hair='bob',hat='muff',coat='longpuffer',len=.56,legs='tights',shoe='boot',bag='tote',mitt=1,seed=3),
 'm_over':dict(fem=0,mix={AM:.6,CM:.4,UM:1,'head/head-square':.35},hair='two',hat=None,coat='wool',db=1,len=.52,scarf='loop',legs='slacks',shoe='leather',bag='tote',seed=4),
 'w_parka':dict(fem=1,mix={AF:.35,CF:.65,UF:.5,UFm:.5,'head/head-diamond':.4},hair='pony',hat=None,coat='parka',len=.62,legs='jeans',shoe='boot',bag='cup',seed=5),
 'm_short':dict(fem=0,mix={AM:.3,CM:.7,UM:.8,UMx:.2,'head/head-rectangular':.4},hair='crop',hat=None,coat='knit',scarf='tail',legs='slacks',shoe='sneaker',bag='cup',seed=6),
 'w_beret':dict(fem=1,mix={AF:.5,CF:.5,UF:.8,UFm:.2,'head/head-oval':.7},hair='bob',hat='beret',coat='wool',db=1,len=.6,scarf='loop',legs='tights',shoe='boot',bag=None,mitt=1,seed=7),
 'm_field':dict(fem=0,mix={AM:.9,CM:.1,UM:1},hair='crop',hat='beanie',coat='parka',len=.68,legs='jeans',shoe='boot',bag=None,seed=8)}
def person(name):
    k=VAR[name];fem=k['fem'];sd=k['seed'];B=Body(k['mix']);o=P();ct=k['coat'];head(B,o,fem);K=Skull(B)
    if ct=='wool':
        c=Coat(B,k['len'],1.447,lambda z:np.interp(z,[.8,.98,1.1,1.3,1.40,1.447],[.036,.016 if k.get('belt') else .028,.022,.022,.014,.006]),flare=.17 if fem else .12);folds(c,sd,.985 if k.get('belt') else None,.014 if fem else .009);c.emit(o);lapel_coat(c,o,k['db'],seed=sd);S={s:sleeve(B,s,o,'coat',(.02,.018,.017),'wool',sd+i) for i,s in enumerate('LR')};
        if k.get('belt'):belt(c,o,.99)
    elif ct in('puffer','longpuffer'):
        zb=.86 if ct=='puffer' else k['len'];c=Coat(B,zb,1.447,lambda z:np.interp(z,[.8,1.0,1.3,1.41,1.447],[.05,.046,.042,.024,.01]),flare=.07);puffer(c,zb+.03,1.41,.082,.02,sd);c.emit(o);zipper(c,o,zb+.005,1.42);S={s:sleeve(B,s,o,'coat',(.034,.03,.022),'puffer',sd+i) for i,s in enumerate('LR')};collar(c,o,1.395,1.485,.112,.108,'coat',.024,sd,True)
        for s in(1,-1):c.patch(o,lambda z,s=s:s*.62-.02+(z-.95)*.9*s*-1,lambda z,s=s:s*.62+.05+(z-.95)*.9*s*-1,.90,1.03,.008,'trim',2,5)
    elif ct=='parka':
        c=Coat(B,k['len'],1.447,lambda z:np.interp(z,[.8,.98,1.3,1.41,1.447],[.036,.03,.03,.018,.008]),flare=.08);folds(c,sd,1.0,.006);c.emit(o);zipper(c,o,k['len']+.004,1.42,.085);S={s:sleeve(B,s,o,'coat',(.026,.024,.022),'wool',sd+i) for i,s in enumerate('LR')};hood(c,o);collar(c,o,1.395,1.455,.098,.1,'coat',.014,sd)
        for s in(1,-1):
            c.patch(o,lambda z,s=s:s*.78-.36,lambda z,s=s:s*.78+.36,.80,.945,.016,'coat',4,4,bulge=.006);c.patch(o,lambda z,s=s:s*.78-.38,lambda z,s=s:s*.78+.38,.925,.965,.023,'coat',4,2);button(c,o,s*.78,.94,.007,'metal')
    else:
        c=Coat(B,.87,1.447,lambda z:np.interp(z,[.87,.9,.96,1.3,1.41,1.447],[.018,.018,.03,.022,.014,.006]));folds(c,sd,.95,.0);c.r+=(.0022*np.sin(c.a*56))[None]*((c.z<.925)[:,None]);c.emit(o,'coat');S={s:sleeve(B,s,o,'coat',(.02,.02,.012),'wool',sd+i) for i,s in enumerate('LR')};collar(c,o,1.395,1.435,.088,.08,'coat',.012,sd)
    if k.get('scarf'):scarf(c,o,k['scarf'],sd)
    hair(K,o,k['hair'],c,k['hat'],sd+10,.135 if k.get('scarf') else .095)
    if k['hat']:headwear(K,o,k['hat'],sd+1 if name=='m_puffer' and 0 else (3 if name=='m_field' else 2))
    for s in 'LR':
        if k.get('mitt'):mitten(B,o,s)
        else:hand(B,o,s)
    trousers(B,o,k['legs'],fem,sd,(.27 if fem else .195) if k['shoe']=='boot' and k['legs']=='jeans' else 0)
    for s in 'LR':shoe(o,k['shoe'],s,fem)
    if k['bag']:bag(c,o,k['bag'],S)
    reduce_(o,k.get('q',1.))
    v=np.concatenate(o.v);uv=np.concatenate(o.uv);sl=np.concatenate(o.sl);w=np.concatenate(o.w);n=np.concatenate(o.n);w[w<.02]=0
    top=np.sort(w,1)[:,-4][:,None];w=np.where(w>=top,w,0);w/=w.sum(1,keepdims=True)
    return v,o.f,uv,sl,w,n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
KEEP=dict(coat=.36,trim=1,pants=.4,shoe=.55,scarf=.42,hat=.45,fur=.6,hair=.5,bag=1,knit=.6,sole=.6,white=.7,metal=1,dark=.7,skin=1)
def reduce_(o,q):
    f=o.f;o.f=[];off=0;c=0;k=0;starts=np.r_[0,np.cumsum([len(v) for v in o.v])];byp=[[] for _ in o.v];own=np.searchsorted(starts,[x[0] for x in f],'right')-1
    for x,i in zip(f,own):byp[i].append([j-starts[i] for j in x])
    for i in range(len(o.v)):
        v,ff,n=o.v[i],byp[i],o.n[i];r=KEEP.get(SLOTS[int(o.sl[i][0])],1)*q;hr=SLOTS[int(o.sl[i][0])]
        if r<1 and len(v)>90:
            v2,f2=decimate(v,ff,r,np.zeros(len(v)));tr=cKDTree(v);a=interp(tr,v2,n,o.w[i],o.uv[i]);nn=a[0]/(np.linalg.norm(a[0],axis=1,keepdims=True)+1e-9);o.v[i],o.n[i],o.w[i],o.uv[i]=v2,nn,a[1],a[2];o.sl[i]=np.full(len(v2),o.sl[i][0]);ff=f2
        o.f+=[[j+c for j in x] for x in ff];c+=len(o.v[i])
def ao(v,f,n,rays=40,dist=.22):
    t=BVHTree.FromPolygons(v.tolist(),f);rs=np.random.RandomState(0);d=rs.randn(rays,3);d/=np.linalg.norm(d,axis=1,keepdims=True);o=np.zeros(len(v))
    for i in range(len(v)):
        dd=d*np.sign((d@n[i]))[:,None]*1.;dd=dd+n[i]*.6;dd/=np.linalg.norm(dd,axis=1,keepdims=True);p=Vector(v[i]+n[i]*.004);h=0
        for q in dd:
            r=t.ray_cast(p,Vector(q),dist)
            if r[0] is not None:h+=1-(r[3]/dist)**.5*.8
        o[i]=1-h/rays
    return np.clip(o*1.12,.12,1)
PALD=dict(skin=0xecc3a8,hair=0x2a1d18,coat=0xc7a27a,trim=0x4a3428,pants=0x3b3f55,shoe=0x4a3024,scarf=0x9c3a40,hat=0xb03a42,dark=0x1c1614,bag=0x8a5a3a,lip=0xc76b78,white=0xf7f4ef,sole=0x2a2522,fur=0xefe4d2,knit=0xd9d2c6,metal=0xb9a67a)
COL={'w_long':0xc49a6c,'m_puffer':0x39506e,'w_puffer':0xe9dfd0,'m_over':0x4a4f5c,'w_parka':0x6f7a5a,'m_short':0x8a4a44,'w_beret':0xa84a52,'m_field':0x55604a}
