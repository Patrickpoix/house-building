"""H325 double-grip manual tongue scraper with an open, rounded steel arc.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view edge
-- render r01 --project <project> --format glb --view counter

Static countertop asset only. No dental, material safety or cleaning claims.
The counter view can show the original A156 brush, imported read-only for
scale, and never included in either exported deliverable.
"""
import argparse
import json
from math import cos,exp,pi,sin
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H325"
M={}

def C(t):
    u=abs(t);s=-1. if t<0. else 1.
    if u<=.5:
        a=u*pi
        return np.array((s*.0303*sin(a),-.020-.035*cos(a),.0071+.00172*cos(a)**2))
    a=(u-.5)/.5
    return np.array((s*(.0303+.00755*a*a),-.020+.092*a,
                    .00710+.00022*sin(pi*a)-.00117*a*a))

def frame(t):
    p=C(t)
    h=C(t+.00005)-C(t-.00005);h[2]=0.;h/=np.linalg.norm(h)
    return p,np.array((-h[1],h[0],0.))

def loft(rings,close=False):
    v=sum(rings,[]);n=len(rings[0]);f=[]
    for i in range(len(rings) if close else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def ring(t,A,B,N=64,band=0.,foot=False):
    p,u=frame(t);r=[]
    for j in range(N):
        q=2*pi*j/N;Z=B*sin(q);x=A*cos(q)
        if foot:Z=max(-.00370,Z)
        # Flat and lightly ribbed grip, leaving the lower surface smooth.
        Z+=band*max(0.,sin(q))**5
        r.append(tuple(p+u*x+np.array((0.,0.,Z))))
    return r

def steel_size(t):
    f=max(0.,1.-(abs(t)/.51)**2)**2
    # Smooth, intentionally blunt elliptical contact cross section.
    A=.00147+.00106*f
    B=.00144+.00178*f
    return A,B

def steel():
    ts=np.linspace(-.974,.974,292)
    return loft([ring(t,*steel_size(t),N=80) for t in ts])

def grip(side):
    outer=[]
    U=np.linspace(1.012,.626,93)
    span=(.626,.650,.710,.786,.866,.935,.975,1.012)
    xp=(.0020,.00312,.00490,.00535,.00493,.00485,.00445,.00348)
    zp=(.00180,.00263,.00389,.00435,.00429,.0040,.00366,.00310)
    for t in U:
        a=float(np.interp(t,span,xp));b=float(np.interp(t,span,zp))
        amp=.00026*max(0.,1.-((t-.807)/.095)**4)
        ripple=amp*(.5+.5*cos((t-.71)*2*pi*51))**3
        outer.append(ring(side*t,a,b,band=ripple,foot=True))
    for t,r1,r2 in ((.626,.00177,.00168),(.634,.00175,.00168),
                   (.682,.00175,.00168),(.764,.00175,.00168),
                   (.851,.00175,.00168),(.939,.00175,.00168),(.986,.00175,.00168),
                   (1.003,.00170,.00164)):
        outer.append(ring(side*t,r1,r2))
    return loft(outer)

def collar(side):
    sections=((.610,.00163,.00155),(.610,.00189,.00182),(.615,.00280,.00263),
              (.624,.00294,.00268),(.632,.0022,.00203),(.633,.00166,.00156))
    return loft([ring(side*t,a,b) for t,a,b in sections],True)

def parts():
    return [
      ("H325 continuous rolled blunt arc and arms",steel(),"metal"),
      ("H325 left molded muted fern grip",grip(-1),"sage"),
      ("H325 right molded muted fern grip",grip(1),"sage"),
      ("H325 left satin biscuit grip ferrule",collar(-1),"trim"),
      ("H325 right satin biscuit grip ferrule",collar(1),"trim"),
    ]

def materials(out):
    for k,n,c,r,met in (
      ("metal","H325 champagne inoxidable satin",(.502,.430,.328),.37,.78),
      ("sage","H325 mat pine-sage overmold",(.172,.258,.194),.55,.05),
      ("trim","H325 warmer champagne collar",(.434,.344,.234),.42,.61)):
        m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Metallic"].default_value=met;p.inputs["Roughness"].default_value=r
        p.inputs["Specular IOR Level"].default_value=.34;M[k]=m
    tex=out/"textures";tex.mkdir()
    X=np.linspace(0,1,2048,dtype=np.float32)[None,:];Y=X.T
    a=.369+.046*np.sin(2*pi*(622*X+.19*np.sin(24*Y)))+.013*np.sin(2*pi*(864*X+33*Y))
    b=.554+.028*np.sin(2*pi*(318*X+243*Y))*np.sin(2*pi*(218*X-317*Y))+.011*np.sin(2*pi*(477*X+350*Y))
    for k,n,v in (("metal","H325 arc longitudinal brushing",a),("sage","H325 silicone speckled pore",b)):
        im=image_from_values(n,v,tex/(k+".png"),"Non-Color")
        nt=M[k].node_tree;texnode=nt.nodes.new("ShaderNodeTexImage");texnode.image=im
        nt.links.new(texnode.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update()
    d.materials.append(M[k]);uv=d.uv_layers.new(name="Arced finish projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.49+x/.09+.7*z*p.normal.x,.5+y/.15+.4*z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*g) for g in parts()]
    o[0]["reference"]="DrTung's U shape and BIOWITEL two-handle rounded scraper morphology. Original broad arched cross section, satin steel appearance, sage grip sleeves and smooth ferrules."
    o[0]["scope"]="Nonfunctional scene geometry. No oral hygiene, cleaning, safety, material, force or clinical claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H325 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=5:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"non-solid component {name}")
        n+=len(bm.verts);bm.free()
    v=np.array([tuple(o.matrix_world @ p.co) for o in obs.values() for p in o.data.vertices])
    dim=np.ptp(v,axis=0)*1e3
    if not (80<dim[0]<86 and 128<dim[1]<135 and 8<dim[2]<12):
        raise ValueError(f"dimensions are unexpected {dim}")
    get=lambda k:next(o for n,o in obs.items() if k in n)
    O=tree(get("blunt arc"));all_t=[];all_w=[];all_h=[]
    for t in np.linspace(-.373,.373,27):
        p,d=frame(float(t))
        for R,k in ((d,"w"),(np.array((0.,0.,1.)),"h")):
            x=O.ray_cast(p+.011*R,-R,.023)[0]
            y=O.ray_cast(p-.011*R,R,.023)[0]
            if x is None or y is None:raise ValueError(f"real continuous arc missing at {t,k}")
            m=sum((x[j]-y[j])*R[j] for j in range(3))
            if not .0033<m<.00655:raise ValueError(f"bad rounded arc section {t,k,m}")
            (all_w if k=="w" else all_h).append(m)
        a=.00079
        b=O.ray_cast(p+a*d+np.array((0.,0.,.010)),(0,0,-1),.015)[0]
        c=O.ray_cast(p-a*d+np.array((0.,0.,.010)),(0,0,-1),.015)[0]
        q=O.ray_cast(p+np.array((0.,0.,.010)),(0,0,-1),.015)[0]
        if any(v is None for v in (b,c,q)) or not .00013<q.z-(b.z+c.z)*.5<.00026:
            raise ValueError("rounded lip is not a continuous bowed surface")
        all_t.append(q.z-(b.z+c.z)*.5)
    hand=[]
    for s,side in ((-1,"left"),(1,"right")):
        G=tree(get(side+" molded"));F=tree(get(side+" satin"))
        for t in (.69,.737,.791,.845,.906,.951):
            p,d=frame(s*t)
            for V in (d,-d,np.array((0.,0.,1.)),np.array((0.,0.,-1.))):
                h,_,_,r=G.ray_cast(p,V,.009)
                q,_,_,k=O.ray_cast(p,V,.009)
                if any(v is None for v in (h,q)) or not .00016<r-k<.0004:
                    raise ValueError(f"usable overmold insert-bore space not present {side,t,r,k}")
                hand.append(r-k)
        p,d=frame(s*.620)
        for R in (d,-d,np.array((0.,0.,1.)),np.array((0.,0.,-1.))):
            if F.ray_cast(p,R,.005)[0] is None:raise ValueError("ferrule face absent")
    openpass=0
    for y in np.linspace(-.028,.063,10):
        for x in (-.011,0.,.011):
            if any(t.ray_cast((x,float(y),.020),(0,0,-1),.025)[0] is not None for t in
                   (O,tree(get("left molded")),tree(get("right molded")))):
                raise ValueError("negative space between the two actual arms is blocked")
            openpass+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as file:
            magic,ver,total,size,typ=struct.unpack("<4sIIII",file.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(file.read(size))
        if len(d.get("images",[]))!=2 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("portable brushed steel or matte grip finish missing")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
           continuous_blunt_arc_sections=len(all_w),rounded_contact_crown_samples=len(all_t),
           center_crown_roll_mm=round(all_t[len(all_t)//2]*1e3,4),
           closed_grip_bore_probes=len(hand),min_fitted_repeat_grip_radial_gap_mm=round(min(hand)*1e3,4),
           open_U_negative_space_probes=openpass,no_hygiene_safety_or_force_claim=True)

def reference_brush(project,ground):
    p=project/"assets"/"A156"/"A156.glb"
    if not p.is_file():raise FileNotFoundError(p)
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    o=[o for o in bpy.context.scene.objects if o not in before]
    R=Matrix.Rotation(-.13,4,"Z")
    z=min((R @ q.matrix_world @ v.co).z for q in o if q.type=="MESH" for v in q.data.vertices)
    T=Matrix.Translation((.076,.015,ground-z))@R
    for q in o:
        if q.parent not in o:q.matrix_world=T@q.matrix_world

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,ob=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in ob.values())
    ground=min((o.matrix_world @ p.co).z for o in ob.values() for p in o.data.vertices)
    stage.location.z=ground-.00003
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.122,.088,.065,1.)
    if view=="counter":reference_brush(project,ground)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.42
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.243,.214,.194,1.)
    bg.inputs["Strength"].default_value=.17
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.139,-.121,.165);o.data.energy=11.2;o.data.size=.182;o.data.size_y=.061
        elif o.location.y>0:
            o.location=(.113,.145,.132);o.data.energy=9.;o.data.size=.167;o.data.size_y=.028
        else:
            o.location=(.119,-.115,.089);o.data.energy=2.1;o.data.size=.10;o.data.size_y=.075
        orient(o,(0.,-.025 if view=="edge" else .003,.006))
    setups={
      "hero":((.139,-.159,.164),(.001,.006,.006),.192),
      "edge":((.090,-.093,.046),(.000,-.041,.010),.079),
      "counter":((.129,-.131,.227),(.031,.008,.006),.225),
    }
    a,t,s=setups[view];cam.location=a;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","edge","counter"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,p,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
