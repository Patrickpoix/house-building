"""H364 original powder-puff dry suspension stand.

Beautyblender Eclipse documents a cosmetic applicator stand; Taiki documents
flat triangular velour puff form; SHOBIDO instructs shade drying for its
puffs. Unlike a kitchen sponge drainage caddy, this open two-hook stand holds
an actual flat puff by its elastic finger ribbon, never by either face.
Only H364 meshes are delivered. The untouched H220 r02 is a dry scene/witness,
not included in the asset or counted twice. No hygiene/design load claim.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H364"
ZP=.05070
XS=.0104
Y0=-.03520
TIP=.05046
BASE="open-window celadon footed plinth"
RIM="oatmeal underside and aperture fillet"
RIBBON="Raised woven elastic finger ribbon"
O={}
A220=("H220","r02","h220-nacre-velour-powder-puff.glb")

def E(t):
    q=max(0.,min(1.,float(t)));return q*q*(3.-2.*q)

def circ(a,x,y,n=2.64):
    return (abs(cos(a)/x)**n+abs(sin(a)/y)**n)**(-1./n)

def pos(r,a,z,cy=0.):
    return (r*cos(a),cy+r*sin(a),z)

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

def footprint(a,z,t):
    # Oval-window soft rectangle and wider base outline share a dedicated
    # shifted opening center. Window is genuinely open above the countertop.
    theta=.0219+.0027*sin(a)
    i=circ(a,.03595,theta,2.23)
    o=circ(a,.0525,.0420,2.43)
    y0=.0058*(1.-t)-.0011*t
    return pos(i+(o-i)*t,a,z,y0)

def base():
    p=((.00326,.735),(.00326,.865),(.00340,.929),(.00373,.964),(.00418,.985),(.00484,.997),
       (.00574,1.),(.00700,.997),(.0086,.987),(.00987,.963),(.01061,.924),
       (.01110,.865),(.01148,.813),(.01170,.744),(.01194,.629),(.01201,.490),
       (.01195,.340),(.01184,.243),(.01169,.163),(.01152,.105),
       (.01128,.063),(.01091,.040),(.01035,.025),(.00961,.020),
       (.00810,.020),(.00667,.026),(.00512,.039),(.00439,.052),
       (.00381,.084),(.00362,.122),(.00342,.198),(.00326,.419))
    def r(z,u,a):
        # Soft kiln seam no periodic architectural ribs on the inside face.
        Z=z+.000116*E((z-.0065)/.004)*cos(3*a+.24)
        return footprint(a,Z,u)
    return loops(p,r,n=264)

def rim():
    p=((.00466,.053),(.00439,.072),(.00420,.101),(.00423,.146),(.00446,.163),
       (.00484,.164),(.00524,.146),(.00543,.117),(.00547,.091),
       (.00538,.062),(.00518,.048),(.00494,.043),(.00473,.046))
    return loops(p,lambda z,u,a:footprint(a,z,u),n=264)

def pad(x,y):
    p=((0.,.38),(0.,.575),(.00005,.73),(.00025,.855),(.00064,.962),
       (.00114,1.),(.00228,.998),(.00278,.976),(.00312,.933),
       (.00343,.871),(.00364,.782),(.00367,.591),(.00367,.263))
    return loops(p,lambda z,r,a:(x+.00652*r*cos(a),y+.00526*r*sin(a),z),n=96,close=False)

def ferrule(s):
    p=((.01023,.00133),(.01102,.00134),(.01224,.00134),(.01334,.00134),(.01380,.00138),
       (.01403,.00152),(.01409,.00186),(.01398,.00223),(.01377,.00270),(.01339,.00313),
       (.01298,.00332),(.01229,.00344),(.01155,.00346),(.01078,.00338),(.01035,.00321),
       (.01013,.00290),(.01002,.00263),(.01002,.00177))
    return loops(p,lambda z,r,a:(s*XS+1.11*r*cos(a),Y0+.995*r*sin(a),z),n=144)

def path(r,s):
    u=np.asarray([(s*XS,Y0,.01072),(s*XS,Y0,.0167),(s*XS,-.03513,.02175),
                  (s*XS,-.03483,.02510),(s*XS,-.03365,.02856),
                  (s*XS,-.03148,.03102),(s*XS,-.02806,.03269),
                  (s*XS,-.02456,.03337),(s*XS,-.02197,.03348),
                  (s*XS,-.01936,.03352),(s*XS,-.01764,.03410),
                  (s*XS,-.01643,.03547),(s*XS,-.01606,.03807),
                  (s*XS,-.01601,.04178),(s*XS,-.01601,.04673),
                  (s*XS,-.01604,.04970),(s*XS,-.01606,TIP)])
    q=[];rad=[]
    L=7;N=104
    for j in range(len(u)-1):
        a,b=u[j:j+2];v=(b-u[max(0,j-1)])*.5;w=(u[min(len(u)-1,j+2)]-a)*.5
        h=np.linalg.norm(b-a)
        if np.linalg.norm(v)>h:v*=h/np.linalg.norm(v)
        if np.linalg.norm(w)>h:w*=h/np.linalg.norm(w)
        for t in np.linspace(0.,1.,L,endpoint=False):
            p=t*t;d=p*t;q.append((2*d-3*p+1)*a+(d-2*p+t)*v+(-2*d+3*p)*b+(d-p)*w)
            rad.append((1-t)*r[j]+t*r[j+1])
    q.append(u[-1]);rad.append(r[-1])
    V=[];F=[];U=[];J=len(q)
    for j,p in enumerate(q):
        a=q[min(j+1,J-1)]-q[max(0,j-1)];a/=np.linalg.norm(a);n=np.array((1.,0.,0.));k=np.cross(a,n)
        for u0 in range(N):
            t=u0*2*pi/N
            V.append(tuple(p+rad[j]*(cos(t)*n+sin(t)*k)))
    for i in range(J-1):
        for j in range(N):
            k=(j+1)%N;F.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
            U.append(((j/N,i/(J-1)),((j+1)/N,i/(J-1)),((j+1)/N,(i+1)/(J-1)),(j/N,(i+1)/(J-1))))
    for i in (0,J-1):
        c=len(V);V.append(tuple(q[i]))
        for j in range(N):
            k=(j+1)%N;F.append((i*N+j,i*N+k,c))
            U.append(tuple((.5+.423*cos(2*pi*a/N),.5+.423*sin(2*pi*a/N)) for a in (j,k))+((.5,.5),))
    return V,F,U

def hook(s):
    return path((.00169,.00164,.00157,.00154,.00149,.00147,.00140,.00138,.001386,.00139,.00138,
                 .00134,.00130,.00131,.00132,.00131,.00108),s)

def cap(s):
    p=((.04628,.00073),(.04628,.00117),(.04649,.00132),(.04686,.00140),(.04731,.00145),(.04929,.00146),
       (.04982,.00148),(.05040,.00144),(.05084,.00134),(.05113,.00120),(.05130,.00100),(.05137,.00078),
       (.05136,.00041),(.05131,.00018))
    return loops(p,lambda z,r,a:(XS*s+r*cos(a),-.01605+r*sin(a),z),n=152,close=False)

def parts():
    S=[(BASE,base(),"sage",0),(RIM,rim(),"oat",0)]
    for s,k in ((-1.,"left"),(1.,"right")):
        S.extend([(f"{k} open bronze anchor ferrule",ferrule(s),"bronze",0),
                  (f"{k} continuous J ribbon hook",hook(s),"bronze",2),
                  (f"{k} rounded honey hook cap",cap(s),"clay",2)])
    for k,(x,y) in enumerate(((-.0351,-.0209),(.0351,-.0209),(-.0301,+.0275),(.0301,.0275)),1):
        S.append((f"separate dark counter pad {k}",pad(x,y),"rubber",2))
    return [("H364 "+n,g,k,e) for n,g,k,e in S]

def materials(out):
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1280,dtype=np.float32)[None,:];v=np.linspace(0.,1.,520,dtype=np.float32)[:,None]
    r=.564+.035*np.sin(2*pi*(156*u+192*v))+.049*np.sin(2*pi*(338*u-91*v))+.018*np.cos(2*pi*(92*u+263*v))
    b=.452+.045*np.cos(2*pi*(172*u+6.2*v))+.029*np.sin(2*pi*(124*u-221*v))
    A=image_from_values(ID+" dry fired glaze",r,T/"glaze-uniform-rough.png","Non-Color")
    B=image_from_values(ID+" dark draw satin bronze",b,T/"drawn-bronze-rough.png","Non-Color")
    for k,n,c,r,m,t in (("sage","dry smoked celadon kiln glaze",(.127,.221,.164),.56,.044,A),
                         ("oat","warmed oatmeal aperture reveal",(.330,.239,.146),.58,.026,A),
                         ("bronze","aged champagne rolled rod",(.373,.248,.142),.452,.721,B),
                         ("clay","rusted honey rounded end",(.348,.164,.090),.62,.035,None),
                         ("rubber","dark moss counter foot",(.058,.080,.054),.725,.023,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.245
        if t:
            q=w.nodes.new("ShaderNodeTexImage");q.image=t;w.links.new(q.outputs["Color"],p.inputs["Roughness"])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H364 laid glaze and hook-aligned grain UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def original(out):
    f=out.parents[1].joinpath(*A220)
    if not f.is_file():raise FileNotFoundError("The exact previously accepted H220 r02 fixture is required for dry geometry QA: "+str(f))
    return f

def h220(path):
    with path.open("rb") as f:
        m,v,n,h,k=struct.unpack("<4sIIII",f.read(20));j=json.loads(f.read(h))
        s,c=struct.unpack("<II",f.read(8));buf=f.read(s)
    if m!=b"glTF" or v!=2 or n!=path.stat().st_size or c!=0x004e4942:
        raise ValueError("unexpected preserved H220 fixture format")
    def acc(i):
        p=j["accessors"][i];b=j["bufferViews"][p["bufferView"]]
        d={5126:"<f4",5125:"<u4",5123:"<u2",5121:"<u1"}[p["componentType"]];n={"VEC3":3,"SCALAR":1}[p["type"]]
        return np.ndarray((p["count"],n),d,buffer=buf,offset=p.get("byteOffset",0)+b.get("byteOffset",0),
            strides=(b.get("byteStride",np.dtype(d).itemsize*n),np.dtype(d).itemsize))
    Q={}
    for node in j["nodes"]:
        if any(k in node for k in ("matrix","translation","rotation","scale")) or "mesh" not in node:
            raise ValueError("prior digital fixture coordinate basis changed")
        name=node["name"];V=[];F=[]
        for p in j["meshes"][node["mesh"]]["primitives"]:
            A=acc(p["attributes"]["POSITION"]).astype("float64")*[1.,-1.,-1.];i0=len(V)
            V.extend(tuple(v) for v in A);F.extend(tuple(int(x)+i0 for x in q) for q in acc(p["indices"]).reshape(-1,3))
        Q[name]=(V,F)
    if len(Q)!=5 or sum(RIBBON in n for n in Q)!=1:raise ValueError("incorrect flat powder puff specimen")
    return Q

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def oldtree(V,F,y,z):
    return BVHTree.FromPolygons([(p[0],p[1]+y,p[2]+z+ZP) for p in V],F,all_triangles=True)

def audit(out,fmt):
    sc,OB=load(out,fmt)
    if len(OB)!=12:raise ValueError("not the original independent stand")
    V=[];N=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces);want=0 if any(k in n for k in (BASE,RIM,"ferrule")) else 2
        if chi!=want or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-16 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent stand component {n,chi,want}")
        N+=len(b.verts);V.extend(tuple(o.matrix_world@v.co) for v in o.data.vertices);b.free()
    dm=np.ptp(V,axis=0)*1e3
    if not (104.<dm[0]<107. and 83.4<dm[1]<85.8 and 50.8<dm[2]<52.2):
        raise ValueError(f"unexpected whole stand outer bound {dm}")
    B=tree(get(OB,BASE));F=tree(get(OB,RIM))
    if not B.overlap(F):raise ValueError("ceramic edge inlay is loose")
    H=[]
    for k in ("left","right"):
        r=tree(get(OB,k+" open bronze"));t=tree(get(OB,k+" continuous"));f=tree(get(OB,k+" rounded honey"))
        if not (r.overlap(t) and r.overlap(B) and t.overlap(f)):
            raise ValueError(f"independent ribbon attachment is floating {k}")
        H.append(t);H.append(f)
    for j in range(1,5):
        P=tree(get(OB,f"counter pad {j}"))
        if not P.overlap(B):raise ValueError(f"counter foot not fitted {j}")
    M={n:tree(o) for n,o in OB.items()}
    J=h220(original(out));rkey=next(n for n in J if RIBBON in n)
    states=[]
    for y,z in ((0.,0.),(0.,.003),(0.,.007),(0.,.011),(0.,.016),(0.,.021),(0.,.025),
                (.004,.025),(.009,.025),(.016,.025),(.023,.025),(.030,.025)):
        for n,(v,f) in J.items():
            q=oldtree(v,f,y,z)
            for k,b in M.items():
                if b.overlap(q):raise ValueError(f"scope-locked exact puff finds contact/interference {y,z,n,k}")
        states.append([y*1e3,z*1e3])
    R0=oldtree(*J[rkey],0.,0.)
    # Down-facing exact H220 ribbon edge vs top of both supporting bends. The
    # tiny photographed allowance avoids forcing a fabric deformation model.
    support=[]
    for s in (-1.,1.):
        near=[]
        T=H[0] if s<0 else H[2]
        for x in (s*XS-.00056,s*XS,s*XS+.00056):
            for y in (-.0229,-.02252,-.02211,-.02181,-.02149):
                a=R0.ray_cast((x,y,.020),(0.,0.,1.),.024)[0]
                b=T.ray_cast((x,y,.046),(0.,0.,-1.),.029)[0]
                if a is None or b is None:continue
                c=(a[2]-b[2])*1e3
                if c<.04:raise ValueError(f"actual old cloth intersects the staged bend {x,y,c}")
                if c<.81:near.append(c)
        if len(near)<4:raise ValueError(f"insufficient witness sites at the real lower ribbon edge on side {s}")
        support.extend(near)
    base0=get(OB,BASE)
    clearance=min(p[2]+ZP for n,(v,f) in J.items() for p in v)-max((base0.matrix_world@p.co)[2] for p in base0.data.vertices)
    window=0
    for x in np.linspace(-.022,.022,9):
        for y in np.linspace(-.009,.018,7):
            q0=(x,y,-.003)
            if any(t.ray_cast(q0,(0.,0.,1.),.025)[0] is not None for n,t in M.items()):
                raise ValueError(f"counter aperture isn't a true unblocked ventilation window {x,y}")
            window+=1
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=12 or len(d.get("images",[]))<2 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("glTF independent geometry/materials missing")
    return {"format":fmt,"manifold_stand_objects":len(OB),"welded_vertices":N,"broad_stand_bounds_mm":np.round(dm,6).tolist(),
            "exact_H220_use_witness_withdrawal_poses_y_z_mm":states,"actual_ribbon_support_witness_samples":len(support),
            "dry_support_allowance_mm":[min(support),max(support)],"minimum_edge_over_base_mm":clearance*1e3,
            "unblocked_counter_vent_rays":window,"scope":"digital H220 fixture only, no actual fabric, hygiene or support/load ratings"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Standalone two-pin ribbon-suspension countertop prop with open well. Exact existing H220 is documentation only; no shared powder or hygiene testing."
    P[0]["refs"]="https://beautyblender.com/products/eclipse-blend-store-2-piece-set ; https://www.taikicosmetics.com/en/sponges-puffs/131-houppe-triangle.html ; https://www.shobido-corp.co.jp/news/pdf/2025/PR_250227.pdf"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def fixture(out,sc):
    A=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(original(out)),merge_vertices=True)
    S=[o for o in sc.objects if o not in A]
    if len([o for o in S if o.type=="MESH"])!=5 or sum(RIBBON in o.name for o in S)!=1:
        raise ValueError("five exact H220 scene witness components required")
    P=Matrix.Translation((0.,0.,ZP))@Matrix.Rotation(pi/2.,4,"X")
    for o in S:o.matrix_world=P@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.091,.068,.051,1.)
    p.inputs["Roughness"].default_value=.899;p.inputs["Specular IOR Level"].default_value=.171
    floor.location.z=-.0002
    if view!="hero":fixture(out,sc)
    V={"hero":((.122,-.137,.135),(.000,-.006,.0257),.146,.86,-1.58),
       "hung":((.115,.129,.137),(.000,-.006,.0435),.153,.89,-1.66),
       "loop":((.074,-.080,.091),(.000,-.019,.0480),.094,.82,-1.65)}
    P,A,S,R,E0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E0
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.187;k.inputs["Color"].default_value=(.244,.206,.167,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-.106,-.107,.115) if view!="loop" else (-.073,-.054,.068)
            l.data.energy=13.1 if view!="loop" else 5.95
            l.data.size=.106 if view!="loop" else .061;l.data.size_y=.049 if view!="loop" else .025
            l.data.color=(1.,.899,.811)
        elif l.location.y>0:
            o=(.103,.090,.096) if view!="loop" else (.068,.063,.062)
            l.data.energy=9.9 if view!="loop" else 4.06
            l.data.size=.087 if view!="loop" else .044;l.data.size_y=.045 if view!="loop" else .018
            l.data.color=(.882,.937,1.)
        else:
            o=(.104,-.115,.039) if view!="loop" else (.078,-.064,.023)
            l.data.energy=4.84 if view!="loop" else 2.09
            l.data.size=.086 if view!="loop" else .046;l.data.size_y=.036 if view!="loop" else .017
        l.location=tuple(x+y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","hung","loop"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
