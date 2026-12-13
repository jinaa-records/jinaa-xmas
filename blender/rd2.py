import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/display2.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=16;scn.render.resolution_x=480;scn.render.resolution_y=270
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.3,.45,1)
for o in bpy.data.objects:
  if o.type=='MESH' and 'glass' in o.name: o.hide_render=True
bpy.ops.mesh.primitive_plane_add(size=1,location=(2.8,-.005,1.8));p=bpy.context.object;p.scale=(5.6,1,2.45);p.rotation_euler=(math.pi/2,0,0)
m=bpy.data.materials.new('bk');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(1,.8,.6,1);b.inputs['Emission Color'].default_value=(1,.75,.5,1);b.inputs['Emission Strength'].default_value=.5;p.data.materials.append(m)
l=bpy.data.lights.new('k','AREA');l.energy=300;l.size=4;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.location=(2.8,-3,4);lo.rotation_euler=(math.radians(50),0,0)
cd=bpy.data.cameras.new('c');cd.lens=26;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
cam.location=(2.8,-3.6,1.7);cam.rotation_euler=(mathutils.Vector((2.8,0,1.45))-cam.location).to_track_quat('-Z','Y').to_euler()
th=['th_toy','th_orn','th_bake','th_globe','th_knit','th_flower']
for t in th:
  for o in bpy.data.objects:
    if o.parent and o.parent.name.startswith('th_'): o.hide_render=(o.parent.name!=t) or ('glass' in o.name)
  scn.render.filepath=f'/tmp/t_{t}.png';bpy.ops.render.render(write_still=True)
