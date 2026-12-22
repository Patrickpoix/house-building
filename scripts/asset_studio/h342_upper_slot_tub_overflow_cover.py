"""H342 removable upper-window bathtub overflow trim cover, not a valve or drain.
Official visual type refs: KOHLER Clearflo K-7272 and PerfectFill K-31799.
Original curved satin champagne face, soft hidden open gasket and retaining
tongues tailored as static geometry to the separate H336 digital fixture.
No plumbing, capture/flow, safety, leak sealing or universal fit claim.
"""
from math import cos,pi,sin
from pathlib import Path
from functools import lru_cache
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio
from h336_freestanding_soaking_bathtub import liner_grid,LIPCOL,NCELL

ID="H342"
M={}
NQ=19
R0,K0,C0=liner_grid()
R0=np.asarray(R0)
Y0=float(R0[K0:K0+2,LIPCOL:LIPCOL+NCELL+1,1].mean())
Z0=float(R0[K0:K0+2,LIPCOL:LIPCOL+NCELL+1,2].mean())
BAN=R0[K0-5:K0+6,15:71,:]
A0=R0[K0,:,2];A1=R0[K0+1,:,2]
OPENR=R0[K0:K0+2,LIPCOL:LIPCOL+NCELL+1,:]

def rows(x):
    y=Y0-x
    return np.array([(np.interp(y,a[::-1,1],a[::-1,2]),np.interp(y,a[::-1,1],a[::-1,0]))
                     for a in BAN])

CX=float(np.interp(Z0,rows(0.)[:,0],rows(0.)[:,1]))

@lru_cache(maxsize=50000)
def base(x,z):
    q=rows(x)
    return float(np.interp(Z0+z,q[:,0],q[:,1])-CX)

@lru_cache(maxsize=20000)
def level(x):
    y=Y0-x
    return .5*sum(np.interp(y,OPENR[i,::-1,1],OPENR[i,::-1,2]) for i in (0,1))-Z0

def p0(x,z,depth):
    z+=level(x)
    return float(x),base(float(x),float(z))+depth,float(z)

def sp(x,p):
    return np.sign(x)*abs(x)**p

def rounded(a,b,r,z0,n=NQ):
    return [(x+r*cos(t),z+r*sin(t)+z0)
            for i,(x,z) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(n) for t in ((i+j/(n-1))*pi/2,)]

def loft(A,closed=False):
    n=len(A[0]);k=len(A);v=[tuple(p) for row in A for p in row]
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
       for i in range(k if closed else k-1) for j in range(n)]
    if not closed:f.extend((tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))))
    return v,f

def rings(P,close=False):
    return loft([[p0(x,z,y) for x,z in rounded(a,b,r,h)] for a,b,r,h,y in P],close)

def cover():
    # Upper intake remains a real continuous through aperture (single closed
    # genus-1 wall). Narrow top reveals distinguish it from a blank pipe cap.
    return rings((
      (.0814,.0196,.0087,-.0073,-.00227),(.08297,.02062,.0098,-.0072,-.00312),
      (.08388,.02133,.01034,-.00713,-.00441),(.08385,.02142,.01042,-.00713,-.0055),
      (.08291,.02062,.01014,-.00703,-.00695),(.08132,.01971,.00948,-.00702,-.00837),
      (.07871,.01887,.00885,-.00689,-.00918),(.0711,.01730,.00818,-.00569,-.00945),
      (.06120,.01343,.00696,-.00294,-.00950),(.05591,.00714,.00493,-.00049,-.00930),
      (.05315,.00474,.00361,-.00232,-.00886),(.05246,.00425,.00379,-.00230,-.00819),
      (.05171,.00372,.00353,-.00226,-.00676),(.05168,.00371,.00352,-.00224,-.00464),
      (.05186,.00386,.00356,-.00220,-.00318),(.05237,.00429,.00386,-.00220,-.00256),
      (.05519,.00771,.00487,-.00071,-.00245),(.06151,.01283,.00635,-.00277,-.00248),
      (.06988,.01644,.00794,-.00612,-.00243),(.07842,.01865,.00853,-.00720,-.00229)),True)

