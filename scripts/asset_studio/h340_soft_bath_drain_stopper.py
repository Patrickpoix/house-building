"""H340 soft bath drain stopper with real folding D-ring and flared soft skirt.
Visual product type references: Danco rubber tub stoppers and OXO Tub Stopper.
Original sage elastomer form and warm satin lift hardware. H336 is an existing
read-only display/fit fixture; it is never part of the H340 export. No real
pressure, seal, retention, thermal, chemical or universal compatibility tests.
"""
from math import cos,pi,sin
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio
from h336_freestanding_soaking_bathtub import DX,DY

ID="H340"
N=160
AY=-.0028
AZ=.0319
M={}
STAGES=(0.,19.,42.,62.,81.,92.)
def sp(x,p):
    return np.sign(x)*abs(x)**p

def loft(A,closed=False):
    n=len(A[0]);k=len(A);v=[tuple(p) for row in A for p in row]
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
         for i in range(k if closed else k-1) for j in range(n)]
    if not closed:f.extend((tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))))
    return v,f

def softplug():
    P=[(.0049,.00055),(.01391,.00057),(.01927,.00064),(.02078,.00115),(.02169,.00216),
       (.02195,.00323),(.02225,.00412),(.02286,.00483),(.02304,.00542),
       (.02291,.00574),(.02265,.00611),(.02280,.00681),(.02316,.00761),
       (.02362,.00845),(.02366,.00912),(.02345,.00952),(.02354,.01008),
       (.02371,.01053),(.02444,.01118),(.02583,.01152),(.02749,.01253),
       (.02956,.01365),(.03164,.01460),(.03419,.01537),(.03627,.01592),
       (.03803,.01646),(.03883,.01708),(.03901,.01770),(.03888,.01824),
       (.03843,.01865),(.03760,.01888),(.03594,.01914),(.03312,.01942),
       (.03063,.01968),(.02691,.01997),(.02530,.02029),(.02501,.02027),
       (.02454,.02017),(.02403,.02020),(.02356,.02036),(.02090,.02085),
       (.01701,.02190),(.01235,.02268),(.00705,.02294),(.00273,.02308)]
    Q=[]
    for r,z in P:
        k0=.64+.36*min(1.,r/.026)
        Q.append([((r+.00008*sin(4*t)*k0)*cos(t),(r+.00008*sin(4*t)*k0)*sin(t),
                   z+.000031*cos(7*t)*k0) for j in range(N) for t in (2*pi*j/N,)])
    return loft(Q)

def couch():
    P=[(.00993,.0072,.02061),(.01086,.00788,.02104),(.01113,.00814,.02173),
       (.01104,.00810,.0225),(.01057,.00766,.02325),(.00913,.00666,.02424),
       (.00788,.00594,.02515),(.00675,.00505,.02591),(.00475,.00395,.02622)]
    return loft([[(a*sp(cos(t),.64),AY+b*sp(sin(t),.67),z-.0011*sin(t)**2)
                  for j in range(112) for t in (j*2*pi/112,)] for a,b,z in P])

def tunnel():
    # Real open-ended brass-like hinge sleeve, beneath the lower wire of the
    # lift ring. Its inner wall, flange and round lip are continuous one mesh.
    p=[(-.00695,.00206),(-.00658,.00215),(.00657,.00215),(.00698,.00208),
       (.00723,.00235),(.00736,.00335),(.00710,.00490),(.00640,.00561),
       (.00546,.00585),(-.00547,.00585),(-.00644,.00559),(-.00711,.00491),
       (-.00734,.00336),(-.00723,.00237)]
    return loft([[(x,AY+r*cos(t),AZ+r*sin(t)) for j in range(96) for t in (j*2*pi/96,)] for x,r in p],True)

def corners(Q,a=.235,k=12):
    oo=[]
    for i,b in enumerate(Q):
        p=Q[i-1];c=Q[(i+1)%len(Q)]
        oo.extend((b[0]+a*((1-t)**2*(p[0]-b[0])+t*t*(c[0]-b[0])),
          b[1]+a*((1-t)**2*(p[1]-b[1])+t*t*(c[1]-b[1]))) for t in np.linspace(0.,1.,k))
    return oo

