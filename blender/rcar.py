import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/carousel.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=24;scn.render.resolution_x=560;scn.render.resolution_y=420
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.35,.38,.62,1);bg.inputs[1].default_value=.8
l=bpy.data.lights.new('k','SUN');l.energy=2.5;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(50),0,math.radians(40))
cd=bpy.data.cameras.new('c');cd.lens=30;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
for nm,(p,t) in {'wide':((9,-9,3.2),(0,0,2.4)),'close':((4.3,-3.2,1.6),(2,-1.2,1.3))}.items():
  cam.location=p;cam.rotation_euler=(mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/c_{nm}.png';bpy.ops.render.render(write_still=True)
