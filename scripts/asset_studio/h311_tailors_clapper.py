"""H311 uncoated beech tailor's seam clapper, not an iron rest or cutting board.

Local build: -- build r01 --project <actual root>
Camera proof: -- render r01 --project <root> --view hero|grip|use
Use --format glb to inspect the actual reimported asset. The sample fabric is a
temporary render prop, never packaged. Geometry exercise only, no applied heat,
pressure or finishing-bench certification.
"""
import argparse
import json
from math import cos, exp, pi, sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H311"
M={}

# Milling cross section: continuous working flat, softened lower edges,
# side flanks and lightly crowned upper end over the hand recess.
# First coordinates are normalized half-width (dimensionless), second are Z metres.
PROFILE=np.array([
 (-.54,0.),(-.25,0.),(0.,0.),(.25,0.),(.54,0.),(.73,0.),
 (.86,.0001),(.926,.00065),(.973,.0017),(.996,.0031),(1.,.0053),
 (1.,.010),(1.,.016),(1.,.023),(1.,.030),(.99,.0343),(.974,.0371),
 (.941,.0396),(.887,.0412),(.810,.0424),(.67,.0433),(.44,.044),
 (.19,.0443),(0.,.04435),(-.19,.0443),(-.44,.044),(-.67,.0433),
 (-.810,.0424),(-.887,.0412),(-.941,.0396),(-.974,.0371),(-.99,.0343),
 (-1.,.030),(-1.,.023),(-1.,.016),(-1.,.010),(-1.,.0053),
 (-.996,.0031),(-.973,.0017),(-.926,.00065),(-.86,.0001),(-.73,0.),
],dtype=float)

