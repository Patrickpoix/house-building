"""H326 narrow radial interdental brush with a vented reversible cover.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view filaments
-- render r01 --project <project> --format glb --view capped

A static oral-care scene asset. No actual tooth size, medical performance,
material suitability, brushing instruction or hygiene claim.
"""
import argparse
import json
from math import cos,pi,sin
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

ID="H326"
Z=.0060
YBASE=-.01775
MOUTH=-.0135
WIRELEN=.0193
BCOUNT=336
EXTY=.01495
M={}

def loft(rings,closed=False):
    n=len(rings[0]);v=sum(rings,[]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not closed:f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def profile(g,n=96,grit=0.):
    return loft([[(A*cos(a),y,Z+B*sin(a)+grit*max(0.,sin(a))**3)
                  for j in range(n) for a in (2*pi*j/n,)] for y,A,B in g])

def handle():
    return profile([(-.0181,.00069,.00069),(-.0169,.00158,.00158),(-.0148,.0036,.0026),
       (-.0127,.00555,.00415),(-.0107,.00596,.00432),(-.0076,.00612,.00451),
       (-.003,.00725,.00476),(.003,.00808,.00495),(.011,.00824,.00499),
       (.018,.00781,.00476),(.024,.00673,.00434),(.027,.00560,.00377),
       (.0318,.00543,.00366),(.03355,.00494,.0032),(.0346,.00421,.00264)])

def handle_insert(side):
    g=[(-.0058,.0032,.00285),(-.0044,.0046,.00339),(-.001,.00631,.00421),
       (.005,.00732,.00476),(.012,.00775,.00485),(.018,.00738,.00447),
       (.0235,.0058,.00352),(.026,.0037,.00268)]
    rr=[]
    for y,A,B in g:
        rr.append([(A*cos(a),y,Z+side*.00062+B*sin(a))
                  for j in range(96) for a in (2*pi*j/96,)])
    return loft(rr)

def axis(s,phase):
    a=2*pi*s/.00183+phase
    z=.00030*(s/WIRELEN)**2
    return np.array((.000137*cos(a),YBASE-s,Z+z+.000137*sin(a)))

def pipe(P,n,radii):
    P=np.asarray(P,dtype=float);rr=[]
    for i,p in enumerate(P):
        T=P[min(i+1,len(P)-1)]-P[max(0,i-1)];T/=np.linalg.norm(T)
        A=np.array((1.,0.,0.))-T*T[0]
        if np.linalg.norm(A)<.05:A=np.array((0.,1.,0.))-T*T[1]
        A/=np.linalg.norm(A);B=np.cross(T,A)
        rr.append([tuple(p+radii[i]*(cos(a)*A+sin(a)*B))
                   for j in range(n) for a in (2*pi*j/n,)])
    return loft(rr)

def wire(k):
    S=np.linspace(-.0010,WIRELEN,420)
    rad=[.000109 if s<WIRELEN-.00037 else .000109-.000065*((s-(WIRELEN-.00037))/.00037)**2 for s in S]
    return pipe([axis(s,k*pi) for s in S],12,rad)

def brush_points():
    gen=np.random.default_rng(306023)
    for k,s in enumerate(np.linspace(.00145,.01721,BCOUNT)):
        angle=2*pi*k*.61803398875+gen.uniform(-.16,.16)
        radial=np.array((cos(angle),0.,sin(angle)))
        tw=2*pi*s/.00183
        phase=0. if cos(angle-tw)>=0 else pi
        p=axis(s,phase)
        f=(s-.00145)/(.01721-.00145)
        length=(.00292-.00195*f**1.54)*gen.uniform(.90,1.13)
        d=np.array((0.,-1.,0.))
        c=gen.uniform(.00004,.00031)
        P=[p,p+.36*length*radial+c*.38*d,
           p+.76*length*radial+c*.85*d,p+length*radial+c*1.42*d]
        base=gen.uniform(.000032,.000058)
        yield P,[base,base*.94,base*.79,base*.32],phase

def bristles():
    v=[];f=[]
    for P,R,_ in brush_points():
        v0,f0=pipe(P,7,R);a=len(v);v.extend(v0)
        f.extend(tuple(a+i for i in J) for J in f0)
    return v,f

def cap():
    # Real cup with two series of side vents; the smallest lumens are
    # cut into both wall skins and bridged around each opening.
    n=96
    y=[-.0456,-.0452,-.0446,-.0436,-.0423,-.0412,-.0403,-.0395,-.0387,-.0378,
       -.0369,-.0360,-.0351,-.0341,-.0331,-.0320,-.0310,-.0295,-.0265,-.022,
       -.0179,-.0154,MOUTH]
    knot=[-.0456,-.043,-.040,-.031,-.020,MOUTH]
    u=[.0030,.00435,.00515,.00567,.00652,.00695]
    w=[.0031,.00407,.00468,.00504,.00537,.00557]
    v=[];f=[];D=len(y)
    for inside in (False,True):
        for i,Y in enumerate(y):
            A=float(np.interp(Y,knot,u));B=float(np.interp(Y,knot,w))
            d=.00091 if inside else 0.
            if inside and i<3:Y+=.00115*(1-i/3)
            v.extend(((A-d)*cos(t),Y,Z+(B-d)*sin(t)) for j in range(n) for t in (2*pi*j/n,))
    W=n*D
    lost={(i,j) for i in (7,8,12,13) for j in range(n)
          if min(abs(j-12.0),abs(j-44.0),abs(j-76.0))<4}
    for i in range(D-1):
        for j in range(n):
            if (i,j) in lost:continue
            k=(j+1)%n;r=(i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j)
            f.extend((r,tuple(q+W for q in reversed(r))))
            for name,(a,b) in zip(((i-1,j),(i,k),(i+1,j),(i,(j-1)%n)),zip(r,r[1:]+r[:1])):
                if name in lost:f.append((b,a,a+W,b+W))
    for j in range(n):
        s=(D-1)*n;a=s+j;b=s+(j+1)%n;f.append((a,b,b+W,a+W))
    f.extend((tuple(reversed(range(n))),tuple(W+j for j in range(n))))
    return v,f

def parts():
    return [
      ("H326 modern clay compact flattened handle",handle(),"stone"),
      ("H326 single matte fern thumb overmold",handle_insert(1),"sage"),
      ("H326 paired helical core strand A",wire(0),"coat"),
      ("H326 paired helical core strand B",wire(1),"coat"),
      ("H326 individual circumferential tapered bristles",bristles(),"floss"),
      ("H326 tea frost perforated dual-fit cap",cap(),"clear"),
    ]

def materials(out):
    for k,n,c,r,m in (
      ("stone","H326 breakfast stone hand grip",(.498,.319,.214),.51,.04),
      ("sage","H326 olive matte insert",(.220,.301,.224),.62,.02),
      ("coat","H326 warm dark wire coating",(.224,.186,.130),.41,.30),
      ("floss","H326 slightly flax fine filaments",(.648,.570,.442),.64,0.),
      ("clear","H326 tea frost travel cover",(.722,.596,.398),.18,0.)):
        q=bpy.data.materials.new(n);q.diffuse_color=(*c,1.);q.use_nodes=True
        b=q.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=q.diffuse_color
        b.inputs["Roughness"].default_value=r;b.inputs["Metallic"].default_value=m
        b.inputs["Specular IOR Level"].default_value=.32
        if k=="clear":
            b.inputs["IOR"].default_value=1.46;b.inputs["Transmission Weight"].default_value=.82
        if k=="floss":b.inputs["Sheen Weight"].default_value=.26
        M[k]=q
    T=out/"textures";T.mkdir()
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:];y=x.T
    A=.508+.024*np.sin(2*pi*(296*x+313*y))*np.sin(2*pi*(381*x-119*y))+.013*np.sin(2*pi*(601*x+321*y))
    B=.60+.038*np.sin(2*pi*(178*x+614*y))*np.sin(2*pi*(399*x-531*y))
    for k,n,a in (("stone","H326 satin mold micro texture",A),("sage","H326 thumb elastomer surface",B)):
        im=image_from_values(n,a,T/(k+".png"),"Non-Color")
        nt=M[k].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Measured material projection")
    for p in d.polygons:
        p.use_smooth=(len(p.vertices)==4)
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.51+x/.024+.49*z,.53+y/.103)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*g) for g in parts()]
    o[0]["reference"]="TePe Original manufacturer product overview and Curaprox CPS Prime visual references for axial wire and a tiny radial brush. Original ceramic-colored holder, twin helical core and vented fitted cover."
    o[0]["scope"]="No actual device fit, medical, material, size-grading, hygiene, biocompatibility or cleaning claims."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H326 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=6:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def tree(o,override=None):
    x=o.matrix_world if override is None else override
    return BVHTree.FromPolygons([x@p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def extension():
    return Matrix.Translation((0.,EXTY,2*Z))@Matrix.Rotation(pi,4,"X")

def audit(out,fmt):
    sc,obs=load(out,fmt);n=0;detached_filament_meshes=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-15 for p in bm.faces):
            raise ValueError(f"non-solid component {name}")
        if "tapered bristles" in name:
            unseen=set(bm.verts)
            while unseen:
                start=unseen.pop();stack=[start];count=1
                while stack:
                    v=stack.pop()
                    for edge in v.link_edges:
                        w=edge.other_vert(v)
                        if w in unseen:
                            unseen.remove(w);stack.append(w);count+=1
                if count!=28:raise ValueError(f"unexpected reconstructed filament vertices {count}")
                detached_filament_meshes+=1
            if detached_filament_meshes!=BCOUNT:raise ValueError("lost distinct closed bristle pieces")
        n+=len(bm.verts);bm.free()
    V=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(V,axis=0)*1e3
    if not (16<dim[0]<18 and 79<dim[1]<82 and 10<dim[2]<12):
        raise ValueError(f"unexpected transport dimensions {dim}")
    get=lambda s:next(o for k,o in obs.items() if s in k)
    H=tree(get("compact flattened"));K=tree(get("perforated dual"));F=tree(get("tapered bristles"))
    WA,WB=[tree(get("core strand "+n)) for n in ("A","B")]
    root=0;give=[]
    for j,(P,R,p) in enumerate(brush_points()):
        d=(P[1]-P[0]);d/=np.linalg.norm(d)
        B=WA if p==0 else WB
        k,_,_,r=B.ray_cast(P[0],d,.00019)
        side=np.cross(d,(0.,1.,0.));side/=np.linalg.norm(side)
        q,_,_,w=F.ray_cast(P[0]+.55*(P[1]-P[0]),side,.00011)
        if k is None or q is None or not .000071<r<.000147 or not .000013<w<.000061:
            raise ValueError(f"actual micro-bristle root not attached in mesh sample {j,r,w}")
        root+=1;give.append(r)
    if len(get("tapered bristles").data.vertices)<BCOUNT*28*.98:
        raise ValueError("individual brush micro-filaments lost")
    cross=[len(K.overlap(T)) for T in (F,WA,WB,H)]
    if any(cross):
        raise ValueError(f"fitted cover hits its micro head {cross}")
    # Opposite-end fit is verified with a true coordinate transform, not
    # a second case model, and does not include a claim of snap force.
    cap_o=get("perforated dual")
    E=tree(cap_o,extension()@cap_o.matrix_world)
    ext=len(E.overlap(H))
    if ext:raise ValueError(f"actual cap does not fit other end {ext}")
    passages=0;guards=0
    for y in (-.0386,-.03495):
        for b in (12,44,76):
            t=2*pi*b/96.;d=(cos(t),0.,sin(t))
            if K.ray_cast((0.,y,Z),d,.009)[0] is not None:
                raise ValueError("actual anti-condensation slots not pierced")
            passages+=1
    for y in (-.041,-.0311,-.027,-.0193):
        for b in (7,36,65):
            t=2*pi*b/96.
            if K.ray_cast((0.,y,Z),(cos(t),0.,sin(t)),.01)[0] is None:
                raise ValueError("stiffening shell around open slots lost")
            guards+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        opt=next(m for m in d["materials"] if "tea frost" in m["name"])
        if len(d.get("images",[]))!=2 or any("bufferView" not in i for i in d["images"]) or opt.get(
           "extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0.)<.80:
            raise ValueError("portable optical cap or soft finish absent")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
                individual_reconstructed_closed_filaments=detached_filament_meshes,
                individual_wire_root_real_rays=root,minimum_measured_wire_sleeve_root_mm=round(min(give)*1e3,4),
                true_cap_vents=passages,supporting_closed_shell_rays=guards,
                cap_solid_collision_closed=sum(cross),cap_solid_collision_extension=ext,
                only_static_geometry_no_oral_care_claim=True)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.100,.075,.063,1.)
    cap=next(o for n,o in obs.items() if "perforated dual" in n)
    bottom=min((cap.matrix_world @ p.co).z for p in cap.data.vertices)
    if view in ("hero","filaments"):
        cap.matrix_world=Matrix.Translation((.019,.034,-bottom+.00075) if view=="hero" else (.100,.100,0.))@cap.matrix_world
    elif view=="extension":
        cap.matrix_world=extension()@cap.matrix_world
    stage.location.z=.00065
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.31
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.242,.216,.196,1.)
    bg.inputs["Strength"].default_value=.17
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.087,-.080,.103);o.data.energy=4.9;o.data.size=.090;o.data.size_y=.041
        elif o.location.y>0:
            o.location=(.074,.054,.079);o.data.energy=3.4;o.data.size=.078;o.data.size_y=.019
        else:
            o.location=(.067,-.063,.068);o.data.energy=.9;o.data.size=.058;o.data.size_y=.042
        orient(o,(.002,-.029 if view=="filaments" else -.004,.007))
    loc={
      "hero":((.068,-.096,.083),(.006,-.001,.007),.109),
      "filaments":((.037,-.060,.034),(.000,-.026,.0069),.0365),
      "capped":((.076,-.087,.077),(.000,-.006,.0065),.114),
      "extension":((.069,-.089,.078),(.000,.003,.0070),.121),
    }
    p,q,s=loc[view];cam.location=p;orient(cam,q)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=6
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","filaments","capped","extension"),default="hero")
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
