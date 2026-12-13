import bpy,math,mathutils,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/xmas/blender/smalltree.glb')
scn=bpy.context.scene
for o in scn.objects:
  if o.name=='treeB':o.location.x+=1.8
scn.render.engine='CYCLES';scn.cycles.samples=24;scn.render.resolution_x=520;scn.render.resolution_y=420
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.25,.26,.45,1);bg.inputs[1].default_value=.7
l=bpy.data.lights.new('k','SUN');l.energy=2;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(55),0,math.radians(20))
cd=bpy.data.cameras.new('c');cd.lens=40;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
cam.location=(0.9,-5.2,1.6);cam.rotation_euler=(mathutils.Vector((0.9,0,1.25))-cam.location).to_track_quat('-Z','Y').to_euler()
scn.render.filepath='/tmp/st.png';bpy.ops.render.render(write_still=True)