def drape_ring():
    s=((-0.0139,0.),(.0139,0.),(.01792,.0043),(.01921,.0102),
       (.01795,.01939),(.01389,.02625),(.00842,.02969),(-.00796,.02969),
       (-.01383,.02617),(-.01801,.01925),(-.01925,.01003),(-.01787,.00431))
    R=corners(s,.253,12)
    P=np.array([(x,AY,AZ+z) for x,z in R])
    X=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);X/=np.linalg.norm(X,axis=1)[:,None]
    U=np.broadcast_to((0.,1.,0.),X.shape)
    Q=np.cross(X,U)
    rr=.00137+.00033*np.clip((P[:,2]-AZ)/.017,0.,1.)
    V=[]
    for j,(p,r,u,w) in enumerate(zip(P,rr,U,Q)):
        V.append([p+r*(.91*u*cos(t)+w*sin(t)) for n in range(18) for t in (2*pi*n/18,)])
    return loft(V,True)

def parts():
    return [(ID+" tapered soft bath plug with shaped contact skirt",softplug(),"moss"),
       (ID+" contrasting squashed soft collar overmold",couch(),"deep"),
       (ID+" straight-bore actual metal lift hinge tunnel",tunnel(),"bronze"),
       (ID+" folding D shaped solid pull eye",drape_ring(),"bronze")]

