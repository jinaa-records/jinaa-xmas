"""Blender 5: build the eight passers-by, skin them to the game rig, add the clips and export people.glb"""
import sys
from people import *
OUT=sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True);scn=bpy.context.scene;scn.render.fps=24
ad=bpy.data.armatures.new('PersonRig');rig=bpy.data.objects.new('People',ad);scn.collection.objects.link(rig)
def sel(o):bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
sel(rig);bpy.ops.object.mode_set(mode='EDIT');eb=ad.edit_bones
def bone(n,h,t,par=None):
    b=eb.new(n);b.head=tuple(h);b.tail=tuple(t);b.roll=0
    if par:b.parent=eb[par]
bone('root',(0,0,0),(0,0,.1));bone('hips',(0,0,.885),(0,0,1.0),'root');bone('spine',(0,0,1.0),(0,0,1.36),'hips');bone('head',(0,-.005,1.455),(0,-.005,1.69),'spine')
for s,d in((1,'L'),(-1,'R')):
    m=lambda n:SK[n]*[s,1,1]
    bone('thigh.'+d,m('thigh'),m('knee'),'hips');bone('shin.'+d,m('knee'),m('ank'),'thigh.'+d);bone('foot.'+d,m('ank'),m('ball'),'shin.'+d);bone('upperarm.'+d,m('sh'),m('el'),'spine');bone('forearm.'+d,m('el'),m('wr'),'upperarm.'+d)
bpy.ops.object.mode_set(mode='OBJECT')
mat=bpy.data.materials.new('person')
def emit(name,v,f,uv,sl,w,n,A):
    me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],[list(map(int,q)) for q in f]);li=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',li);u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',uv[li].ravel())
    c=np.c_[(sl+.5)/16,A,np.zeros(len(v)),np.ones(len(v))];at=me.color_attributes.new('Col','FLOAT_COLOR','POINT');at.data.foreach_set('color',c.astype(np.float32).ravel());me.color_attributes.active_color=at;me.color_attributes.render_color_index=0
    me.shade_smooth();me.normals_split_custom_set_from_vertices(n.tolist());me.materials.append(mat);o=bpy.data.objects.new(name,me);scn.collection.objects.link(o)
    for b in BN:
        g=o.vertex_groups.new(name=b);k=w[:,BI[b]]
        for i in np.nonzero(k>1e-3)[0]:g.add([int(i)],float(k[i]),'REPLACE')
    o.parent=rig;o.modifiers.new('arm','ARMATURE').object=rig;print(name,len(v),sum(len(q)-2 for q in f),flush=True)
for name in VAR:
    v,f,uv,sl,w,n=person(name);A=ao(v,f,n);emit(name,v,f,uv,sl,w,n,A)
    # far version: reduced per material so colours stay crisp
    V2,F2,U2,S2,W2,N2,A2=[],[],[],[],[],[],[];c=0
    for s in np.unique(sl):
        ids=np.nonzero(sl==s)[0];mp=np.full(len(v),-1);mp[ids]=np.arange(len(ids));ff=[[int(mp[i]) for i in q] for q in f if sl[q[0]]==s];nm=SLOTS[int(s)]
        if nm in('metal','dark') or (nm=='trim' and len(ids)<200 and 0):continue
        rt={'skin':.24,'hair':.2,'coat':.2,'shoe':.22,'scarf':.2,'hat':.22,'fur':.2,'pants':.22}.get(nm,.3)
        v2,f2=decimate(v[ids],ff,rt,np.zeros(len(ids)));a=interp(cKDTree(v[ids]),v2,n[ids],w[ids],uv[ids],A[ids]);V2.append(v2);F2+=[[i+c for i in q] for q in f2];c+=len(v2);N2.append(a[0]/(np.linalg.norm(a[0],axis=1,keepdims=True)+1e-9));W2.append(a[1]);U2.append(a[2]);A2.append(a[3]);S2.append(np.full(len(v2),s))
    emit(name+'_lo',np.concatenate(V2),F2,np.concatenate(U2),np.concatenate(S2),np.concatenate(W2),np.concatenate(N2),np.concatenate(A2))
