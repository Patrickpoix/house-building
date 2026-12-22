"""H408 / Tane: letter-size three-ring loose-leaf binder, opened as a standalone asset.
Original studio linen folio design. Scale and functional reference:
 https://www.avery.com/products/binders/05711
PLAIN standards-inspired 215.9 x 279.4 mm leaf / 107.95 mm ring pitch.
Three true split rings are editable with a synchronized open morph. The real
right-ring cross-section fits a nominal punched hole. Photo-only leaf is not saved.
No retail capacity, spring force, or paper wear claim.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use [width] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H408"
FRONT="01 Oat linen front board"
BACK="02 Oat linen back board"
SPINE="03 Cased spine board"
HL="04 Left bookcloth hinge"
HR="05 Right bookcloth hinge"
RAIL="06 Cambered ring rail"
RIVS=("07 Forward shoulder rivet","08 Rear shoulder rivet")
RADIUS=14.24
WIRE=1.38
ZR=18.40
PITCH=107.95
YS=(-PITCH,0.,PITCH)
RINGKEY="Rings opened 12 degrees"
M_LINE="Oat linen wraps"
M_HINGE="Fog sage binding cloth"
M_RAIL="Flax gray satin steel rail"
M_RING="Clear nickel ring steel"
N=40
PAGE_LEFT=-3.30
PAGE_RIGHT=212.60
HOLEX=9.30
HOLE_R=3.57
PAGE_Z=7.63
PAGE_T=.228

def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def ring_name(i,sign):
    return "%02d Ring %s %s half"%(9+2*i+(sign==1),("north","center","south")[i],("right" if sign==1 else "left"))

def expected():
    names={FRONT:M_LINE,BACK:M_LINE,SPINE:M_LINE,HL:M_HINGE,HR:M_HINGE,RAIL:M_RAIL}
    names.update({k:M_RING for k in RIVS})
    names.update({ring_name(i,s):M_RING for i in range(3) for s in (-1,1)})
    return names

def plain(name,c,r,m=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1);a.use_nodes=True
    nodes=a.node_tree.nodes.get("Principled BSDF").inputs
    nodes["Base Color"].default_value=(*c,1);nodes["Roughness"].default_value=r
    nodes["Metallic"].default_value=m
    return a

def cloth(out):
    rng=np.random.default_rng(408402)
    n=2048;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None];knit=lattice(rng,197);large=lattice(rng,28)
    fine=lattice(rng,661)
    A=np.cos(math.tau*(460*u+.055*large))
    B=np.cos(math.tau*(492*v+.061*knit))
    exchange=np.cos(math.pi*(460*u)+.025*knit)*np.cos(math.pi*(492*v)+.021*large)
    h=.017*A+.018*B+.011*exchange+.0039*fine
    tone=1+.032*large+.031*exchange+.023*A+.024*B+.014*fine
    return material(out,M_LINE,tone[...,None]*np.array([.676,.576,.442],np.float32),
                    .775+.027*knit+.012*fine,h,285.)

def rounded(w,h,r,n=15):
    P=[]
    for k in range(4):
        m=math.pi/2*k;q=np.linspace(m,m+math.pi/2,n)
        P.extend(np.c_[np.sign(math.cos(m+.2))*(w/2-r)+r*np.cos(q),
                       np.sign(math.sin(m+.2))*(h/2-r)+r*np.sin(q)])
    return np.asarray(P)

def mesh(name, rings, mat, deform=None):
    points=np.asarray(rings);J,n=points.shape[:2]
    fs=[tuple(reversed(range(n)))];uv=[]
    def planar(k,j):
        x,y,z=points[k,j]
        return .5+x/285.,.5+y/285.
    uv.extend(planar(0,i) for i in reversed(range(n)))
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=2).mean(axis=1))]
    u/=u[-1]
    for i in range(J-1):
        for k in range(n):
            h=(k+1)%n
            fs.append((i*n+k,i*n+h,(i+1)*n+h,(i+1)*n+k))
            uv.extend(((u[i],k/n),(u[i],(k+1)/n),(u[i+1],(k+1)/n),(u[i+1],k/n)))
    fs.append(tuple((J-1)*n+k for k in range(n)))
    uv.extend(planar(J-1,k) for k in range(n))
    m=bpy.data.meshes.new(name);m.from_pydata((points.reshape(-1,3)*.001).tolist(),[],fs)
    if m.validate():raise ValueError("Broken sourced block "+name)
    m.materials.clear();m.materials.append(mat)
    m.uv_layers.new(name="Tane physical material UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()
    ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
    if deform is not None:
        ob.shape_key_add(name="Basis")
        k=ob.shape_key_add(name=RINGKEY)
        for q,p in zip(k.data,np.asarray(deform).reshape(-1,3)*.001):q.co=p
        k.value=0.
    return ob

def board(name,x,w,h,depth,m,z=.0):
    rows=[]
    for d,rise in [(1.03,0.),(.50,.20),(.17,.54),(0.,1.07),(0.,depth-1.07),
                   (.17,depth-.54),(.50,depth-.20),(1.03,depth)]:
        a=rounded(w-2*d,h-2*d,max(2.,6.-d))
        rows.append(np.c_[a[:,0]+x,a[:,1],np.full(len(a),z+rise)])
    return mesh(name,rows,m)

def small_plate(name,x,w,h,thick,m,z=0):
    rows=[]
    for d,dz in ((.48,0.),(.14,.16),(0.,.35),(0.,thick-.35),(.14,thick-.16),(.48,thick)):
        a=rounded(w-d*2,h-d*2,max(.61,min(w/2-.5,2.5)-d),12)
        rows.append(np.c_[a[:,0]+x,a[:,1],np.full(len(a),z+dz)])
    return mesh(name,rows,m)

def rivet(name,y,m):
    a=np.arange(88)*math.tau/88
    rows=[np.c_[r*np.cos(a),y+r*np.sin(a),np.full(len(a),z)]
          for r,z in [(2.13,5.96),(2.78,6.17),(3.03,6.40),(2.91,6.75),(2.55,6.98),(1.95,7.09),(.92,7.13)]]
    return mesh(name,rows,m)

def ring_centers(sign,opened=False):
    a=np.linspace(math.radians(-55.5),math.pi/2-.0054,152)
    q=np.c_[RADIUS*np.cos(a),ZR+RADIUS*np.sin(a)]
    if opened:
        k=math.radians(12.)
        base=q[0].copy()
        q=(q-base)@np.array([[math.cos(k),-math.sin(k)],[math.sin(k),math.cos(k)]])+base
    q[:,0]*=sign
    return q

def ring_wire(i,sign,opened):
    p=ring_centers(sign,opened)
    tangent=np.gradient(p,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal=np.c_[tangent[:,1],-tangent[:,0]]
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    r=WIRE-.086*ease((length-length[-1]+.23)/.23)
    a=np.arange(N)*math.tau/N
    X=p[:,0,None]+normal[:,0,None]*r[:,None]*np.cos(a)
    Z=p[:,1,None]+normal[:,1,None]*r[:,None]*np.cos(a)
    Y=YS[i]+r[:,None]*np.sin(a)
    return np.stack((X,Y,Z),axis=-1)

def assemble(out):
    m=cloth(out)
    rib=plain(M_HINGE,(.345,.409,.309),.719)
    grey=plain(M_RAIL,(.328,.313,.290),.345,.83)
    nickel=plain(M_RING,(.456,.429,.382),.242,.94)
    board(FRONT,-136.8,225,294,4.10,m)
    board(BACK,136.8,225,294,4.10,m)
    board(SPINE,0.,37.6,293.0,3.65,m)
    small_plate(HL,-21.46,5.54,290,1.27,rib,1.82)
    small_plate(HR,21.46,5.54,290,1.27,rib,1.82)
    small_plate(RAIL,0.,31.8,259.5,2.43,grey,3.68)
    for n,y in zip(RIVS,(-123.5,123.5)):rivet(n,y,nickel)
    for i in range(3):
        for s in (-1,1):
            mesh(ring_name(i,s),ring_wire(i,s,False),nickel,ring_wire(i,s,True))

def get_out(tag):
    if not re.fullmatch(r"r[0-9]{2}",tag) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from the main house-building project directory")
    return Path.cwd()/"assets"/"Studio"/ASSET/tag

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def inspect(ob,mode,mat,zplanes=()):
    slots=[s.material for s in ob.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=mat or not ob.data.uv_layers or \
       {p.material_index for p in ob.data.polygons}!={0}:
        raise ValueError("Missing UV/PBR for "+ob.name)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh();b=bmesh.new();b.from_mesh(m);b.transform(ob.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    faults=sum(not e.is_manifold for e in b.edges);tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    v=b.calc_volume(signed=True)
    if faults or tiny or v<=0:
        raise ValueError("Broken reopened solid "+str((ob.name,faults,tiny,v)))
    P=np.array([tuple(u.co) for u in b.verts])*1000.
    slices=[[] for z in zplanes]
    for ed in b.edges if zplanes else ():
        A,B=[np.array(tuple(u.co))*1000. for u in ed.verts]
        if A[2]==B[2]:continue
        for j,z in enumerate(zplanes):
            if min(A[2],B[2])<=z<=max(A[2],B[2]):
                t=(z-A[2])/(B[2]-A[2]);slices[j].append(A[:2]+t*(B[:2]-A[:2]))
    T=BVHTree.FromBMesh(b);b.free()
    return T,P,slices

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    names=expected()
    if set(obs)!=set(names):raise ValueError("Unexpected part set")
    k={}; info={}
    for n,o in obs.items():
        kbs=o.data.shape_keys
        if names[n]==M_RING and n not in RIVS:
            if kbs is None or kbs.key_blocks.get(RINGKEY) is None:
                raise ValueError("A split ring lacks its editable opening morph")
            key=kbs.key_blocks[RINGKEY]
            if abs(key.value)>.0001:raise ValueError("Default ring pose must be closed")
            k[n]=key
        info[n]=inspect(o,mode,names[n],(PAGE_Z-.001,PAGE_Z+PAGE_T*.55,PAGE_Z+PAGE_T+.001) if n in k else ())
    b=info[BACK][1]
    if abs(np.ptp(b[:,0])-225)>.02 or abs(np.ptp(b[:,1])-294)>.02 or abs(np.min(b[:,2]))>.01:
        raise ValueError("Wrong board scale or footing")
    work_margins=[];gaps=[];anchors=[]
    for i,y in enumerate(YS):
        L,LP,ls=info[ring_name(i,-1)]
        R,RP,rs=info[ring_name(i,1)]
        if L.overlap(R):raise ValueError("Ring halves intersect")
        gaps.append(float(RP[:,0].min()-LP[:,0].max()))
        if not info[RAIL][0].overlap(L) or not info[RAIL][0].overlap(R):
            raise ValueError("Ring not visually seated in mounting rail at "+str(y))
        anchors.append(True)
        for left,right in zip(ls,rs):
            A=np.asarray(left);B=np.asarray(right)
            if A.size==0 or B.size==0 or np.any(A[:,0]>PAGE_LEFT-.22):
                raise ValueError("Opposite ring interferes with page edge")
            margin=HOLE_R-float(np.linalg.norm(B-np.array([HOLEX,y]),axis=1).max())
            if margin<.18:raise ValueError("The fitted page hole collides "+str((y,margin)))
            work_margins.append(margin)
    if not .09<min(gaps)<=max(gaps)<.18:
        raise ValueError("Unexpected closed split gap "+str(gaps))
    for key in k.values():key.value=1.
    bpy.context.view_layer.update()
    open_gaps=[]
    for i in range(3):
        L,LP,_=inspect(obs[ring_name(i,-1)],mode,M_RING)
        R,RP,_=inspect(obs[ring_name(i,1)],mode,M_RING)
        if L.overlap(R):raise ValueError("Open split rings overlap")
        open_gaps.append(float(RP[:,0].min()-LP[:,0].max()))
    if not 10.2<min(open_gaps)<=max(open_gaps)<11.8:
        raise ValueError("Opening range not as designed "+str(open_gaps))
    for key in k.values():key.value=0.
    report=dict(status="passed",mode=mode,closed_molds=len(info),ring_pitch_mm=PITCH,
       nominal_working_page_mm=[215.9,279.4],default_split_gaps_mm=gaps,
       opened_split_gaps_mm=open_gaps,mounted_pairs=len(anchors),
       regular_punch_radius_mm=HOLE_R,actual_page_sections=len(work_margins),
       min_sleeved_paper_gap_mm=min(work_margins),
       limitation="Geometric support and sheet fit only; no physical clamping, service life or page count.")
    with (out/("h408-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(report,fp,indent=2)
    print(json.dumps(report),flush=True)

def stage_page():
    width=PAGE_RIGHT-PAGE_LEFT
    damp=lambda x:3.36*ease((x-24.)/30.)
    # Box is boolean-punched flat; deform only the paper beyond the hole margin to meet the cover.
    m=plain("Photo-only ivory leaf",(.765,.730,.639),.88)
    bpy.ops.mesh.primitive_cube_add(size=1.,location=((PAGE_RIGHT+PAGE_LEFT)*.0005,0.,(PAGE_Z+PAGE_T*.5)*.001))
    o=bpy.context.object;o.name="Photo-only perforated letter leaf"
    o.scale=(width*.001,.2794,PAGE_T*.001)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    # Bidirectional horizontal cuts introduce a few bending stations without changing punch radii.
    b=bmesh.new();b.from_mesh(o.data)
    for x in (24.,31.,38.,45.,54.,90.):
        geom=list(b.verts)+list(b.edges)+list(b.faces)
        bmesh.ops.bisect_plane(b,geom=geom,dist=1e-8,plane_co=((x*.001)-o.location.x,0,0),plane_no=(1,0,0))
    b.to_mesh(o.data);b.free();o.data.update()
    o.data.materials.append(m)
    for y in YS:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=HOLE_R*.001,depth=.020,location=(HOLEX*.001,y*.001,PAGE_Z*.001))
        c=bpy.context.object
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        modifier=o.modifiers.new("Circular paper punch","BOOLEAN")
        modifier.solver="EXACT";modifier.operation="DIFFERENCE";modifier.object=c
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        bpy.data.objects.remove(c,do_unlink=True)
    for v in o.data.vertices:
        v.co.z-=float(damp((v.co.x+o.location.x)*1000.))*.001

def render(out,mode,view,w="1920",spp="64"):
    P={"hero":((-.368,-.403,.408),(0,0,.016),.650),
       "detail":((.143,-.186,.130),(0,-.037,.016),.237),
       "use":((-.255,-.340,.395),(.052,0,.012),.590),
       "open":((.171,-.218,.154),(0,-.040,.016),.248)}
    p,t,s=P[view];dest=out/(mode+"-"+view+"-"+w+".png")
    if dest.exists():raise FileExistsError(dest)
    sc=load(out,ASSET,mode)
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.002
    matte=bpy.data.materials.get("Temporary - matte gray")
    if matte:matte.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.280,.313,.244,1.)
    if view=="use":stage_page()
    if view=="open":
        for o in sc.objects:
            if o.type=="MESH" and o.data.shape_keys:
                key=o.data.shape_keys.key_blocks.get(RINGKEY)
                if key:key.value=1.
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main(tag,a,*args):
    out=get_out(tag)
    if a=="build" and not args:return build(out)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|open [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
