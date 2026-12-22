"""H405 / Mora: 5 mm desk correction-tape applicator.
Official photo and proportion references (no reproduced logos/geometry):
 https://www.tombow.com/en/products/mono_air_cax/
 https://bungu.plus.co.jp/product/correct/disposable/whiper_mini/
Original molded pocket case, curved frosted cap and an actual geometric ribbon path
between two visible reels around a roller. Reel coupling, pressure transfer, clips
and consumer durability are not simulated. No claimed material or refill length.
CLI from main house-building: -- r01 build | r01 audit blend|glb |
 r01 render blend|glb hero|detail|service [width] [samples].
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lookdev import load,orient,studio

ASSET="H405"
N=160
SHELL="01 Oat lower molding"
RIM="02 Sage sidewall with open applicator throat"
LID="03 Frosted reel window"
SHOE="04 Tapered lower head support"
FORK="05 Tapered upper head support"
PIN="06 Roller pivot"
TOE="07 Transfer roller"
FEED="08 Supply reel flanges"
TAKE="09 Take-up reel flanges"
FW="10 Reserved correction film"
TW="11 Returning used carrier"
FP="12 Supply axle"
TP="13 Take-up axle"
TAPE="14 Continuous five millimeter working ribbon"
CAP="15 Slide-off dust cap"
COLORS={
 "Oat molded shell":((.531,.444,.339),.335,0.),
 "Fog sage edging":((.316,.393,.313),.383,0.),
 "Satin translucent sage window":((.556,.645,.546),.187,.67),
 "Maple tone engineering polymer":((.455,.319,.194),.39,0.),
 "Warm concealed graphite polymer":((.133,.118,.100),.372,0.),
 "Paper white coating":((.811,.765,.664),.71,0.),
 "Smoked old carrier reel":((.509,.413,.285),.465,0.),
 "Nose cap sage satin":((.407,.477,.371),.336,0.),
}
MATS={SHELL:"Oat molded shell",RIM:"Fog sage edging",LID:"Satin translucent sage window",
  SHOE:"Fog sage edging",FORK:"Fog sage edging",PIN:"Warm concealed graphite polymer",
  TOE:"Maple tone engineering polymer",FEED:"Maple tone engineering polymer",
  TAKE:"Maple tone engineering polymer",FW:"Paper white coating",TW:"Smoked old carrier reel",
  FP:"Warm concealed graphite polymer",TP:"Warm concealed graphite polymer",
  TAPE:"Paper white coating",CAP:"Nose cap sage satin"}
P=np.array((-43.1,0.))
F=np.array((12.,.0))
Q=np.array((-11.9,.0))
RF,RR,RQ=12.62,1.54,7.13
G=.095
ZB,ZT=4.05,9.05


def tangent(a,ra,b,rb,upper):
    v=b-a
    L=np.linalg.norm(v)
    d=v/L
    n=(ra-rb)/L
    q=math.sqrt(1.-n*n)
    w=n*d+(q if upper else -q)*np.array((-d[1],d[0]))
    return a+ra*w,b+rb*w,w


def tape_path():
    top,lead,nu=tangent(P,RR+G,F,RF+G,True)
    bot,tail,nd=tangent(P,RR+G,Q,RQ+G,False)
    a=math.atan2(nu[1],nu[0])%math.tau
    b=math.atan2(nd[1],nd[0])%math.tau
    t=np.linspace(a,b,58)
    turn=P+(RR+G)*np.c_[np.cos(t),np.sin(t)]
    paths=np.concatenate((np.linspace(lead,top,22)[:-1],turn,np.linspace(bot,tail,13)[1:]))
    normals=np.concatenate((np.tile(nu,(21,1)),np.c_[np.cos(t),np.sin(t)],np.tile(nd,(12,1))))
    return paths,normals


def paint(name):
    rgb,rough,trans=COLORS[name]
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    sh=mat.node_tree.nodes.get("Principled BSDF").inputs
    sh["Base Color"].default_value=(*rgb,1)
    sh["Roughness"].default_value=rough
    sh["Transmission Weight"].default_value=trans
    sh["IOR"].default_value=1.463
    return mat


def mesh(name, vertices, faces, mat, uv=None, smooth=True):
    m=bpy.data.meshes.new(name)
    m.from_pydata((np.asarray(vertices)*.001).tolist(),[],faces)
    if m.validate():
        raise ValueError("Invalid molded faces "+name)
    ob=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(ob)
    m.materials.clear();m.materials.append(mat)
    for face in m.polygons:
        face.material_index=0;face.use_smooth=smooth and len(face.vertices)==4
    if uv is None:
        ax=np.asarray(vertices)
        uv=[(.50+ax[i,0]/108.,.50+ax[i,1]/57.) for face in faces for i in face]
    m.uv_layers.new(name="Manufactured part UV").data.foreach_set("uv",np.asarray(uv,np.float32).ravel())
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free()
    m.update()
    return ob


def body_curve(t,s):
    a=np.cos(t);b=np.sin(t)
    # Hemispheric rear with a slight flattened long finger-grip waist.
    return np.c_[-1.+35*s*a,19.22*s*b*(1+.179*a-.023*np.cos(3*t))]


def body_plate(name,prof,mat):
    t=np.arange(N)*math.tau/N
    p=[np.c_[body_curve(t,s),np.full(N,z)] for s,z in prof]
    return multi_ring(name,p,mat)


def multi_ring(name, rows, mat, cyc=False):
    P=np.asarray(rows);n=P.shape[1]
    f=[];uv=[]
    if not cyc:
        f.append(tuple(reversed(range(n))))
        uv.extend((.5+P[0,j,0]/105.,.5+P[0,j,1]/55.) for j in reversed(range(n)))
    for i in range(len(P) if cyc else len(P)-1):
        j=(i+1)%len(P)
        for k in range(n):
            h=(k+1)%n
            f.append((i*n+k,i*n+h,j*n+h,j*n+k))
            uv.extend(((k/n,i/len(P)),((k+1)/n,i/len(P)),((k+1)/n,(i+1)/len(P)),(k/n,(i+1)/len(P))))
    if not cyc:
        f.append(tuple((len(P)-1)*n+k for k in range(n)))
        uv.extend((.5+P[-1,k,0]/105,.5+P[-1,k,1]/55) for k in range(n))
    return mesh(name,P.reshape(-1,3),f,mat,uv=uv)


def wall(mat):
    t=np.linspace(-math.pi+.57,math.pi-.57,164)
    spec=[(.985,2.34),(.994,2.56),(.998,3.10),(1.,5.2),(1.,8.87),(.996,10.41),
          (.986,10.94),(.941,10.94),(.938,10.59),(.938,2.60),(.944,2.34)]
    return swept_loop(RIM, [np.c_[body_curve(t,s),np.full(len(t),z)] for s,z in spec],mat)


def swept_loop(name, loops, mat):
    P=np.asarray(loops).transpose(1,0,2)
    return multi_ring(name,P,mat)


def zsolid(name,center,spec,mat,cyc=False,n=120):
    t=np.arange(n)*math.tau/n
    rows=[np.c_[center[0]+r*np.cos(t),center[1]+r*np.sin(t),np.full(n,z)] for r,z in spec]
    return multi_ring(name,rows,mat,cyc)


def head_shape(name,profile,center,mat,axial=False):
    if not axial:
        rows=[]
        for z,w in profile:
            rows.append([(x,y*w,z) for x,y in center])
        return multi_ring(name,rows,mat)
    t=np.arange(120)*math.tau/120.
    return multi_ring(name,[np.c_[np.full(len(t),x),a*np.cos(t),6.56+b*np.sin(t)] for x,a,b in profile],mat)


def ribbon(mat):
    xy,Nr=tape_path()
    sections=[]
    for p,d in zip(xy,Nr):
        a=p-d*.039;b=p+d*.039
        sections.append([(a[0],a[1],ZB),(b[0],b[1],ZB),(b[0],b[1],ZT),(a[0],a[1],ZT)])
    ob=multi_ring(TAPE,sections,mat)
    for p in ob.data.polygons:
        p.use_smooth=False
    return ob


def assemble():
    m={k:paint(k) for k in COLORS}
    q=lambda name:m[MATS[name]]
    body_plate(SHELL,[(.905,0.),(.941,0.),(.966,.24),(.985,.65),(.996,1.14),
          (.997,1.77),(.988,2.14),(.972,2.28),(.915,2.28),(.109,2.28)],q(SHELL))
    wall(q(RIM))
    body_plate(LID,[(.045,11.),(.935,11.),(.974,11.),(.989,11.19),(.990,11.59),
          (.988,12.03),(.969,12.63),(.917,13.02),(.841,13.20),(.48,13.26),(.032,13.28)],q(LID))
    shape=[(-44.8,-1.65),(-44.44,-2.39),(-42.9,-2.79),(-39.8,-3.35),
           (-35.0,-4.48),(-29.3,-4.86),(-28.0,-4.26),(-28.0,4.26),
           (-29.3,4.86),(-35.0,4.48),(-39.8,3.35),(-42.9,2.79),(-44.44,2.39),(-44.8,1.65)]
    head_shape(SHOE,[(2.35,.89),(2.53,1.),(3.41,1.),(3.65,.91)],shape,q(SHOE))
    head_shape(FORK,[(9.47,.91),(9.64,1.),(10.31,1.),(10.50,.89)],shape,q(FORK))
    zsolid(PIN,P,[(.64,3.65),(.77,3.78),(.77,9.36),(.64,9.47)],q(PIN))
    zsolid(TOE,P,[(.84,3.84),(1.36,3.84),(1.54,4.05),(1.54,9.05),(1.36,9.26),(.84,9.26)],q(TOE),True)
    def spool(name,center,reel,core):
        zsolid(name,center,[(1.35,2.66),(reel-.51,2.66),(reel,2.93),(reel,3.67),
                  (reel-.38,3.89),(core,3.89),(core,9.19),(reel-.33,9.19),
                  (reel,9.39),(reel,9.85),(reel-.41,10.02),(1.35,10.02)],q(name),True)
    spool(FEED,F,13.38,3.55);spool(TAKE,Q,7.78,2.97)
    zsolid(FW,F,[(3.60,ZB),(RF-.10,ZB),(RF,4.15),(RF,8.95),(RF-.10,ZT),(3.60,ZT)],q(FW),True)
    zsolid(TW,Q,[(3.02,ZB),(RQ-.10,ZB),(RQ,4.15),(RQ,8.95),(RQ-.10,ZT),(3.02,ZT)],q(TW),True)
    for name,center in ((FP,F),(TP,Q)):
        zsolid(name,center,[(1.15,2.32),(1.26,2.49),(1.26,10.47),(1.09,10.64)],q(name))
    ribbon(q(TAPE))
    cap=[(-49.8,2.2,2.6),(-49.56,4.05,3.92),(-48.95,5.52,5.09),(-48.20,6.26,5.76),
         (-47.18,7.00,6.15),(-45.7,7.22,6.39),(-41.7,7.57,6.46),(-37.47,7.84,6.48),
         (-36.73,7.86,6.47),(-36.32,7.68,6.39),(-36.18,7.44,6.29),
         (-36.18,6.99,5.68),(-36.61,7.06,5.75),(-37.20,7.12,5.78),
         (-41.70,6.71,5.70),(-45.65,6.19,5.42),(-46.92,5.51,4.94),
         (-47.59,4.68,4.24),(-48.09,3.54,3.41),(-48.32,1.8,1.92)]
    head_shape(CAP,cap,None,q(CAP),True)


def path_for(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from house-building as cwd")
    return Path.cwd()/"assets"/"Studio"/ASSET/rev


def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    assemble()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=True)


def check_mesh(o,mode):
    slots=[s.material for s in o.material_slots]
    if not o.data.uv_layers or len(slots)!=1 or slots[0] is None or slots[0].name!=MATS[o.name] or \
       {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Missing PBR material or UV "+o.name)
    b=bmesh.new();b.from_mesh(o.data);b.transform(o.matrix_world)
    raw=sum(not e.is_manifold for e in b.edges)
    if mode=="glb" and raw:
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold for e in b.edges);tiny=sum(f.calc_area()<1.e-14 for f in b.faces)
    v=b.calc_volume(signed=True)
    ps=np.array([tuple(v.co) for v in b.verts])*1000.
    tree=BVHTree.FromBMesh(b);b.free()
    if bad or tiny or v<=0:
        raise ValueError("Invalid closed part "+str((o.name,raw,bad,tiny,v)))
    return tree,ps


def hit(tree,o,d,length=.125):
    return tree.ray_cast(Vector(o),Vector(d),length)[0]


def audit(out,mode):
    scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    obs={o.name:o for o in scene.objects if o.type=="MESH"}
    if set(obs)!=set(MATS):
        raise ValueError("Unexpected objects in model "+str(set(obs)))
    parts={n:check_mesh(o,mode) for n,o in obs.items()}
    T={n:w[0] for n,w in parts.items()}
    r=parts[TAPE][1];width=float(np.ptp(r[:,2]))
    if abs(width-5.)>1e-3 or np.min(parts[SHELL][1][:,2]) < -.004:
        raise ValueError("Incorrect tape width or ground")
    clashes={}
    for a,b in [(TAPE,TOE),(TAPE,FW),(TAPE,TW),(TAPE,RIM),(TAPE,LID),(TAPE,SHOE),(TAPE,FORK),
                (TOE,PIN),(FEED,FP),(TAKE,TP),(FEED,TAKE),(FEED,RIM),(TAKE,RIM),
                (FW,FEED),(TW,TAKE),(SHELL,RIM),(LID,RIM),(CAP,SHELL),(CAP,LID),(CAP,RIM)]:
        clashes[a+" | "+b]=len(T[a].overlap(T[b]))
    if any(clashes.values()):
        raise ValueError("Unexpected overlaps: "+str({p:n for p,n in clashes.items() if n}))
    cavity=[]
    for y in (-2.1,0.,2.1):
        for z in (4.,6.55,9.1):
            q=hit(T[CAP],(-.034,y*.001,z*.001),(-1,0,0),.021)
            if q is None or not -49.3<q.x*1000<-46.9:
                raise ValueError("Dust cap does not show a clear front-open cavity "+str((y,z,q)))
            cavity.append(float(q.x*1000))
    throat=[]
    for a in np.linspace(math.radians(111),math.radians(249),23):
        d=Vector((math.cos(a),math.sin(a),0.))
        for z in (4.5,6.55,8.60):
            o=Vector((P[0]*.001,P[1]*.001,z*.001))
            # The roller is a hollow sleeve: an outward ray from its axis first
            # hits the inner axle bore. From outside, the first hit is its actual
            # working surface. The ribbon is separate and not part of this BVH.
            old=hit(T[TOE],o+d*.004,-d,.004)
            tape=hit(T[TAPE],o,d,.004)
            if tape is None or old is None:
                raise ValueError("Broken roller-to-film arc")
            throat.append((tape-old).dot(d)*1000.)
    if not (.035<min(throat)<=max(throat)<.10):
        raise ValueError("Incorrect roller working surface-to-tape allowance: "+str((min(throat),max(throat))))
    cap_obj=obs[CAP];saved=cap_obj.location.copy()
    sweeps=[]
    for d in (0.,-1.5,-3.,-5.,-8.,-11.,-14.,-17.):
        cap_obj.location.x=saved.x+d*.001;bpy.context.view_layer.update()
        cap,_=check_mesh(cap_obj,mode)
        if any(cap.overlap(T[n]) for n in (SHOE,FORK,TOE,PIN,TAPE)):
            raise ValueError("Moving cap intersects head or ribbon at "+str(d))
        sweeps.append(d)
    cap_obj.location=saved;bpy.context.view_layer.update()
    row=dict(status="passed",mode=mode,closed_mesh_parts=len(parts),tape_width_mm=width,
         rounded_roller_rays=len(throat),roller_ribbon_gap_mm=[min(throat),max(throat)],
         cap_cavity_rays=len(cavity),cap_cavity_floor_x_mm=[min(cavity),max(cavity)],
         axial_cap_release_sample_mm=sweeps,disjoint_part_pairs=len(clashes),
         limitation="Actual export geometry only. No film transfer, friction, drive coupling or snap certification.")
    with (out/("h405-audit-"+mode+".json")).open("x",encoding="utf-8") as fp:json.dump(row,fp,indent=2)
    print(json.dumps(row),flush=True)


def render(out,mode,view,w="1920",spp="64"):
    p,t,scale={"hero":((-.151,-.166,.144),(-.006,0,.007),.115),
                 "detail":((-.124,-.070,.092),(-.030,0,.0065),.064),
                 "service":((-.115,-.137,.171),(-.003,.001,.010),.122)}[view]
    sc=load(out,ASSET,mode)
    q=out/(mode+"-"+view+"-"+w+".png")
    if q.exists():raise FileExistsError(q)
    cap=next(o for o in sc.objects if o.name==CAP)
    cap.location.x+=.055;cap.location.y-=.027
    if view=="service":
        lid=next(o for o in sc.objects if o.name==LID)
        lid.location.x+=.009;lid.location.y+=.015;lid.location.z+=.029
    if view=="detail":
        cap.hide_render=True
    cam=studio(sc);cam.location=p;orient(cam,t)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.data.clip_start=.0007
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4
    sc.cycles.samples=int(spp);sc.render.filepath=str(q)
    bpy.ops.render.render(write_still=True)


def main(rev,action,*args):
    out=path_for(rev)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb, or render blend|glb hero|detail|service [px] [spp]")


if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