def gasket():
    return rings((
      (.08018,.01876,.00850,-.00699,-.00264),(.08123,.01904,.00899,-.00698,-.00244),
      (.08197,.01945,.00944,-.00702,-.00181),(.08208,.01963,.00942,-.00708,-.00114),
      (.08148,.01923,.00914,-.00709,-.00061),(.08047,.01875,.00871,-.00707,-.00045),
      (.07073,.01698,.00798,-.00548,-.00049),(.06083,.01241,.00582,-.00295,-.00056),
      (.05681,.00710,.00494,-.00165,-.00055),(.05366,.00507,.00454,-.00223,-.00054),
      (.05315,.00462,.00424,-.00220,-.00135),(.05303,.00458,.00420,-.00222,-.00202),
      (.05371,.00516,.00458,-.00223,-.00292),(.05635,.00763,.00575,-.00167,-.00310),
      (.06120,.01233,.00711,-.00332,-.00301),(.07357,.01701,.00860,-.00622,-.00279)),True)

def inlay():
    # Raised soft green highlight only in the lower solid cheek.
    return rings(((.06778,.00218,.00195,-.01764,-.00902),
       (.06688,.00236,.00198,-.01764,-.00956),(.06639,.00208,.00183,-.01764,-.01002),
       (.06563,.00162,.00154,-.01764,-.01018),(.06084,.00128,.00123,-.01764,-.01001)))

def pin(which):
    C=which*.0577
    # Furniture-style flex catches are rounded, narrow and backed by the
    # genuine open side-blocks of the old overflow. No live securing claims.
    P=((-0.00513,.00389,.00184,-.00496),(-.00472,.00367,.00184,-.00320),
       (-.00427,.00306,.00152,-.00146),(-.00367,.00243,.00124,.0000),
       (-.00330,.00216,.00115,.00258),(-.00311,.00199,.00102,.00819),
       (-.00282,.00187,.00087,.01302),(-.00204,.00166,.00094,.0170),
       (-.00137,.00153,.00107,.01915),(-.00190,.00134,.00079,.02061),
       (-.00276,.00108,.00069,.02124))
    A=[]
    for z,a,b,d in P:
        A.append([p0(C+a*sp(cos(t),.78),z+b*sin(t),d)
                  for i in range(68) for t in (i*2*pi/68,)])
    return loft(A)

def parts():
    return [(ID+" brushed curved true upper-window overflow faceplate",cover(),"brass"),
            (ID+" open throat warm isolation gasket",gasket(),"seal"),
            (ID+" lower moss decorative ribbon",inlay(),"sage"),
            (ID+" left hidden flexible insertion tongue",pin(-1),"clip"),
            (ID+" right hidden flexible insertion tongue",pin(1),"clip")]

def materials(out):
    for k,n,c,r,m in (
       ("brass","quiet champagne warm shadow brass",(.475,.317,.171),.385,.73),
       ("seal","retro smoked olive elastomer washer",(.124,.153,.105),.71,.01),
       ("sage","subtle thyme gray inset matte line",(.163,.226,.154),.64,.04),
       ("clip","dark soft bronze hidden catches",(.194,.162,.108),.58,.27)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.33
        M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0,1,1536,dtype=np.float32)[None,:];V=U.T
    a=.384+.036*np.sin(2*pi*(3.14*U+584*V))+.024*np.cos(2*pi*(1.85*U+729*V))
    c=.68+.049*np.sin(2*pi*(187*U+232*V))*np.cos(2*pi*(319*U-169*V))
    pa=image_from_values(ID+" brushed brass broad axial satin",a,T/"overflow-brass-rough.png","Non-Color")
    pb=image_from_values(ID+" subdued molded rubber fine grain",c,T/"overflow-gasket-rough.png","Non-Color")
    for k,img in (("brass",pa),("clip",pa),("seal",pb),("sage",pb)):
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=img
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    B=bmesh.new();B.from_mesh(d);bmesh.ops.recalc_face_normals(B,faces=list(B.faces));B.to_mesh(d);B.free()
    d.update();d.materials.append(M[k]);UV=d.uv_layers.new(name="Face axis linear brush grain")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.50+x/.193+.63*y*p.normal.x,.54+z/.080-.32*y*p.normal.z)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,X=None):
    m=o.matrix_world if X is None else X
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def reference(out,sc):
    root=out.parents[1]/"H336"
    for r in sorted(root.glob("r*"),reverse=True):
        p=r/"H336.glb"
        if not(p.is_file() and (r/"audit-blend.json").is_file() and (r/"audit-glb.json").is_file()):continue
        Q=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
        O=[o for o in sc.objects if o not in Q and o.type=="MESH"]
        if len(O)!=7:raise ValueError("H336 audited GLB changed original part count")
        for o in O:o.name="Temporary "+o.name
        bpy.context.view_layer.update()
        return O,r.name
    raise FileNotFoundError("the audited actual H336 GLB is required for this digital mounting trim")

