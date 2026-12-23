"""Glaze Fold | H303 isolated two-cell laundry-pac display prop.

Original muted sage and clay lobes under one continuous micro-creased
transparent packet. Purely a digital household prop: no actual ingredients,
film composition, compartment concentration, dosing guidance, or process.
"""
from pathlib import Path
from math import sin,cos,pi
from functools import lru_cache
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H303"
REFS=("https://tide.com/en-us/our-commitment/americas-number-one-detergent/our-products/laundry-pacs ; "
      "https://www.ariel.co.uk/en-gb/product/by-type/pods/ariel-original-all-in-1-pods ; "
      "https://www.persil.de/produkte/produktform/vordosiert.html")
O={}
FILM="01 Continuous clear thin-film packet with two undulating lobes"
RIM="04 Frosted and gently puckered perimeter flange"
DIV="05 Curved dividing seam relief"
WITNESS="06 Tiny visible peripheral compression waves"
LOBES={-1:("02 Sage enclosed left fill display",-.485,.396,.865,.01025,.00469),
        1:("03 Clay enclosed right fill display",.457,.368,.796,.00795,.00393)}

def world(u,v):
    x=.02445*u*np.sqrt(1.-.365*v*v)
    y=.02008*v*np.sqrt(1.-.31*u*u)
    x+=.00225*sin(1.37*pi*v)*(1.-abs(u))**1.17
    x+=.00042*sin(4.8*v+.29)*u*u
    y+= .00048*sin(4*u+.32)*v
    return x,y

def h0(u,v):
    return .00028*u+.00027*v+.00023*sin(3.8*v+1.6*u)+.00011*cos(7.9*v-1.2*u)

def ripple(u,v):
    e=max(abs(u),abs(v))
    return e**9*(.000070*sin(42*u+34*v)+.000092*cos(48*u-21*v))+.000033*cos(26*u+12*v)

def hills(u,v):
    a,b=0.,0.
    for n,c,w,h,t,d in LOBES.values():
        p=(u-c)/w
        q=(v-.029*p)/h
        r=max(0.,1.-abs(p)**3.25-abs(q)**3.1)**.61
        a+=t*r*(1.+.081*p-.035*q)
        b+=d*r*(1.-.070*p+.058*q)
    return a,b

def thick(u,v,layer):
    A,B=hills(u,v);z=h0(u,v)+ripple(u,v)
    press=.00020+.000027*cos(9.4*u+15.1*v)
    return z+(A+press if layer==0 else -B-press*.79)

