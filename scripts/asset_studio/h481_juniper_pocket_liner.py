"""H481 / Juniper Pocket, original push-in root-space liner for ornamental containers.
A flexible simulated textile liner with physical openings and base, bound cuff and removable-by-lifting rim clips.
Reference for the general liner idea: https://www.velda.com/pond-products/bottom-plants/plant-baskets/cloth-liner/
Separate photo pot and inert sample insert only; no biological, filtration, root-retention or growth performance claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|weave|insert|seated [width] [samples]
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

ASSET="H481"
SIDE="01 Continuously connected side net textile"
FLOOR="02 Continuously connected base net textile"
SOLE="03 Reinforced oak green central floor button"
LIP="04 Continuous wrapped upper cuff"
SEAM="05 Continuous sewn lower junction welt"
CLIPS=("06 First rounded real pot rim hook","07 Second rounded real pot rim hook")
HANDLES=("08 Saddle cloth first lift tab","09 Saddle cloth second lift tab")
NET="Muted willow woven olive green"
TAPE="Warm olive and oat bound tape"
TAB="Soft russet lift webbing"
BRASS="Satin mellow bronze rim hangers"
OWN={SIDE:NET,FLOOR:NET,SOLE:TAPE,LIP:TAPE,SEAM:TAPE,**dict.fromkeys(CLIPS,BRASS),**dict.fromkeys(HANDLES,TAB)}
NU=80
NV=38
BU=70
BV=9
ZB=8.60
ZH=98.30
TH=.492
UP=np.asarray([0.,0.,1.])
POL=np.arange(160)*math.tau/160.
D8=np.asarray(((0,0),(.5,0),(1,0),(1,.5),(1,1),(.5,1),(0,1),(0,.5)))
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
    W=.5+np.stack(((K[:,:,0]-.21*K[:,:,2])/161.,(K[:,:,1]+.338*K[:,:,2])/148.),axis=-1)
    return p,f,W.reshape(-1,2)

def side(a,b,t=0.):
    z=ZB+(ZH-ZB)*b
    f=.745*b+.255*math.sin(.5*math.pi*b)
    fl=(.58*math.cos(9*a+.31)+.29*math.sin(13*a-.27))*math.sin(math.pi*b)**2
    rx=48.24+17.31*f+fl+t
    ry=39.24+13.44*f+fl+t
    return np.asarray([rx*math.cos(a),ry*math.sin(a),z])

def bottom(a,b,t=0.):
    f=.132+.868*b
    return np.asarray([48.24*f*math.cos(a),39.24*f*math.sin(a),ZB-1.11*(1.-f*f)+t])

def cellular(n,m,fn):
    M=Stitch()
    O=D8-.5
    P=O/np.sum(abs(O)**4,axis=1,keepdims=True)**.25
    for j in range(m):
        B=j/m;E=(j+1)/m
        for i in range(n):
            L=[]
            for t in (-TH,TH):
                T=((i+D8[:,0])%n)*math.tau/n
                Q=[fn(a,(j+b)/m,t) for a,b in zip(T,D8[:,1])]
                U=[fn((i+.5+x*.354)*math.tau/n,(j+.5+y*.349)/m,t) for x,y in P]
                M.join(Q,U)
                L.append((Q,U))
            (K,A),(W,B)=L
            M.join(A,B)
            for k in ((0,1) if j==0 else (4,5) if j==m-1 else ()):
                l=(k+1)%8;M.face(K[k],K[l],W[l]);M.face(K[k],W[l],W[k])
    return uv(M.data())

def annulus(loc,b,profile):
    Q=[]
    for v,z in profile:
        q=np.asarray([loc(a,b,v) for a in POL]);q[:,2]+=z
        Q.append(q)
    return uv(loft(Q,True))

def lip():
    return annulus(side,1.,((-2.12,-3.07),(-2.36,-2.3),(-2.40,-.6),(-2.19,1.38),(-1.57,2.01),
       (.46,2.14),(1.69,1.83),(2.48,1.10),(2.64,.08),(2.39,-1.76),(1.97,-2.89),(.55,-3.18)))

def seam():
    return annulus(side,0.,((-1.62,-2.83),(-2.04,-2.21),(-2.16,-.96),(-1.67,1.02),(-.83,1.40),
       (.84,1.32),(1.40,.69),(1.69,-.64),(1.47,-1.86),(.66,-2.80)))

def sole():
    Q=[]
    for f,z in ((.085,7.18),(.130,7.24),(.149,7.52),(.153,7.82),(.140,8.30),(.086,8.31)):
        Q.append(np.c_[48.24*f*np.cos(POL),39.24*f*np.sin(POL),np.full(len(POL),z)])
    return uv(loft(Q))

def swept(P,width,depth,axis):
    P=np.asarray(P);U=np.asarray(axis);tangent=np.gradient(P,axis=0)
    N=np.cross(tangent,U);N/=np.linalg.norm(N,axis=1,keepdims=True)
    a=np.arange(36)*math.tau/36.;A=np.cos(a);B=np.sin(a)
    return uv(loft(P[:,None,:]+width*A[None,:,None]*U[None,None,:]+depth*B[None,:,None]*N[:,None,:]))

def curl(points):
    P=np.asarray(points);Q=[]
    for a,b,c,d in zip(np.r_[P[:1],P[:-2]],P[:-1],P[1:],np.r_[P[2:],P[-1:]]):
        t=np.linspace(0.,1.,8,endpoint=False)[:,None]
        Q.extend(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.r_[Q,[P[-1]]]

def hook(s):
    Q=curl([(65.38,0.,92.34),(65.54,0.,97.59),(65.91,0.,100.58),(67.34,0.,102.83),
      (70.57,0.,103.14),(74.16,0.,102.82),(77.26,0.,102.73),(79.80,0.,102.67),
      (81.27,0.,101.73),(81.96,0.,99.79),(82.09,0.,96.54),(82.79,0.,93.22)])
    Q[:,0]*=s
    return swept(Q,2.873,1.263,(0.,1.,0.))

def handle(s):
    Q=curl([(-15.62,s*52.82,98.24),(-13.87,s*53.18,101.03),(-10.76,s*53.39,105.77),
      (-6.22,s*53.28,109.89),(-.45,s*52.47,111.53),(5.01,s*52.9,110.29),(9.56,s*53.18,107.47),
      (13.14,s*53.39,102.92),(15.62,s*52.82,98.24)])
    return swept(Q,2.76,.840,(0.,1.,0.))

def parts():
    return {SIDE:cellular(NU,NV,side),FLOOR:cellular(BU,BV,bottom),SOLE:sole(),LIP:lip(),SEAM:seam(),
           CLIPS[0]:hook(-1),CLIPS[1]:hook(1),HANDLES[0]:handle(-1),HANDLES[1]:handle(1)}

def material_set(out):
    rng=np.random.default_rng(481133);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,19);b=lattice(rng,97);c=lattice(rng,294);d=lattice(rng,633)
    warp=np.cos(math.tau*(251.*U+.33*a));weft=np.cos(math.tau*(211.*V+.56*b))
    T=warp*weft
    P={}
    for n,col,r,f,h in (
       (NET,(.191,.276,.162),.751,.069*T+.068*warp+.051*weft+.039*c,.0081*warp+.0062*weft+.0093*c),
       (TAPE,(.381,.302,.165),.730,.081*a+.062*b+.092*T+.043*d,.0107*T+.0073*c+.0088*d),
       (TAB,(.395,.176,.090),.745,.079*a+.087*T+.047*c,.0096*T+.0087*c+.0061*d)):
        P[n]=material(out,n,np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None],r+.037*a+.038*c,h,497.)
    P[BRASS]=solid(BRASS,(.531,.352,.161),.486,.665)
    return P

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Juniper Pocket woven finish UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Removable household container liner with real side and base openings. Archive has no soil, plants or pot."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (NET,TAPE,TAB):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-2*NU*NV if o.name==SIDE else -2*BU*BV if o.name==FLOOR else 0 if o.name in (LIP,SEAM) else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    opened=[];blocked=[];floor=[];welts=[];hooks=[]
    for i in range(0,NU,2):
        for j in range(0,NV,2):
            a=(i+.482)*math.tau/NU;b=(j+.517)/NV
            c=side(a,b)
            d=c.copy();d[2]=0.;d/=np.linalg.norm(d)
            if hit(SIDE,c-2.61*d,d,5.29) is not None:raise ValueError("A true side mesh cell has been sealed")
            a=(i+.022)*math.tau/NU;q=side(a,b);v=q.copy();v[2]=0.;v/=np.linalg.norm(v)
            h=hit(SIDE,q-2.6*v,v,5.3)
            if h is None or not .45<np.linalg.norm(q-h)<.65:raise ValueError("Actual net strut at a cell boundary missing")
            opened.append((i,j));blocked.append(float(np.linalg.norm(q-h)))
    for i in range(0,BU,2):
        for j in range(BV):
            a=(i+.481)*math.tau/BU;b=(j+.499)/BV
            q=bottom(a,b)
            if hit(FLOOR,q-2.92*UP,UP,5.84) is not None:raise ValueError("A through-floor mesh cell has been sealed")
            q=bottom((i+.019)*math.tau/BU,b)
            k=hit(FLOOR,q-2.92*UP,UP,5.84)
            if k is None or not .452<q[2]-k[2]<.553:raise ValueError("The laid base web is missing real struts")
            floor.append(float(q[2]-k[2]))
    for j in range(58):
        a=(j+.29)*math.tau/58.
        for name,b,dz in ((LIP,1.,-.91),(SEAM,0.,-.437)):
            c=side(a,b);c[2]+=dz
            d=c.copy();d[2]=0.;d/=np.linalg.norm(d)
            k=hit(name,c-5*d,d,10.)
            if k is None or not 1.77<np.linalg.norm(k-c)<3.08:raise ValueError("Upper or lower continuous sewn rim is missing a wall")
            welts.append(float(np.linalg.norm(k-c)))
    for s,n in zip((-1,1),CLIPS):
        for x in (73.56,74.84,76.49,78.37):
            for y in (-.59,.107,.742):
                q=np.asarray([s*x,y,97.1]);a=hit(n,q,UP,8.7)
                if a is None or not 101.202<a[2]<101.914:raise ValueError("The rim hook has no open support shoulder")
                if hit(n,q,-UP,8.4) is not None:raise ValueError("Real hook fails to leave a pot lip gap")
                hooks.append(float(a[2]))
        for dx in (-2.91,-1.39,.023,1.71,2.99):
            q=(dx,s*52.98,104.4)
            if hit(HANDLES[int(s>0)],q,-UP,5.0) is not None:
                raise ValueError("True free finger opening in the textile lifting tab was closed")
    return dict(side_open_mesh_cells=NU*NV,base_open_mesh_cells=BU*BV,
       independent_side_opening_rays=len(opened),actual_side_strut_witness_rays=len(blocked),
       minimum_side_strut_radial_half_thickness_mm=min(blocked),independent_base_net_witnesses=len(floor),
       actual_wrap_witnesses=len(welts),real_bridge_seat_witnesses=len(hooks),
       bridge_underside_z_mm=[min(hooks),max(hooks)],filter_or_living_root_model_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The nine separately editable liner parts must remain editable")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 167.97<E[0]<168.13 or not 112.26<E[1]<112.40 or not 106.53<E[2]<106.67:
        raise ValueError(f"Original removable liner dimensions changed: {E}")
    print("H481 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def shifted(d,t):
    p,f,u=d;return p+np.asarray(t),f,u

def pot():
    E=((1.98,61.49,49.2),(2.18,64.04,51.25),(2.69,65.69,52.52),(4.21,66.13,53.04),
       (8.28,66.86,53.8),(15.38,67.83,54.47),(43.42,71.91,57.8),
       (75.81,76.82,61.55),(96.04,79.57,64.12),(99.06,80.417,64.778),
       (100.08,80.46,64.84),(101.38,79.17,64.10),(101.42,77.56,62.58),
       (100.87,76.06,61.60),(99.58,75.21,61.206),
       (96.32,74.77,60.92),(73.48,71.93,58.54),(44.49,68.44,55.63),
       (17.15,64.99,52.33),(10.41,63.4,51.45),(8.47,61.83,49.73),(7.99,57.31,45.41))
    return uv(loft([np.c_[x*np.cos(POL),y*np.sin(POL),np.full(len(POL),z)] for z,x,y in E]))

def plug():
    E=((9.88,22.30,18.21),(11.16,30.11,22.19),(13.75,36.35,27.27),(19.21,39.72,29.31),
       (31.32,41.76,32.88),(57.96,42.39,34.87),(66.06,41.31,34.21),(70.45,38.79,31.98),
       (73.78,33.81,27.79),(74.23,18.32,14.05))
    Q=[]
    for z,x,y in E:
        e=1.+.047*np.cos(5*POL+.219)+.026*np.sin(9*POL+.120*z)
        Q.append(np.c_[x*e*np.cos(POL),y*e*np.sin(POL),z+.93*np.cos(5*POL+z)])
    return uv(loft(Q))

def petal(x,y,z,t,l,w):
    E=np.asarray([math.cos(t),math.sin(t),0.]);S=np.asarray([-E[1],E[0],0.])
    T=np.linspace(.014,.992,36);a=np.arange(28)*math.tau/28.
    C=np.asarray([x,y,z])+T[:,None]*l*E+(l*(.821*T-.348*T*T))[:,None]*UP
    r=w*np.sin(math.pi*T)**.80
    Q=C[:,None,:]+r[:,None,None]*np.cos(a)[None,:,None]*S[None,None,:]+(
        (.233+.41*np.sin(math.pi*T))[:,None]*np.sin(a)[None,:]-.141*r[:,None]*np.cos(a)[None,:]**2)[:,:,None]*UP
    return uv(loft(Q))

def props():
    D={"External pot fixture":(pot(),"POT"),"Inert brown compressible sample cylinder":(plug(),"SOIL")}
    for i in range(4):
        x,y=np.asarray([math.cos(i*1.79),math.sin(i*1.79)])*(4.0+2.9*i)
        z=72.91;P=curl([(x,y,z),(x+2.01,y-1.05,86.98),(x+2.54,y-.92,102.1),(x+1.88,y+.79,113.62+6.15*i)])
        D[f"Artificial bent display stem {i+1}"]=(swept(P,.915,.732,(0.,1.,0.)),"LEAF_DARK")
        for j in range(3):
            k=7.1*j;theta=i*1.976+j*2.326
            D[f"Artificial folded display leaf {i+1}-{j+1}"]=(petal(P[-1,0],P[-1,1],P[-1,2]-k,theta,
                29.1+7.3*(j%2)+2.77*(i%2),8.64+1.26*(j%2)),("LEAF","LEAF_DARK")[j%2])
    return D

def stage_data(v,P):
    d={n:(shifted(q,(0.,0.,66.8)) if v=="insert" else q,OWN[n]) for n,q in P.items()}
    if v=="seated":d.update(props())
    if v=="insert":d["External pot fixture"]=(pot(),"POT")
    return d

VIEWS={
    "hero":((.325,-.465,.379),(.000,.000,.054),.244,4,5),
    "weave":((.122,-.181,.146),(.030,-.034,.055),.117,3,4),
    "insert":((.221,-.489,.452),(.000,.000,.087),.325,5,6),
    "seated":((.290,-.488,.482),(.000,.000,.072),.279,4,5)
}
def stage(s,v):
    if v not in ("insert","seated"):return
    M={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    for n,v0,r in (("POT",(.495,.309,.197),.708),("SOIL",(.107,.075,.052),.912),
                   ("LEAF",(.177,.326,.135),.687),("LEAF_DARK",(.127,.231,.092),.768)):
        M[n]=solid("Photo only demonstration "+n,v0,r)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,M[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),62.8,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),32.4,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.247,.379,.514),71.6,.245,.414,(1.,.904,.769),(-.02,.017,.034)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.271,.259,.218,1.)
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