def materials(out):
    for k,n,c,r,m in (
       ("moss","smoked sap green elastomer matte",(.205,.299,.216),.67,.025),
       ("deep","muted fern flexible anchor piece",(.143,.219,.142),.71,.02),
       ("bronze","subtle old satin champagne treated metal",(.435,.264,.127),.41,.73)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        P=q.node_tree.nodes["Principled BSDF"];P.inputs["Base Color"].default_value=q.diffuse_color
        P.inputs["Roughness"].default_value=r;P.inputs["Metallic"].default_value=m
        P.inputs["Specular IOR Level"].default_value=.31
        M[k]=q
    d=out/"textures";d.mkdir()
    U=np.linspace(0,1,1024,dtype=np.float32)[None,:];V=U.T
    s=np.sin(2*pi*(277*U+287*V))*np.cos(2*pi*(313*U-251*V))
    c=np.sin(2*pi*(407*U+431*V))*np.cos(2*pi*(451*V-247*U))
    B=image_from_values(ID+" fine moulded elastomer roughness",.663+.034*s+.041*c,d/"molded-softer-rough.png","Non-Color")
    C=image_from_values(ID+" brushed metal radius roughness",.41+.029*np.sin(2*pi*(553*U+1.7*V))+
                        .024*np.sin(2*pi*(451*U+4.1*V)),d/"brass-rough.png","Non-Color")
    for k,img in (("moss",B),("deep",B),("bronze",C)):
        nt=M[k].node_tree;q=nt.nodes.new("ShaderNodeTexImage");q.image=img
        nt.links.new(q.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();d.materials.append(M[k]);uv=d.uv_layers.new(name="Mold grain and brass brushed projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.499+x/.105+.39*z*p.normal.x,.471+y/.104+.57*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,T=None):
    w=o.matrix_world if T is None else T
    return BVHTree.FromPolygons([w@v.co for v in o.data.vertices],
                                [tuple(f.vertices) for f in o.data.polygons])

def move(a):
    t=Matrix.Translation((0.,AY,AZ))
    return t@Matrix.Rotation(a*pi/180,4,"X")@t.inverted()

def reference(out,sc):
    root=out.parents[1]/"H336"
    for r in sorted(root.glob("r*"),reverse=True):
        p=r/"H336.glb"
        if not (p.is_file() and (r/"audit-blend.json").is_file() and (r/"audit-glb.json").is_file()):
            continue
        O=set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
        A=[o for o in sc.objects if o not in O and o.type=="MESH"]
        if len(A)!=7:raise ValueError("H336 GLB changed its existing fixture components")
        for o in A:o.name="Temporary "+o.name
        bpy.context.view_layer.update()
        return A,"H336 "+r.name+" actual audited GLB"
    raise FileNotFoundError("audited H336 bath GLB required for the scoped geometric fit")

def seated(out,sc,obs,keep=False):
    O,src=reference(out,sc)
    F=next(o for o in O if "open waste flange" in o.name)
    f=tree(F)
    side=[tree(o) for o in O]
    G=next(o for n,o in obs.items() if "shaped contact" in n);b=tree(G)
    q0=[]
    for r in (.02765,.03097,.03494,.03721):
        for i in range(16):
            t=2*pi*i/16;x=r*cos(t);y=r*sin(t)
            a=f.ray_cast((DX+x,DY+y,.174),(0.,0.,-1.),.061)[0]
            c=b.ray_cast((x,y,-.012),(0.,0.,1.),.058)[0]
            if a is None or c is None:
                raise ValueError("the fitted skirt must cover the measured existing flange")
            q0.append(a.z-c.z)
    H=max(q0)+.00032
    cover=[H-z for z in q0]
    if max(cover)>.0021 or min(cover)<.00027:
        raise ValueError(f"actual measured covering skirt height is implausible {min(cover),max(cover)}")
    tests=0;hit=0
    for x in (-.016,-.008,0.,.008,.016):
        for y in (-.016,-.008,0.,.008,.016):
            if any(t.ray_cast((DX+x,DY+y,.183),(0.,0.,-1.),.126)[0] is not None for t in side):
                raise ValueError("the fixture's open outlet was not actually open before placement")
            tests+=1
            if b.ray_cast((x,y,.092),(0.,0.,-1.),.116)[0] is None:
                raise ValueError("following placement stopper does not block the beam projected onto drain")
            hit+=1
    for lift in (0.,.0017,.0048,.0082,.013,.019):
        W=Matrix.Translation((DX,DY,H+lift))
        for n,o in obs.items():
            Q=tree(o,W@o.matrix_world)
            if any(Q.overlap(s) for s in side):
                raise ValueError(f"solid interpenetration with actual reference fixture lift={lift} {n}")
    edges=[];Tpipe=tree(next(o for o in O if "waste tail" in o.name))
    for dz in (.0035,.0061,.0094):
        for i in range(12):
            t=i*2*pi/12;a=(cos(t),sin(t),0.)
            q=b.ray_cast((0.,0.,dz),a,.031)[0]
            if q is None:raise ValueError("taper side surface missing")
            z=dz+H
            h=f.ray_cast((DX,DY,z),a,.064)[0]
            if h is None:
                # At lower test stations the installed taper is inside the
                # existing tubular waste rather than the ring's upper collar.
                h=Tpipe.ray_cast((DX,DY,z),a,.062)[0]
            if h is None:
                # Thin lip between two retained waste components may be below
                # this ray; the swept true intersections still test that area.
                continue
            r=(h.x-DX)*a[0]+(h.y-DY)*a[1]-(q.x*a[0]+q.y*a[1])
            if r<.00037:raise ValueError("actual taper no longer clears the existing drain throat")
            edges.append(r)
    if len(edges)<12:raise ValueError("insufficient real fixture diameter samples")
    W=Matrix.Translation((DX,DY,H))
    lift_eye=next(o for n,o in obs.items() if "D shaped" in n)
    if any(tree(lift_eye,W@move(29.)@lift_eye.matrix_world).overlap(s) for s in side):
        raise ValueError("the actual seated angled display ring crosses the existing bath rim")
    if keep:
        for n,o in obs.items():
            R=move(29.) if "D shaped" in n else Matrix.Identity(4)
            o.matrix_world=W@R@o.matrix_world
    else:
        for o in O:bpy.data.objects.remove(o,do_unlink=True)
    return dict(reference=src,actual_contact_geometry_rays=len(q0),
        finite_display_skirt_gap_mm=[round(min(cover)*1e3,4),round(max(cover)*1e3,4)],
        actual_bare_drain_through_rays=tests,actual_covered_drain_projection_rays=hit,
        measured_noninterfering_insertion_poses=6,actual_taper_radial_sample_count=len(edges),
        minimum_actual_taper_to_drain_gap_mm=round(min(edges)*1e3,4),
        display_vertical_location_mm=round(H*1e3,5),static_no_actual_sealing_claim=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*r) for r in parts()]
    O[0]["scope"]="Original soft tapered bath stopper with continuous contact brim and modeled pivoting D-ring. Exact digital placement in an existing H336 fixture is not a production fit, seal, material, drain performance or universal compatibility claim."
    O[0]["reference"]="Danco rubber tub stopper and OXO silicone tub stopper official illustrations are structural guidance. No commercial model, package, graphics or texture copied."
    bpy.context.view_layer.objects.active=O[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        r=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(r,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(r),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();D={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(D)!=4:raise ValueError(f"unexpected stopper assembly component count {len(D)}")
    return sc,D

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces):
            raise ValueError("actual reopened solid or UV missing "+n)
        if ("D shaped" in n or "metal lift hinge" in n) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
            raise ValueError("two true open rings (hinge and lift eye) must not turn into opaque solids")
        nv+=len(b.verts);b.free()
    dim=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (77.<dim[0]<80. and 77.<dim[1]<80. and 58.<dim[2]<66.):
        raise ValueError(f"unexpected nominal soft plug geometry {dim}")
    get=lambda s:next(o for n,o in obs.items() if s in n)
    A=tree(get("contact skirt"));B=tree(get("soft collar"))
    C=tree(get("hinge tunnel"));R0=get("D shaped");R=tree(R0)
    if not A.overlap(B) or not B.overlap(C) or A.overlap(C):
        raise ValueError("hinge must be carried by molded overmold rather than floating or breaching the main plug")
    holes=0;gap=[]
    for x in (-.005,0.,.005):
        for t in np.arange(8)*2*pi/8:
            d=(0.,cos(t),sin(t))
            p=C.ray_cast((x,AY,AZ),d,.009)[0]
            q=R.ray_cast((x,AY,AZ),d,.006)[0]
            if p is None or q is None:raise ValueError("actual pivot lacks a straight tubular wall or ring axle")
            a=(p.y-q.y)*d[1]+(p.z-q.z)*d[2]
            if not .00054<a<.00110:raise ValueError(f"pivot axle is not captured with a clear actual bore {a}")
            gap.append(a)
    for z in (AZ+.009,AZ+.014,AZ+.019):
        for x in (-.009,0.,.009):
            if R.ray_cast((x,-.017,z),(0,1,0),.040)[0] is not None:
                raise ValueError("open D-ring grip space missing")
            holes+=1
    for a in STAGES:
        RR=tree(R0,move(a)@R0.matrix_world)
        if any(B0.overlap(RR) for B0 in (A,B,C)):
            raise ValueError(f"rigid D-ring presentation fold intersects its molded housing {a}")
    M=seated(out,sc,obs)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,v,n,h,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or v!=2 or p.stat().st_size!=n:raise ValueError("invalid GLB")
            d=json.loads(f.read(h))
        if len(d.get("images",[]))!=2 or any("bufferView" not in x for x in d["images"]):
            raise ValueError("portable material roughness maps not embedded")
    return dict(format=fmt,world_dimensions_mm=dim.round(3).tolist(),actual_editable_parts=len(obs),
        welded_vertices=nv,actual_open_D_ring_grab_rays=holes,actual_pivot_wall_and_axle_samples=len(gap),
        actual_minimum_pivot_clearance_mm=round(min(gap)*1e3,4),
        actual_noninterfering_hinge_positions=len(STAGES),**M)

def render(out,fmt,view,px,spp):
    D=out/f"{fmt}-{view}-{px}.png"
    if D.exists():raise FileExistsError(D)
    sc,obs=load(out,fmt);cam=studio(sc)
    F=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    p=F.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.102,.079,.069,1.)
    p.inputs["Roughness"].default_value=.90;p.inputs["Specular IOR Level"].default_value=.22
    F.location.z=.00014;X=0.;Y=0.;Z=.024
    if view=="installed":
        q=seated(out,sc,obs,True)
        X,Y,Z=DX,DY,.001*q["display_vertical_location_mm"]+.026
        F.location.z=.002080
        print("H340 fixture display "+json.dumps(q),flush=True)
    elif view=="seat":
        # Same rigid artifact reoriented to expose the tapered underside and skirt.
        A=Matrix.Rotation(-2.25,4,"X")@Matrix.Rotation(-.208,4,"Z")
        for n,o in obs.items():
            if "D shaped" in n:o.matrix_world=move(13.)@o.matrix_world
            o.matrix_world=A@o.matrix_world
        h=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)
        for o in obs.values():o.matrix_world=Matrix.Translation((0.,0.,.00042-h))@o.matrix_world
    else:
        for n,o in obs.items():
            if "D shaped" in n:o.matrix_world=move(23.)@o.matrix_world
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.80 if view!="installed" else -1.60
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.13
    w.inputs["Color"].default_value=(.239,.210,.184,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(X-.129,Y-.128,Z+.178);o.data.energy=8.9 if view!="installed" else 13.1
            o.data.size=.133;o.data.size_y=.052;o.data.color=(1.,.930,.856)
        elif o.location.y>0:
            o.location=(X+.152,Y+.118,Z+.165);o.data.energy=5.9 if view!="installed" else 10.5
            o.data.size=.119;o.data.size_y=.043;o.data.color=(.882,.941,1.)
        else:
            o.location=(X+.154,Y-.142,Z+.074);o.data.energy=2.0
            o.data.size=.110;o.data.size_y=.083
        orient(o,(X,Y,Z))
    V={"hero":((.136,-.176,.135),(0.,-.004,.027),.119,.86),
       "seat":((.121,-.141,.149),(.0125,.0022,.039),.124,.85),
       "installed":((X+.203,Y-.263,Z+.234),(X,Y,Z-.002),.178,.88)}
    pos,aim,s,r=V[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(D);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--view",choices=("hero","seat","installed"),default="hero")
    p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass actual local project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