def fit(out,sc,obs,keep=False):
    O,version=reference(out,sc)
    F=tree(next(o for o in O if "inner stone liner" in o.name))
    Back=tree(next(o for o in O if "stone apron" in o.name))
    K=[tree(o) for o in O]
    W=Matrix.Translation((CX-.00061,Y0,Z0))@Matrix.Rotation(-pi/2,4,"Z")
    P=[tree(o,W@o.matrix_world) for o in obs.values()]
    if any(q.overlap(k) for q in P for k in K):
        raise ValueError("mounted cover or insertion tongue crosses actual H336 surfaces")
    through=0;depth=[];near=[]
    for x in np.linspace(-.046,.046,11):
        for z in (-.00485,-.00360,-.00225,-.00094,.00052):
            w=W@Vector(p0(float(x),z,-.029))
            if any(A.ray_cast(w,(1,0,0),.049)[0] is not None for A in [F]+P):
                raise ValueError(f"installed upper mouth no longer flows into true existing wall opening {x,z}")
            p=Back.ray_cast(w,(1,0,0),.079)[0]
            if p is None:raise ValueError("original backing apron no longer behind overflow")
            t=Back.ray_cast((p.x+.0001,p.y,p.z),(1,0,0),.030)[0]
            if t is None or t.x-p.x<.005:
                raise ValueError("not a backed cavity on actual bath")
            through+=1;depth.append((p.x-w[0])*1e3)
    for x in (-.072,-.056,-.027,0.,.026,.058,.070):
        for z in (-.0186,-.0126,.0121):
            o=W@Vector(p0(x,z,-.026))
            q=F.ray_cast(o,(1.,0.,0.),.078)[0]
            if q is None:raise ValueError("gasket cannot follow actual bath wall near outer perimeter")
            p=W@Vector(p0(x,z,-.00049))
            v=q.x-p[0]
            if not .00043<v<.00255:raise ValueError(f"gasket curvature is not seated alongside bathtub {x,z,v}")
            near.append(v*1e3)
    for d in (.0,.0027,.0061,.0105,.0155,.024):
        T=Matrix.Translation((-d,0.,0.))@W
        for n,o in obs.items():
            if "insertion tongue" in n:
                B=tree(o,T@o.matrix_world)
                if any(B.overlap(K0) for K0 in K):raise ValueError(f"actual concealed tab strikes tub wall when withdrawn {d,n}")
    if keep:
        for o in obs.values():o.matrix_world=W@o.matrix_world
    else:
        for o in O:bpy.data.objects.remove(o,do_unlink=True)
    return dict(actual_fit_fixture="H336 "+version+" audited GLB",actual_installed_clear_mouth_rays=through,
        actual_backed_cavity_rays=len(depth),actual_wall_to_gasket_witnesses=len(near),
        actual_mapped_gasket_gap_minmax_mm=[round(min(near),5),round(max(near),5)],
        actual_noninterfering_tab_lift_states=6,true_installed_surface_crossings=0,
        existing_wall_not_modified=True,not_liquid_or_real_retention_test=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=5:raise ValueError(f"incorrect upper drain cover assembly component count {len(d)}")
    return sc,d

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-14 for p in b.faces):
            raise ValueError("actual current format has an invalid molded closure or UV "+n)
        if any(x in n for x in ("overflow faceplate","isolation gasket")) and len(b.verts)-len(b.edges)+len(b.faces)!=0:
            raise ValueError("trim and gasket require a true open topologically distinct window")
        nv+=len(b.verts);b.free()
    ds=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (165.<ds[0]<171. and 29.<ds[1]<56. and 43.<ds[2]<54.):
        raise ValueError(f"unexpected upper-window faceplate dimensions {ds}")
    q=lambda s:tree(next(o for n,o in obs.items() if s in n))
    A=q("upper-window");G=q("isolation gasket");C=q("decorative ribbon")
    if not A.overlap(G) or not A.overlap(C):
        raise ValueError("the independently modeled trim gasket or decorative band is unseated")
    for s in ("left hidden","right hidden"):
        T=q(s)
        if not (T.overlap(A) and T.overlap(G)):
            raise ValueError(f"hidden tongue attachment to the face and soft carrier is missing {s}")
    aperture=0;rims=0
    for x in np.linspace(-.046,.046,13):
        for z in (-.00485,-.00360,-.00225,-.00094,.00052):
            p=p0(float(x),z,-.032)
            if any(S.ray_cast(p,(0,1,0),.056)[0] is not None for S in (A,G,C)):
                raise ValueError(f"open upper mouth is absent {x,z}")
            aperture+=1
        p=p0(float(x),.0066,-.032)
        if A.ray_cast(p,(0,1,0),.056)[0] is None:raise ValueError("thin actual upper intake roof lost")
        rims+=1
        p=p0(float(x),-.0065,-.032)
        if A.ray_cast(p,(0,1,0),.056)[0] is None:raise ValueError("below-slot cheek should be a solid part")
        rims+=1
    r=fit(out,sc,obs)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("invalid GLB")
            d=json.loads(f.read(l))
        if len(d.get("images",[]))!=2 or any("bufferView" not in a for a in d["images"]):
            raise ValueError("warm finish material maps not carried in GLB")
    return dict(format=fmt,world_dimensions_mm=ds.round(3).tolist(),actual_editable_parts=len(obs),
        welded_vertices=nv,actual_open_upper_window_rays=aperture,
        physical_upper_roof_and_lower_blueprint_rays=rims,**r)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Independent trim for static view over H336 built-in side opening; genuine upper mouth, through gasket and concealed pair of tabs. No fluid, fit, water-tightness, load, actual work or compatibility claims. No fixture bundled."
    O[0]["references"]="KOHLER Clearflo slotted overflow and PerfectFill photographs are product-type reference only; original upper mouth, side curvature, sage strip and geometry."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,obs=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    m=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.105,.083,.070,1.);m.inputs["Roughness"].default_value=.906
    m.inputs["Specular IOR Level"].default_value=.23
    X,Y,Z=0.,0.,.018
    if view=="installed":
        p=fit(out,sc,obs,True);print("H342 display "+json.dumps(p),flush=True)
        X,Y,Z=CX,Y0,Z0;f.location.z=.00194
    else:
        a=-pi/2 if view=="hero" else pi/2
        W=Matrix.Rotation(a,4,"X")
        for o in obs.values():o.matrix_world=W@o.matrix_world
        bottom=min((o.matrix_world@v.co).z for o in obs.values() for v in o.data.vertices)
        for o in obs.values():o.matrix_world=Matrix.Translation((0.,0.,.0004-bottom))@o.matrix_world
        f.location.z=0.
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.62 if view!="installed" else -1.78
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.15
    w.inputs["Color"].default_value=(.226,.204,.183,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(X-.115,Y-.158,Z+.159);o.data.energy=11.9 if view!="installed" else 16.6
            o.data.size=.151;o.data.size_y=.059;o.data.color=(1.,.949,.882)
        elif o.location.y>0:
            o.location=(X+.101,Y+.121,Z+.130) if view!="installed" else (X-.166,Y+.137,Z+.135)
            o.data.energy=6.5;o.data.size=.123;o.data.size_y=.042;o.data.color=(.863,.936,1.)
        else:
            o.location=(X+.163,Y-.177,Z+.091) if view!="installed" else (X-.120,Y-.178,Z+.074)
            o.data.energy=3.0;o.data.size=.137;o.data.size_y=.076
        orient(o,(X,Y,Z))
    D={"hero":((.099,-.163,.166),(0.,.006,.020),.202,.76),
       "rear":((.088,.169,.154),(0.,-.002,.020),.199,.75),
       "installed":((X-.265,Y-.076,Z+.119),(X,Y,Z-.010),.233,.75)}
    pos,aim,s,r=D[view];cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","rear","installed"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
