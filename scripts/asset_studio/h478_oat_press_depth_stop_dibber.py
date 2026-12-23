"""H478 / Oat Press, original adjustable depth-stop dibber for household potting.
A blunt pressure end, genuine coaxial helical adjustable stop, warm sculpted palm grip.
Category context: https://www.burgonandball.com/collections/plastic-free-gardening/products/dibblet
Checks use inert test medium geometry; no planting instructions, load or growing outcome claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|range|thread|use [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H478"
PIN="01 Rounded forming nose continuous to helical shank"
STOP="02 Scalloped depth foot with true internal helix"
PALM="03 Elongated oak palm grip with blind socket"
OAK="Honey oat waxed oak cross palm grain"
CLAY="Apricot ceramic look depth foot"
INK="Deep smoked green satin forming nose"
OWN={PIN:INK,STOP:CLAY,PALM:OAK}
A=np.arange(112)*math.tau/112.
PITCH=4.00
BASE=29.72
LOW=21.32
HIGH=45.72
FOOT=9.40
DELTA=.234
UP=np.asarray([0.,0.,1.])
NOSE=((.31,1.10),(.48,1.74),(.79,2.21),(1.33,2.74),(2.10,3.09),
      (3.52,3.42),(6.37,3.75),(10.87,4.17),(14.23,4.69),(17.82,5.24))
HEAD=((62.21,5.24),(64.2,5.24),(66.01,6.24),(66.70,7.77),(67.32,8.21),
      (68.60,8.21),(68.77,7.41),(68.86,6.21),(72.00,6.21),(74.36,6.21),(75.09,5.92))
GRIP_R=((68.88,8.08,7.62),(69.24,8.71,8.19),(70.18,9.41,8.89),
        (73.51,10.92,10.04),(77.83,13.91,11.89),(84.31,19.87,15.11),
        (91.47,24.19,18.64),(98.57,24.96,20.31),(104.84,23.95,20.30),
        (110.08,21.39,19.11),(113.27,17.18,15.88),(115.14,10.38,10.01),
        (115.68,4.49,4.38),(115.81,1.61,1.59))

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/163.,.5+y/163.])
        self.F.append(ix)
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face(c,A[i],A[(i+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for j,k in ((a,b),(b,c),(c,a)):
                q=(min(j,k),max(j,k))
                if q not in E:E[q]=(i,j<k)
                else:
                    if E[q] is None:raise ValueError("Source edge shared by three faces")
                    l,p=E[q];v=p==(j<k);E[q]=None
                    adj[i].append((l,v));adj[l].append((i,v))
        if any(a is not None for a in E.values()):raise ValueError("Source shell has boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,t in adj[i]:
                s=state[i]^t
                if j in state:
                    if state[j]!=s:raise ValueError("Nonorientable source part")
                else:state[j]=s;todo.append(j)
        if len(todo)!=len(F):raise ValueError("Source component disconnected")
        k=np.array([state[i] for i in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];vol=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(vol)<1.e-8:raise ValueError("Zero authored body volume")
        if vol<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def rad(z,r,a=A):
    return np.c_[r*np.cos(a),r*np.sin(a),np.full(len(a),z)]

def thread(z,a):
    u=np.abs((z/PITCH-a/math.tau+.5)%1.-.5)
    t=np.clip((.377-u)/.277,0.,1.)
    return 5.24+1.125*(t*t*(3.-2.*t))

def pin_r(z,a):
    if z<17.82:return float(np.interp(z,[v[0] for v in NOSE],[v[1] for v in NOSE]))
    if z>62.21:return float(np.interp(z,[v[0] for v in HEAD],[v[1] for v in HEAD]))
    return 5.24+(thread(z,a)-5.24)*min(1.,(z-17.82)/2.28,(62.21-z)/2.15)

def x_uv(d):
    p,f,u=d;X=p[np.asarray(f)]
    U=.5+np.stack(((X[:,:,0]+.18*X[:,:,2])/71.,(X[:,:,1]+.09*X[:,:,2])/65.),axis=-1)
    return p,f,U.reshape(-1,2)

def body():
    Z=np.r_[[q[0] for q in NOSE[:-1]],np.linspace(17.82,62.21,523),[q[0] for q in HEAD[1:]]]
    return x_uv(loft([rad(z,pin_r(z,A)) for z in Z]))

def flange():
    Q=[]
    for k,r,w in ((0.,18.78,0.),(0.,19.83,.019),(.39,20.68,.085),(1.30,21.18,.326),
                 (2.64,21.51,.624),(4.12,21.58,.828),(5.91,21.61,.828),(7.41,21.25,.620),
                 (8.69,20.70,.381),(9.30,19.93,.201),(9.4,18.78,.103),(9.4,14.76,.033)):
        q=r+w*(.89*np.cos(8*A)+.16*np.sin(16*A+.32))
        Q.append(rad(BASE+k,q))
    for z in BASE+np.linspace(FOOT,0.,125):
        extra=.406*max(0.,1.-min(z-BASE,BASE+FOOT-z)/.61)
        Q.append(rad(z,thread(z,A)+DELTA+extra))
    return x_uv(loft(Q,True))

def palm():
    Q=[]
    for z,x,y in GRIP_R:
        s=(z-69.0)/47.
        t=1.+.034*np.sin(3*A+.412)*np.sin(math.pi*s)
        Q.append(np.c_[x*np.cos(A)*t,y*np.sin(A)*t,np.full(len(A),z)])
    J=[rad(z,r) for z,r in ((68.88,6.89),(69.61,6.44),(75.70,6.44),(76.72,6.44),(77.11,6.12))]
    return x_uv(loft(J[::-1]+Q))

def parts():
    return {PIN:body(),STOP:flange(),PALM:palm()}

def material_set(out):
    rng=np.random.default_rng(478720);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,19);b=lattice(rng,98);c=lattice(rng,261);d=lattice(rng,663)
    grain=np.cos(math.tau*(49.8*V+.783*a+.369*np.cos(4.12*U)+.11*b))
    grain2=np.cos(math.tau*(126.5*V+.284*a+.182*b+.172*c))
    P={}
    for n,color,m,t,h in (
       (OAK,(.507,.327,.149),.557,.102*a+.128*grain+.039*grain2+.033*c,.018*grain+.0065*grain2+.0059*d),
       (CLAY,(.565,.239,.137),.599,.054*a+.039*b+.071*c+.042*d,.0064*b+.0116*d)):
        base=np.array(color,np.float32)[None,None,:]*(1.+t)[...,None]
        P[n]=material(out,n,base,m+.046*a+.029*c,h,477.)
    P[INK]=solid(INK,(.132,.198,.178),.458,.484)
    return P

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Oat Press original finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=True
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    P=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
       o=mesh(n,d,M[OWN[n]])
       o["design intent"]="Household depth-stop dibber with a blunt pressure end; inert photo fixtures never exported."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (OAK,CLAY):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name==STOP else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def rot(q):
    c,s=math.cos(q),math.sin(q)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def lifted(d,h):
    a=(h-BASE)*math.tau/PITCH
    p,f,u=d;return p@rot(a).T+[0,0,h-BASE],f,u

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    radial=[];grooves=[];mates=[];feet=[];tip=[];settings=[LOW,BASE,HIGH]
    for h in settings:
        a=(h-BASE)*math.tau/PITCH
        for j in range(22):
            t=(j+.27)*math.tau/22.;d=np.array([math.cos(t),math.sin(t),0.])
            d0=rot(-a)@d;L=[]
            for f in (.113,.197,.289,.491,.628,.773,.897):
                z=h+FOOT*f
                p=np.array([0.,0.,z]);r=np.array([0.,0.,z-(h-BASE)])
                A0=hit(PIN,p+8.12*d,-d,4.);B=hit(STOP,r,d0,9.)
                if A0 is None or B is None:raise ValueError("Actual threaded male or matching female bore missing")
                r1=float(A0@d);r2=float(B@d0);radial.append(r2-r1);L.append(r1)
                if abs(r1-thread(z,t))>.016 or abs(r2-thread(z,t)-DELTA)>.015:
                    raise ValueError("The true helical flanks no longer match the depth coordinate")
            a0=hit(PIN,(0.,0.,-2.1)+1.019*d,UP,2.9)
            if a0 is None or not .306<a0[2]<.314:raise ValueError("The cushioned forming tip is not broad and blunt")
            tip.append(float(a0[2]))
            grooves.append(max(L)-min(L))
            p=hit(STOP,np.array([0.,0.,BASE-1.92])+14.17*d,UP,2.6)
            if p is None or abs(p[2]-BASE)>.0023:raise ValueError("The stop lacks a genuine broad planar bearing face")
            feet.append(float(p[2]+(h-BASE)-a0[2]))
    for z in (69.06,70.11,72.3,74.17):
        for t in (.062,.598,1.117,1.666,2.06,2.69,3.441,4.181,5.392,5.919):
            d=np.asarray([math.cos(t),math.sin(t),0.]);p=np.array([0.,0.,z])
            a=hit(PIN,p+7.38*d,-d,2.5);b=hit(PALM,p,d,8.)
            if a is None or b is None:raise ValueError("The keyed-length pin or the blind handle bore is missing")
            mates.append(float((b-a)@d))
    back=hit(PALM,(0.,0.,66.3),UP,16.0)
    upper=hit(PIN,(0.,0.,84.),-UP,12.)
    if back is None or upper is None or not 2.00<back[2]-upper[2]<2.04:raise ValueError("No actual blind-end clearance in the palm grip")
    if not .216<min(radial)<max(radial)<.251 or min(grooves)<.73 or not .216<min(mates)<max(mates)<.575:
        raise ValueError(f"Measuring actual motion: thread/valley/handle {min(radial),max(radial),min(grooves),min(mates),max(mates)}")
    return dict(actual_pitched_thread_with_helix_witnesses=len(radial),actual_thread_radial_fit_mm=[min(radial),max(radial)],
       minimum_real_thread_crest_to_valley_witness_mm=min(grooves),bearing_face_witnesses=len(feet),
       inert_formation_stop_geometric_gap_mm=[settings[i]-.31 for i in range(3)],
       rounded_pressure_landing_witnesses=len(tip),actual_grip_radial_clearance_mm=[min(mates),max(mates)],
       real_blind_socket_end_mm=float(back[2]-upper[2]),force_or_growing_result_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Three editable dibber bodies must remain separate")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 48.9<E[0]<51.5 or not 43.9<E[1]<45.9 or not 115.47<E[2]<115.54:
        raise ValueError(f"Original dibber extent changed: {E}")
    print("H478 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def shifted(d,R,T):
    p,f,u=d;return p@R.T+T,f,u

LAT=np.asarray([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
PITCH_R=np.asarray([[.93358,0.,.35837],[0.,1.,0.],[-.35837,0.,.93358]])
ORIGIN=np.asarray([-57.01,0.,25.29])

def ram_pose(d,n,v):
    if v=="hero":return shifted(d,LAT,ORIGIN)
    if v=="thread":
        return shifted(d,PITCH_R,np.asarray((-22.,0.,2.) if n==PIN else (24.,-3.,26.) if n==STOP else (11.,25.3,-4.4)))
    return d

def puck(x,y,h,active):
    top=57.4
    Q=[rad(z,r) for z,r in ((2.08,18.39),(2.67,20.61),(4.27,21.29),(5.08,21.34),
      (top-4.,21.37),(top-2.01,21.21),(top-1.02,20.58),(top,19.64))]
    # Actual three-dimensional blind impression in inert press-test medium.
    for q in np.r_[[h],np.linspace(h-.21,.48,149),[.31,.17]]:
       r=pin_r(max(.31,q),A) if active else (5.24+.522*max(0.,min(1.,(q-17.82)/2.28)) if q>=17.82 else pin_r(max(.31,q),A))
       Q.append(rad(top-h+q,r+.121))
    p,f,u=loft(Q);return p+[x,y,0.],f,u

def stage_data(v,P):
    D={}
    if v in ("hero","thread"):
        return {n:(ram_pose(d,n,v),OWN[n]) for n,d in P.items()}
    if v=="range":
        for label,h,x in (("short",LOW,-34.9),("deep",HIGH,34.9)):
            for n,d in P.items():
                if n==STOP:d=lifted(d,h)
                p,f,u=d;D[label+" "+n]=((p+[x,0.,-.28],f,u),OWN[n])
    if v=="use":
        C=[(-51.1,8.5,LOW),(.1,-.9,BASE),(51.3,8.8,HIGH)]
        for i,(x,y,h) in enumerate(C):
            D[f"Inert carved test puck {i+1}"]=(puck(x,y,h,i==1),"test")
        x,y,h=C[1]
        for n,d in P.items():
            p,f,u=d;D[n]=((p+[x,y,57.46-h],f,u),OWN[n])
    return D

VIEWS={
  "hero":((.148,-.339,.335),(.000,0.,.024),.184,3,4),
  "range":((.018,-.454,.234),(0.,0.,.058),.182,5,6),
  "thread":((.186,-.347,.248),(.025,0.,.058),.193,4,5),
  "use":((.162,-.504,.367),(.003,0.,.069),.241,4,5)
}

def stage(s,v):
    m={n:s.objects[n].data.materials[0] for n in OWN}
    by={OWN[n]:q for n,q in m.items()}
    for n in OWN:s.objects[n].hide_render=True
    if v=="use":by["test"]=solid("Photo only dark baked-crumb inert test media",(.107,.059,.043),.873)
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,by[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.492),51.5,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),21.8,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),47.8,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.212,.210,.183,1.)
def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z,y,x=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*y//x;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=8
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