def pbr(key,name,col,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Specular IOR Level"].default_value=.25
    M[key]=m
    return p

def material_maps(out):
    pbr("long","H311 warm steamed-beech longitudinal grain",(.508,.339,.202),.60)
    pbr("end","H311 raw beech end grain",(.457,.292,.158),.67)
    tex=out/"textures";tex.mkdir()
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    y=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    grain_x=x+.017*np.sin(2*pi*(y*1.09+x*.8))+.007*np.sin(2*pi*(y*3.41-x*.19))
    G=.054*np.cos(2*pi*(grain_x*9.+.17*np.sin(y*9.)))+.018*np.cos(2*pi*grain_x*93.5)+.011*np.sin(2*pi*grain_x*254.2)
    G+=.012*np.cos(2*pi*(x*32.-y*18.))
    # Speckle only the wood rays, never dirt, burns or stains.
    rays=np.cos(2*pi*(149.4*x+1.24*y))**18*np.cos(2*pi*(47.7*y+2.8*x))**16
    G-=.014*rays
    r=np.sqrt(((x+.26)*.86)**2+((y+.83)*.51)**2)
    rings=.045*np.cos(2*pi*(r*10.6+.13*np.sin(9*x+3*y)))+.016*np.cos(2*pi*(r*34.6+.10*np.cos(10*y)))
    R=.009*np.cos(2*pi*(239*x+.49*np.cos(59*y)))*np.cos(2*pi*(197*y-.47*x))
    end=rings+R
    for key,g,tint in (("long",G,(.527,.355,.214)),("end",end,(.490,.317,.169))):
        rgb=np.clip(np.array(tint,dtype=np.float32)[None,None,:]+g[:,:,None]
                    *np.array([.89,.74,.56],dtype=np.float32),0,1)
        rough=np.clip(.63-.34*g,.55,.72) if key=="long" else np.clip(.67-.35*g,.55,.76)
        nt=M[key].node_tree;p=nt.nodes["Principled BSDF"]
        for label,arr,cs,socket in (("base",rgb,"sRGB","Base Color"),("rough",rough,"Non-Color","Roughness")):
            im=image_from_values(f"H311 {key} grain {label}",arr,tex/f"H311_{key}_{label}.png",cs)
            nd=nt.nodes.new("ShaderNodeTexImage");nd.image=im
            nt.links.new(nd.outputs["Color"],p.inputs[socket])

def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

def y_width(y):
    w=.0262+.0080*smooth((y+.098)/.196)
    r=.0148
    u=max(0.,min(1.,(abs(y)-(.121-r))/r))
    return w-r*(1.-sqrt(max(0.,1.-u*u)))

def ring_section():
    # Hermite interpolation between guide points in physical arc length.
    # Component-wise monotonic tangents preserve the exact sole plane.
    C=np.vstack((PROFILE,PROFILE[0]))
    P=C.copy();P[:,0]*=.032
    dl=np.linalg.norm(np.diff(P,axis=0),axis=1)
    v=np.diff(C,axis=0)/dl[:,None]
    grads=np.zeros_like(C)
    for i in range(len(PROFILE)):
        lo,hi=v[i-1],v[i]
        yes=(lo*hi)>0
        if np.any(yes):
            grads[i,yes]=2/(1/lo[yes]+1/hi[yes])
    grads[-1]=grads[0]
    p=[]
    for i,d in enumerate(dl):
        cuts=max(2,int(np.ceil(d/.0011)))
        for j in range(cuts):
            t=j/cuts
            p.append((2*t**3-3*t*t+1)*C[i]+(t**3-2*t*t+t)*d*grads[i]
                     +(-2*t**3+3*t*t)*C[i+1]+(t**3-t*t)*d*grads[i+1])
    return np.asarray(p)

def form():
    L=.121
    # Dense samples around the rounded plan-view end, softened planar end face.
    Y=np.unique(np.r_[np.linspace(-L,L,171),-L+.013*(1.-np.cos(np.linspace(0,pi/2,19))),
                         L-.013*(1.-np.cos(np.linspace(0,pi/2,19)))])
    sect=ring_section()
    n=len(sect)
    V=[]
    for yi,y in enumerate(Y):
        w=y_width(float(y))
        end_blend=smooth((L-abs(y))/.0038)
        for x,z in sect:
            d=.00535*exp(-((z-.0241)/.0065)**2)*smooth((.092-abs(y+.002))/.022)
            xw=w*x-np.sign(x)*d*smooth((abs(x)-.71)/.25)
            cx=xw*(.955+.045*end_blend)
            zz=z+(.0016-.0032*z/.04435)*(1.-end_blend)*.43
            V.append((float(cx),float(y),float(zz)))
    F=[]
    for i in range(len(Y)-1):
        for j in range(n):
            k=(j+1)%n;F.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    a=len(V);V.extend([tuple(np.mean(V[:n],axis=0)),tuple(np.mean(V[-n:],axis=0))])
    F.extend((a,(j+1)%n,j) for j in range(n))
    F.extend((a+1,(len(Y)-1)*n+j,(len(Y)-1)*n+(j+1)%n) for j in range(n))
    return V,F

def mesh(name,v,f,keys,wood=False):
    p=np.array(v)
    a,b,c=np.swapaxes(p[np.array([(q[0],i,j) for q in f for i,j in zip(q[1:-1],q[2:])])],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:f=[tuple(reversed(q)) for q in f]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    for key in keys:me.materials.append(M[key])
    uv=me.uv_layers.new(name="Directional wood-cut atlas")
    for p in me.polygons:
        cross=wood and abs(p.normal.y)>.72
        p.material_index=int(cross)
        p.use_smooth=len(p.vertices)==4
        for i in p.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co
            if cross:q=(.5+x/.085,.10+z/.054)
            elif abs(p.normal.x)>.72:q=(.49+z/.061,.5+y/.264)
            else:q=(.5+x/.084,.5+y/.264)
            uv.data[i].uv=q
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    material_maps(out)
    v,f=form();o=mesh("One-piece solid beech tailor clapper",v,f,("long","end"),True)
    o["references"]="Tailor's Press original beech clapper official 25 x 9 x 5 cm; Riley Blake hardwood clapper for known scale and seam-setting function."
    o["scope"]="Passive flat seam-setting clapper. No heating element, electrical function, cookware, or practical fabric treatment outcome modeled."
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        rep=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(rep,indent=2)+"\n",encoding="utf8")
        print("H311 "+fmt+" "+json.dumps(rep),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=="MESH"]
    if len(obs)!=1:raise ValueError("expected one solid hardwood tool")
    return sc,obs[0]

def audit(out,fmt):
    sc,o=load(out,fmt);bpy.context.view_layer.update()
    me=o.data;bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    if any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1e-14 for p in bm.faces) or bm.calc_volume(signed=True)<=0 or not me.uv_layers.active:
        raise ValueError("tool not a closed valid part")
    vol=bm.calc_volume();num=len(bm.verts);bm.free()
    pts=[o.matrix_world @ p.co for p in me.vertices]
    a=np.asarray(pts);dims=np.ptp(a,axis=0)*1000
    if not (64<dims[0]<71 and 240<dims[1]<245 and 43<dims[2]<46) or abs(a[:,2].min())>2e-5:
        raise ValueError(f"sole plane or dimensions {dims}")
    bvh=BVHTree.FromPolygons(pts,[tuple(p.vertices) for p in me.polygons])
    flat=[]
    for y in np.linspace(-.098,.095,21):
        for x in np.linspace(-.020,.020,9):
            h=bvh.ray_cast((float(x),float(y),-.012),(0,0,1))[0]
            if h is None:raise ValueError("missing pressing face region")
            flat.append(h.z)
    if max(flat)-min(flat)>2e-5:
        raise ValueError("pressing underside is not flat")
    depress=[]
    for sign in (-1,1):
        for y in np.linspace(-.065,.064,11):
            values=[]
            for z in (.010,.0241,.034):
                q=bvh.ray_cast((sign*.06,float(y),z),(-sign,0,0))[0]
                if q is None:raise ValueError("lost finger recess cross-section")
                values.append(abs(q.x))
            depress.append(.5*(values[0]+values[2])-values[1])
    if min(depress)<.0031 or max(depress)>.006:
        raise ValueError("actual finger-groove relief missing")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=p.stat().st_size:raise ValueError("bad GLB header")
            d=json.loads(fp.read(n))
        if len(d["materials"])!=2 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("long grain and end grain must travel with the GLB")
        for m in d["materials"]:
            if not {"baseColorTexture","metallicRoughnessTexture"}<=m["pbrMetallicRoughness"].keys():
                raise ValueError("incomplete portable wood surface")
    return dict(format=fmt,dimensions_mm=dims.round(3).tolist(),solid_vertices=num,
                solid_mm3=round(vol*1e9,3),flat_sole_rays=len(flat),measured_sole_range_mm=round((max(flat)-min(flat))*1000,4),
                grip_rays=len(depress)*3,genuine_bilateral_groove_depth_mm=[round(min(depress)*1000,3),round(max(depress)*1000,3)],
                outcome="physical geometry only, not a moisture removal, pressure or cooldown test")

