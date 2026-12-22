import numpy as np, json, os, glob
D='/home/claude/mh/mhsrc/makehuman/data/'; R='/home/claude/mh/mpfb2/src/mpfb/data/'
V=[];VT=[];F=[];G={};g=None
for l in open(D+'3dobjs/base.obj'):
    s=l.split()
    if not s: continue
    if s[0]=='v': V.append([float(x) for x in s[1:4]])
    elif s[0]=='vt': VT.append([float(x) for x in s[1:3]])
    elif s[0]=='g': g=s[1]
    elif s[0]=='f':
        a=[t.split('/') for t in s[1:]]; F.append(([int(t[0])-1 for t in a],[int(t[1])-1 for t in a])); G.setdefault(g,[]).append(len(F)-1)
V=np.array(V);VT=np.array(VT)
def tgt(n):
    p=D+'targets/'+n+'.target'; o=np.zeros_like(V)
    if not os.path.exists(p): raise Exception(p+' ? '+str([os.path.basename(x) for x in glob.glob(os.path.dirname(p)+'/*')][:80]))
    for l in open(p):
        s=l.split()
        if len(s)==4 and s[0][0]!='#': o[int(s[0])]=[float(x) for x in s[1:]]
    return o
def body(mix):
    v=V.copy()
    for n,w in mix.items(): v+=w*tgt(n)
    return v   # decimetres, y up, z front
def zup(v): return np.stack([v[:,0],-v[:,2],v[:,1]],1)*.1   # metres, z up, front -y
rig=json.load(open(R+'rigs/standard/rig.game_engine.json')); wj=json.load(open(R+'rigs/standard/weights.game_engine.json'))
def cube(v,name):
    ids=sorted({i for f in G[name] for i in F[f][0]}); return v[ids].mean(0)
WN=[b for b in wj['weights'] if b!='Root']
WM=np.zeros((len(V),len(WN)),np.float32)
for k,b in enumerate(WN):
    for i,w in wj['weights'][b]: WM[i,k]=w
def joints(v): return {b:cube(v,rig['bones'][b]['head']['cube_name'] if 'bones' in rig else rig[b]['head']['cube_name']) for b in WN}
FEM={'macrodetails/asian-female-young':.7,'macrodetails/caucasian-female-young':.3,'macrodetails/universal-female-young-averagemuscle-averageweight':1}
MAL={'macrodetails/asian-male-young':.7,'macrodetails/caucasian-male-young':.3,'macrodetails/universal-male-young-averagemuscle-averageweight':1}
