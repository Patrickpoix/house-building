"""Modern cloth-board, exposed-link notebook. No text or reproduction of a historic binding."""
from pathlib import Path
from math import pi,sin,cos
import sys,bpy,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from bifolia import NQ,NF,BASE,PITCH,STATIONS,HEAD,WIDTH,stock,folio
from ocellus import Batch
from hide import lattice
from camera_finish import material
from texture_a019_study import save_image
from worsted import plain
ASSET='Isola-P02';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
LID=BASE+(NQ-1)*PITCH+1.25;BOTTOM=2.48
def bindcloth(out,art):
    N=2048;U=(np.arange(N,dtype=np.float32)+.5)/N;u=U[None,:];v=U[:,None]
    rng=np.random.default_rng(275);fleck=lattice(rng,566);grain=lattice(rng,59)
    wa=2*pi*(247*u+.023*np.sin(8*pi*v)+.043*grain);we=2*pi*(332*v+.039*grain)
    a=np.cos(wa);b=np.cos(we);cross=np.sin(.5*wa)*np.sin(.5*we)
    weave=.52*(a+b)+.41*cross*(a-b)
    mask=np.zeros((N,N),np.float32)
    if art:
        xx=(u-.63)/.287;yy=(v-.56)/.272;ang=np.arctan2(yy,xx);dist=np.hypot(xx,yy)
        outline=dist*(1.+.17*np.sin(3*ang+.18)+.079*np.cos(5*ang-.58))+.065*np.sin(7*xx+2*yy)
        for h in [.188,.253,.329,.431,.555,.694,.824,.972,1.067]:
            # Original imaginary island contours in copper foil, concentrating to one side.
            gap=(np.cos(ang*1.56+h*7.)<-.91)&(h>.71)
            mask=np.maximum(mask,np.where(gap,0.,np.clip(1.-(np.abs(outline-h)-.003)*96.,0,1)))
        line=np.exp(-((u-.66)/.0019)**2)*((v>.16)&(v<.84));mask=np.maximum(mask,.80*line)
        for yy0 in [.196,.21,.224,.762,.777,.802]:
            mask=np.maximum(mask,np.exp(-((v-yy0)/.0011)**2)*((u>.643)&(u<.683)))
        mask*=np.clip(.98+.067*fleck,0,1)
    tone=1+.103*weave+.07*fleck+.041*grain
    ink=np.array([.023,.121,.132],np.float32)*tone[...,None]
    foil=np.array([.535,.297,.136],np.float32)*(1.+.053*grain[...,None])
    mat=material(out,('Front coast foil' if art else 'Petrol bookcloth'),ink*(1-mask[...,None])+foil*mask[...,None],
        .77+.041*fleck-.468*mask,.029*weave+.0061*grain-.054*mask,121.)
    if art:
        im=save_image('Coast foil coverage',.84*mask,True,output=out,pack=True)
        tx=mat.node_tree.nodes.new('ShaderNodeTexImage');tx.image=im;mat.node_tree.links.new(tx.outputs[0],mat.node_tree.nodes['Principled BSDF'].inputs['Metallic'])
    return mat
def board(zt,mat,is_top):
    bot=zt if is_top else zt-2.24;top=zt+2.24 if is_top else zt
    left=-1.36;right=WIDTH+2.03;h=HEAD+1.44;center=(left+right)*.5
    bpy.ops.mesh.primitive_cube_add(size=1,location=(center*.001,0.,(bot+top)*.0005));o=bpy.context.object;o.name='Front covered board' if is_top else 'Back covered board'
    o.dimensions=((right-left)*.001,2*h*.001,(top-bot)*.001);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bev=o.modifiers.new('Wrapped board corners','BEVEL');bev.width=.00073;bev.segments=5;bpy.ops.object.modifier_apply(modifier=bev.name)
    for j,y in enumerate(STATIONS):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.00053,depth=.006,location=(.0042,y*.001,(bot+top)*.0005))
        drill=bpy.context.object;mod=o.modifiers.new('Real sewing passage','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=drill
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(drill,do_unlink=True)
    me=o.data;me.materials.clear();me.materials.append(mat);me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),dtype=np.int32));uv=me.uv_layers.active or me.uv_layers.new(name='Board')
    for poly in me.polygons:
        n=poly.normal;poly.use_smooth=False
        for li in poly.loop_indices:
            pt=o.matrix_world@me.vertices[me.loops[li].vertex_index].co;X,Y,Z=np.array(pt[:])*1000.
            if abs(n.z)>.65:a,d=(X-left)/(right-left),(Y+h)/(2*h)
            elif abs(n.x)>abs(n.y):a,d=Y/122.+.5,Z/174.
            else:a,d=X/122.,Z/174.
            uv.data[li].uv=(a,d)
    return o