def swatch():
    p=pbr("demo","Temporary warm charcoal twill seam sample",(.121,.159,.166),.83)
    p.inputs["Sheen Weight"].default_value=.28
    pbr("demo2","Temporary dark edge and thread",(.069,.105,.111),.87)
    nx,ny=66,92
    v=[];f=[]
    for i,x in enumerate(np.linspace(-.119,.115,nx)):
        for j,y in enumerate(np.linspace(-.175,.172,ny)):
            z=.0007+.0006*exp(-((x+.003)/.0033)**2)
            z+=.0018*(abs(x)/.119)**6*(.45+.55*cos(y*23)**2)
            v.append((float(x),float(y),z))
    for i in range(nx-1):
        for j in range(ny-1):
            a=i*ny+j;b=(i+1)*ny+j
            f.append((a,b,b+1,a+1))
    o=mesh("Temporary two-panel pressed sample",v,f,("demo",))
    m=o.modifiers.new("Twill thickness","SOLIDIFY");m.thickness=.00066
    # Two closely spaced actual rows run out from beneath the clapper.
    for sign in (-1,1):
        for j in range(43):
            y=-.164+j*.0076;x=-.003+sign*.00315
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=4,radius=1.,location=(x,y,.0013))
            o=bpy.context.object;o.name="Temporary straight stitch";o.scale=(.00019,.00188,.00015)
            o.data.materials.append(M["demo2"])

def render(out,fmt,view,size,spp):
    dest=out/f"{fmt}-{view}-{size}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,o=load(out,fmt);cam=studio(sc)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None"
    sc.view_settings.exposure=-1.14
    bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.247,.223,.198,1.);bg.inputs["Strength"].default_value=.20
    for ob in list(sc.objects):
        if ob.type=="LIGHT":
            if ob.location.x<0:
                ob.location=(-.175,-.214,.222);ob.data.energy=12.0;ob.data.size=.173;ob.data.size_y=.083
            elif ob.location.y>0:
                ob.location=(.155,.164,.143);ob.data.energy=7.0;ob.data.size=.150;ob.data.size_y=.048
            else:
                ob.location=(.072,-.21,.131);ob.data.energy=1.4;ob.data.size=.127;ob.data.size_y=.132
            orient(ob,(0,0,.020))
        elif ob.type=="MESH" and ob!=o:
            ob.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.137,.110,.088,1.)
    if view=="use":
        swatch()
        o.location.z+=.00148
    opts=dict(hero=((.215,-.277,.191),(0,-.008,.019),.298),
              grip=((.175,-.130,.076),(.024,-.054,.025),.183),
              use=((.243,-.297,.262),(0,-.004,.012),.380))
    loc,ang,scale=opts[view]
    cam.location=loc;orient(cam,ang);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=size;sc.render.resolution_y=int(size*.84)
    sc.cycles.samples=spp;sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","grip","use"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
