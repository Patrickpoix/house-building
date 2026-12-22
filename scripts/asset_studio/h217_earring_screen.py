"""H217 Arroyo: freestanding perforated earring display for a dressing table.
Functional reference, not copied: https://www.akrinity.in/product/earring-organiser-stand-for-women
Maker reference: https://www.etsy.com/listing/865605203/earring-holder-brigitte-earring-display
Original satin sea-moss stoneware screen and smoky walnut slot base. Six spare
earrings stage the intended scale during hero, but are not saved or exported.
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

PROJECT_ID="H217"
STEM="h217-arroyo-earring-display"
M=.001
XEDGE=(-64.,-41.,-20.,0.,20.,41.,64.)
ZEDGE=(24.,58.,83.,108.,133.,161.,185.)
XC=(-51.,-31.,-8.5,8.5,31.,51.)
ZC=(47.,71.,96.,121.,147.)
FOOT_N=64

def vol(v,f):
    return sum(float(np.dot(v[p[0]],np.cross(v[p[k]],v[p[k+1]])))
               for p in f for k in range(1,len(p)-1))/6.

def qs(v,f):
    v=np.asarray(v,dtype=float)
    f=[tuple(p) for p in f]
    if vol(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def weld(parts):
    v=[];faces=[];ids={}
    for arr,ff in parts:
        poly=[]
        for xyz in arr:
            key=tuple(np.round(xyz,7))
            if key not in ids:ids[key]=len(v);v.append(xyz)
            poly.append(ids[key])
        faces.extend(tuple(poly[i] for i in f) for f in ff)
    return qs(v,faces)

def wg(x,z):
    # Sculpted, continuously changing crown: no disconnected add-on arc.
    x=np.asarray(x);z=np.asarray(z)
    r=np.maximum(0.,(z-120.)/65.)
    xx=x*(1-.052*r*r*(np.abs(x)/64.)**7)
    zz=z-26.0*r*r*(np.abs(x)/64.)**2.6
    return xx,zz

def ceramic(x,y,z,shrink=0.):
    x=np.asarray(x);z=np.asarray(z);y=np.broadcast_to(y,x.shape)
    if shrink:
        xx=np.where(np.abs(x)>63.999999,x-np.sign(x)*shrink,x)
        zz=np.where(z>184.999999,z-shrink,np.where(z<24.000001,z+shrink,z))
    else:xx=x;zz=z
    xx,zz=wg(xx,zz)
    return np.stack((xx,y,zz),axis=-1)

def scrim():
    N=64;blocks=[]
    a=np.arange(N)*math.tau/N+math.pi/4.
    c,s=np.cos(a),np.sin(a);d=np.maximum(np.abs(c),np.abs(s));u,v=c/d,s/d
    for j in range(len(ZEDGE)-1):
        zl,zh=ZEDGE[j:j+2]
        for i in range(len(XEDGE)-1):
            xl,xh=XEDGE[i:i+2]
            xx=(xh+xl)/2.+(xh-xl)*.5*u
            zz=(zh+zl)/2.+(zh-zl)*.5*v
            # Always preserve the exact shared tile coordinates. Tiles in crown
            # row are solid; perforation counts are five rows by six columns.
            if j<len(ZC):
                x,z=XC[i],ZC[j]
                # Form a true circular bore after reshaping the tile crown.
                # Warping the section itself would narrow the two high outer holes.
                cx,cz=wg(x,z)
                rings=[ceramic(xx,-3.35,zz,1.34)]+[
                        np.stack((cx+rr*c,np.full(N,y),cz+rr*s),axis=-1)
                        for rr,y in ((2.52,-3.35),(2.28,-3.24),(2.08,-2.94),(1.91,-2.62),
                                     (1.91,2.62),(2.08,2.94),(2.28,3.24),(2.52,3.35))]
                rings.append(ceramic(xx,3.35,zz,1.34))
                f=[]
                for k in range(len(rings)-1):
                    for b in range(N):
                        p=(b+1)%N
                        f.append((k*N+b,k*N+p,(k+1)*N+p,(k+1)*N+b))
                Va=np.concatenate(rings)
            else:
                r1=ceramic(xx,-3.35,zz,1.34);r2=ceramic(xx,3.35,zz,1.34)
                V=[]
                center=.5*(xl+xh)
                c0=ceramic(np.array([center]),-3.35,np.array([.5*(zl+zh)]))
                c1=ceramic(np.array([center]),3.35,np.array([.5*(zl+zh)]))
                Va=np.concatenate((r1,r2,c0,c1))
                f=[]
                for b in range(N):
                    k=(b+1)%N
                    f.extend(((b,k,2*N),(b+N,2*N+1,k+N)))
            blocks.append((Va,f))
    # Build the two-way eased edge only where the tile outline is exposed.
    for j in range(len(ZEDGE)-1):
        zl,zh=ZEDGE[j:j+2]
        for i in range(len(XEDGE)-1):
            xl,xh=XEDGE[i:i+2]
            xx=(xh+xl)/2.+(xh-xl)*.5*u
            zz=(zh+zl)/2.+(zh-zl)*.5*v
            for k in range(N):
                l=(k+1)%N
                if not ((abs(xx[k]+64)<1e-6 and abs(xx[l]+64)<1e-6) or (abs(xx[k]-64)<1e-6 and abs(xx[l]-64)<1e-6) or
                        (abs(zz[k]-24)<1e-6 and abs(zz[l]-24)<1e-6) or (abs(zz[k]-185)<1e-6 and abs(zz[l]-185)<1e-6)):
                    continue
                rings=[ceramic(xx[[k,l]],y,zz[[k,l]],r)
                       for y,r in ((-3.35,1.34),(-3.20,.72),(-2.80,.25),(-2.13,0),
                                   (2.13,0),(2.80,.25),(3.20,.72),(3.35,1.34))]
                E=np.concatenate(rings)
                fs=[(2*i+1,2*i,2*i+2,2*i+3) for i in range(len(rings)-1)]
                blocks.append((E,fs))
    return weld(blocks)

def rounded(hx,hy,r,z):
    q=[]
    for cx,cy,start in ((hx-r,hy-r,0),(-hx+r,hy-r,90),(-hx+r,-hy+r,180),(hx-r,-hy+r,270)):
        for a in np.linspace(start,start+90,FOOT_N//4)*math.pi/180.:
            q.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    return np.asarray(q)

def loft(prof,c=(0.,0.)):
    n=FOOT_N
    v=np.concatenate([rounded(*a) for a in prof])
    v[:,:2]+=np.asarray(c)
    f=[tuple(range(n-1,-1,-1))]
    for i in range(len(prof)-1):
        for k in range(n):
            j=(k+1)%n
            f.append((i*n+k,i*n+j,(i+1)*n+j,(i+1)*n+k))
    f.append(tuple(range((len(prof)-1)*n,len(prof)*n)))
    return qs(v,f)

def spindle(prof,x,z,n=64):
    u=np.arange(n)*math.tau/n
    v=[]
    for y,rx,rz in prof:
        v.extend(zip(x+rx*np.cos(u),np.full(n,y),z+rz*np.sin(u)))
    f=[tuple(range(n-1,-1,-1))]
    for i in range(len(prof)-1):
        for k in range(n):
            j=(k+1)%n
            f.append((i*n+k,i*n+j,(i+1)*n+j,(i+1)*n+k))
    f.append(tuple(range((len(prof)-1)*n,len(prof)*n)))
    return qs(v,f)

def stage_geometry():
    # Physical slot bottom 20.75, separate precisely compressed cork bearings.
    # Circular router cut corners and easing are actual geometry.
    base=loft(((69.8,26.1,9.3,1.35),(72.7,27.3,10.5,1.71),(74.4,28.9,10.9,3.29),
              (75.1,29.55,11.4,5.6),(75.2,29.7,11.5,8.2),(74.81,29.37,11.1,22.52),
              (74.38,28.85,10.6,24.3),(73.60,28.16,10.2,25.78),(72.43,27.05,9.55,26.82),
              (70.96,25.78,8.83,27.19),(67.08,4.81,2.04,27.19),(66.55,4.38,1.75,26.91),
              (66.39,4.24,1.61,26.47),(66.36,4.18,1.57,21.35),(66.08,3.93,1.53,20.75)))
    panel=scrim()
    lab=[("01 / Glazed ceramic screen, 30 true through bores","glaze",panel,True,"xz"),
         ("02 / Walnut plinth with blind retention slot","wood",base,True,"xy")]
    for x,desc in ((-42.,"left"),(42.,"right")):
        p=loft(((9.14,3.21,1.21,20.74),(9.38,3.39,1.31,20.89),(9.37,3.37,1.30,24.02),(9.18,3.20,1.23,24.14)),(x,0.))
        lab.append(("03 / Cork screen seat "+desc,"cork",p,True,"xy"))
    for y,desc in ((-16.5,"front"),(16.5,"rear")):
        p=loft(((51.3,3.42,2.1,0.),(52.0,3.75,2.31,.36),(52.0,3.75,2.31,1.42),(51.3,3.42,2.1,1.53)),(0.,y))
        lab.append(("04 / Non-marking underside strip "+desc,"feet",p,True,"xy"))
    return lab

I={
"glaze":("01 Moss satin stoneware",(.216,.310,.235),.35,0.0,"ceramic"),
"wood":("02 Warm smoked walnut",(.241,.107,.047),.48,0.0,"grain"),
"cork":("03 Natural cork seat",(.309,.201,.103),.87,0.0,"none"),
"feet":("04 Dark recycled rubber",(.050,.038,.033),.86,0.0,"none")}
def mat(name,c,r,m,finish):
    a=bpy.data.materials.new(name);a.use_nodes=True;a.diffuse_color=(*c,1.)
    n=a.node_tree.nodes;l=a.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Metallic"].default_value=m;p.inputs["Roughness"].default_value=r
    if finish=="none":return a
    u,v=np.meshgrid(np.arange(768)/768,np.arange(512)/512)
    rng=np.random.default_rng(217)
    if finish=="grain":
        warped=v+.012*np.sin(math.tau*(1.31*u+1.5*v))+.0047*np.sin(math.tau*(4.1*u+.61*v))
        rel=.20*np.sin(math.tau*(17.0*warped+.08*np.sin(math.tau*2.05*u)))+.10*np.sin(math.tau*41*warped)
        rel+=.12*np.sin(math.tau*(109.*warped+.04*np.sin(math.tau*7*u)))
        rel+=.20*np.tanh((rng.random(v.shape)-.83)*4.)*.35
    else:
        rel=.11*np.sin(math.tau*(u*3.8+.6*v))*np.cos(math.tau*(v*6.7-.34*u))
        rel+=.05*rng.standard_normal(v.shape)
        rel+=.11*np.sin(math.tau*(u*22.7+v*36.9))*np.sin(math.tau*(v*13.6-u*18.3))
        p.inputs["Coat Weight"].default_value=.14;p.inputs["Coat Roughness"].default_value=.38
    rgb=np.clip(np.asarray(c,dtype=float)[None,None,:]*(1.+rel[:,:,None]),0.,1.)
    rgb=np.where(rgb<.0031308,12.92*rgb,1.055*rgb**(1./2.4)-.055)
    im=bpy.data.images.new(name+" / original colour",768,512,alpha=True)
    im.colorspace_settings.name="sRGB"
    im.pixels.foreach_set(np.c_[rgb.reshape(-1,3),np.ones(u.size)].astype(np.float32).ravel());im.pack()
    tex=n.new("ShaderNodeTexImage");tex.image=im;l.new(tex.outputs["Color"],p.inputs["Base Color"])
    return a

def obj(name,geo,material,smooth,axis):
    v,f=geo
    d=bpy.data.meshes.new(name)
    d.from_pydata((v*M).tolist(),[],f);d.update()
    d.materials.append(material)
    uv=d.uv_layers.new(name="Portable UV")
    if axis=="xz":p=(v[:,0]+66.)/132.;q=(v[:,2]-22.)/167.
    else:p=(v[:,0]+77.)/154.;q=(v[:,1]+31.)/62.
    for face in d.polygons:
        face.use_smooth=smooth
        for i in face.loop_indices:
            ix=d.loops[i].vertex_index
            uv.data[i].uv=(float(p[ix]),float(q[ix]))
    a=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(a)
    return a

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=PROJECT_ID
    s["intended_use"]="Countertop open storage for up to 15 pairs of pierced earrings, no jewelry included"
    materials={k:mat(*a) for k,a in I.items()}
    for name,m,geometry,smooth,axis in stage_geometry():
        obj(name,geometry,materials[m],smooth,axis)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H217 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def man(v,f):
    ids={};idx=[]
    for x in v:
        k=tuple(np.round(x,4))
        if k not in ids:ids[k]=len(ids)
        idx.append(ids[k])
    e=Counter()
    for p in f:
        q=[idx[i] for i in p]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(v!=2 for v in e.values())

def audit(out,mode):
    s=load(out,mode);a=[o for o in s.objects if o.type=="MESH"]
    assert len(a)==6 and len(s.objects)==6
    table={}
    for o in a:
        v=np.array([tuple(o.matrix_world@t.co) for t in o.data.vertices],dtype=float)/M
        f=[tuple(t.vertices) for t in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.uv_layers) and len(o.data.materials)
        assert vol(v,f)>1e-5 and man(v,f)==0,(o.name,vol(v,f),man(v,f))
        table[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(p):
        vs=[v for k,v in table.items() if k.startswith(p)]
        assert len(vs)==1;return vs[0]
    ceramic=get("01 /");plinth=get("02 /")
    def ray(item,p,d):
        pt,_,_,_=item[1].ray_cast(p,d,500.)
        return None if pt is None else tuple(float(t) for t in pt)
    quant=[]
    for x in XC:
        for z in ZC:
            wc=wg(x,z);cx,cz=float(wc[0]),float(wc[1])
            for phi in np.arange(32)*math.tau/32:
                c,p=math.cos(phi),math.sin(phi)
                assert ray(ceramic,(cx+1.50*c,-20,cz+1.50*p),(0,1,0)) is None,(x,z,phi)
                front=ray(ceramic,(cx+3.08*c,-20,cz+3.08*p),(0,1.,0.))
                rear=ray(ceramic,(cx+3.08*c,20,cz+3.08*p),(0,-1.,0.))
                assert front is not None and rear is not None
                assert 6.68<rear[1]-front[1]<6.72
                quant.append(rear[1]-front[1])
    fits=[];floor=[]
    for x in (-60.,-42.,0.,42.,60.):
        for z in (25.62,26.02,26.52):
            body_front=ray(ceramic,(x,-10.,z),(0,1,0))
            body_back=ray(ceramic,(x,10.,z),(0,-1,0))
            sft=ray(plinth,(x,-10.,z),(0,1,0))
            sbk=ray(plinth,(x,10.,z),(0,-1,0))
            assert all(t is not None for t in (body_front,body_back,sft,sbk))
            c1=body_front[1]-sft[1];c2=sbk[1]-body_back[1]
            assert .80<c1<1.05 and .80<c2<1.05,(x,z,c1,c2)
            fits.extend((c1,c2))
        r=ray(plinth,(x,0,32.),(0,0,-1))
        assert r is not None and abs(r[2]-20.75)<.035
        floor.append(r[2])
    pad_levels=[]
    for desc,x in (("left",-42.),("right",42.)):
        pad=get("03 / Cork screen seat "+desc)
        top=float(pad[0][:,2].max());base=float(ceramic[0][:,2].min())
        assert .09<top-base<.18,(desc,base,top)
        pad_levels.append(top-base)
    size=np.ptp(np.concatenate([v[0] for v in table.values()]),axis=0)
    assert 150.2<size[0]<150.6 and 59.1<size[1]<59.6 and 184.6<size[2]<185.2,size
    # Normalized center of support and open back for fitting the butterfly backs.
    assert abs(float(ceramic[0][:,0].min()+ceramic[0][:,0].max()))<.003
    report=dict(asset=PROJECT_ID,mode=mode,app=bpy.app.version_string,local_size_mm=size.tolist(),
                component_meshes=len(a),screen_bores=30,ray_samples_per_bore=32,
                panel_min_solid_thickness_mm=min(quant),min_mounting_side_gap_mm=min(fits),
                max_mounting_side_gap_mm=max(fits),slot_centerline_floor_mm=floor,
                nominal_cork_preload_mm=pad_levels,
                note="Separate unbranded demonstration earrings are staged for the hero only and never exported.")
    data=json.dumps(report,indent=2,allow_nan=False)
    j=out/("audit-"+mode+".json")
    if not j.exists():
        with j.open("x",encoding="utf8") as f:f.write(data+"\n")
    print("H217 AUDIT PASS",data,flush=True)

def round_drop(x,y,z,rx,rz,r):
    v=[];f=[];n=56;sides=10
    for i in range(n):
        t=i*math.tau/n;c,h=math.cos(t),math.sin(t)
        for j in range(sides):
            a=j*math.tau/sides
            v.append((x+(rx+r*math.cos(a))*c,y+r*math.sin(a),z+(rz+r*math.cos(a))*h))
    for i in range(n):
        k=(i+1)%n
        for j in range(sides):
            l=(j+1)%sides
            f.append((i*sides+j,i*sides+l,k*sides+l,k*sides+j))
    return qs(v,f)

def witnesses():
    brass=mat("Temporary soft brushed gold post/ring",(.65,.423,.207),.24,.84,"none")
    bone=mat("Temporary oyster glass cabochon",(.620,.557,.461),.24,.07,"none")
    stone=mat("Temporary muted warm black teal stone",(.091,.151,.149),.31,.1,"none")
    for xc,zc,typ in [(-8.5,147.,0),(8.5,147.,0),(31.,121.,1),(51.,121.,1),(-51.,96.,2),(-31.,96.,2)]:
        c=wg(xc,zc);x,z=float(c[0]),float(c[1])
        sh=(( -7.00,1.1,1.1),(-6.90,2.7,2.55),(-5.87,3.20,3.03),(-4.50,3.20,3.03),
            (-3.75,2.94,2.81),(-3.42,2.18,2.0),(-3.35,.56,.56),(6.94,.56,.56),(7.20,.38,.38))
        if typ==2:
            sh=((-6.96,1.10,1.10),(-6.46,2.04,2.04),(-5.89,2.24,2.24),(-4.2,2.14,2.14),
                (-3.43,1.84,1.84),(-3.35,.55,.55),(6.9,.55,.55),(7.20,.38,.38))
        obj("Temporary stud position witness",spindle(sh,x,z),brass,True,"xz")
        if typ==0:
            p=((-8.52,.32,.29),(-8.35,1.35,1.30),(-7.99,2.16,2.01),(-7.40,2.64,2.51),
               (-6.91,2.69,2.56),(-6.72,2.63,2.50))
            obj("Temporary polished off-white cabochon",spindle(p,x,z),bone,True,"xz")
        elif typ==1:
            p=((-8.09,.85,.72),(-7.96,1.99,1.68),(-7.73,2.40,2.10),(-6.74,2.52,2.17))
            obj("Temporary sage-grey glass",spindle(p,x,z),stone,True,"xz")
        else:
            obj("Temporary slender gold drop",round_drop(x,-6.36,z-9.,4.35,7.01,.66),brass,True,"xz")

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="hero":witnesses()
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0,0,-.00005))
    stage=mat("STUDIO ONLY / dusky umber charcoal",(.019,.013,.018),.94,0.,"none")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    tex=n.new("ShaderNodeTexNoise");tx=n.new("ShaderNodeTexCoord");bp=n.new("ShaderNodeBump")
    tex.inputs["Scale"].default_value=1550.;tex.inputs["Detail"].default_value=2.
    bp.inputs["Strength"].default_value=.14;bp.inputs["Distance"].default_value=.00010
    l.new(tx.outputs["Object"],tex.inputs["Vector"]);l.new(tex.outputs["Fac"],bp.inputs["Height"])
    l.new(bp.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for name,pos,pow,a,b,color in (
        ("Side light across soft ceramic",(-.26,-.32,.36),35,.14,.33,(1.,.931,.855)),
        ("Whisper warm rear line",(.12,.19,.30),16,.123,.24,(1.,.919,.845)),
        ("Low cooler return",(.24,-.25,.145),10,.119,.278,(.873,.955,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=pow;d.size=a;d.size_y=b;d.color=color
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,0,.093))
    world=bpy.data.worlds.new("STUDIO ONLY / suspended soft ambient");world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.48,.45,.47,1)
    b.inputs["Strength"].default_value=.12
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.00055;d.clip_end=6
    if view=="hero":
        o.location=(.177,-.352,.213);aim(o,(0,0,.089));d.ortho_scale=.285
    else:
        o.location=(.184,-.223,.135);aim(o,(0,0,.048));d.ortho_scale=.185
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.10
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H217 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"));p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    out=a.project.resolve()/"assets"/"Studio"/PROJECT_ID/a.rev
    if a.task=="build":
        assert not a.mode and not a.view;build(out)
    elif a.task=="audit":
        assert a.mode and not a.view;audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
