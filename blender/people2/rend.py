import bpy,math
from mathutils import Vector
def setup(w=700,h=700,s=24,bg=(.32,.33,.38)):
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=s;sc.cycles.use_denoising=True;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.view_settings.view_transform='Standard'
    W=bpy.data.worlds.new('w');sc.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(*bg,1);W.node_tree.nodes['Background'].inputs[1].default_value=.9
    l=bpy.data.lights.new('k','AREA');l.energy=60;l.size=1.5;o=bpy.data.objects.new('k',l);sc.collection.objects.link(o);o.location=(-1.6,-2.2,2.9);o.rotation_euler=(Vector((0,0,1.3))-o.location).to_track_quat('-Z','Y').to_euler()
def shot(path,loc,at,lens=50):
    sc=bpy.context.scene;c=bpy.data.cameras.get('c') or bpy.data.cameras.new('c');o=bpy.data.objects.get('c')
    if not o:o=bpy.data.objects.new('c',c);sc.collection.objects.link(o)
    c.lens=lens;o.location=loc;o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.camera=o;sc.render.filepath=path;bpy.ops.render.render(write_still=True)
