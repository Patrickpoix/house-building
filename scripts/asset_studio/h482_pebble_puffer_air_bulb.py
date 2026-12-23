"""H482 / Pebble Puffer, original soft household air bulb for an ornamental leaf-care scene.
Rubber-like hollow shell, real rounded nozzle and inlet, separately editable neck collar and reed.
Hand bulb design context only: https://jjc.cc/index/goods/detail.html?id=3364
Photography uses only a modeled ceramic pot and ornamental rosette. No pressure, dust transport, airflow, suction or cleaning claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|squeeze|service|use [width] [samples]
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

ASSET="H482"
BODY="01 Soft hollow peach palm shell"
NOSE="02 Compact cream nozzle with true rounded channel"
RING="03 Removable mellow throat collar"
BASE="04 Open hollow heel insert"
REED="05 Thin flexible olive internal reed"
ROSE="Matte muted coral soft shell finish"
IVORY="Dusty ivory soft spout finish"
BRASS="Warm satin brass throat collar"
GREEN="Smoky fern heel insert and flexible reed"
OWN={BODY:ROSE,NOSE:IVORY,RING:BRASS,BASE:GREEN,REED:GREEN}
THROAT=77.14
A=np.arange(128)*math.tau/128.
C,S=np.cos(A),np.sin(A)
UP=np.array([0.,0.,1.])

OUT=(
 (1.91,13.99,12.34,0.),(2.37,15.42,13.89,.01),(3.28,16.73,15.10,.006),(5.87,18.89,16.68,.019),
 (9.77,21.12,18.19,.02),(15.9,24.58,20.65,.036),(23.86,27.09,22.95,.067),
 (32.78,28.42,24.07,.094),(41.88,28.19,23.78,.036),(50.32,26.12,21.42,-.035),
 (58.35,22.80,18.03,-.051),(65.11,17.36,14.44,-.063),
 (69.43,12.82,11.56,-.043),(72.82,10.52,9.88,-.011),(76.61,10.52,9.88,0.),
 (77.14,10.19,9.55,0.))
INS=(
 (77.14,6.35,5.79),(76.61,6.29,5.71),(72.03,6.29,5.71),(70.22,6.53,5.91),
 (67.27,11.70,9.84),(63.71,15.79,12.58),(57.22,21.10,15.99),
 (49.93,24.15,19.41),(41.86,26.02,21.68),(32.79,26.14,21.91),(23.86,25.11,20.91),
 (15.76,22.28,18.57),(12.40,19.01,15.14),(11.59,14.50,12.35),
 (11.44,8.37,8.37),(11.06,7.850,7.850),(2.48,7.850,7.850),(1.91,8.120,8.120))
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

def uv(d):
    p,f,u=d;K=p[np.asarray(f)]
    W=.5+np.stack(((K[:,:,0]+.154*K[:,:,2])/129.,(K[:,:,1]-.211*K[:,:,2])/149.),axis=-1)
    return p,f,W.reshape(-1,2)

def section(z,x,y=None,cx=0.,ridge=0.,offset=0.):
    if y is None:y=x
    k=1.+ridge*(.75*np.sin(3.*A+.33)+.37*np.cos(11.*A)-.22*np.cos(2.*A+.6))
    return np.c_[cx+x*C*k,offset+y*S*k,np.full(len(A),z)]

def sweep(table,d=.433):
    P=np.asarray(table,float);scale=np.sign(P[-1,0]-P[0,0])
    H=abs(np.diff(P[:,0]));Q=P[:,1:]
    V=np.diff(Q,axis=0)/H[:,None];D=np.zeros_like(Q);D[0]=V[0];D[-1]=V[-1]
    for i in range(1,len(P)-1):
        m=(V[i-1]*V[i])>0.
        a=2.*H[i]+H[i-1];b=H[i]+2.*H[i-1]
        D[i,m]=(a+b)/(a/V[i-1,m]+b/V[i,m])
    R=[]
    for i,h in enumerate(H):
        for u in np.linspace(0.,1.,int(math.ceil(h/d))+1,endpoint=False):
            u2=u*u;u3=u*u2
            R.append(np.r_[P[i,0]+u*h*scale,Q[i]*(2*u3-3*u2+1)+h*D[i]*(u3-2*u2+u)+
                        Q[i+1]*(-2*u3+3*u2)+h*D[i+1]*(u3-u2)])
    return np.r_[R,[P[-1]]]

def deform(p,t):
    E=p.copy();z=E[:,2]
    q=np.clip((z-9.6)/57.8,0.,1.);k=t*np.sin(math.pi*q)**1.34
    k[(z<=9.6)|(z>=67.4)]=0.
    E[:,0]*=1.-.333*k;E[:,1]*=1.+.079*k
    E[:,0]+=.358*k
    return E

def bulb(t=0.):
    # Twin generous thumb surfaces; soft longitudinal accents die out in the neck.
    def arch(z,r,h,orn):
        w=max(0.,min((z-9.)/15.,(65.-z)/18.,1.))
        q=section(z,r,h,ridge=.0078*w,offset=orn)
        q[:,1]+=w*.291*np.cos(7.0*A+.114)*np.abs(S)**6
        return q
    Q=[arch(z,x,y,k) for z,x,y,k in sweep(OUT)]
    Q.extend(section(z,x,y) for z,x,y in sweep(INS))
    p,f,u=uv(loft(Q,True))
    return deform(p,t),f,u

def nozzle():
    E=((71.32,5.72,5.10,0.),(71.65,5.99,5.40,0.),(76.11,5.997,5.406,0.),
       (76.38,6.14,5.53,0.),(76.54,8.39,7.59,.01),(77.08,9.07,8.08,.02),
       (79.19,8.70,7.73,.03),(81.63,7.63,6.64,.08),(85.83,6.58,5.53,.32),
       (90.04,5.92,4.82,.78),(96.49,5.16,4.26,1.78),(102.81,4.78,3.94,3.11),(107.81,4.25,3.63,4.30),
       (110.03,3.54,3.213,4.831),(110.68,2.94,2.761,4.984))
    I=((110.68,2.155,2.118,4.984),(110.381,1.901,1.879,4.913),(109.40,1.870,1.846,4.67),
       (106.32,1.871,1.849,3.946),(99.41,1.889,1.875,2.36),(92.23,1.96,1.94,1.01),
       (85.54,2.203,2.174,.282),(80.98,2.546,2.509,.069),(76.47,2.751,2.717,.014),
       (71.90,2.782,2.741,0.),(71.32,3.046,2.98,0.))
    return uv(loft([section(z,x,y,c) for z,x,y,c in np.r_[sweep(E),sweep(I)]],True))

def collar():
    E=((75.16,11.06,10.68),(75.47,11.66,11.11),(75.88,11.85,11.34),(77.82,11.53,11.01),
       (78.20,10.91,10.58),(78.20,9.27,8.44),(77.71,9.23,8.40),(77.49,9.34,8.59),
       (77.35,10.41,10.12),(77.05,10.81,10.33),(75.45,10.84,10.37),(75.16,10.97,10.57))
    return uv(loft([section(z,x,y) for z,x,y in E],True))

def heel():
    E=((.55,10.96),(.70,12.37),(1.11,12.85),(1.63,12.68),(1.70,7.63),(2.24,7.576),
        (11.11,7.576),(11.58,7.41),(11.68,6.751),
        (11.68,5.185),(11.35,5.037),(8.91,5.036),(2.91,5.53),(1.02,5.79),(.55,6.15))
    return uv(loft([section(z,r) for z,r in E],True))

def reed():
    Q=((11.703,5.552),(11.821,6.09),(12.008,6.182),(12.261,6.134),(12.484,5.924),(12.611,5.480))
    return uv(loft([section(z,r,r*.931) for z,r in Q]))

def parts():
    return {BODY:bulb(),NOSE:nozzle(),RING:collar(),BASE:heel(),REED:reed()}

def material_set(out):
    rng=np.random.default_rng(482141);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,22);b=lattice(rng,99);c=lattice(rng,241);d=lattice(rng,688)
    M={}
    for n,col,r,f,h in (
        (ROSE,(.506,.251,.175),.661,.031*a+.045*b+.066*c+.032*d,.010*b+.0103*c+.0124*d),
        (IVORY,(.634,.501,.325),.647,.025*a+.037*b+.060*c,.009*c+.010*d)):
        M[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.035*a+.040*c,h,491.)
    M[BRASS]=solid(BRASS,(.530,.347,.176),.482,.659)
    M[GREEN]=solid(GREEN,(.188,.240,.144),.717,.048)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Pebble Puffer original finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Small household hand dust bulb. No exterior process, flow or dispersal performance claim."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (ROSE,IVORY):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=2 if o.name==REED else 0
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    wall=[];neck=[];heel_gap=[];lumen=[];intake=[]
    for z in np.linspace(17.13,61.78,22):
        for t in np.linspace(.035,math.tau+.035,28,endpoint=False):
            d=np.asarray([math.cos(t),math.sin(t),0.]);q=np.asarray([0.,0.,z])
            a=hit(BODY,q,d,35.);b=hit(BODY,q+33.4*d,-d,18.4)
            if a is None or b is None or not 1.38<(b-a)@d<3.96:
                raise ValueError("Actual hollow chamber has lost its continuous soft wall")
            wall.append(float((b-a)@d))
    for t in np.linspace(.093,math.tau+.093,51,endpoint=False):
        d=np.asarray([math.cos(t),math.sin(t),0.])
        for z,A0,B,Q,x in ((6.281,BASE,BODY,heel_gap,9.3),(74.44,NOSE,BODY,neck,7.82)):
            p=np.asarray([0.,0.,z])
            a=hit(A0,p+x*d,-d,5.1);b=hit(B,p,d,9.3)
            if a is None or b is None:raise ValueError("Real removable insertion spigot or receiver pocket missing")
            Q.append(float((b-a)@d))
        for r in (.0,1.16,2.35,3.82):
            p=np.asarray([0.,0.,-2.15])+r*d
            if hit(BASE,p,UP,17.) is not None:raise ValueError("The rear cartridge has lost its true open through geometry")
            c=hit(REED,p,UP,17.)
            if c is None or not 11.699<c[2]<11.705:raise ValueError("Real separate seated silicone diaphragm missing")
            intake.append(float(c[2]))
    I=((73.37,0.),(78.21,.033),(85.65,.293),(94.98,1.523),(101.13,2.744),(106.73,4.057),(109.82,4.77))
    for z,x in I:
        for t in np.linspace(.069,math.tau+.069,23,endpoint=False):
            d=np.asarray([math.cos(t),math.sin(t),0.]);q=np.asarray([x,0.,z])
            b=hit(NOSE,q,d,5.13)
            if b is None or not 1.78<(b-q)@d<3.06:raise ValueError("A real connected aperture in the soft nozzle has vanished")
            lumen.append(float((b-q)@d))
    for t in np.linspace(0.,math.tau,17,endpoint=False):
        p=np.asarray([4.984,0.,114.0])+np.asarray([1.348*math.cos(t),1.348*math.sin(t),0.])
        if hit(NOSE,p,-UP,5.17) is not None:raise ValueError("The soft rounded tip no longer opens into its own channel")
    if not .265<min(heel_gap)<max(heel_gap)<.280 or not .279<min(neck)<max(neck)<.338:
        raise ValueError(f"Measured removable fitting geometry changed {min(heel_gap),max(heel_gap),min(neck),max(neck)}")
    return dict(hollow_wall_witnesses=len(wall),wall_geometry_mm=[min(wall),max(wall)],heel_actual_fit_mm=[min(heel_gap),max(heel_gap)],
      real_nozzle_receiver_fit_mm=[min(neck),max(neck)],rear_open_cartridge_and_separate_reed_rays=len(intake),
      real_as_authored_nozzle_lumen_sections=len(lumen),tip_true_opening_rays=17,pressure_or_airflow_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The five independent squeezable bulb parts changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 56.1<E[0]<57.28 or not 47.3<E[1]<49.6 or not 110.09<E[2]<110.18:
        raise ValueError(f"Original air bulb extent changed: {E}")
    print("H482 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

LAT=np.asarray([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
def placed(q,t,R=None):
    p,f,u=q
    return (p if R is None else p@R.T)+np.asarray(t),f,u

def pottery():
    E=((1.79,33.1),(1.92,37.7),(2.91,40.7),(6.11,41.36),(10.53,42.23),(21.74,44.88),(37.16,47.14),
       (43.29,47.46),(44.62,46.71),(44.87,45.52),(44.41,43.12),(43.04,42.26),
       (41.19,42.48),(26.91,39.51),(15.91,36.71),(12.27,34.21),(11.78,30.90))
    return uv(loft([section(z,r,r*.908,62.48,offset=7.45) for z,r in E]))

def pot_fill():
    return uv(loft([section(z,r,r*.908,62.48,offset=7.45) for z,r in ((31.12,24.11),(33.03,38.65),(36.81,39.52),
       (39.76,40.66),(40.15,36.4),(40.72,28.57),(40.89,12.83))]))

def rosette(t,l,w,h,b):
    x0,y0,z0=(62.48,7.45,40.91)
    e=np.asarray([math.cos(t),math.sin(t),0.]);F=np.asarray([-math.sin(t),math.cos(t),0.])
    U=np.linspace(.004,.996,42);Q=np.arange(32)*math.tau/32.
    M=np.asarray([x0,y0,z0])+U[:,None]*l*e+(h*(.39*U+.61*U**2)+b*np.sin(math.pi*U))[:,None]*UP
    W=w*np.sin(math.pi*U)**.73
    D=(1.83+1.41*np.sin(math.pi*U))*np.sin(math.pi*U)**.50
    G=M[:,None,:]+W[:,None,None]*np.cos(Q)[None,:,None]*F[None,None,:]+(
        D[:,None]*np.sin(Q)[None,:]+.098*W[:,None]*np.cos(Q)[None,:]**2)[:,:,None]*UP
    return uv(loft(G))

def use_props():
    D={"Exterior oaty ceramic pot":(pottery(),"pot"),"Inert pot texture placeholder":(pot_fill(),"medium")}
    for i in range(17):
        t=.27+i*math.tau/7.08;k=i//6
        D[f"Artificial succulent rosette leaf {i+1:02d}"]=(rosette(t,43.3-12.12*k,8.9-1.37*k,
                 3.70+11.3*k,8.19+1.38*(i%3)),("leaf0","leaf1","leaf2")[i%3])
    return D

def stage_data(v,P):
    if v=="hero":return {n:(d,OWN[n]) for n,d in P.items()}
    D={}
    if v=="squeeze":
        for s,label in ((-1,"rest"),(1,"pinch")):
            for n,d in P.items():
                if s>0 and n==BODY:d=bulb(.87)
                D[label+" "+n]=(placed(d,(s*39.3,0.,0.)),OWN[n])
    if v=="service":
        deltas={BODY:(0.,0.,0.),NOSE:(24.2,0.,0.),RING:(10.2,0.,.173),
                BASE:(-25.5,0.,0.),REED:(-19.8,-16.7,1.6)}
        for n,d in P.items():
            D[n]=(placed(d,np.asarray([-49.2,0.,28.89])+deltas[n],LAT),OWN[n])
    if v=="use":
        for n,d in P.items():D[n]=(placed(d,(-94.08,-11.73,60.91),LAT),OWN[n])
        D.update(use_props())
    return D

VIEWS={
 "hero":((.196,-.346,.261),(.000,.000,.055),.174,5,6),
 "squeeze":((.151,-.395,.274),(.000,.000,.055),.185,5,6),
 "service":((.190,-.347,.266),(.005,-.004,.029),.211,3,4),
 "use":((.155,-.427,.385),(.003,.001,.052),.275,4,5)
}
def stage(s,v):
    if v=="hero":return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        for n,c,r in (("pot",(.562,.374,.230),.692),("medium",(.116,.075,.042),.918),
                      ("leaf0",(.233,.313,.139),.594),("leaf1",(.188,.269,.113),.611),("leaf2",(.140,.231,.109),.676)):
            M[n]=solid("Photo only modeled plant demonstration "+n,c,r)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),54.4,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),24.7,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),45.1,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.264,.242,.204,1.)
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
