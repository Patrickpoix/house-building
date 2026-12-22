"""H426 / Ormi: hand-rocking blotter with replaceable absorbent paper.
Class/function reference: https://ar.culture.ru/en/subject/press-pape-dlya-promokaniya-chernil
and https://www.galenleather.com/products/rocking-ink-blotter
Original open warm brass grip, walnut saddle, paper and cork underlay as
separate solids. No claimed absorbency, release forces or paper drying times.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|reverse [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H426"
SHOE="01 Burnished walnut curved rocker saddle"
GRIP="02 Through open arched palm handle"
CORK="03 Soft cork compensating carrier"
PAPER="04 Replaceable terracotta blotting sheet"
L="05 Left captive bronze refill latch"
R="06 Right captive bronze refill latch"
BOSS=("07 Low left small grip collar","08 Low right small grip collar")
MW="Plain oiled walnut saddle"
MB="Champagne warm hand-brushed bronze"
MC="Graphite natural cork backing"
MP="Peach porous blotting paper"
RR=104.6

def expects():
    return {SHOE:MW,GRIP:MB,CORK:MC,PAPER:MP,L:MB,R:MB,**{k:MB for k in BOSS}}

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def wood(out):
    r=np.random.default_rng(42637)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    k=lattice(r,23);m=lattice(r,163);f=lattice(r,624)
    dev=.021*np.sin(math.tau*(u*.95+.18))+.007*np.cos(math.tau*(2.2*u+.44*v))
    grain=np.sin(math.tau*(27.*(v+dev)+.17*k))
    pit=np.exp(-8.7*np.abs(np.sin(math.tau*(61*(v+dev)+.15*k))))*(.53+.47*m)
    c=(1+.086*grain+.055*k+.023*m-.062*pit)[...,None]*np.array([.463,.309,.201],np.float32)
    return material(out,MW,c,.54+.032*m+.025*pit,.0076*grain-.0082*pit+.0015*f,124.6)

def paper_texture(out):
    r=np.random.default_rng(426721)
    m=lattice(r,41);a=lattice(r,291);f=lattice(r,668)
    w=np.maximum(0.,a+.47*f-.41);p=np.maximum(0.,.78*f-.84)
    C=((1.+.049*m+.041*a+.019*f)*(1.-.074*w-.025*p))[...,None]*np.array([.762,.542,.444],np.float32)
    return material(out,MP,C,.81+.044*a+.025*p,.0099*a+.0027*f-.0068*w,123.0)

def ease(t):
    t=np.clip(t,0.,1.);return t*t*(3.-2.*t)

def arc(x):
    x=np.asarray(x)
    return RR-np.sqrt(RR*RR-x*x)

def rounded(w,d,r,n=17):
    A=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        A.extend(np.c_[u*(w/2-r)+r*np.cos(a),v*(d/2-r)+r*np.sin(a)])
    return np.asarray(A)

def laminate(k):
    A=[]
    if k=="wood":
        x0=61.28;N=152
    elif k=="carrier":x0=60.57;N=151
    else:x0=59.66;N=168
    for x in np.linspace(-x0,x0,N):
        tip=ease((abs(x)-52.7)/8.86)
        if k=="wood":
            w=49.90-7.46*tip;low=arc(x)+1.74
            t=30.83-.013*abs(x)-1.26*tip-low
            off=2.05-.39*tip
        elif k=="carrier":
            w=47.73-4.98*tip;low=arc(x)+.800;t=1.08;off=.25
        else:w=47.1-4.47*tip;low=arc(x);t=.852;off=.077
        p=rounded(w,t,off,14)
        A.append(np.c_[np.full(len(p),x),p[:,0],p[:,1]+low+t/2])
    return np.asarray(A)

def latch(side):
    p=[]
    for x in np.linspace(52.90,61.25,52):
        a=(x-52.90)/8.35
        width=36.6+10.6*ease(a)
        height=1.28+.60*ease(a)
        z=arc(x)+.65+1.90*ease(a)
        q=rounded(width,height,min(height*.42,.64),12)
        p.append(np.c_[np.full(len(q),side*x),q[:,0],z+q[:,1]+height/2.])
    return np.asarray(p)

def arch():
    a=np.arange(154)*math.tau/154;C=np.cos(a);S=np.sin(a)
    P=[]
    for y,rx,rz,z in ((-7.32,36.89,15.81,43.35),(-7.12,37.93,16.55,43.17),(-6.56,38.63,17.05,43.07),
                      (-5.71,39.0,17.41,43.06),(5.71,39.0,17.41,43.06),(6.53,38.63,17.05,43.07),
                      (7.09,37.93,16.55,43.17),(7.32,36.89,15.81,43.35),
                      (7.32,29.11,9.70,42.04),(7.07,28.72,9.24,42.04),
                      (6.40,28.42,8.93,42.04),(5.32,28.34,8.80,42.04),(-5.32,28.34,8.80,42.04),
                      (-6.40,28.42,8.93,42.04),(-7.07,28.72,9.24,42.04),(-7.32,29.11,9.70,42.04)):
        P.append(np.c_[rx*C*(1+.025*S),np.full(len(a),y),z+rz*S])
    return np.asarray(P)

def post(x):
    a=np.arange(100)*math.tau/100
    return np.asarray([np.c_[x+r*np.cos(a),.85*r*np.sin(a),np.full(len(a),z)] for r,z in
       ((4.25,27.92),(4.83,28.18),(5.20,28.66),(5.42,29.53),(5.26,31.05),(4.83,31.50),(4.64,32.73))])

def arrays(R,ring=False,paper=False,warp=False):
    j,n=R.shape[:2];P=R.reshape(-1,3);F=[];U=[]
    planar=lambda p:(.5+p[0]/124.6,.5+p[1]/54.0)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(planar(P[i]) for i in F[-1])
    for i in range(j if ring else j-1):
        h=(i+1)%j
        for z in range(n):
            a=(z+1)%n;f=(i*n+z,i*n+a,h*n+a,h*n+z);F.append(f)
            if paper:U.extend(planar(P[k]) for k in f)
            else:U.extend(((i/j,z/n),(i/j,(z+1)/n),((i+1)/j,(z+1)/n),((i+1)/j,z/n)))
    if not ring:
        F.append(tuple((j-1)*n+k for k in range(n)));U.extend(planar(P[i]) for i in F[-1])
    if warp:
        Q=np.r_[P,R[[0,-1]].mean(axis=1)]
        FF=F[1:-1];UU=U[n:-n]
        for i in range(n):
            v=(i+1)%n
            for f in ((j*n,v,i),(j*n+1,(j-1)*n+i,(j-1)*n+v)):
                FF.append(f);UU.extend(planar(Q[k]) for k in f)
        P,F,U=Q,FF,UU
    return P,F,U

def mesh(n,R,mat,ring=False,paper=False,warp=False):
    P,F,U=arrays(R,ring,paper,warp)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source geometry "+n)
    m.materials.append(mat);m.uv_layers.new(name="Ormi physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in m.polygons:p.material_index=0;p.use_smooth=(len(p.vertices)==4 or warp)
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def assemble(out):
    W=wood(out);P=paper_texture(out)
    B=solid(MB,(.528,.433,.304),.356,.72)
    C=solid(MC,(.204,.169,.135),.76)
    mesh(SHOE,laminate("wood"),W)
    mesh(CORK,laminate("carrier"),C)
    mesh(PAPER,laminate("paper"),P,False,True)
    mesh(GRIP,arch(),B,True)
    for n,x in zip(BOSS,(-25.,25.)):mesh(n,post(x),B)
    for n,s in ((L,-1),(R,1)):mesh(n,latch(s),B)

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main house-building")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,mode,m):
    k=[s.material for s in o.material_slots]
    if len(k)!=1 or k[0] is None or k[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Actual UV or material mismatch "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    n=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    t=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if n or t or v<=0:raise ValueError("Actual part invalid "+str((o.name,n,t,v)))
    P=np.array([tuple(k.co) for k in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,l):
    v,_,_,r=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),l*.001)
    return None if v is None else r*1000.

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expects()
    if set(O)!=set(E):raise ValueError("Lost named independent components")
    G={n:inspect(o,mode,E[n]) for n,o in O.items()}
    W=G[SHOE][1];P=G[PAPER][1];C=G[CORK][1];A=G[GRIP][1]
    if not 122.50<np.ptp(G[SHOE][0][:,0])<122.62 or not P.overlap(C) or not C.overlap(W) or not W.overlap(A):
        raise ValueError("Actual curved layers or welded grip lost their contact")
    for n in (L,R):
        if not W.overlap(G[n][1]) or not C.overlap(G[n][1]):
            raise ValueError("A stationery paper clip doesn't keep its underlying edge")
    for xx in np.linspace(-22.,22.,17):
        for z in (39.5,43.,47.):
            if ray(A,(xx,-13.,z),(0,1,0),26.) is not None:
                raise ValueError("Real open grip does not pass the finger gauge")
    sample=[]
    for x in np.linspace(-54,54,28):
        for y in (-15.7,-.6,15.7):
            p=ray(P,(x,y,-2.0),(0,0,1),36.)
            k=ray(P,(x,y,arc(x)+2.0),(0,0,-1),3.)
            if p is None or k is None or not -.012<p-2.-arc(x)<.025 or not .829<arc(x)+2.-k-(p-2.)<.866:
                raise ValueError("Actual paper deviates from the continuous arc or thickness")
            sample.append(p-2.-arc(x))
    Q=G[PAPER][0];M=np.vstack([pu for n,(pu,T) in G.items() if n!=PAPER])
    rolling=[]
    for f in (-25.,-13.,0.,13.,25.):
        a=math.radians(f);u=np.array([-math.sin(a),0.,math.cos(a)])
        a0=Q@u;idx=int(np.argmin(a0));rest=float((M@u).min()-a0[idx])
        if not .71<rest<.95 or abs(Q[idx,0]-RR*math.sin(a))>.91:
            raise ValueError("At a true working angle, non-paper component contacts or rocking drifts")
        rolling.append((f,float(Q[idx,0]),rest))
    report=dict(status="passed",format=mode,parts=len(G),actual_working_radius_mm=RR,contact_probes=len(sample),
       paper_profile_error_mm=[min(sample),max(sample)],actual_rocking_clearance=rolling,scope="Geometric paper sweep only.")
    with (out/("h426-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def notecard(out):
    n=RESOLUTION;v=(np.arange(n,dtype=np.float32)+.5)/n-.5
    x=v[None,:]*124.6;y=v[:,None]*54.
    q=1+.013*np.sin(3*x+.5*y)+.006*np.cos(4.6*x-3*y)
    C=q[...,None]*np.array([.763,.729,.640],np.float32)
    # Abstract curving marks, not a copy of anyone's signature or handwriting.
    h=np.zeros((n,n),np.float32)
    for z in (-16.3,-7.9,1.45,10.7,18.4):
        d=np.abs(y-z-1.18*np.sin(x*.306+z*.33))
        dots=(x> -45.1)&(x<46.2)&(np.sin(x*.72+z*.05)+.26*np.cos(x*.275)>.095)
        s=np.clip((.46-d)*18+.50,0,1)*dots
        h=np.maximum(h,s)
    C=C*(1-h[...,None])+h[...,None]*np.array([.247,.221,.218],np.float32)
    M=solid("Photo only warm ink practice paper",(.763,.727,.642),.84)
    N=M.node_tree.nodes.new("ShaderNodeTexImage")
    N.image=save_image("Photo only ink practice strokes",C,False,output=out,pack=True)
    N.extension="EXTEND";M.node_tree.links.new(N.outputs["Color"],M.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    t=rounded(111.4,65.7,5.06)
    t=t+np.array([9.2,-4.3])
    R=np.asarray([np.c_[t,np.full(len(t),z)] for z in (.051,.257)])
    mesh("Photo only contemporary correspondence card",R,M,paper=True)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.152,-.189,.142),(0.,0.,.027),.170),
       "detail":((.106,-.156,.073),(.021,0.,.020),.132),
       "reverse":((.105,-.165,.131),(0.,0.,.028),.176),
       "use":((-.154,-.193,.156),(0.,-.002,.027),.179)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,mode);O=[o for o in sc.objects if o.type=="MESH"]
    if view in ("use","reverse"):
        angle=math.radians(16.0 if view=="use" else 146.0)
        r=Matrix.Rotation(angle,4,"Y")
        m=min((r@o.matrix_world@q.co).z for o in O for q in o.data.vertices)
        lift=Matrix.Translation((0.,0.,(.000294 if view=="use" else .00008)-m))@r
        for o in O:o.matrix_world=lift@o.matrix_world
    if view=="use":notecard(out)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.294,.326,.288,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|reverse [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
