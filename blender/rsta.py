import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/station.blend')
scn=bpy.context.scene
for n,x in (('loco',6),('tender',1.5),('car',-4)):
  o=bpy.data.objects[n];o.location=(x,249.5,0)
scn.render.engine='CYCLES';scn.cycles.samples=20;scn.render.resolution_x=600;scn.render.resolution_y=400
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.3,.34,.55,1);bg.inputs[1].default_value=.9
bpy.ops.mesh.primitive_plane_add(size=120,location=(0,240,0));p=bpy.context.object;m=bpy.data.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.85,.87,.95,1);p.data.materials.append(m)
l=bpy.data.lights.new('k','SUN');l.energy=2.5;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(50),0,math.radians(-30))
cd=bpy.data.cameras.new('c');cd.lens=28;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
for nm,(p,t) in {'wide':((4,232,4),(0,246,1.8)),'train':((10,243.5,1.8),(2,249.5,1.6))}.items():
  cam.location=p;cam.rotation_euler=(mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/sta_{nm}.png';bpy.ops.render.render(write_still=True)
