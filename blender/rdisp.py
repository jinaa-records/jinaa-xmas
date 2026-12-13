import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/display.blend')
scn=bpy.context.scene
bpy.data.objects['disp_merry'].location=(0,0,0);bpy.data.objects['disp_candy'].location=(0,0,0)
scn.render.engine='CYCLES';scn.cycles.samples=24;scn.render.resolution_x=640;scn.render.resolution_y=360
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.3,.45,1)
bpy.ops.mesh.primitive_plane_add(size=1,location=(2.8,.01,2));p=bpy.context.object;p.scale=(7,1,5);p.rotation_euler=(math.pi/2,0,0)
m=bpy.data.materials.new('wall');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.9,.6,.7,1);p.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=1,location=(2.8,-.005,1.8));p=bpy.context.object;p.scale=(5.6,1,2.45);p.rotation_euler=(math.pi/2,0,0)
m=bpy.data.materials.new('bk');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(1,.8,.6,1);b.inputs['Emission Color'].default_value=(1,.75,.5,1);b.inputs['Emission Strength'].default_value=.6;p.data.materials.append(m)
l=bpy.data.lights.new('k','AREA');l.energy=300;l.size=4;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.location=(2.8,-3,4);lo.rotation_euler=(math.radians(50),0,0)
cd=bpy.data.cameras.new('c');cd.lens=30;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
for nm in ('candy','merry'):
  for o in bpy.data.objects:
    if o.name.startswith('disp_'):
      vis=o.name.startswith('disp_'+nm);o.hide_render=not vis
      for c in o.children:c.hide_render=not vis
  cam.location=(2.2,-3.6,1.6);cam.rotation_euler=(mathutils.Vector((2.8,-.3,1.4))-cam.location).to_track_quat('-Z','Y').to_euler()
  scn.render.filepath=f'/tmp/d_{nm}.png';bpy.ops.render.render(write_still=True)