def softpath(ps):
    # Corner rounding on a polyline, identically exact on long straight throat passages.
    ps=np.array(ps,dtype=float);out=[ps[0]]
    for i in range(1,len(ps)-1):
        p=ps[i];da=ps[i-1]-p;db=ps[i+1]-p;la=np.linalg.norm(da);lb=np.linalg.norm(db)
        if min(la,lb)<.0001:continue
        d=min(.25,la*.33,lb*.33);a=p+da*d/la;b=p+db*d/lb
        for f in np.linspace(0.,1.,6):out.append((1-f)**2*a+2*f*(1-f)*p+f*f*b)
    out.append(ps[-1]);return np.array(out)
def yarn(pairs):
    for grp,(s1,s2) in enumerate(zip(STATIONS[::2],STATIONS[1::2])):
        for limb in range(2):
            y=s1 if limb==0 else s2;other=s2 if limb==0 else s1;offset=(-1 if limb else 1)*.139
            inside=(2.86 if limb else 2.34);depth=(-1 if limb else 1)*.027;rad=.111
            low=BOTTOM-2.24-.120
            shaftx=-1.56
            def lock(y,z,sg):
                # A visible lock around the preceding upright, not two sheets of intersecting rope.
                R=.429;points=[(-.52,y+offset,z),(-.75,y+sg*.34,z-.08),(-.95,y+sg*.31,z-.38),(shaftx+.421,y+sg*.347,z-.505)]
                for ang in np.linspace(78.,390.,32):
                    h=ang*pi/180.;f=(ang-78.)/312.
                    points.append((shaftx+R*cos(h),y+sg*R*sin(h),z-.54-.28*f))
                points.extend([(shaftx+.209,y+sg*.50,z-.855),(shaftx-.015,y+sg*.722,z-.72),
                    (shaftx-.16,y+sg*.76,z-.39),(shaftx-.17,y+sg*.61,z+.11),(shaftx-.07,y+sg*.32,z+.34),(shaftx,y,z+.49)])
                return points
            pts=[(2.95,y+offset,BOTTOM+.119),(4.19,y+offset,BOTTOM+.119),(4.19,y+offset,low),
                 (-1.66,y+offset,low),(-1.67,y+offset,BOTTOM+.16),
                 (shaftx,y,BOTTOM+.33),(shaftx,y,BASE-.25),(-.74,y+offset,BASE-.13)]
            for q in range(NQ):
                z=BASE+PITCH*q+depth;inset=(1 if limb==0 else -1)*.132
                pts.extend([(-.32,y+offset,z),(.965,y+offset,z),(1.16,y+offset,BASE+PITCH*q+inset),
                    (inside,y+offset,BASE+PITCH*q+inset),(inside,other+offset,BASE+PITCH*q+inset),
                    (1.16,other+offset,BASE+PITCH*q+inset),(.965,other+offset,z),(-.32,other+offset,z)])
                mirror=1 if limb==0 else -1
                pts.extend(lock(other,z,mirror))
                if q<NQ-1:
                    pts.extend([(shaftx,other,z+PITCH-.25),(-.74,other+offset,z+PITCH-.13)])
                y,other=other,y
            top=LID+2.24+.120
            pts.extend([(-1.69,y+offset,LID+.20),(-1.68,y+offset,top),(4.19,y+offset,top),
                (4.19,y+offset,LID-.114),(3.27,y+offset,LID-.114)])
            pp=softpath(pts);bb=Batch();rr=np.full(len(pp),rad);sweepyarn(bb,pp,rr);bb.finish('Single waxed length %d%s'%(grp+1,'AB'[limb]),[pairs[grp]])
