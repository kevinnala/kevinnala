import bpy, math, random, sys, json, time
import numpy as np
# usage: python curt.py '{json}'
A=json.loads(sys.argv[1])
W,H=A.get('res',[1200,904]); H0=2.70
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'; cy=sc.cycles
cy.device='CPU'; cy.samples=A.get('spp',48); cy.use_denoising=True
cy.max_bounces=8; cy.transparent_max_bounces=24; cy.diffuse_bounces=4; cy.transmission_bounces=6
sc.render.film_transparent=True
sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
# camera: calibrazione sulla foto, in frazioni dell'immagine
cal=A['cal']  # floor, ceil (frazione di H), cx (frazione W), hc, D
pxm=(cal['floor']-cal['ceil'])*H/H0
D=cal['D']; hc=cal['hc']
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
cam.sensor_fit='HORIZONTAL'; cam.sensor_width=36; cam.lens=pxm*D*36/W
co.location=(0,-D,hc); co.rotation_euler=(math.pi/2,0,0)
hor=cal['floor']*H-hc*pxm
cam.shift_y=(hor-H/2)/W; cam.shift_x=-(cal['cx']-0.5)
def mat_cloth(sheer):
    m=bpy.data.materials.new('m'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    out=n.new('ShaderNodeOutputMaterial'); d=n.new('ShaderNodeBsdfDiffuse'); t=n.new('ShaderNodeBsdfTranslucent'); mx=n.new('ShaderNodeMixShader')
    uv=n.new('ShaderNodeUVMap')
    # fiammature del filato, orizzontali e verticali
    def slub(sx,sy):
        mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sx,sy,1); l.new(uv.outputs[0],mp.inputs[0])
        no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1; no.inputs['Detail'].default_value=3; l.new(mp.outputs[0],no.inputs['Vector']); return no
    a=slub(260,9); b=slub(9,260)
    ad=n.new('ShaderNodeMath'); ad.operation='ADD'; l.new(a.outputs[0],ad.inputs[0]); l.new(b.outputs[0],ad.inputs[1])
    mr=n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.6; mr.inputs['From Max'].default_value=1.4
    mr.inputs['To Min'].default_value=.68; mr.inputs['To Max'].default_value=.88; l.new(ad.outputs[0],mr.inputs[0])
    cc=n.new('ShaderNodeCombineColor')
    for i in range(3): 
        tm=n.new('ShaderNodeMath'); tm.operation='MULTIPLY'; tm.inputs[1].default_value=(A.get('tint') or [1,1,1])[i] if not sheer else 1; l.new(mr.outputs[0],tm.inputs[0]); l.new(tm.outputs[0],cc.inputs[i])
    l.new(cc.outputs[0],d.inputs[0]); l.new(cc.outputs[0],t.inputs[0])
    bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.002; l.new(ad.outputs[0],bp.inputs['Height'])
    l.new(bp.outputs[0],d.inputs['Normal'])
    mx.inputs[0].default_value=.55 if sheer else .16
    l.new(d.outputs[0],mx.inputs[1]); l.new(t.outputs[0],mx.inputs[2])
    if sheer:
        tr=n.new('ShaderNodeBsdfTransparent'); m2=n.new('ShaderNodeMixShader')
        # più opaco negli orli (attributo colore) 
        at=n.new('ShaderNodeAttribute'); at.attribute_name='hem'
        mr2=n.new('ShaderNodeMapRange'); mr2.inputs['To Min'].default_value=A.get('open_weave',.5); mr2.inputs['To Max'].default_value=.24
        l.new(at.outputs['Fac'],mr2.inputs[0]); l.new(mr2.outputs[0],m2.inputs[0])
        l.new(mx.outputs[0],m2.inputs[1]); l.new(tr.outputs[0],m2.inputs[2]); l.new(m2.outputs[0],out.inputs[0])
    else: l.new(mx.outputs[0],out.inputs[0])
    return m
def curtain(p):
    """x0,x1 in m; pitch = passo cm; head; y; sheer; fall"""
    rng=random.Random(p.get('seed',1)); x0,x1=p['x0'],p['x1']; L=x1-x0
    n=p['waves']; head=p['head']; y0=p['y']; top=p['top']; bot=p['bot']; am=p['amp']
    CO=36; cols=int(n*CO)+1; rows=90
    pw=L/n; b=-p.get('bulge',0.0)*pw
    t=np.linspace(0,n,cols); k=np.floor(t).astype(int).clip(0,int(math.ceil(n))-1); f=t-k
    N=int(math.ceil(n))+3
    ra=np.array([rng.uniform(-1,1) for _ in range(N*6)]).reshape(6,N)
    def sm(arr): # interpolazione liscia tra onde
        i=np.floor(t).astype(int); g=t-i; g=g*g*(3-2*g); return arr[i]*(1-g)+arr[i+1]*g
    zs=np.concatenate([np.linspace(top,bot,rows)])
    irr=p.get('irr',.12); V=[];UV=[];hem=[]
    for r,z in enumerate(zs):
        h=(top-z)/(top-bot)
        if head=='fettuccia': g=.42+.58*min(1,h*3.2)**.7
        else: g=1
        a=am*g*(1+irr*sm(ra[0])*(.3+h))
        ph=2*np.pi*(t+irr*.55*sm(ra[1])*h+ (irr*.9*sm(ra[4]) if head=='fettuccia' else 0))
        x=x0+t*pw+b*np.sin(2*ph)*(1 if head!='fettuccia' else g)+irr*.10*pw*sm(ra[2])*h*2
        y=y0+a*np.sin(ph)+.012*sm(ra[3])*h+ (.25*a*np.sin(2*ph+sm(ra[5])*3) if head=='fettuccia' else 0)
        zz=np.full(cols,z)
        if p.get('puddle') and h>.965:
            q=(h-.965)/.035; zz=np.maximum(zz, .004+.012*np.abs(np.sin(ph*1.7+sm(ra[2])*2))*q); y=y-(.05+.03*sm(ra[1]))*q**1.3
        V.append(np.stack([x,y,zz],1)); UV.append(np.stack([t*pw*2,np.full(cols,z)],1))
        hem.append(np.full(cols,1.0 if (top-z<.08 or (z-bot)<p.get('hem',.10)) else 0.0))
    V=np.concatenate(V); UV=np.concatenate(UV); hem=np.concatenate(hem)
    F=[(r*cols+c,r*cols+c+1,(r+1)*cols+c+1,(r+1)*cols+c) for r in range(rows-1) for c in range(cols-1)]
    me=bpy.data.meshes.new('t'); me.from_pydata(V.tolist(),[],F)
    ul=me.uv_layers.new(name='UVMap'); idx=np.array([l.vertex_index for l in me.loops]); ul.data.foreach_set('uv',UV[idx].ravel())
    at=me.attributes.new('hem','FLOAT','POINT'); at.data.foreach_set('value',hem)
    me.polygons.foreach_set('use_smooth',[True]*len(F)); me.update()
    o=bpy.data.objects.new('t',me); sc.collection.objects.link(o); me.materials.append(mat_cloth(p.get('sheer',False)))
    return o
