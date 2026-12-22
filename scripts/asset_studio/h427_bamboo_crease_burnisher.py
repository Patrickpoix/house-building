"""H427 / Sumi: rounded bamboo paper crease burnisher, an original desk tool.
Function reference (rounded-at-both-ends design and paper craft pressure):
https://www.gaylord.com/Preservation/Conservation-Tools-%26-Equipment/Bone-Folders/Genuine-Bone-Folder/p/HYB02624
https://www.lib.ncsu.edu/news/special-collections/tools-preservation-trade-things-lift-and-fold
One solid, no blade or cutting edge. No performance or manufacturing claim.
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

ASSET="H427"
BURNISHER="01 Sumi rounded bamboo crease burnisher"
BAMBOO="Amber bamboo with low sheen hand polished rails"
X0=75.
THETA=96
NY=116
NX=146
MILL=1.e-3

def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def profile(x,a,cap=None):
    """Length in millimetres. Positive a has the thumb relief, not a cutting face."""
    k=x/X0
    if cap is None:cap=np.sqrt(max(0.,1.-k*k))
    c=np.cos(a);s=np.sin(a)
    c=np.where(abs(c)<1.e-12,0.,c)
    s=np.where(abs(s)<1.e-12,0.,s)
    wid=(16.52+.61*np.cos((k+.25)*np.pi)+.22*k+.95*np.exp(-((k+.57)/.29)**2))*cap
    y0=1.07*np.sin(k*1.42)-.59
    y=y0+wid*np.sign(c)*abs(c)**.76
    bevel=(3.06+.83*np.exp(-((k-.14)/.49)**2)-.44*k)*cap**.82
    belly=3.53-.57*np.exp(-((k+.105)/.71)**4)
    relief=1.17*np.exp(-((x-2.4)/26.)**4)*np.exp(-((y+1.3)/7.55)**2)*cap
    z=belly+bevel*np.sign(s)*abs(s)**.76-relief*np.clip(s,0.,1.)**7
    return np.c_[np.full(np.size(y),x),y,z]

def geometry():
    P=[];F=[];U=[]
    A=np.arange(THETA)*math.tau/THETA
    t=np.linspace(0.,math.pi,NX+2)
    x=-X0*np.cos(t)
    for j in range(1,len(t)-1):P.extend(profile(x[j],A,math.sin(t[j])))
    P.extend(profile(-X0,np.array([0.]),0.));P.extend(profile(X0,np.array([0.]),0.))
    for j in range(NX-1):
        ul=(x[j+1]+X0)/(2.*X0);ur=(x[j+2]+X0)/(2.*X0)
        for i in range(THETA):
            l=(i+1)%THETA
            a=j*THETA+i;b=j*THETA+l;c=(j+1)*THETA+l;d=(j+1)*THETA+i
            v=i/THETA;w=(i+1)/THETA
            F.extend(((a,b,c),(a,c,d)))
            U.extend(((ul,v),(ul,w),(ur,w),(ul,v),(ur,w),(ur,v)))
    for i in range(THETA):
        l=(i+1)%THETA
        v=i/THETA;w=(i+1)/THETA;k=(i+.5)/THETA
        ul=(x[1]+X0)/(2.*X0);ur=(x[-2]+X0)/(2.*X0)
        F.extend(((NX*THETA,l,i),(NX*THETA+1,(NX-1)*THETA+i,(NX-1)*THETA+l)))
        U.extend(((0.,k),(ul,w),(ul,v),(1.,k),(ur,v),(ur,w)))
    P=np.asarray(P)
    P[:,2]-=.28
    return P,F,U

def bamboo(out):
    rng=np.random.default_rng(427892)
    n=RESOLUTION;k=(np.arange(n,dtype=np.float32)+.5)/n
    u=k[None,:];v=k[:,None]
    a=lattice(rng,29);b=lattice(rng,181);f=lattice(rng,714)
    wav=.008*np.sin(math.tau*(.78*u+.21))+.0036*np.cos(math.tau*(1.72*u+.71*v))
    grain=np.sin(math.tau*(55.*(v+wav)+.25*a+.085*b))
    pore=np.exp(-4.9*abs(np.sin(math.tau*(143.*(v+.9*wav)+.18*a+.15*b)) ))
    ell=np.maximum(0.,pore*(.8+.25*b)-.41+.18*f)
    warmjoint=np.exp(-((u-.273-.007*np.cos(math.tau*(3.8*v+.18)))/.013)**2)*(.51+.49*a)
    dense=np.cos(math.tau*(9.6*v+.075*a+.09*u))
    wash=.055*a+.024*b+.014*f+.029*dense-.045*warmjoint+.053*grain-.064*ell
    edge=.50+.50*np.cos(math.tau*(2.*v+.033))
    C=(1.+wash+.044*edge)[...,None]*np.array([.675,.460,.259],np.float32)
    # Small subtle line-and-dot maker's mark baked flush, no geometry on working surface.
    mark=np.zeros_like(a)
    for i in range(3):
        x=u-(.808+.025*i);z=v-.252
        d=np.sqrt(x*x+(z*.24)**2)
        swe=(z<.026)&(z>-.017)
        stroke=np.clip((.00145-abs(d-(.0055-.00042*i)))*840.,0.,1.)
        mark=np.maximum(mark,stroke*swe*(x<.004))
    C=C*(1.-.65*mark[...,None])+mark[...,None]*np.array([.240,.161,.100],np.float32)
    R=.53-.110*edge+.037*a+.024*b+.011*f+.036*ell+.020*mark
    H=.0052*grain+.0035*b-.0081*ell+.0013*f+.0011*warmjoint
    return material(out,BAMBOO,C,R,H,150.)

def mesh(n,P,F,U,mat,soft=True):
    m=bpy.data.meshes.new(n);m.from_pydata((P*MILL).tolist(),[],F)
    if m.validate():raise ValueError("Invalid source "+n)
    m.materials.append(mat)
    m.uv_layers.new(name="Sumi physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in m.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def outdir(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    mesh(BURNISHER,*geometry(),bamboo(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def readmesh(o,mode):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=BAMBOO or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Missing bamboo material or UV on actual archive")
    if mode=="blend":
        imgs=[i.image for i in mats[0].node_tree.nodes if i.type=="TEX_IMAGE" and i.image]
        if len(imgs)<3 or not all(i.packed_file and min(i.size)>=2048 for i in imgs):raise ValueError("Bamboo PBR maps are not packed")
    E=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=E.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);E.to_mesh_clear()
    if mode=="glb" and any(not r.is_manifold for r in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not k.is_manifold or not k.is_contiguous for k in b.edges)
    d=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or d or v<=0:raise ValueError("Bad actual part "+str((a,d,v)))
    Q=np.asarray([tuple(p.co) for p in b.verts])*1000.
    T=BVHTree.FromBMesh(b)
    b.free()
    return Q,T,v*1.e9

def hit(T,x,y,top):
    s=1. if top else -1.
    p,_,_,d=T.ray_cast(Vector((x*MILL,y*MILL,s*.017)),Vector((0.,0.,-s)),.034)
    if p is None:raise ValueError("Lost actual section at "+str((x,y,top)))
    return 1000.*p.z

def top_paper(y):
    y=np.asarray(y)
    return .645+.103*smooth((y+2.2)/4.2)+.043*np.maximum(y-1.65,0.)**1.27

def use_pose(Q):
    """Position over staged folded sheet; calculate paper contact from actual mesh points."""
    a=math.radians(-12.)
    R=np.array(((1.,0.,0.),(0.,math.cos(a),-math.sin(a)),(0.,math.sin(a),math.cos(a))))
    Q=Q@R.T+np.array((-6.,-15.8,0.))
    ok=(Q[:,0]>=-67.)&(Q[:,0]<=76.)&(Q[:,1]>=-62.)&(Q[:,1]<=63.)
    p=Q[ok];lift=float(np.max(top_paper(p[:,1])-p[:,2]))+.013
    h=p[:,2]+lift-top_paper(p[:,1]);idx=int(h.argmin())
    return R,lift,p[idx],h

def audit(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O=[o for o in sc.objects if o.type=="MESH"]
    if len(O)!=1 or O[0].name!=BURNISHER:raise ValueError("Archive must contain the single solid only")
    Q,T,vol=readmesh(O[0],mode)
    dim=np.ptp(Q,axis=0)
    if not (149.98<dim[0]<150.02 and 33.0<dim[1]<36. and 6.<dim[2]<8.9 and 13000.<vol<26000.):
        raise ValueError("Actual bamboo dimensions or volume incorrect "+str((dim,vol)))
    tips=[]
    for x in (-72.,72.):
        y=1.07*math.sin(x/X0*1.42)-.59
        for h in (-3.04,0.,3.04):
            tip=hit(T,x,y+h,True)-hit(T,x,y+h,False)
            if not 1.13<tip<3.15:raise ValueError("Actual end is not rounded "+str((x,h,tip)))
            tips.append(tip)
    support=[]
    for x in (-31.,-18.,-1.72,13.,24.):
        y=1.07*math.sin(x/X0*1.42)-.59
        A=hit(T,x,y,False);L=hit(T,x,y-4.6,False);R=hit(T,x,y+4.6,False)
        if not .025<min(L-A,R-A)<.58 or abs(L-R)>.022:raise ValueError("Actual rubbing surface is broken or angular")
        support.extend((L-A,R-A))
    c=hit(T,2.4,-1.3,True)
    h=.5*(hit(T,2.4,-7.7,True)+hit(T,2.4,5.1,True))
    if not .26<h-c<1.25:raise ValueError("Actual thumb landing is not sculpted "+str(h-c))
    r,z,contact,gaps=use_pose(Q)
    if not (.005<min(gaps)<.027 and -10.5<contact[1]<4.1):
        raise ValueError("Burnisher misses the visible paper crease "+str((contact,min(gaps))))
    report=dict(status="passed",format=mode,solids=1,dimensions_mm=dim.tolist(),volume_mm3=vol,
      rounded_end_thickness_mm=tips,working_face_rise_mm=[min(support),max(support)],
      thumb_landing_relief_mm=h-c,staged_paper_contact_x_y_mm=contact[:2].tolist(),
      staged_local_gap_mm=float(min(gaps)),scope="Folded paper is a photo prop, not an exported asset.")
    with (out/("h427-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def solid(n,c,r):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r
    return a

def paper(out):
    a=solid("Photo only pale mineral blue bookcraft cardstock",(.420,.535,.531),.84)
    w=RESOLUTION
    t=(np.arange(w,dtype=np.float32)+.5)/w
    u=t[None,:];v=t[:,None]
    wav=.010*np.sin(u*831.4+v*1132.)+.019*np.cos(u*1191.9-v*1024.2)
    C=(1.+wav)[...,None]*np.array([.500,.604,.591],np.float32)
    ink=np.zeros((w,w),np.float32)
    for i in range(6):
        d=np.sqrt(((u-(.62-.035*i))*.71)**2+(v-(.83+.005*i))**2)
        m=np.clip((.0024-abs(d-.036-.017*i))*503.,0.,1.)
        ink=np.maximum(ink,m*((v>.66)&(v<.91)&(u>.42)&(u<.91)))
    C=C*(1.-ink[...,None]*.6)+ink[...,None]*np.array([.194,.273,.296],np.float32)
    n=a.node_tree.nodes.new("ShaderNodeTexImage")
    n.image=save_image("Photo only curved ink pattern",C,False,output=out,pack=True)
    n.extension="EXTEND";a.node_tree.links.new(n.outputs["Color"],a.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    Ys=np.sort(np.unique(np.r_[np.linspace(-62.,63.,NY),np.linspace(-3.5,5.5,45)]))
    P=[];F=[];U=[]
    for y in Ys:
        r=max(0.,abs(y-0.50)-58.)
        for x,z in ((-67.0+0.42*r,top_paper(y)),(76.-.51*r,top_paper(y)),
                    (76.-.51*r,top_paper(y)-.315),(-67.+.42*r,top_paper(y)-.315)):
            P.append((x,y,z))
    P=np.asarray(P)
    for i in range(len(Ys)-1):
        for j in range(4):
            k=(j+1)%4
            F.append((4*i+j,4*(i+1)+j,4*(i+1)+k,4*i+k))
    F.extend(((0,1,2,3),tuple(4*(len(Ys)-1)+i for i in (3,2,1,0))))
    for f in F:
        U.extend(((P[i,0]+67.)/143.,(P[i,1]+62.)/125.) for i in f)
    o=mesh("Photo only folded cyan stationery with continuous rounded hinge",P,F,U,a)
    for f in o.data.polygons:f.use_smooth=(len(f.vertices)==4 and f.index%4==0)
    return o

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.101,-.169,.166),(0.,0.,.003),.202),
       "detail":((.159,-.075,.104),(.042,-.001,.002),.130),
       "use":((.138,-.187,.213),(.002,.002,.004),.247),
       "reverse":((-.052,-.163,.130),(0.,0.,.003),.212)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,mode);o=sc.objects[BURNISHER]
    if view=="use":
        A=np.asarray([tuple(o.matrix_world@k.co) for k in o.data.vertices])*1000.
        R,z,_,_=use_pose(A)
        o.matrix_world=Matrix.Translation((-.006,-.0158,z*MILL))@Matrix(R.tolist()).to_4x4()@o.matrix_world
        paper(out)
    else:
        R=Matrix.Rotation(math.radians(156. if view=="reverse" else 0.),4,"X")
        Z=min((R@o.matrix_world@q.co).z for q in o.data.vertices)
        o.matrix_world=Matrix.Translation((0.,0.,.000093-Z))@R@o.matrix_world
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.234,.270,.255,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(rev,a,*args):
    p=outdir(rev)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|reverse [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