@lru_cache(maxsize=1)
def continuous():
    U=np.linspace(-1.,1.,143);W=np.linspace(-1.,1.,125);nx=len(U);K=len(U)*len(W)
    V=[(*world(u,v),thick(u,v,j)) for j in (0,1) for v in W for u in U]
    F=[];UV=[]
    for a in (0,1):
        for i,v in enumerate(W[:-1]):
            for j,u in enumerate(U[:-1]):
                k=a*K+i*nx+j
                q=(k,k+1,k+nx+1,k+nx)
                q=q if a==0 else q[::-1]
                F.append(q);UV.append(tuple((((d-a*K)%nx)/(nx-1),((d-a*K)//nx)/(len(W)-1)) for d in q))
    E=list(range(nx))+list(range(2*nx-1,K,nx))+list(range(K-2,K-nx-1,-1))+list(range(K-2*nx,0,-nx))
    for a,b in zip(E,E[1:]+E[:1]):
        F.append((b,a,a+K,b+K));UV.append(((.22,.82),(.29,.82),(.29,.89),(.22,.89)))
    return V,F,UV

def stack(P,fn,ring=112,c=True):
    V=[fn(p,j) for p in P for j in range(ring)];F=[];U=[]
    J=len(P)
    for i in range(J if c else J-1):
        a=(i+1)%J
        for j in range(ring):
            k=(j+1)%ring;F.append((i*ring+j,i*ring+k,a*ring+k,a*ring+j))
            U.append(((j/ring,i/J),((j+1)/ring,i/J),((j+1)/ring,(i+1)/J),(j/ring,(i+1)/J)))
    if not c:
        for i in (0,J-1):
            f=len(V);V.append(tuple(np.mean(V[i*ring:(i+1)*ring],axis=0)))
            for j in range(ring):
                k=(j+1)%ring;F.append((i*ring+j,i*ring+k,f))
                U.append(tuple((.5+.45*cos(2*pi*t/ring),.5+.45*sin(2*pi*t/ring)) for t in (j,k))+((.5,.5),))
    return V,F,U

def inner_uv(s,r,a):
    n,c,w,h,t,d=LOBES[s]
    co,si=cos(a),sin(a)
    u=c+w*r*np.sign(co)*abs(co)**(2./3.25)
    v=h*r*np.sign(si)*abs(si)**(2./3.10)+.029*(u-c)/w
    return u,v

def fill(s):
    # Independent enclosed display masses. Their surfaces lie strictly
    # within the continuous film in both directions and do not intermix.
    P=list((t,1) for t in np.linspace(.011,.970,45))+[(.973,.54),(.975,.0),(.973,-.54)]
    P+=list((t,-1) for t in np.linspace(.970,.012,45))
    def f(row,j):
        r,k=row;u,v=inner_uv(s,r,2*pi*j/144)
        z=h0(u,v)+ripple(u,v)
        A,B=hills(u,v)
        return (*world(u,v),z+(k*(A-.00024) if k>=0 else k*(B-.00018)))
    return stack(P,f,144,False)

def pipe(P,w,h,closed=False,N=20):
    P=np.asarray(P,dtype=float)
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0) if closed else np.gradient(P,axis=0)
    T/=np.linalg.norm(T,axis=1)[:,None]
    a=np.cross(T,((0,0,1)));a/=np.linalg.norm(a,axis=1)[:,None]
    b=np.cross(T,a)
    return stack(range(len(P)),lambda j,i:tuple(P[j]+w*cos(2*pi*i/N)*a[j]+h*sin(2*pi*i/N)*b[j]),N,closed)

def ring_shape(n=.982,N=100):
    # Actual closed skirt outlining the packet. Avoid repeated corners
    # in the perimeter loop and use the same seam warp as the membrane.
    return [(u,v) for u,v in (
        [(x,-n) for x in np.linspace(-n,n,N,endpoint=False)]+[(n,y) for y in np.linspace(-n,n,N,endpoint=False)]+
        [(x,n) for x in np.linspace(n,-n,N,endpoint=False)]+[(-n,y) for y in np.linspace(n,-n,N,endpoint=False)])]

def perimeter():
    P=[(*world(u,v),h0(u,v)+ripple(u,v)+.000038) for u,v in ring_shape()]
    return pipe(P,.00056,.000205,True,18)

def partition():
    P=[(*world(.010,v),thick(.010,v,0)-.000044) for v in np.linspace(-.910,.910,89)]
    return pipe(P,.00089,.00017,False,26)

def waves():
    V=[];F=[];U=[]
    P=ring_shape(.963,14)
    # Avoid the four sharpest corner portions; hand-shaped wavelets are
    # short arc signatures, not an industrial construction procedure.
    P=[p for j,p in enumerate(P) if j%14 not in (0,1,13) and j%2==0]
    for j,(u,v) in enumerate(P):
        du,dv=(.017,0.) if abs(v)>.960 else (0.,.017)
        B=[]
        for t in np.linspace(-1.,1.,13):
            x,y=u+du*t,v+dv*t
            if du:y+=.007*(1-t*t)
            else:x+=.007*(1-t*t)
            B.append((*world(x,y),thick(x,y,0)+.000027+.000065*(1-t*t)))
        a,b,c=pipe(B,.00012+.000019*cos(j),.000092,False,12)
        q=len(V);V.extend(a);F.extend(tuple(q+i for i in e) for e in b);U.extend(c)
    return (V,F,U),2*len(P)

@lru_cache(maxsize=1)
def specs():
    g,k=waves()
    return ((FILM,continuous(),"film",2),(LOBES[-1][0],fill(-1),"sage",2),
            (LOBES[1][0],fill(1),"clay",2),(RIM,perimeter(),"edge",0),
            (DIV,partition(),"edge",2),(WITNESS,g,"edge",k))

def materials(out):
    N=896;v,u=np.mgrid[0:N,0:N].astype(np.float32)/(N-1);rng=np.random.default_rng(303)
    grain=rng.normal(0.,.007,size=u.shape)
    f=(np.maximum(np.abs(u-.5),np.abs(v-.5))*.2)
    film=np.clip(.102+f+grain+.008*np.cos(2*pi*(24*u+41*v)),.066,.239).astype(np.float32)
    edge=np.clip(.252+.039*np.sin(2*pi*(72*u+4*v))+.018*np.cos(154*v-59*u)+grain,.161,.39).astype(np.float32)
    M={"film":image_from_values("H303 tiny clear sheet gloss undulation",film,out/"clear-film-roughness.png","Non-Color"),
       "edge":image_from_values("H303 soft diffusion at sealed edge",edge,out/"edge-roughness.png","Non-Color")}
    Q=(("film","Clear bag film, slightly softened photographic specular",(.932,.965,.958),.123,1.385,.944),
       ("edge","Hazy transparent folded edge and center spine",(.618,.715,.643),.267,1.415,.562),
       ("sage","Muted juniper green enclosed color with wet sheen",(.141,.383,.274),.211,1.348,.269),
       ("clay","Mutely warm clay enclosed color with wet sheen",(.411,.197,.124),.234,1.348,.252))
    O.clear()
    for k,name,C,r,ior,t in Q:
        a=bpy.data.materials.new(name=name);a.use_nodes=True;a.diffuse_color=(*C,1.)
        p=a.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(*C,1.)
        p.inputs["Roughness"].default_value=r;p.inputs["IOR"].default_value=ior
        p.inputs["Transmission Weight"].default_value=t;p.inputs["Specular IOR Level"].default_value=.31
        if k in M:
            w=a.node_tree.nodes.new("ShaderNodeTexImage");w.image=M[k];w.interpolation="Linear"
            a.node_tree.links.new(w.outputs["Color"],p.inputs["Roughness"])
        O[k]=a

def hit(T,p,d,L):
    return T.ray_cast(p,d,L)[3]

def assess(T,V,over):
    # Independent rays verify the filled lobes sit inside the closed
    # packet from top and bottom. The separate seam strip remains empty.
    enclosing=0;sep=0;per=0;flat=[];clear=[]
    for s in (-1,1):
        K=T[LOBES[s][0]]
        for r in np.linspace(.07,.88,13):
            for a in np.linspace(0,2*pi,45,endpoint=False):
                u,v=inner_uv(s,r,a);x,y=world(u,v)
                for sign in (-1,1):
                    p=(x,y,.021*sign);d=(0.,0.,-sign)
                    h=hit(T[FILM],p,d,.045);q=hit(K,p,d,.045)
                    if h is None or q is None or not .00029<q-h<.00066:
                        raise ValueError(("lost physically enclosed offset",s,r,a,sign,h,q))
                    clear.append(q-h);enclosing+=1
        if over(FILM,LOBES[s][0]):raise ValueError(("display fill breaks outer skin",s))
    if over(LOBES[-1][0],LOBES[1][0]):raise ValueError("distinct color volumes must not intersect")
    for v in np.linspace(-.858,.842,89):
        x,y=world(.010,v)
        for u in (.00001,.00044,-.00044):
            p=(x+u,y,.016)
            if any(hit(T[LOBES[s][0]],p,(0,0,-1),.034) is not None for s in (-1,1)):
                raise ValueError(("continuous separating ribbon contains fill",v,u))
            a=hit(T[FILM],p,(0,0,-1),.025);b=hit(T[FILM],(x+u,y,-.016),(0,0,1),.025)
            if a is None or b is None or not .00025<.032-a-b<.00051:
                raise ValueError(("empty ribbon must remain a thin closed sheet",v,u,a,b))
            flat.append(.032-a-b);sep+=1
    for u,v in ring_shape(.978,34):
        x,y=world(u,v);p=(x,y,.021)
        if hit(T[FILM],p,(0,0,-1),.035) is None or hit(T[RIM],p,(0,0,-1),.035) is None:
            raise ValueError(("folded perimeter detached or discontinuous",u,v))
        per+=1
    for n in (RIM,DIV,WITNESS):
        if not over(FILM,n):raise ValueError(("raised seam folds not attached",n))
    return {"independent_bilobed_envelope_pair_probes":enclosing,"empty_partition_probes":sep,
            "closed_bound_perimeter_witnesses":per,
            "model_only_fill_to_skin_offset_mm":np.round([min(clear)*1000,max(clear)*1000],6).tolist(),
            "model_only_seam_relief_band_mm":np.round([min(flat)*1000,max(flat)*1000],6).tolist()}

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H303 enclosed pod roughness and fold UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def audit_mesh(o,fmt):
    b=bmesh.new()
    b.from_mesh(o.data)
    if fmt!="glb":
        return b
    # glTF splits display normals and UVs into vertex records. Blender's
    # importer only rejoins position+normal. Check canonical geometric
    # connectivity position-exactly without altering the rendered mesh/UVs.
    representative={};mapping={};ix={}
    for v in b.verts:
        p=tuple(v.co)
        if not all(np.isfinite(p)):
            raise ValueError(f"non-finite GLB position in {o.name}")
        q=representative.get(p)
        if q is None:
            representative[p]=v
            ix[v]=len(representative)-1
        else:
            mapping[v]=q
            ix[v]=ix[q]
    faces=set();edge={}
    for face in b.faces:
        f=tuple(ix[v] for v in face.verts)
        key=tuple(sorted(f))
        if len(set(f))!=len(f) or key in faces:
            raise ValueError(f"collapsed or duplicated geometric GLB face in {o.name}")
        faces.add(key)
        for a,c in zip(f,f[1:]+f[:1]):
            h=(min(a,c),max(a,c))
            n,w=edge.get(h,(0,0))
            edge[h]=(n+1,w+(1 if a<c else -1))
    if any(v!=(2,0) for v in edge.values()):
        raise ValueError(f"geometric GLB seam not closed or inconsistently wound in {o.name}")
    if mapping:
        bmesh.ops.weld_verts(b,targetmap=mapping)
        if len(b.verts)!=len(representative) or len(b.faces)!=len(faces) or len(b.edges)!=len(edge):
            raise ValueError(f"exact GLB adjacency restoration changed geometry in {o.name}")
    return b




def audit(out,fmt):
    _,OB=load(out,fmt);target={n:k for n,g,m,k in specs()}
    if set(OB)!=set(target):raise ValueError(f"expected strictly isolated film props only {sorted(set(target)^set(OB))}")
    count=0;V={}
    for n,o in OB.items():
        b=audit_mesh(o,fmt);chi=len(b.verts)-len(b.edges)+len(b.faces)
        vol=b.calc_volume(signed=True)
        area=min((f.calc_area() for f in b.faces),default=0.)
        border=sum(not e.is_manifold for e in b.edges)
        UV=o.data.uv_layers.active
        badUV=UV is None or not len(UV.data) or any(not all(np.isfinite(q.uv)) for q in UV.data)
        if chi!=target[n] or not np.isfinite(vol) or vol<=0 or border or not np.isfinite(area) or area<1e-15 or badUV:
            raise ValueError(f"invalid inert packet component {n!r}: chi={chi}, expected={target[n]}, "
                             f"signed_vol={vol}, nonmanifold_edges={border}, min_face_area={area}, bad_uv={badUV}")
        count+=len(b.verts);b.free()
        V[n]=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices])
    dm=np.ptp(np.vstack(list(V.values())),axis=0)*1e3
    if not (48.<dm[0]<52. and 39.<dm[1]<42. and 13.<dm[2]<17.):
        raise ValueError(f"outside isolated seam packet envelope {dm}")
    T={n:tree(o) for n,o in OB.items()};Q=assess(T,V,lambda a,b:bool(T[a].overlap(T[b])))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if (m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target)
                or len(d.get("images",[]))!=2 or any("bufferView" not in j for j in d["images"])):
            raise ValueError("isolated packet and original roughness textures missing")
        extension="KHR_materials_transmission"
        a={j["name"]:j for j in d.get("materials",[])}
        keys=[j for j in a if "Clear bag film" in j]
        if not keys or a[keys[0]].get("extensions",{}).get(extension,{}).get("transmissionFactor",0.)<.89:
            raise ValueError("not a genuine translucent envelope")
        if any(any(j.get("emissiveFactor",())) for j in d.get("materials",[])):
            raise ValueError("no emissive package materials")
    return {"format":fmt,"isolated_part_meshes":len(OB),"welded_vertices":count,"whole_bounds_mm":np.round(dm,6).tolist(),**Q,
            "scope":"Inert original display mesh only. No real materials, components, percentages, manufacture or use instructions."}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in specs()]
    P[0]["scope"]="Inert original 3D laundry pac prop. Closed thin envelope, two nonintersecting colored display volumes, curved center seam; not formulation, manufacture or usage advice."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view=="reverse":
        M=Matrix.Rotation(pi,4,'X')
        for o in OB.values():o.matrix_world=M@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    floor.location.z=-.01096 if view=="reverse" else -.00550
    stage(OB,view)
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.087,.071,.057,1.);p.inputs["Roughness"].default_value=.839
    p.inputs["Specular IOR Level"].default_value=.162
    V={"hero":((.055,-.096,.069),(.000,-.002,.0027),.070,.855,-2.26,.047),
       "seam":((.021,-.040,.093),(.000,-.002,.0033),.059,.885,-2.20,.041),
       "reverse":((-.056,-.055,.076),(.000,.000,-.003),.071,.838,-2.22,.045),
       "edge":((.053,-.096,.028),(.003,-.004,.003),.063,.790,-2.22,.040)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    sc.cycles.transmission_bounces=10
    k=sc.world.node_tree.nodes["Background"];k.inputs["Strength"].default_value=.17
    k.inputs["Color"].default_value=(.245,.217,.190,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.24,-.68,.89);l.data.energy=540*side;l.data.size=.73*s0;l.data.size_y=.42*s0;l.data.color=(1.,.928,.856)
        elif l.location.y>0:
            o=(.84,.95,.62);l.data.energy=449*side;l.data.size=.68*s0;l.data.size_y=.47*s0;l.data.color=(.900,.950,1.)
        else:
            o=(1.13,-.38,.48);l.data.energy=173*side;l.data.size=.63*s0;l.data.size_y=.46*s0;l.data.color=(1.,.950,.890)
        if view=="seam":o=(o[0],o[1]*1.25,o[2]*.65)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp;sc.render.filepath=str(d)
    bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","seam","reverse","edge"),default="hero")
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
