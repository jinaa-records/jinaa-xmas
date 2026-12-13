import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/tree.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=20;scn.render.resolution_x=480;scn.render.resolution_y=640
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.35,.4,.7,1);bg.inputs[1].default_value=.9
l=bpy.data.lights.new('k','SUN');l.energy=2.5;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(50),0,math.radians(30))
cd=bpy.data.cameras.new('c');cd.lens=35;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
for nm,(p,t) in {'full':((0,-20,6),(0,0,6.5)),'close':((2.5,-6.5,4),(0,0,4.5))}.items():
  cam.location=p;cam.rotation_euler=(mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/t_{nm}.png';bpy.ops.render.render(write_still=True)
