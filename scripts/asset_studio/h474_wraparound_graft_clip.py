"""H474 / Clover Joint, original wrap-around horticultural stem alignment clip.
Two hinged open-window shells, separate soft lining bands, a real three-knuckle hinge and a swing-over gate.
Category context: https://www.bato.nl/en/horticultural-products/grafting-clips/grafting-clip-standard/grafting-clip-standard-1-5-mm/
The two colored stalks are inert geometry witnesses only, not procedures, living tissue or a healing/pressure claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|open|use|window|latch [width] [samples]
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

ASSET="H474"
SAGE="Soft fennel-shell satin polymer"
CLAY="Warm almond terracotta front shell polymer"
FLEX="Pale amber soft translucent liner"
METAL="Satin champagne micro-hinge axle"
GRAPH="Moss-dark moulded swing gate"
FIX="01 Fennel rear inspection-window jaw"
MOV="02 Almond front inspection-window jaw"
LIN=tuple(tuple(f"03 {t} {p} soft stem channel insert" for p in ("lower","upper")) for t in ("Rear","Front"))
HING=("04 Lower rear bored hinge knuckle","05 Upper rear bored hinge knuckle","06 Front bored hinge knuckle")
PIN="07 One-piece stepped hinge axle"
GRIP=("08 Rear rounded wing","09 Front rounded wing")
SADD=("10 Lower latch pivot saddle","11 Upper latch pivot saddle")
GP="12 Captive gate hinge axle"
GC="13 Real-bore swing-gate hub"
GATE="14 Rounded swing-gate hook"
CATCH="15 Front moving striker button"
CH="16 Mobile striker bracket foot"
OWN={FIX:SAGE,MOV:CLAY,**{n:FLEX for s in LIN for n in s},**{n:METAL for n in HING},
    PIN:METAL,GRIP[0]:SAGE,GRIP[1]:CLAY,SADD[0]:SAGE,SADD[1]:SAGE,GP:METAL,
    GC:GRAPH,GATE:GRAPH,CATCH:METAL,CH:CLAY}
FRONT=(MOV,*LIN[1],HING[2],GRIP[1],CATCH,CH)
SWING=(GC,GATE)
HINGEC=np.asarray([-6.36,0.])
GATEC=np.asarray([6.386,1.455])
STR=np.asarray([6.867,-2.240])
JAW_ANG=math.radians(-98.00)
GATE_ANG=math.radians(65.0)
STOP=2.725
ROD=2.684
NPHI=116
ARC=np.linspace(.074,math.pi-.074,NPHI+1)
WIN=(39,77)
LEVEL=(.410,.521,.792,1.118,2.216,6.701,6.952,7.24,9.780,10.104,10.37,14.392,15.226,15.792,16.043)
PRO=(5.06,5.23,5.35,5.42,5.451,5.451,5.451,5.451,5.451,5.451,5.451,5.451,5.40,5.28,5.07)
INNER=(4.347,4.211,4.079,4.038,4.038,4.038,4.038,4.038,4.038,4.038,4.038,4.038,4.041,4.128,4.299)
HBOR=.977
HPIN=.872
AB=np.arange(80)*math.tau/80.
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

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()

def rr(w,h,r):
    q=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,18)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def place_rr(w,h,r,z,x=0.,y=0.):
    p=rr(w,h,r)+[x,y]
    return xy(p,z)

def box(x,y,z0,z1,w,h,r):
    k=min(.81,(z1-z0)*.20)
    return loft([place_rr(w*a,h*a,r*a,z,x,y) for z,a in (
            (z0,.976),(z0+k,1.),(z1-k,1.),(z1,.981))])

def smooth_rr(hx,hy,r):
    U=[]
    # Densities fixed across profiles so the hidden and visible rings register exactly.
    for i,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=i*math.pi*.5;cx=x*(hx-r);cy=y*(hy-r)
        q=np.linspace(a,a+math.pi*.5,18,endpoint=False)
        U.extend(np.c_[cx+r*np.cos(q),cy+r*np.sin(q)])
        p=np.array([cx+r*math.cos(a+math.pi*.5),cy+r*math.sin(a+math.pi*.5)])
        X,Y=((-1,1),(-1,-1),(1,-1),(1,1))[i]
        b=np.asarray([X*(hx-r)+r*math.cos(a+math.pi*.5),Y*(hy-r)+r*math.sin(a+math.pi*.5)])
        n=91 if i%2==0 else 73
        U.extend(p+np.linspace(0.,1.,n,endpoint=False)[:,None]*(b-p))
    return np.asarray(U)

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def uvmesh(d,uvmode=0):
    P,F,_=d;X=P[np.asarray(F)]
    if uvmode==1:U=.5+X[:,:,:2]/[231.,206.]
    else:U=np.stack((.5+(X[:,:,0]+.312*X[:,:,2])/234.,.5+(X[:,:,1]+.182*X[:,:,2])/211.),axis=-1)
    return P,F,U.reshape(-1,2)

def box(z0,z1,x,y,w,h,r,ba=.53):
    q=((z0,.0),(z0+ba,1.),(z1-ba,1.),(z1,.0));A=[]
    for k,s in q:
        step=(1.-s)*ba
        A.append(xy(smooth_rr(w/2.-step,h/2.-step,r-step*.43)+[x,y],k))
    return uvmesh(loft(A),1)

def ears(P):
    Q=P[:,:2];tri=[]
    n=len(Q);k=list(range(n))
    prev=np.roll(Q,-1,axis=0)
    if np.sum(Q[:,0]*prev[:,1]-Q[:,1]*prev[:,0])<0.:k=k[::-1]
    def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    while len(k)>3:
        js=np.asarray(k);removed=False
        for i,v in enumerate(k):
          l=k[i-1];r=k[(i+1)%len(k)]
          a,b,c=Q[[l,v,r]]
          if cross(b-a,c-a)<1.e-7:continue
          rest=Q[js[(js!=l)&(js!=r)&(js!=v)]]
          if np.any((cross(b-a,rest-a)>-1.e-8)&(cross(c-b,rest-b)>-1.e-8)&(cross(a-c,rest-c)>-1.e-8)):continue
          tri.append((l,v,r));k.pop(i);removed=True;break
        if not removed:raise ValueError("Untriangulable slot collar return")
    tri.append(tuple(k))
    return tri

def rot(P,c,a,v=False):
    c=np.asarray(c,dtype=np.float64);p=np.asarray(P,dtype=np.float64).copy();q=p[...,:2] if v else p[...,:2]-c
    t=math.cos(a);s=math.sin(a)
    p[...,:2]=q@np.asarray([[t,s],[-s,t]])+(0. if v else c)
    return p

def posed(d,c,a):
    P,F,U=d
    return rot(P,c,a),F,U

def uv(d):
    P,F,_=d;D=P[np.asarray(F)]
    U=np.stack((.5+(D[:,:,0]+.62*D[:,:,1])/29.,.5+(D[:,:,2]-8.2)/19.4),axis=-1)
    return P,F,U.reshape(-1,2)

def polar(r,z,T=ARC):
    return np.c_[r*np.cos(T),r*np.sin(T),np.full(len(T),z)]

def shell(sign):
    M=Stitch()
    Ai=[polar(r,z)*[1.,sign,1.] for r,z in zip(INNER,LEVEL)]
    Ao=[polar(r,z)*[1.,sign,1.] for r,z in zip(PRO,LEVEL)]
    lo,hi=WIN
    def patch(A,B,C,D):
        M.face(A,B,C);M.face(A,C,D)
    for k in range(len(Ai)-1):
       for j in range(NPHI):
          if 6<=k<9 and lo<=j<hi:continue
          for S in (Ai,Ao):
            patch(S[k][j],S[k][j+1],S[k+1][j+1],S[k+1][j])
       for j in (0,-1):
          patch(Ai[k][j],Ao[k][j],Ao[k+1][j],Ai[k+1][j])
       if 6<=k<9:
          for j in WIN:patch(Ai[k][j],Ao[k][j],Ao[k+1][j],Ai[k+1][j])
    for k in (0,-1):M.join(Ai[k],Ao[k],False)
    for k in (6,9):
        M.join(Ai[k][lo:hi+1],Ao[k][lo:hi+1],False)
    return uv(M.data())

def lining(z,sgn):
    X=((2.986,.0),(3.209,.08),(3.79,.14),(3.924,.334),(3.941,.574),(3.948,1.03),
       (3.949,4.24),(3.942,4.773),(3.834,5.062),(3.101,5.109),(2.904,4.975),(2.783,4.72),
       (STOP,4.20),(STOP,1.006),(2.781,.491),(2.866,.193))
    L=[]
    for a in np.linspace(.061,math.pi-.061,101):
        x=math.cos(a);y=sgn*math.sin(a)
        L.append(np.asarray([[rx*x,rx*y,z+dz] for rx,dz in X]))
    return uv(loft(L))

def ring(xy0,z0,z1,R,r):
    z0=float(z0);z1=float(z1);step=min(.224,(z1-z0)*.18)
    Q=((z0,R-.15),(z0+step,R-.005),(z1-step,R),(z1,R-.16),(z1,r+.137),
       (z1-step,r),(z0+step,r),(z0,r+.137))
    return uv(loft([polar(k,z,AB)+np.r_[xy0,0.] for z,k in Q],True))

def axle(xy0,Q):
    return uv(loft([polar(r,z,AB)+np.r_[xy0,0.] for z,r in Q]))

def knob_boring_piece(a,b,c,d,x,y):
    RR=[]
    # Slight front camber within the thumb surface, not a separate functional clasp.
    for z,k in ((c,.883),(c+.204,.968),(c+.68,1.),(d-.677,1.),(d-.288,.956),(d,.871)):
        t=np.linspace(0.,math.tau,96,endpoint=False)
        z1=z+.072*k*np.sin(2.*t)
        A=np.c_[x+a*k*np.cos(t),y+b*k*np.sin(t),z1]
        RR.append(A)
    return uv(loft(RR))

HOOK=np.asarray(((6.799,2.21),(7.603,1.989),(8.343,1.204),(8.746,.217),
 (8.968,-.862),(8.987,-2.139),(8.757,-3.113),(8.155,-3.892),(7.347,-4.289),
 (6.554,-4.261),(6.043,-3.944),(5.993,-3.572),(6.064,-3.316),(6.258,-3.172),
 (6.59,-3.198),(6.906,-3.295),(7.309,-3.118),(7.710,-2.742),(7.896,-2.31),
 (7.829,-1.729),(7.386,-1.136),(7.039,-.428),(6.791,.305),(6.660,.896),
 (6.603,1.484)))

def chaikin(Q,n=2):
    for _ in range(n):
        N=np.roll(Q,-1,axis=0);Q=np.stack((.816*Q+.184*N,.184*Q+.816*N),axis=1).reshape(-1,2)
    return Q

def ears(P):
    Q=P[:,:2];tri=[];k=list(range(len(Q)));R=np.roll(Q,-1,axis=0)
    if np.sum(Q[:,0]*R[:,1]-Q[:,1]*R[:,0])<0.:k=k[::-1]
    def cr(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    while len(k)>3:
        js=np.asarray(k);good=False
        for i,v in enumerate(k):
            j=k[i-1];l=k[(i+1)%len(k)];a,b,c=Q[[j,v,l]]
            if cr(b-a,c-a)<1.e-10:continue
            rest=Q[js[(js!=j)&(js!=v)&(js!=l)]]
            if np.any((cr(b-a,rest-a)>-1.e-9)&(cr(c-b,rest-b)>-1.e-9)&(cr(a-c,rest-c)>-1.e-9)):
                continue
            tri.append((j,v,l));del k[i];good=True;break
        if not good:raise ValueError("The clip hook could not be stitched into a closed section")
    tri.append(tuple(k));return tri

def hook_poly():
    return chaikin(HOOK)

def hook_art():
    Q=hook_poly();c=Q.mean(axis=0)
    A=[xy(c+(Q-c)*k,z) for z,k in ((8.22,.977),(8.39,1.),(9.881,1.),(10.019,.974))]
    D=Stitch()
    for p,q in zip(A[:-1],A[1:]):D.join(p,q)
    for p in (A[0],A[-1]):
        for f in ears(p):D.face(*p[np.asarray(f)])
    return uv(D.data())

def parts():
    return {FIX:shell(1),MOV:shell(-1),LIN[0][0]:lining(1.269,1),LIN[0][1]:lining(10.45,1),
       LIN[1][0]:lining(1.269,-1),LIN[1][1]:lining(10.45,-1),
       HING[0]:ring(HINGEC,.875,4.843,1.635,HBOR),HING[1]:ring(HINGEC,11.882,15.857,1.635,HBOR),
       HING[2]:ring(HINGEC,5.146,11.585,1.633,HBOR),
       PIN:axle(HINGEC,((.244,1.207),(.352,1.376),(.558,1.421),(.801,1.374),(.829,.829),
              (1.104,HPIN),(15.638,HPIN),(15.906,.829),(15.927,1.374),(16.164,1.421),
              (16.292,1.364),(16.372,1.207))),
       GRIP[0]:knob_boring_piece(3.46,1.07,1.79,5.09,-8.12,2.754),
       GRIP[1]:knob_boring_piece(3.46,1.07,10.42,14.482,-8.12,-2.754),
       SADD[0]:ring(GATEC,6.914,7.819,1.355,.644),SADD[1]:ring(GATEC,10.425,11.426,1.355,.644),
       GP:axle(GATEC,((6.633,.713),(6.722,.832),(6.868,.842),(6.888,.555),(7.089,.542),
          (11.231,.542),(11.455,.555),(11.478,.864),(11.686,.833),(11.734,.651))),
       GC:ring(GATEC,8.127,10.131,1.424,.644),
       GATE:hook_art(),
       CATCH:axle(STR,((7.28,.734),(7.421,.806),(7.619,.774),(8.103,.744),(9.909,.744),
          (10.267,.780),(10.391,.772),(10.52,.665))),
       CH:knob_boring_piece(1.72,.91,6.981,8.096,5.884,-1.780)}

def material_set(out):
    rng=np.random.default_rng(474520);f=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(f,f);a=lattice(rng,19);b=lattice(rng,131);c=lattice(rng,397);d=lattice(rng,683)
    F={}
    for n,col,rr,x,h in (
       (SAGE,(.197,.282,.154),.620,.060*a+.073*b+.061*c,.0077*b+.0119*d),
       (CLAY,(.449,.204,.112),.587,.068*a+.071*b+.051*c,.0071*b+.0104*d),
       (GRAPH,(.124,.176,.104),.624,.063*a+.069*b+.057*c,.0087*b+.0119*d)):
        base=np.array(col,np.float32)[None,None,:]*(1.+x)[...,None]
        F[n]=material(out,n,base,rr+.034*a+.021*c,h,15.2)
    F[METAL]=solid(METAL,(.515,.384,.226),.459,.680)
    F[FLEX]=solid(FLEX,(.873,.730,.514),.286)
    p=F[FLEX].node_tree.nodes["Principled BSDF"].inputs
    p["Transmission Weight"].default_value=.594;p["IOR"].default_value=1.415
    return F
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Clover Joint local millimetric UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Hinged clamp for inert stem alignment geometry. No pressure or horticultural procedure demonstrated."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (SAGE,CLAY,GRAPH):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==FLEX:
        p=next((n for n in mats[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if p is None:raise ValueError("The soft collar lost its translucent shader")
        t=p.inputs["Transmission Weight"];ix=p.inputs["IOR"].default_value
        if not (t.is_linked or t.default_value>.53) or not 1.38<ix<1.453:
            raise ValueError(f"Translucent collar response was lost: {t.default_value}, {ix}")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in (FIX,MOV,GC,*HING,*SADD) else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("True inspection port or closed tooling solid was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def edge_distance(p,A):
    B=np.roll(A,-1,axis=0);V=B-A
    tv=np.clip(((p-A)*V).sum(axis=1)/(V*V).sum(axis=1),0.,1.)
    g=np.linalg.norm(A+tv[:,None]*V-p,axis=1)
    dy=B[:,1]-A[:,1]
    with np.errstate(divide="ignore",invalid="ignore"):
        xx=A[:,0]+(p[1]-A[:,1])*(B[:,0]-A[:,0])/dy
    inside=np.count_nonzero(((A[:,1]<=p[1])&(B[:,1]>p[1])|(B[:,1]<=p[1])&(A[:,1]>p[1]))&(xx>p[0]))%2==1
    return float(g.min())*(-1. if inside else 1.)

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    Z=np.asarray([0.,0.,1.]);U=np.asarray([0.,1.,0.])
    holes=[];liners=[];sleeve=[];ledges=[];clear=[]
    for n,(c,z,pr,pin) in zip((*HING,*SADD,GC),(
        (HINGEC,2.71,.872,PIN),(HINGEC,13.52,.872,PIN),(HINGEC,8.19,.872,PIN),
        (GATEC,7.35,.542,GP),(GATEC,10.89,.542,GP),(GATEC,9.17,.542,GP))):
        h=np.r_[c,z]
        for v in (Z,-Z):
            if ray(n,h-4.39*v,v,8.78) is not None:raise ValueError("A true vertical hinge bearing was sealed")
            holes.append(n)
        for j in range(22):
            a=(j+.262)*math.tau/22.;d=np.asarray([math.cos(a),math.sin(a),0.])
            p=ray(n,h,d,1.75);q=ray(pin,h+1.55*d,-d,1.3)
            if p is None or q is None:raise ValueError("Actual axle or bore face missing")
            sleeve.append(float((p-q)@d))
    if not .098<min(sleeve)<max(sleeve)<.111:raise ValueError(f"Real hinge radial clearance broken: {min(sleeve),max(sleeve)}")
    for i,ns in enumerate(LIN):
        s=1. if i==0 else -1.;n=(FIX if i==0 else MOV)
        for x in np.linspace(-1.89,1.89,17):
            for z in (7.472,8.571,9.631):
                if ray(n,(x,6.3*s,z),-s*U,7.09) is not None:
                    raise ValueError("The central inspection opening became a blind visual cue")
                clear.append(x)
        for z,w in ((4.38,ns[0]),(13.61,ns[1])):
            for j in range(32):
                a=(.083+(j+.5)*(math.pi-.166)/32.)
                d=np.asarray([math.cos(a),s*math.sin(a),0.])
                p=ray(w,(0.,0.,z),d,3.5);q=ray(n,(0.,0.,z),d,4.36)
                r=ray(w,(0.,0.,z)+4.7*d,-d,1.6)
                if p is None or q is None or r is None:raise ValueError("Real soft channel contact or shell back wall missing")
                liners.append(float(p@d)-ROD);ledges.append(float((q-r)@d))
                i0=ray(n,(0.,0.,z)+6.3*d,-d,2.5)
                if i0 is None:raise ValueError("Body wall above or below the viewing slot vanished")
    if not .034<min(liners)<max(liners)<.045 or not .084<min(ledges)<max(ledges)<.103:
        raise ValueError(f"Actual soft sleeve or fitted seat clearance: {min(liners),max(liners)}, {min(ledges),max(ledges)}")
    for x,y in ((0.,0.),(2.45,0.),(-2.45,0.),(0.,2.46),(0.,-2.46),(1.70,1.43)):
       if any(ray(n,(x,y,-1.3),Z,20.) is not None for n in OWN):
           raise ValueError("Closed stem axis has been obstructed")
    V=M[GATE][0];p=np.r_[STR,9.13]
    q=ray(GATE,p,-U,2.81);h=ray(CATCH,p-1.2*U,U,1.)
    if q is None or h is None or not .187<h[1]-q[1]<.426:
        raise ValueError("A real closed retainer no longer embraces the moving striker")
    Q=hook_poly()
    blocked=rot(np.r_[STR,0.],HINGEC,math.radians(-2.50))
    hold= .744-edge_distance(blocked[:2],Q)
    if hold<.28:raise ValueError("The actual latched hook no longer blocks an attempted jaw opening")
    d0=[];d1=[]
    for a in np.linspace(0.,GATE_ANG,81):
        p=rot(np.r_[STR,0.],GATEC,-a)
        d0.append(edge_distance(p[:2],Q)-.744)
    for a in np.linspace(0.,JAW_ANG,91):
        p=rot(np.r_[STR,0.],HINGEC,a)
        r=rot(p,GATEC,-GATE_ANG)
        d1.append(edge_distance(r[:2],Q)-.744)
    if min(d0)<.061 or min(d1)<1.08:
        raise ValueError(f"The releasing hook or mobile striker is bound: {min(d0),min(d1)}")
    vv=rot(M[MOV][0],HINGEC,JAW_ANG)
    if min(vv[:,1])>-10.40:raise ValueError("Active jaw did not expose the real stem slot")
    A=np.asarray([0.,-1.,0.]);S=np.asarray([1.,0.,0.])
    insert=[]
    for z in (3.43,5.507,8.56,12.22,14.748):
      for d in (-2.667,-2.57,-1.22,0.,1.24,2.57,2.667):
        p=d*S+z*Z
        for n in OWN:
            if n in FRONT:r=ray(n,rot(p,HINGEC,-JAW_ANG),rot(A,HINGEC,-JAW_ANG,True),13.)
            elif n in SWING:r=ray(n,rot(p,GATEC,-GATE_ANG),rot(A,GATEC,-GATE_ANG,True),13.)
            else:r=ray(n,p,A,13.)
            if r is not None:raise ValueError("Real open access obstructed by "+n)
        insert.append(d)
    return dict(axle_true_passes=len(holes),axle_clearance_mm=[min(sleeve),max(sleeve)],
      both_real_inspection_windows=len(clear),soft_axis_contact_witnesses=len(liners),
      closed_rod_geom_clearance_mm=[min(liners),max(liners)],shell_to_liner_fit_mm=[min(ledges),max(ledges)],
      closed_underhook_catch_gap_mm=float(h[1]-q[1]),latched_stop_overlap_witness_mm=hold,gate_swing_fit_mm=[min(d0),min(d1)],
      two_sweep_sample_counts=[len(d0),len(d1)],open_side_entry_clearance_witnesses=len(insert))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable plant clip inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not (20.<E[0]<22. and 10.77<E[1]<11.04 and 15.9<E[2]<16.3):
        raise ValueError(f"The closed clip envelope is wrong: {E}")
    print("H474 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def stalks():
    return {
       "Photo only lower synthetic gauge stalk":axle((0.,0.),((-17.63,2.362),(-17.16,2.481),(-12.75,2.667),
              (-9.29,2.710),(-2.0,2.688),(2.13,ROD),(8.405,ROD),(8.451,2.660))),
       "Photo only upper synthetic gauge stalk":axle((0.,0.),((8.529,2.660),(8.558,ROD),(14.35,ROD),(18.67,2.678),
              (24.19,2.551),(29.18,2.310),(32.671,2.190),(33.112,2.154)))}

VIEWS={
 "hero":((.0401816,-.0645561,.0429652),(-.0018184,-.0005561,.0080652),.0310,4,5),
 "open":((.0477079,-.0732399,.0540548),(-.0022921,-.0022399,.0089548),.0361,4,5),
 "use":((.0350067,-.0691461,.0491751),(-.0019933,-.0001461,.0264751),.0669,5,4),
 "window":((.015,-.068,.038),(0.,-.002,.0256),.0270,3,4),
 "latch":((.031,-.044,.031),(.0054,-.0005,.0091),.0221,3,4)
}

def stage(s,v):
    if v=="open":
        P=parts()
        for n in FRONT+SWING:
            o=s.objects[n];m=o.data.materials[0];o.hide_render=True
            d=posed(P[n],HINGEC,JAW_ANG) if n in FRONT else posed(P[n],GATEC,GATE_ANG)
            mesh("Photo only open "+n,d,m)
    if v in ("use","window"):
        for i,(n,d) in enumerate(stalks().items()):
            pp=solid(f"Photo only inert grass tone {i+1}",((.115,.205,.071),(.251,.352,.099))[i],.666)
            mesh(n,d,pp)
        for o in s.objects:
            if o.type=="MESH":o.location=(0.,0.,.019)

def lights(s,v):
    dz=.019 if v in ("use","window") else 0.
    L=(
      ((-.030,-.039,.054),.370,.030,.042,(1.,.877,.740),(.0,.0,.007)),
      ((.041,-.014,.023),.152,.019,.025,(.884,.943,1.),(.001,-.001,.007)),
      ((.030,.031,.046),.249,.024,.033,(1.,.900,.785),(.0,.0,.010)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=(p[0],p[1],p[2]+dz);o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,(q[0],q[1],q[2]+dz))
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.139,.149,.129,1.);B["Strength"].default_value=.399
    s.view_settings.exposure=-.195
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.195,.213,.186,1.)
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
