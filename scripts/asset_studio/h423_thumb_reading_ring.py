"""H423 / Junia: walnut one-thumb reading ring with rounded page-support wings.
Functional morphology reference only: https://www.thumbthing.com/product/thumbthing
One original shape/size; removable-appearance inner liner and two page contact
pads are separate mesh parts. Proof book is created only at render, never saved
in either export. Geometric fit only, not a human-comfort or book-clamping claim.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|reverse [px] [spp]
"""
import math,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H423"
WRAP="01 Hand rubbed walnut butterfly"
SOFT="02 Molded soft olive thumb sleeve"
PADS=("03 Left paper contact pad","04 Right paper contact pad")
WOOD="Warm ribbon walnut"
LINER="Soft moss elastomer"
SUEDE="Warm light cork leather"
ZC=22.65
RX=11.72
RZ=10.86
IX=10.72
IZ=9.89
N=208

def flat(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True
    d=a.node_tree.nodes["Principled BSDF"].inputs
    d["Base Color"].default_value=(*c,1);d["Roughness"].default_value=r;d["Metallic"].default_value=m
    return a

def wood(out):
    rng=np.random.default_rng(423712)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    g=lattice(rng,23);m=lattice(rng,116);f=lattice(rng,559)
    x=v+.029*np.sin(math.tau*(u*1.19+.24))+ .009*np.cos(math.tau*(2*u+.86*v))
    growth=np.sin(math.tau*(25*x+.21*g));band=np.sin(math.tau*(68*x+.15*m))
    pore=np.exp(-7.7*np.abs(band))*(.49+.51*m)
    tint=1.+.094*growth+.052*g+.029*m-.056*pore
    C=tint[...,None]*np.array([.526,.346,.219],np.float32)
    return material(out,WOOD,C,.51+.045*m+.025*pore,.010*growth-.0083*pore+.0023*f,93.7)

def outer():
    kl=np.asarray(((45.55,8.52),(44.30,10.45),(40.3,12.02),(34.10,14.49),(27.48,16.51),
      (23.15,18.12),(19.75,26.06),(15.43,32.70),(9.36,36.24),(2.49,37.65),(-4.48,37.64),
      (-10.87,35.40),(-15.66,31.25),(-19.15,25.53),(-23.11,18.67),(-29.67,16.35),
      (-37.01,13.81),(-43.29,11.0),(-45.02,9.45),(-44.34,7.26),(-41.48,6.75),(-37.3,7.19),
      (-31.07,6.36),(-24.63,5.16),(-18.54,3.18),(-11.24,2.18),(-5.53,1.14),
      (-.15,.13),(5.42,.82),(11.32,2.03),(17.87,3.16),(24.62,4.68),(32.45,6.10),(40.09,6.76),
      (43.93,7.42)))
    # Once around the analytic polar frame, using periodic shape-preserving
    # slopes keeps the softened wing silhouette strictly single-valued.
    P=kl-np.array([0.,ZC]);a=np.unwrap(np.arctan2(P[:,1],P[:,0]));r=np.linalg.norm(P,axis=1)
    if np.any(np.diff(a)<=0):raise ValueError("Original outline station order")
    A=np.r_[a[-1]-math.tau,a,a[0]+math.tau];R=np.r_[r[-1],r,r[0]]
    z=np.diff(R)/np.diff(A)
    m=np.zeros(len(r))
    for i in range(len(r)):
        if z[i]*z[i+1]>0:m[i]=2./(1./z[i]+1./z[i+1])
    M=np.r_[m[-1],m,m[0]]
    q=a[0]+np.mod(np.arange(N)*math.tau/N-a[0],math.tau)
    i=np.searchsorted(A,q,"right")-1;h=A[i+1]-A[i];v=(q-A[i])/h
    return (2*v**3-3*v*v+1)*R[i]+(v**3-2*v*v+v)*h*M[i]+(-2*v**3+3*v*v)*R[i+1]+(v**3-v*v)*h*M[i+1]

def frame_rows():
    a=np.arange(N)*math.tau/N;c,s=np.cos(a),np.sin(a)
    r=outer();RR=[]
    for y,d in ((-7.49,1.20),(-7.14,.62),(-6.53,.23),(-5.84,0.),
                 (5.80,0.),(6.45,.21),(7.11,.61),(7.47,1.14)):
        # Soft sculpting: the wings narrow at their tips in the front/rear direction.
        x=(r-d)*c;z=ZC+(r-d)*s
        Y=y*(1.-.27*np.clip((np.abs(x)-18.)/28,0,1)**1.18)
        RR.append(np.c_[x,Y,z])
    for y,dx,dz in ((7.47,.90,.91),(7.11,.48,.47),(6.50,.17,.18),(5.72,0.,0.),
                    (-5.78,0.,0.),(-6.50,.17,.18),(-7.11,.48,.47),(-7.49,.89,.90)):
        RR.append(np.c_[(RX+dx)*c,np.full(len(c),y),ZC+(RZ+dz)*s])
    return np.asarray(RR)

def tube_rows():
    a=np.arange(N)*math.tau/N;c,s=np.cos(a),np.sin(a)
    f=[]
    for y,x,z in ((-7.10,RX+.44,RZ+.431),(-6.51,RX+.213,RZ+.231),
      (-5.70,RX+.048,RZ+.060),(5.71,RX+.054,RZ+.059),(6.49,RX+.22,RZ+.232),
      (7.09,RX+.45,RZ+.431),(7.11,IX+.64,IZ+.63),(6.54,IX+.307,IZ+.31),
      (5.79,IX+.096,IZ+.11),(4.15,IX,IZ),(-4.14,IX,IZ),
      (-5.80,IX+.098,IZ+.108),(-6.54,IX+.306,IZ+.31),(-7.11,IX+.64,IZ+.63)):
        f.append(np.c_[x*c,np.full(len(a),y),ZC+z*s])
    return np.asarray(f)

def leaf_z(x):
    u=np.asarray(x)
    soft=np.sqrt(u*u+2.5*2.5)-2.5
    return .154*soft-.000115*soft**2

def rounded(w,d,r,n=17):
    P=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        P.extend(np.c_[u*(w/2-r)+r*np.cos(a),v*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def pad_rows(side):
    A=[]
    for w,d,r,z in ((13.71,4.62,1.87,.059),(14.16,5.0,2.06,.157),(14.4,5.31,2.16,.32),
       (14.38,5.27,2.13,1.91),(13.77,4.88,1.94,2.24),(13.12,4.35,1.76,2.40)):
        v=rounded(w,d,r)+[side*29.5,-.16]
        A.append(np.c_[v,leaf_z(v[:,0])+z])
    return np.asarray(A)

def arrays(A,ring=False,pad=False,surface=False):
    j,n=A.shape[:2];P=A.reshape(-1,3);F=[];U=[]
    uv=lambda p:(.50+p[0]/93.7,.5+(p[2]-20.)/45.3) if not surface else (.5+p[0]/228.,.5+p[1]/170.)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(uv(P[k]) for k in F[-1])
    for i in range(j if ring else j-1):
        z=(i+1)%j
        for m in range(n):
            b=(m+1)%n;f=(i*n+m,i*n+b,z*n+b,z*n+m);F.append(f)
            if ring and i not in (7,j-1):
                U.extend(((m/n,i/j),((m+1)/n,i/j),((m+1)/n,(i+1)/j),(m/n,(i+1)/j)))
            else:U.extend(uv(P[k]) for k in f)
    if not ring:
        F.append(tuple((j-1)*n+k for k in range(n)));U.extend(uv(P[k]) for k in F[-1])
    if pad:
        Q=np.r_[P,A[[0,-1]].mean(axis=1)]
        F=F[1:-1];U=U[n:-n]
        for v in range(n):
            l=(v+1)%n
            for f in ((j*n,l,v),(j*n+1,(j-1)*n+v,(j-1)*n+l)):
                F.append(f);U.extend(uv(Q[k]) for k in f)
        P=Q
    return P,F,U

def mesh(n,R,mat,ring=False,pad=False,surface=False):
    P,F,U=arrays(R,ring,pad,surface)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source "+n)
    m.materials.append(mat)
    m.uv_layers.new(name="Junia physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4 or pad
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def assemble(out):
    W=wood(out);L=flat(LINER,(.392,.436,.219),.61);P=flat(SUEDE,(.532,.375,.238),.76)
    mesh(WRAP,frame_rows(),W,True);mesh(SOFT,tube_rows(),L,True)
    for n,s in zip(PADS,(-1,1)):mesh(n,pad_rows(s),P,False,True)

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Run this recipe from main house-building")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,mode):
    s=[k.material for k in o.material_slots]
    if len(s)!=1 or s[0] is None or s[0].name!=m or not o.data.uv_layers or \
       {f.material_index for f in o.data.polygons}!={0}:raise ValueError("Expected measured UV and material "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh()
    b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not f.is_manifold for f in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not k.is_manifold or not k.is_contiguous for k in b.edges)
    t=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if f or t or v<=0:raise ValueError("Actual reopened bad solid "+str((o.name,f,t,v)))
    P=np.asarray([tuple(k.co) for k in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,l):
    v,_,_,r=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),l*.001)
    return None if v is None else r*1000.

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    E={WRAP:WOOD,SOFT:LINER,**{n:SUEDE for n in PADS}}
    if set(O)!=set(E):raise ValueError("Named wood, liner or paper pads missing")
    D={n:inspect(o,E[n],mode) for n,o in O.items()}
    p,b=D[WRAP];s=D[SOFT][1]
    if not 90.1<np.ptp(p[:,0])<91.6 or not b.overlap(s):
        raise ValueError("Measured whole ring outline or liner fails seating")
    margins=[];valid_counts=0
    for y in (-6.1,-3.22,0.,3.22,6.1):
        for a in np.linspace(.014,math.tau+.014,48,endpoint=False):
            C=(math.cos(a),0.,math.sin(a))
            V=ray(s,(0,y,ZC),C,17.)
            if V is None:raise ValueError("Through thumb wall missing")
            g=1/math.sqrt((C[0]/10.30)**2+(C[2]/9.47)**2)
            if not .37<V-g<1.11:raise ValueError("Thumb sleeve gauge cannot fit "+str((y,V,g)))
            margins.append(V-g)
            valid_counts+=1
    for x,z in ((0.,0.),(-8.8,0.),(8.8,0.),(0.,8.2),(0.,-8.2),(-6,5),(6,-5)):
        if any(ray(t,(x,-14.,ZC+z),(0,1,0),28.) is not None for t in (s,b)):
            raise ValueError("Thumb aperture does not pass through")
    touches=[]
    for i,side in enumerate((-1,1)):
        n=PADS[i];t=D[n][1]
        if not t.overlap(b):raise ValueError("Soft wing seat detached")
        for x in (26.,28.4,31.,33.):
            v=ray(t,(side*x,0.,leaf_z(side*x)-.55),(0,0,1),5.)
            w=ray(b,(side*x,0.,leaf_z(side*x)-.55),(0,0,1),9.)
            if v is None or w is None or not .045<v-.55<.137 or not .31<w-v<2.31:
                raise ValueError("Both leaf supports fail their physical contact zone "+str((side,x,v,w)))
            touches.append(v-.55)
    report=dict(status="passed",format=mode,solid_parts=len(D),real_width_mm=float(np.ptp(p[:,0])),
        checked_bore_profiles=valid_counts,nominal_hard_gauge_mm=[20.6,18.94],
        liner_gauge_gap_mm=[min(margins),max(margins)],paired_paper_contacts_mm=touches,
        scope="Geometric bore and resting support model, no human fit guarantee.")
    with (out/("h423-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def book(out):
    N=RESOLUTION;q=(np.arange(N,dtype=np.float32)+.5)/N-.5
    x=abs(q[None,:]*228.);y=q[:,None]*170.
    P=(1+.012*np.cos(x*2.73+y*.78)+.008*np.cos(y*17.7-x*.71))[...,None]*np.array([.785,.710,.569],np.float32)
    L=np.zeros((N,N),bool)
    # Fictitious type rhythm and chapter dividers, no copied literary content.
    for i in range(23):
        v=55.7-i*5.13
        L|=(np.abs(y-v)<(.31+.16*(i%4==0)))&(x>15.)&(x<(88.4-(i%6)*2.71))&(np.sin(2.37*x+i*.63)+.37*np.cos(5.43*x)>.07)
    for XX,YY in ((46.3,64.1),(36.72,-67.1)):
        L|=((x-XX)**2+(1.35*(y-YY))**2<23.1)&(abs(np.sin(x*2.1+y*.65))>.72)
    P[L]=(.392,.360,.289)
    paper=flat("Photo only antique unbranded book paper",(.744,.682,.568),.88)
    n=paper.node_tree.nodes.new("ShaderNodeTexImage");n.image=save_image("Photo only original book layout",P,False,output=out,pack=True)
    paper.node_tree.links.new(n.outputs["Color"],paper.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    hard=flat("Photo only moss cloth book cover",(.249,.306,.222),.78)
    raw=flat("Photo only stacked paper page cut",(.697,.642,.524),.85)
    for s in (-1,1):
        def rows(lim,length,lower,upper):
            R=[]
            for xx in np.linspace(0.,lim,64):
                x=s*xx;curve=float(leaf_z(x))
                ys=length-1.2*(xx/lim)**8
                R.append(np.array([[x,-ys,curve+lower],[x,ys,curve+lower],
                                   [x,ys,curve+upper],[x,-ys,curve+upper]]))
            return np.asarray(R)
        mesh("Photo only board cover "+str(s),rows(113.0,81.7,1.20,3.2),hard,surface=True)
        mesh("Photo only text block "+str(s),rows(109.9,79.2,3.14,14.78),raw,surface=True)
        mesh("Photo only typeset leaf "+str(s),rows(109.7,78.9,14.76,15.),paper,surface=True)

def render(out,mode,view,w="1920",spp="64"):
    C={"hero":((.088,-.147,.121),(0.,0.,.019),.137),
       "detail":((-.056,-.103,.072),(.003,0.,.024),.085),
       "reverse":((.062,.173,.094),(0.,0.,.018),.139),
       "use":((-.185,-.224,.220),(0.,-.002,.023),.341)}
    p,t,s=C[view];p=tuple(p)
    path=out/(mode+"-"+view+"-"+w+".png")
    if path.exists():raise FileExistsError(path)
    sc=load(out,ASSET,mode)
    if view=="use":
        for o in sc.objects:
            if o.type=="MESH":o.location.z+=.015
        book(out)
    camera=studio(sc);camera.location=p;orient(camera,t)
    camera.data.type="ORTHO";camera.data.ortho_scale=s;camera.data.clip_start=.001
    m=bpy.data.materials.get("Temporary - matte gray")
    if m:m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.342,.375,.337,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    v=outdir(r)
    if a=="build" and not args:return build(v)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(v,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(v,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|reverse [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
