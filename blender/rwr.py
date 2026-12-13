import bpy,math,mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/xmas/blender/wreath.blend')
scn=bpy.context.scene;scn.render.engine='CYCLES';scn.cycles.samples=24;scn.render.resolution_x=500;scn.render.resolution_y=500
w=bpy.data.worlds.new('w');scn.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.45,.55,1)
l=bpy.data.lights.new('k','SUN');l.energy=3;lo=bpy.data.objects.new('k',l);scn.collection.objects.link(lo);lo.rotation_euler=(math.radians(60),0,math.radians(20))
cd=bpy.data.cameras.new('c');cd.lens=50;cam=bpy.data.objects.new('c',cd);scn.collection.objects.link(cam);scn.camera=cam
cam.location=(.25,-1.3,.15);cam.rotation_euler=(mathutils.Vector((0,0,-.05))-cam.location).to_track_quat('-Z','Y').to_euler()
scn.render.filepath='/tmp/wr.png';bpy.ops.render.render(write_still=True)