def sweepyarn(batch,p,r):
    # Parallel transport avoids a frame singularity in the vertical board passages.
    F=[];V=[];uv=[];G=[];K=10;up=None;ss=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    for i,pt in enumerate(p):
        v=p[min(i+1,len(p)-1)]-p[max(i-1,0)];v/=np.linalg.norm(v)
        if up is None:up=np.array([0.,0.,1.]) if abs(v[2])<.85 else np.array([1.,0.,0.])
        up=up-np.dot(up,v)*v;up/=np.linalg.norm(up);left=np.cross(up,v)
        a=2*pi*np.arange(K)/K;mod=1.+.037*np.cos(3*a+2*pi*ss[i]/.67)
        V.extend(pt+(np.cos(a)[:,None]*left+np.sin(a)[:,None]*up)*(r[i]*mod)[:,None])
    for i in range(len(p)-1):
        for j in range(K):
            h=(j+1)%K;F.append([i*K+j,i*K+h,(i+1)*K+h,(i+1)*K+j]);G.append(0)
            uv.extend([(ss[i]/6.7,j/K),(ss[i]/6.7,(j+1)/K),(ss[i+1]/6.7,(j+1)/K),(ss[i+1]/6.7,j/K)])
    for i,rev in [(0,True),(len(p)-1,False)]:
        for j in range(1,K-1):
            face=[i*K,i*K+j,i*K+j+1];F.append(face[::-1] if rev else face);G.append(0)
            uv.extend([(.5+.5*cos(2*pi*(h%K)/K),.5+.5*sin(2*pi*(h%K)/K)) for h in F[-1]])
    batch.record(V,F,G,uv)
def spun(out):
    # UV u repeats every 6.70 mm, v every circumference (~0.697 mm). Three plies
    # and finer flax striations require different physical gradients along each axis.
    rng=np.random.default_rng(113);N=2048;s=(np.arange(N,dtype=np.float32)+.5)/N
    u=s[None,:];v=s[:,None];cloud=lattice(rng,54);noise=lattice(rng,492)
    phase=2*pi*(3*v+10*u+.044*np.sin(2*pi*(2*u-v))+.006*cloud)
    core=(.5+.5*np.cos(phase))**.64
    fuzz=np.cos(2*pi*(11*v+37*u)+.48*np.sin(phase)+.17*noise)
    fine=np.cos(2*pi*(17*v+61*u)+.72*np.sin(phase+.61))
    h=.013*core+.0025*fuzz+.0012*fine+.00053*noise;dy,dx=np.gradient(h,2*pi*.111/N,6.7/N)
    nm=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1);nm/=np.linalg.norm(nm,axis=-1)[...,None]
    normal=save_image('Three-ply flax twist normal',nm*.5+.5,True,output=out,pack=True)
    rough=save_image('Waxed linen roughness',np.clip(.599-.126*core+.032*fuzz+.018*noise,0,1),True,output=out,pack=True)
    tint=save_image('Linen interply shadow',np.clip(.70+.275*core+.018*fuzz+.007*fine,0,1),False,output=out,pack=True)
    mats=[]
    for name,rgb in [('Saffron waxed linen',(.43,.190,.048)),('Natural waxed linen',(.589,.495,.328)),('Saffron companion linen',(.415,.177,.041))]:
        mat=plain(name,rgb,.53);tr=mat.node_tree;bs=tr.nodes['Principled BSDF']
        ns=tr.nodes.new('ShaderNodeNormalMap');nt=tr.nodes.new('ShaderNodeTexImage');nt.image=normal
        tr.links.new(nt.outputs[0],ns.inputs['Color']);tr.links.new(ns.outputs[0],bs.inputs['Normal'])
        rr=tr.nodes.new('ShaderNodeTexImage');rr.image=rough;tr.links.new(rr.outputs[0],bs.inputs['Roughness'])
        tex=tr.nodes.new('ShaderNodeTexImage');tex.image=tint;mix=tr.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY'
        ins={s.identifier:s for s in mix.inputs};outs={s.identifier:s for s in mix.outputs}
        ins['Factor_Float'].default_value=1.;ins['B_Color'].default_value=(*rgb,1.);tr.links.new(tex.outputs[0],ins['A_Color']);tr.links.new(outs['Result_Color'],bs.inputs['Base Color']);mats.append(mat)
    return mats
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only folder')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    paper=stock(out);f,b=[bindcloth(out,flag) for flag in (True,False)];board(BOTTOM,b,False);board(LID,f,True)
    for q in range(NQ):
        for k in range(NF):folio(q,k,paper)
        print('ISOLA gatherings',q+1,flush=True)
    yarn(spun(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