# ---------- clips ----------
rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
def act(name, keys, loc=None, n=24):
    a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for bn, seq in keys.items():
        for f, r in seq:
            rig.pose.bones[bn].rotation_euler = r; rig.pose.bones[bn].keyframe_insert('rotation_euler', frame=f)
    for f, l in (loc or []):
        rig.pose.bones['root'].location = l; rig.pose.bones['root'].keyframe_insert('location', frame=f)
def X(a): return (a, 0, 0)
# natural walk: heel strike -> passing -> push-off, knee bends on swing, foot rolls, hips sway, shoulders counter-rotate
act('Walk', {
 'thigh.L': [(0, X(-.4)), (6, X(-.05)), (12, X(.34)), (18, X(-.18)), (24, X(-.4))],
 'thigh.R': [(0, X(.34)), (6, X(-.18)), (12, X(-.4)), (18, X(-.05)), (24, X(.34))],
 'shin.L':  [(0, X(.05)), (3, X(.18)), (6, X(.08)), (12, X(.2)), (16, X(.95)), (20, X(.55)), (24, X(.05))],
 'shin.R':  [(0, X(.2)), (4, X(.95)), (8, X(.55)), (12, X(.05)), (15, X(.18)), (18, X(.08)), (24, X(.2))],
 'foot.L':  [(0, X(.25)), (3, X(0)), (10, X(-.1)), (13, X(-.45)), (18, X(.1)), (24, X(.25))],
 'foot.R':  [(0, X(-.1)), (1, X(-.45)), (6, X(.1)), (12, X(.25)), (15, X(0)), (22, X(-.1)), (24, X(-.1))],
 'upperarm.L': [(0, (.28, 0, -.05)), (12, (-.26, 0, -.05)), (24, (.28, 0, -.05))],
 'upperarm.R': [(0, (-.26, 0, .05)), (12, (.28, 0, .05)), (24, (-.26, 0, .05))],
 'forearm.L': [(0, X(-.1)), (12, X(-.42)), (24, X(-.1))], 'forearm.R': [(0, X(-.42)), (12, X(-.1)), (24, X(-.42))],
 'hips':  [(0, (0, .035, -.07)), (12, (0, -.035, .07)), (24, (0, .035, -.07))],
 'spine': [(0, (.04, -.03, .1)), (12, (.04, .03, -.1)), (24, (.04, -.03, .1))],
 'head':  [(0, (-.03, 0, -.05)), (12, (-.03, 0, .05)), (24, (-.03, 0, -.05))]},
 loc=[(0, (0, 0, -.012)), (6, (0, 0, .018)), (12, (0, 0, -.012)), (18, (0, 0, .018)), (24, (0, 0, -.012))])
