"""H499 / Willow Trace, original manual contour comb with real separately moving finger blades.
Woodworking profile registration only; retained bank and an independent end cam. Original shape, not a calibrated measuring device.
Appearance references: https://access.generaltools.com/angle-izer-contour-gauge-with-lock
https://shop.wolfcraft.com/en-fr/products/p_6980_contourgaugepro
Temporary panels and locked-profile poses are staged, only the gauge is archived.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|capture|lock|transfer [width] [samples]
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

ASSET="H499"
COUNT=77
PITCH=127.8/(COUNT-1)
CENTERS=(np.arange(COUNT)-.5*(COUNT-1))*PITCH
THICK=1.36
YC0=9.10
LO=-38.41
HI=38.41
XS=77.0
LOCK=math.radians(78.)
RATIO=math.tau/120.
A=np.arange(120)*RATIO
UP=np.asarray([0.,0.,1.])
DX=np.asarray([1.,0.,0.])
DY=np.asarray([0.,1.,0.])
SAGE="Muted evergreen fine-grain frame"
WOOD="Warm pale ash top rail grain and warm ink"
DARK="Warm pearly charcoal separate sliding pins"
BRONZE="Satin muted brass cam and register"
RUST="Soft chili-terracotta lever end"
TOP="01 Printed curved pale ash real housing rail"
BOTTOM="02 Continuous sage rounded bottom housing rail"
LEFT="03 Left fixed end cheek and crossrail grip"
RIGHT="04 Right true captive cam well lower frame"
RAIL="05 True transverse square-ended polished retaining rail"
SHOE="06 Actual free moving end pressure shoe"
CAM="07 Offset circular brake cam with independent axle hole"
HANDLE="08 Warm ergonomic flip lever"
AXLE="09 True capped cam pin"
RUB="10 Dark compliant end backing"
FINGERS=tuple(f"Finger {i+1:02d} separate longitudinal-slot slider" for i in range(COUNT))
OWN={TOP:WOOD,BOTTOM:SAGE,LEFT:SAGE,RIGHT:SAGE,RAIL:BRONZE,SHOE:BRONZE,
     CAM:BRONZE,HANDLE:RUST,AXLE:BRONZE,RUB:DARK,**dict.fromkeys(FINGERS,DARK)}
RINGS={CAM,*FINGERS}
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


def uv(d,k=0):
    p,f,u=d;C=p[np.asarray(f,int)]
    if k:
        U=.5+C[:,:,0]/219.;V=.5+(C[:,:,1]+.242*(C[:,:,2]-9.))/106.
    else:
        U=.5+C[:,:,0]/165.;V=.5+(C[:,:,1]+.261*(C[:,:,2]-15.7))/42.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def rr(w,h,r,t=24):
    P=[]
    for k,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        q=k*math.pi/2.+np.linspace(0.,math.pi/2.,t)
        P.extend(np.c_[a*(w-r)+r*np.cos(q),b*(h-r)+r*np.sin(q)])
    return np.asarray(P)

def zblock(Q,x=0.,y=0.,mode=0):
    L=[]
    for z,w,h,r in Q:
        U=rr(w,h,r)+[x,y];L.append(np.c_[U,np.full(len(U),z)])
    return uv(loft(L),mode)

def xblock(Q,y=0.,z=YC0,mode=1):
    L=[]
    for x,w,h,r in Q:
        U=rr(w,h,r)+[y,z];L.append(np.c_[np.full(len(U),x),U])
    return uv(loft(L),mode)

def toprail():
    return zblock(((11.976,70.53,10.22,4.23),(12.19,71.22,10.64,4.35),
       (12.76,71.73,11.18,4.71),(13.56,71.99,11.37,4.87),(15.28,71.95,11.27,4.83),
       (16.38,71.47,10.92,4.54),(16.81,70.80,10.48,4.31),(17.04,69.89,10.02,4.12)),
       x=-1.35,y=.075)

def bottomrail():
    return zblock(((2.83,71.26,10.03,4.17),(3.02,71.97,10.44,4.42),(3.59,72.51,10.92,4.66),
       (4.43,72.67,11.23,4.85),(5.37,72.65,11.18,4.8),(6.12,72.16,10.74,4.51),
       (6.35,71.34,10.39,4.34)),x=.24,y=.05,mode=1)

def cheek():
    return zblock(((3.18,4.64,10.21,2.32),(3.43,5.05,10.64,2.57),(4.19,5.28,10.83,2.72),
       (5.42,5.31,10.79,2.70),(12.68,5.29,10.68,2.67),(13.92,5.16,10.54,2.52),
       (15.86,4.88,10.17,2.39),(16.45,4.38,9.82,2.20)),x=-70.32,mode=1)

def rail():
    return xblock(((-74.19,1.36,.89,.35),(-73.88,1.49,1.013,.38),(-71.73,1.51,1.02,.41),
       (-63.33,1.52,1.024,.401),(-9.08,1.52,1.024,.401),(54.66,1.52,1.024,.401),
       (64.62,1.52,1.024,.398),(66.03,1.49,1.011,.391),(66.32,1.36,.91,.38)))

def right_cap():
    return zblock(((2.71,5.83,8.93,2.6),(2.91,6.29,9.49,2.88),(3.37,6.51,9.74,3.11),
       (4.18,6.52,9.71,3.06),(5.45,6.49,9.65,3.03),(6.51,6.06,9.27,2.82),
       (6.94,5.58,8.84,2.61)),x=74.35,mode=1)

def shoe():
    return xblock(((67.31,1.96,1.19,.644),(67.08,2.11,1.366,.72),(65.09,2.11,1.366,.72),
       (64.685,2.39,1.53,.81),(64.685,5.31,1.97,1.05),(64.864,5.62,2.06,1.16),(65.38,5.79,2.19,1.21),
       (67.56,5.79,2.19,1.21),(69.13,5.42,2.08,1.14),(70.21,4.83,1.92,1.03),
       (71.55,3.69,1.78,.98),(71.85,3.36,1.67,.81),(71.91,3.13,1.53,.77)))

def rubber():
    return xblock(((-65.302,5.84,2.37,1.14),(-65.21,5.96,2.55,1.26),(-64.99,6.02,2.61,1.29),
       (-64.687,5.84,2.46,1.21)),mode=1)

def cam():
    W=[]
    for z,x,r in ((7.48,75.74,3.55),(7.71,75.74,3.71),(8.08,75.74,3.78),(11.49,75.74,3.78),
       (11.96,75.74,3.71),(12.23,75.74,3.57),(12.23,XS,1.99),(11.91,XS,1.842),
       (7.79,XS,1.842),(7.48,XS,2.04)):
        W.append(np.c_[x+r*np.cos(A),r*np.sin(A),np.full(len(A),z)])
    return uv(loft(W,True),1)

def cam_pin():
    Q=((4.83,1.39),(5.22,1.67),(7.30,1.67),(11.94,1.67),(12.25,1.68),(12.31,2.37),
       (12.53,2.64),(13.03,2.64),(13.32,2.37),(13.44,1.90))
    return uv(loft([np.c_[XS+r*np.cos(A),r*np.sin(A),np.full(len(A),z)] for z,r in Q]),1)

def handle():
    V=[]
    for x,z,a,b in ((77.86,10.37,3.25,1.45),(78.02,10.44,3.53,1.66),(79.05,10.71,3.84,1.86),
       (81.44,11.08,4.24,1.91),(85.57,11.61,4.81,2.13),(89.71,11.99,5.03,2.29),
       (91.82,12.27,4.81,2.32),(93.09,12.41,4.18,2.10),(93.77,12.53,3.31,1.79),
       (94.12,12.58,2.26,1.23)):
        d=np.sign(np.c_[np.cos(A),np.sin(A)])*np.abs(np.c_[np.cos(A),np.sin(A)])**.78
        V.append(np.c_[np.full(len(d),x),a*d[:,0],z+b*d[:,1]])
    return uv(loft(V),1)

def finger(x,i):
    # Width of actual front contact is well separated from the long true through slot.
    Q=[]
    # Shared circumferential angular directions are chosen at sides, plus gently curved end radii.
    for dx,size in ((-THICK*.5,.982),(-THICK*.5+.128,.999),(-THICK*.5+.29,1.),(THICK*.5-.29,1.),
       (THICK*.5-.126,.999),(THICK*.5,.982)):
        P=rr(38.41*size,2.657*size,1.216*size,t=14)
        Q.append(np.c_[np.full(len(P),x+dx),P+[0.,YC0]])
    for dx,w,h,r in ((THICK*.5,17.59,1.533,1.12),(THICK*.5-.17,17.43,1.366,.99),
       (-THICK*.5+.17,17.43,1.366,.99),(-THICK*.5,17.59,1.533,1.12)):
        P=rr(w,h,r,t=14)
        Q.append(np.c_[np.full(len(P),x+dx),P+[0.,YC0]])
    return uv(loft(Q,True),1)

def parts():
    return {TOP:toprail(),BOTTOM:bottomrail(),LEFT:cheek(),RIGHT:right_cap(),RAIL:rail(),SHOE:shoe(),
       CAM:cam(),HANDLE:handle(),AXLE:cam_pin(),RUB:rubber(),
       **{n:finger(x,i) for i,(x,n) in enumerate(zip(CENTERS,FINGERS))}}

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Willow Trace authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Manual contour duplicator. Only gauge geometry is archived; photographed profiles and blank are stage-only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,SAGE,DARK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in RINGS else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.











FONT={"0":("111","101","101","101","111"),"1":("010","110","010","010","111"),
      "2":("111","001","111","100","111"),"4":("101","101","111","001","001"),
      "6":("111","100","111","101","111"),"8":("111","101","111","101","111")}

def mark_mask(U,V):
    x=(U-.5)*165.
    y=(V-.5)*42.-.261*(17.04-15.7)
    a=np.zeros_like(x)
    for i in range(27):
        k=-64.0+5.0*i
        v=2.51 if i%2==0 else 1.53
        b=np.clip((.116-abs(x-k))*74.,0.,1.)*np.clip((v/2.-abs(y-(-7.87+v/2.)))*76.,0.,1.)
        a=np.maximum(a,b)
    for v in range(0,121,20):
        text=str(v);x0=-64.0+v-.724*len(text)
        for i,n in enumerate(text):
            for j,row in enumerate(FONT[n]):
                for k,d in enumerate(row):
                    if d=="1":
                        f=np.clip((.186-abs(x-(x0+1.43*i+.386*k)))*62.,0.,1.)
                        f*=np.clip((.184-abs(y-(3.12-.376*j)))*63.,0.,1.)
                        a=np.maximum(a,f)
    return a

def material_set(out):
    rng=np.random.default_rng(499921);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,19);b=lattice(rng,87);c=lattice(rng,233);d=lattice(rng,683)
    grain=np.cos(math.tau*(44.*V+.55*a+.26*b+.35*np.cos(math.tau*(.73*U+.27*V))))
    fine=np.cos(math.tau*(173.*V+.29*a+.18*b))
    M={}
    for n,col,r,f,h,metal in (
       (WOOD,(.536,.360,.192),.558,.137*grain+.051*fine+.063*a+.046*d,.0091*grain+.0103*fine+.0083*d,.022),
       (SAGE,(.194,.297,.230),.589,.045*a+.052*b+.073*c+.043*d,.0094*b+.0119*c+.0094*d,.043),
       (DARK,(.213,.187,.153),.531,.051*a+.044*b+.071*fine+.050*d,.0061*fine+.0076*d,.312)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==WOOD:
            t=mark_mask(U,V);K=K*(1.-.912*t[...,None])+np.asarray([.088,.061,.036],np.float32)*.84*t[...,None]
        q=material(out,n,K,r+.032*a+.047*c,h,439.)
        q.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=q
    M[BRONZE]=solid(BRONZE,(.462,.286,.135),.467,.627)
    M[RUST]=solid(RUST,(.452,.210,.128),.635,.020)
    return M

def xyz(x,y,z):return np.asarray([x,y,z])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual ray missed "+n+" "+str(np.round(p,3)))
        return q
    seat=[];pose=[];profile=[];openers=[];parallel=[];outergap=[]
    for n,x in zip(FINGERS,CENTERS):
        p=xyz(x,0.,YC0)
        for k in range(11):
            y=(k-5)*.21;l=p+DY*y
            lower=must(n,l,-UP,3.1);upper=must(n,l,UP,3.1)
            rod1=must(RAIL,l,-UP,3.1);rod2=must(RAIL,l,UP,3.1)
            seat.extend([float(rod1[2]-lower[2]),float(upper[2]-rod2[2])])
            for u in (-.98,-.31,.47,.979):
                L=xyz(x-1.031,y,YC0+u)
                if hit(n,L,DX,2.14) is not None:raise ValueError("A finger lengthwise rail slot became blocked")
                openers.append(1)
        for z in (YC0-.58,YC0+.04,YC0+.57):
            H=must(n,xyz(x,-41.12,z),DY,4.75);T=must(n,xyz(x,41.12,z),-DY,4.75)
            if abs(H[1]-LO)>.004 or abs(T[1]-HI)>.004:
                raise ValueError("At least one independently stored finger tip plane was truncated")
            profile.append(float(T[1]-H[1]))
        for y in (-8.44,-.11,8.51):
            p=xyz(x,y,YC0+1.41)
            q=must(n,p,UP,3.7)
            t=must(TOP,q,UP,5.1)
            outergap.append(float(t[2]-q[2]))
        p=xyz(x,0.,YC0);v=must(n,p,-DY,24.);h=must(n,p,DY,24.)
        pose.append(float((h-v)@DY))
    for k in range(COUNT-1):
        p=xyz(CENTERS[k]+PITCH*.5,29.16,YC0)
        q=must(FINGERS[k],p,-DX,2.1);r=must(FINGERS[k+1],p,DX,2.1)
        parallel.append(float(r[0]-q[0]))
    if not .332<min(seat)<=max(seat)<.35 or not .215<min(outergap)<=max(outergap)<.223:
        raise ValueError(f"Actual separate pin/rail/cover clearance drift {min(seat),max(seat),min(outergap),max(outergap)}")
    if not 34.851<min(pose)<=max(pose)<34.869 or not .316<min(parallel)<=max(parallel)<.326:
        raise ValueError("True shaped rail slots or actual individual separation changed")
    if not 76.811<min(profile)<=max(profile)<76.829:raise ValueError("Actual two opposing tip lengths changed")
    p=xyz(XS,0.,9.21)
    uu=[];P=[]
    for i in range(61):
        a=(i+.271)*math.tau/61.;d=xyz(math.cos(a),math.sin(a),0.)
        u=must(CAM,p,d,7.3);b=must(AXLE,p,d,7.3)
        uu.append(float((u-b)@d))
    for z in (8.41,8.87,9.30,10.01,10.61):
        p=xyz(71.932,0.,z);a=must(CAM,p,DX,8.1);b=must(SHOE,p,-DX,4.5)
        P.append(float((a-b)@DX))
    if not .158<min(uu)<=max(uu)<.184 or not .033<min(P)<=max(P)<.086:
        raise ValueError(f"Real localized end cam drive/axle relief changed: {min(uu),max(uu),min(P),max(P)}")
    ram=[]
    for z in (8.48,8.76,9.01,9.56,9.83):
        for y in (-1.22,-.62,.0,.62,1.22):
            p=xyz(68.23,y,z)
            f=must(SHOE,p,-DX,3.47);r=must(RAIL,p,-DX,4.68)
            ram.append(float((f-r)@DX))
    if not .971<min(ram)<=max(ram)<1.039:
        raise ValueError(f"Actual blind follower notch lost its end clearance {min(ram),max(ram)}")
    bank=[]
    for y in (-4.13,-2.98,2.99,4.12):
        for z in (7.35,7.49,10.72,10.91):
            p=xyz(64.63,y,z)
            a=must(SHOE,p,DX,1.1);b=must(FINGERS[-1],p,-DX,1.1)
            q=xyz(-64.64,y,z)
            c=must(RUB,q,-DX,1.1);v=must(FINGERS[0],q,DX,1.1)
            bank.extend((float((a-b)@DX),float((v-c)@DX)))
    if not .094<min(bank)<=max(bank)<.124:
        raise ValueError(f"Actual ends do not retain the full thin-slider pack: {min(bank),max(bank)}")
    return dict(actual_independent_slotted_fingers=COUNT,actual_slot_through_rays=len(openers),
       actual_bank_end_relief_mm=[min(bank),max(bank)],
       true_end_shoe_to_rail_rays=len(ram),end_shoe_relief_mm=[min(ram),max(ram)],
       measured_rail_support_samples=len(seat),vertical_rail_relief_mm=[min(seat),max(seat)],
       individual_interpin_gap_mm=[min(parallel),max(parallel)],neutral_finger_end_checks=len(profile),
       lengthwise_slot_true_mm=[min(pose),max(pose)],cam_pin_fit_count=len(uu),
       locked_cam_geometric_relief_mm=[min(P),max(P)],force_or_calibration_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Every separately movable contour pin is required")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 169.02<E[0]<170.34 or not 76.811<E[1]<76.829 or not 14.26<E[2]<14.39:
        raise ValueError(f"Original contour gauge geometry changed: {E}")
    print("H499 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def contour(x,mode=0):
    x=np.asarray(x)
    if mode==0:
        a=np.asarray([-69.,-56.,-43.4,-33.7,-26.5,-18.6,-7.3,2.6,13.91,22.5,32.48,43.26,56.8,68.8])
        y=np.asarray([1.80,1.82,3.16,7.76,11.61,12.69,12.44,8.49,3.54,3.21,8.71,9.39,5.41,4.86])
    else:
        a=np.asarray([-69.,-55.2,-44.1,-30.2,-22.4,-11.4,-1.33,11.4,23.50,30.30,42.60,55.41,68.8])
        y=np.asarray([10.44,10.51,9.18,2.5,1.58,1.62,6.49,11.18,12.25,9.90,4.78,2.64,2.70])
    k=np.clip(np.searchsorted(a,x)-1,0,len(y)-2)
    u=np.clip((x-a[k])/(a[k+1]-a[k]),0.,1.)
    s=u*u*(3.-2.*u)
    return LO+y[k]+(y[k+1]-y[k])*s

def shifts(mode):
    return np.asarray([np.max(contour(np.linspace(x-THICK/2.,x+THICK/2.,23),mode))+.134-LO for x in CENTERS])

def tf(d,T,R=None):
    p,f,u=d;return (p if R is None else p@R.T)+np.asarray(T),f,u

def turn(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def pose(P,profile=None,opened=False):
    D=dict(P)
    if profile is not None:
        for n,q in zip(FINGERS,shifts(profile)):D[n]=tf(P[n],(0.,q,0.))
    if opened:
        R=turn(-LOCK);p=xyz(XS,0.,0.)
        for n in (CAM,HANDLE):D[n]=tf(P[n],p-p@R.T,R)
        D[SHOE]=tf(P[SHOE],(.622,0.,0.))
    return D

def coupon(k):
    a=np.linspace(-67.21,67.21,388)
    y=contour(a,k)
    C=Stitch()
    G=[];B=[]
    for z,u in ((.023,.532),(.31,.216),(1.06,0.),(8.97,0.),(9.51,.136),(9.85,.401)):
        G.append(np.c_[a,y-u,np.full(len(a),z)])
        B.append(np.c_[a,np.full(len(a),-59.23+u),np.full(len(a),z)])
    for i in range(len(a)-1):
        for j in (0,len(G)-1):
            A=G[j];D=B[j]
            C.face(A[i],A[i+1],D[i+1]);C.face(A[i],D[i+1],D[i])
    for i in range(len(G)-1):
        for L in (G,B):C.join(L[i],L[i+1],False)
        for j in (0,len(a)-1):
            C.face(G[i][j],B[i][j],B[i+1][j]);C.face(G[i][j],B[i+1][j],G[i+1][j])
    return uv(C.data(),1)

def witness_sheet():
    return zblock(((.023,83.51,32.76,2.47),(.126,83.76,33.02,2.61),
      (.54,83.79,33.07,2.63),(.641,83.64,32.85,2.47)),x=.004,y=-42.39)

def drawn_trace():
    S=shifts(1);u=np.linspace(-64.91,64.91,411)
    v=np.interp(u,CENTERS,S)+LO-1.83
    Q=[];t=np.arange(20)*math.tau/20.
    for x,y in zip(u,v):
        Q.append(np.c_[np.full(len(t),x),y+.479*np.cos(t),.681+.049*np.sin(t)])
    return uv(loft(Q),1)

def stage_data(v,P):
    D=pose(P,0 if v=="capture" else 1 if v in ("lock","transfer") else None,v=="lock")
    z=.029-min(q[0][:,2].min() for q in D.values())
    if v=="transfer":z+=.682
    Q={n:(tf(d,(0.,0.,z)),OWN[n]) for n,d in D.items()}
    if v=="capture":Q["Photo only warm coved wood profile"]=(coupon(0),"PropWood")
    if v=="transfer":
        Q["Photo only cream pre-traced drafting card"]=(witness_sheet(),"PropPaper")
        Q["Photo only oak-profile outline witness"]=(drawn_trace(),"PropInk")
    return Q

VIEWS={
   "hero":((-.125,-.227,.238),(.003,.002,.011),.237,4,5),
   "capture":((-.108,-.219,.269),(-.001,-.014,.010),.263,4,5),
   "lock":((.229,-.111,.179),(.051,-.011,.011),.135,4,5),
   "transfer":((-.075,-.224,.281),(.002,-.013,.011),.263,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="capture":Q["PropWood"]=solid("Photo only warmly cut cherry register sample",(.415,.252,.145),.657)
    if v=="transfer":
        Q["PropPaper"]=solid("Photo only flax cream drawing stock",(.595,.489,.321),.744)
        Q["PropInk"]=solid("Photo only subtle graphite outline",(.109,.083,.056),.693)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.276,-.298,.349),43.7,.270,.323,(1.,.899,.766),(-.021,-.013,.017)),
      ((.308,-.116,.260),24.7,.211,.287,(.874,.936,1.),(.024,-.013,.018)),
      ((.031,.233,.300),43.6,.262,.349,(1.,.923,.771),(-.021,.003,.019)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.128,.151,.148,1.);B["Strength"].default_value=.283
    s.view_settings.exposure=-.298
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.166,.177,.177,1.)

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
