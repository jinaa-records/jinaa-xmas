import sys
from people import *
def lin(h):
    c=np.array([(h>>16)&255,(h>>8)&255,h&255])/255.;return np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4)
def material(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];a=t.nodes.new('ShaderNodeVertexColor');a.layer_name='Preview';im=t.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load('/home/claude/ppl/atlas.png',check_existing=True);im.image.colorspace_settings.name='Non-Color'
    sq=t.nodes.new('ShaderNodeVectorMath');sq.operation='MULTIPLY';t.links.new(im.outputs[0],sq.inputs[0]);t.links.new(im.outputs[0],sq.inputs[1]);x2=t.nodes.new('ShaderNodeVectorMath');x2.operation='SCALE';x2.inputs[3].default_value=2;t.links.new(sq.outputs[0],x2.inputs[0]);mu=t.nodes.new('ShaderNodeVectorMath');mu.operation='MULTIPLY';t.links.new(x2.outputs[0],mu.inputs[0]);t.links.new(a.outputs[0],mu.inputs[1]);t.links.new(mu.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.72;return m
def mesh(name,x=0,doao=False):
    v,f,uv,sl,w,n=person(name);A=ao(v,f,n) if doao else np.ones(len(v));me=bpy.data.meshes.new(name);me.from_pydata((v+[x,0,0]).tolist(),[],f);print(name,len(v),'v',sum(len(q)-2 for q in f),'tri',flush=True)
    li=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',li);u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',uv[li].ravel());pal=dict(PALD);pal['coat']=COL[name];P_=np.array([lin(pal[s]) for s in SLOTS]);c=np.c_[P_[sl]*A[:,None],np.ones(len(v))];at=me.color_attributes.new('Preview','FLOAT_COLOR','POINT');at.data.foreach_set('color',c.ravel());me.shade_smooth();me.normals_split_custom_set_from_vertices(n.tolist())
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(material(name));return o
if __name__=='__main__':
    names=sys.argv[1].split(',');bpy.ops.wm.read_factory_settings(use_empty=True);build('/home/claude/ppl/atlas.png');rend.setup(500*len(names),1000,16)
    for i,nm in enumerate(names):mesh(nm,(i-(len(names)-1)/2)*.85)
    rend.shot('v_full.png',(1.2,-6,1.35),(0,0,.86),max(36*6/(max(.86*len(names),1.95*.5*len(names)))*.98,10))
    sc=bpy.context.scene;sc.render.resolution_x=460;sc.render.resolution_y=460;ims=[]
    for i,nm in enumerate(names):
        x=(i-(len(names)-1)/2)*.85
        for j,(l,a) in enumerate((((x+.12,-1.4,1.6),(x,0,1.55)),((x+.8,-1.0,1.62),(x,0,1.55)),((x-.7,1.2,1.65),(x,0,1.5)))):rend.shot(f'h{i}_{j}.png',l,a,75);ims.append((i,j))
    from PIL import Image
    n=len(names);W=max(460*n,460*3);full=Image.open('v_full.png').convert('RGB');O=Image.new('RGB',(full.width+460*3,max(760,460*n)));O.paste(full,(0,0))
    for i,j in ims:O.paste(Image.open(f'h{i}_{j}.png').convert('RGB'),(full.width+460*j,460*i))
    O.save('view.png')