def simple(name,col,rough=.4,metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; return m
def box(x0,x1,y0,y1,z0,z1,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)); o=bpy.context.object; o.scale=(x1-x0,y1-y0,z1-z0); o.data.materials.append(mat); return o
def cyl(x0,x1,y,z,r,mat):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=x1-x0,location=((x0+x1)/2,y,z),rotation=(0,math.pi/2,0),vertices=48); o=bpy.context.object; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
for p in A.get('curtains',[]): curtain(p)
for q in A.get('rails',[]):
    mt=simple('r',q['col'],.45)
    if q['kind']=='box': box(*q['b'],mt)
    else:
        cyl(q['x0'],q['x1'],q['y'],q['z'],q['r'],mt)
        for x in (q['x0'],q['x1']): cyl(x-.02,x+.02,q['y'],q['z'],q['r']*1.7,mt)
# ombra a terra
bpy.ops.mesh.primitive_plane_add(size=14,location=(0,-3,0)); fl=bpy.context.object; fl.is_shadow_catcher=True; fl.data.materials.append(simple('f',(.5,.38,.26)))
# luci: finestra dietro, stanza davanti
def area(loc,rot,sx,sy,en,col):
    L=bpy.data.lights.new('a','AREA'); L.shape='RECTANGLE'; L.size=sx; L.size_y=sy; L.energy=en; L.color=col
    o=bpy.data.objects.new('a',L); o.location=loc; o.rotation_euler=rot; sc.collection.objects.link(o); o.visible_camera=False; return o
ww=A.get('win',2.0)
area((0,.55,1.35),(-math.pi/2,0,0),ww*2,2.6,A.get('back',90),(1,.97,.92))
area((-3.6,-1.5,1.7),(math.radians(84),0,math.radians(-68)),1.6,2.2,A.get('key',75),(1,.96,.9))
area((2.8,-4.2,1.8),(math.radians(75),0,math.radians(35)),2.4,1.8,A.get('fill',16),(.95,.97,1))
wo=bpy.data.worlds.new('w'); sc.world=wo; wo.use_nodes=True; wo.node_tree.nodes['Background'].inputs[0].default_value=(1,.97,.93,1); wo.node_tree.nodes['Background'].inputs[1].default_value=A.get('amb',.2)
if A.get('close'):
    from mathutils import Vector
    k=A['close']; cam.shift_x=cam.shift_y=0; cam.lens=k['lens']; co.location=k['loc']; co.rotation_euler=(Vector(k['to'])-Vector(k['loc'])).to_track_quat('-Z','Y').to_euler()
    cam.dof.use_dof=True; cam.dof.focus_distance=k['focus']; cam.dof.aperture_fstop=k['f']
    wl=simple('w',(.78,.70,.60),.9); cl=simple('c',(.86,.83,.78),.95)
    box(-6,6,-5,.6,2.70,2.75,cl); box(-6,-2.05,0,.1,0,2.7,wl); box(2.05,6,0,.1,0,2.7,wl); box(-3.6,-3.5,-5,.6,0,2.7,wl)
    fr=simple('fr',(.03,.03,.03)); box(-2.05,2.05,.02,.08,2.63,2.70,fr); box(-2.05,-2.0,.02,.08,0,2.7,fr); box(-.03,.03,.02,.08,0,2.7,fr)
    g=bpy.data.materials.new('g'); g.use_nodes=True; nn=g.node_tree.nodes; nn.clear(); e=nn.new('ShaderNodeEmission'); ou=nn.new('ShaderNodeOutputMaterial'); no=nn.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=2.2; rp=nn.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.42; rp.color_ramp.elements[0].color=(.30,.36,.20,1); rp.color_ramp.elements[1].position=.6; rp.color_ramp.elements[1].color=(.95,.97,.92,1)
    lk=g.node_tree.links; lk.new(no.outputs[0],rp.inputs[0]); lk.new(rp.outputs[0],e.inputs[0]); e.inputs[1].default_value=1.1; lk.new(e.outputs[0],ou.inputs[0]); box(-6,6,2.5,2.52,-1,5,g)
sc.render.filepath=A['out']; t0=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',A['out'],round(time.time()-t0,1))
