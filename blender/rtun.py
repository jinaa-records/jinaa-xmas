import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/tunnel.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=24;scn.render.resolution_x=560;scn.render.resolution_y=420
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.35,.36,.6,1);bg.inputs[1].default_value=.8
bpy.ops.mesh.primitive_plane_add(size=60,location=(0,195,0));p=bpy.context.object;m=bpy.data.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.85,.87,.95,1);p.data.materials.append(m)
l=bpy.data.lights.new('k','SUN');l.energy=2.5;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(50),0,math.radians(30))
cd=bpy.data.cameras.new('c');cd.lens=24;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
for nm,(p,t) in {'enter':((1.5,178,1.7),(0,190,1.6)),'inside':((.8,192,1.5),(0,200,2.2))}.items():
  cam.location=p;cam.rotation_euler=(mathutils.Vector(t)-mathutils.Vector(p)).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/t2_{nm}.png';bpy.ops.render.render(write_still=True)