# holding a bag/cup: the hand-carry arm swings less (separate clip so carriers look right)
act('WalkCarry', {
 'thigh.L': [(0, X(-.36)), (6, X(-.05)), (12, X(.3)), (18, X(-.16)), (24, X(-.36))],
 'thigh.R': [(0, X(.3)), (6, X(-.16)), (12, X(-.36)), (18, X(-.05)), (24, X(.3))],
 'shin.L':  [(0, X(.05)), (3, X(.16)), (6, X(.08)), (12, X(.18)), (16, X(.85)), (20, X(.5)), (24, X(.05))],
 'shin.R':  [(0, X(.18)), (4, X(.85)), (8, X(.5)), (12, X(.05)), (15, X(.16)), (18, X(.08)), (24, X(.18))],
 'foot.L':  [(0, X(.22)), (3, X(0)), (10, X(-.1)), (13, X(-.4)), (18, X(.1)), (24, X(.22))],
 'foot.R':  [(0, X(-.1)), (1, X(-.4)), (6, X(.1)), (12, X(.22)), (15, X(0)), (22, X(-.1)), (24, X(-.1))],
 'upperarm.L': [(0, (.1, 0, -.04)), (12, (-.05, 0, -.04)), (24, (.1, 0, -.04))],
 'upperarm.R': [(0, (-.08, 0, .1)), (12, (.08, 0, .1)), (24, (-.08, 0, .1))],
 'forearm.L': [(0, X(-.75)), (24, X(-.75))], 'forearm.R': [(0, X(-.05)), (24, X(-.05))],
 'hips':  [(0, (0, .03, -.06)), (12, (0, -.03, .06)), (24, (0, .03, -.06))],
 'spine': [(0, (.03, -.025, .08)), (12, (.03, .025, -.08)), (24, (.03, -.025, .08))],
 'head':  [(0, (-.03, 0, -.04)), (12, (-.03, 0, .04)), (24, (-.03, 0, -.04))]},
 loc=[(0, (0, 0, -.01)), (6, (0, 0, .015)), (12, (0, 0, -.01)), (18, (0, 0, .015)), (24, (0, 0, -.01))])
# browsing a stall: weight on one leg, leaning in, looking around, one hand reaching / pointing
act('Browse', {
 'hips': [(0, (0, 0, .12)), (96, (0, 0, .12))], 'thigh.L': [(0, (-.05, 0, .06)), (96, (-.05, 0, .06))], 'shin.L': [(0, X(.12)), (96, X(.12))], 'foot.L': [(0, X(-.06)), (96, X(-.06))],
 'spine': [(0, (.1, 0, -.06)), (30, (.14, .03, .04)), (60, (.12, -.02, -.1)), (96, (.1, 0, -.06))],
 'head': [(0, (.12, 0, .1)), (24, (.2, .04, -.15)), (48, (.1, -.03, .3)), (72, (.22, 0, .05)), (96, (.12, 0, .1))],
 'upperarm.R': [(0, (-.5, 0, .12)), (20, (-.75, 0, .1)), (40, (-.75, 0, .1)), (60, (-.4, 0, .12)), (96, (-.5, 0, .12))],
 'forearm.R': [(0, X(-.7)), (20, X(-.45)), (40, X(-.5)), (60, X(-.8)), (96, X(-.7))],
 'upperarm.L': [(0, (0, 0, -.06)), (96, (0, 0, -.06))], 'forearm.L': [(0, X(-.15)), (96, X(-.15))]}, n=96)
act('Idle', {'spine': [(0, X(0)), (36, X(-.02)), (72, X(0))], 'head': [(0, (0, 0, 0)), (24, (.03, .04, .12)), (54, (-.01, -.02, -.1)), (72, (0, 0, 0))],
 'hips': [(0, (0, 0, -.06)), (72, (0, 0, -.06))], 'thigh.R': [(0, (-.04, 0, -.05)), (72, (-.04, 0, -.05))], 'shin.R': [(0, X(.1)), (72, X(.1))],
 'upperarm.L': [(0, (0, 0, -.07)), (36, (0, 0, -.1)), (72, (0, 0, -.07))], 'upperarm.R': [(0, (0, 0, .07)), (36, (0, 0, .1)), (72, (0, 0, .07))],
 'forearm.L': [(0, X(-.15)), (72, X(-.15))], 'forearm.R': [(0, X(-.15)), (72, X(-.15))]}, n=72)
rig.animation_data.action=None
for pb in rig.pose.bones:pb.rotation_euler=(0,0,0);pb.location=(0,0,0)
for a in bpy.data.actions:
    tr=rig.animation_data.nla_tracks.new();tr.name=a.name;tr.strips.new(a.name,0,a);tr.mute=True
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb','.blend'))
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_yup=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_skins=True,export_apply=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_image_format='NONE')
print('DONE')
