import bpy,math,sys
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/jina3.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=24;scn.cycles.device='CPU';scn.render.resolution_x=360;scn.render.resolution_y=520
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.5,.7,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.2
l=bpy.data.lights.new('k','AREA');l.energy=120;l.size=2;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.location=(1.2,-2,2.2);lo.rotation_euler=(math.radians(55),0,math.radians(30))
cd=bpy.data.cameras.new('c');cd.lens=60;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
rig=bpy.data.objects['Jina']
def shot(name,ang,act=None,frame=0,z=.85,dist=3.2,lookz=.85):
  rig.animation_data.action=bpy.data.actions[act] if act else None
  for t in rig.animation_data.nla_tracks:t.mute=True
  scn.frame_set(frame)
  a=math.radians(ang);cam.location=(math.sin(a)*dist,-math.cos(a)*dist,z)
  d=(0-cam.location.x,0-cam.location.y,lookz-cam.location.z)
  import mathutils;cam.rotation_euler=mathutils.Vector(d).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/r3_{name}.png';bpy.ops.render.render(write_still=True)
shot('front',0,'Idle')
shot('three',35,'Walk',3)
shot('face',15,'Idle',0,z=1.5,dist=.9,lookz=1.48)
shot('wave',0,'PoseWave')
shot('open',-20,'PoseOpen')
shot('back',160,'Walk',15)
