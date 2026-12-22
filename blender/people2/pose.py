from mhlib import *
# shared skeleton of the game rig (metres, z up, front -y)
SK=dict(hip=np.array([0,0,.89]),thigh=np.array([.092,0,.885]),knee=np.array([.098,-.004,.478]),ank=np.array([.1,.012,.074]),ball=np.array([.104,-.115,.014]),
 sh=np.array([.172,.008,1.347]),el=np.array([.226,.018,1.103]),wr=np.array([.243,-.03,.868]),neck=np.array([0,.004,1.44]),head=np.array([0,-.03,1.548]))
def rotab(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def axang(ax,t):
    ax=ax/np.linalg.norm(ax);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def posed(mix,height=1.69,hand_twist=0.0,curl=.33):
    v=zup(body(mix)); ids=sorted({i for f in G['body'] for i in F[f][0]}); lo=v[ids,2].min(); H=v[ids,2].max()-lo; s=height/H; v=(v-[0,0,lo])*s; v[:,1]-=0
    J=joints(v); T={}
    def seg(b,h0,t0,h1,t1,side=None):
        R0=rotab(t0-h0,t1-h1); d=(t0-h0)/np.linalg.norm(t0-h0); k=np.linalg.norm(t1-h1)/np.linalg.norm(t0-h0)
        A=R0@(np.eye(3)+(k-1)*np.outer(d,d)); T[b]=(A,h1-A@h0)
    I=np.eye(3)
    head_t=SK['head']-J['head']
    # torso: keep shape, shift so that hip and head land on the rig; interpolate offsets
    hipo=np.array([0,-(J['thigh_l'][1]),SK['thigh'][2]-J['thigh_l'][2]]); 
    sho=np.array([0,SK['sh'][1]-J['upperarm_l'][1],SK['sh'][2]-J['upperarm_l'][2]])
    for b in WN:
        if b in('pelvis',):T[b]=(I,hipo)
        if b.startswith('spine_01'):T[b]=(I,hipo*.8+sho*.2)
        if b.startswith('spine_02'):T[b]=(I,hipo*.4+sho*.6)
        if b.startswith('spine_03') or b.startswith('clavicle'):T[b]=(I,sho)
        if b=='neck_01':T[b]=(I,sho*.5+head_t*.5)
        if b=='head':T[b]=(I,head_t)
    for sd,sg in(('l',1),('r',-1)):
        m=lambda n:SK[n]*[sg,1,1]
        th=m('thigh');th[0]=SK['thigh'][0]*sg
        seg('thigh_'+sd,J['thigh_'+sd],J['calf_'+sd],m('thigh'),m('knee')); seg('calf_'+sd,J['calf_'+sd],J['foot_'+sd],m('knee'),m('ank'))
        seg('foot_'+sd,J['foot_'+sd],J['ball_'+sd],m('ank'),m('ball')); T['ball_'+sd]=T['foot_'+sd]
        seg('upperarm_'+sd,J['upperarm_'+sd],J['lowerarm_'+sd],m('sh'),m('el')); seg('lowerarm_'+sd,J['lowerarm_'+sd],J['hand_'+sd],m('el'),m('wr'))
        # hand hangs along the forearm, palm to the thigh
        wr=J['hand_'+sd];d0=J['middle_01_'+sd]-wr;d1=np.array([sg*.03,-.12,-1.])
        A=rotab(d0,d1); w=axang(d1,sg*hand_twist); A=(w@A)*.9; T['hand_'+sd]=(A,m('wr')-A@wr)
        # finger curl around the knuckle line
        kn=A@(J['pinky_01_'+sd]-J['index_01_'+sd]); 
        for fi,f in enumerate(('index','middle','ring','pinky','thumb')):
            P=T['hand_'+sd]
            if f!='thumb':   # bring the fingers together
                d_=lambda g:(lambda q:q/np.linalg.norm(q))(P[0]@(J[g+'_02_'+sd]-J[g+'_01_'+sd]));a_=d_(f);t_=.28*a_+.72*d_('middle');Q=rotab(a_,t_);h_=P[0]@J[f'{f}_01_{sd}']+P[1];A_=Q@P[0];P=(A_,h_-A_@J[f'{f}_01_{sd}'])
            else:
                a_=P[0]@(J['thumb_02_'+sd]-J['thumb_01_'+sd]);a_/=np.linalg.norm(a_);t_=.6*a_+.4*np.array([0,-.15,-1.]);Q=rotab(a_,t_);h_=P[0]@J['thumb_01_'+sd]+P[1];A_=Q@P[0];P=(A_,h_-A_@J['thumb_01_'+sd])
            for n in(1,2,3):
                b=f'{f}_0{n}_{sd}'; h=P[0]@J[b]+P[1]; c=(curl*(.55+.22*fi) if f!='thumb' else .12)*(1 if n>1 else .8)
                Rm=axang(kn*sg,-c*sg) ; A2=Rm@P[0]; P=(A2,h-A2@J[b]); T[b]=P
    out=np.zeros_like(v)
    W=WM/WM.sum(1,keepdims=True)
    for k,b in enumerate(WN):
        A,t=T[b]; out+=W[:,k:k+1]*(v@A.T+t)
    return out,W,J
