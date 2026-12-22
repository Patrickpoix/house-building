"""H470 / Moss Arc, bead-string layout board with three measured channels and four temporary working pockets.
Three genuine recessed paths with different widths, a metal-free lift-out flocked insert, and a walnut support with blind seating.
Category references only: https://www.beadalon.com/content/faq_archive_4.asp
https://www.beadalon.com/images/Tools%2031%20New.pdf
This is for previewing bead order and length before stringing, not for storing finished jewelry; loose beads are only photo fixtures.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|plan|use|detail|insert [width] [samples]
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

ASSET="H470"
TRAY="01 Eased walnut board cradle with blind liner seat"
LINER="02 Graduated three-path removable flocked work insert"
FEET=tuple(f"03 Cork-rubber quiet foot {i+1}" for i in range(4))
WAL="Warm walnut lightly oiled cradle"
MOSS="Heathered thyme flock with oat graduation"
CORK="Dappled natural cork and rubber"
OWN={TRAY:WAL,LINER:MOSS,**dict.fromkeys(FEET,CORK)}
WH=170.12
DH=133.11
CORNER=21.96
FLOOR=6.314
FBASE=6.367
TOP=18.736
CY=25.68
END=105.33
DIM=(310,244)
PATHS=((133.68,8.18,4.18),(111.17,7.09,3.79),(88.26,6.27,3.39))
DISHES=((-41.12,63.32,53.19,33.72,9.37,6.11),
        (40.94,63.87,53.77,35.13,9.56,6.29),(0.,10.48,109.04,34.52,11.09,5.52),
        (0.,-29.98,66.42,24.46,8.66,4.87))
FS=((-155.5,-118.71),(155.5,-118.71),(155.5,118.71),(-155.5,118.71))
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

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

GLYPHS=(
 ("01110","11011","11011","11011","11011","11011","01110"),
 ("00110","01110","00110","00110","00110","00110","01111"),
 ("01110","11011","00011","00110","01100","11000","11111"),
 ("11110","00011","00011","01110","00011","00011","11110"),
 ("00011","00111","01111","11011","11111","00011","00011"),
 ("11111","11000","11000","11110","00011","11011","01110"),
 ("01110","11000","11000","11110","11011","11011","01110"),
 ("11111","00011","00110","00110","01100","01100","01100"),
 ("01110","11011","11011","01110","11011","11011","01110"),
 ("01110","11011","11011","01111","00011","00011","01110"))
PIX=np.asarray([[[v=="1" for v in row] for row in g] for g in GLYPHS])

def sdf(X,Y,hx,hy,r):
    a=np.abs(X)-hx+r;b=np.abs(Y)-hy+r
    return np.hypot(np.maximum(a,0.),np.maximum(b,0.))+np.minimum(np.maximum(a,b),0.)-r

def curve(s,r):
    ss=np.asarray(s);v=np.abs(ss);m=math.pi*r*.5;a=np.minimum(v,m)/r
    xx=r*np.sin(a)*np.sign(ss);yy=CY-r*np.cos(a)+np.maximum(v-m,0.)
    return np.stack((xx,yy),axis=-1)

def normal(s,r):
    ss=np.asarray(s);a=np.minimum(np.abs(ss)/r,math.pi/2.)
    return np.stack((np.sign(ss)*np.sin(a),-np.cos(a)),axis=-1)

def tangent(s,r):
    ss=np.asarray(s);a=np.minimum(np.abs(ss)/r,math.pi/2.)
    return np.stack((np.cos(a),np.sign(ss)*np.sin(a)),axis=-1)

def coords(X,Y,r):
    d=CY-Y
    mid=math.pi*r*.5
    s=np.where(d>=0.,r*np.arctan2(X,np.maximum(d,0.)),np.where(X>=0.,1.,-1.)*(mid-d))
    D=np.where(d>=0.,np.hypot(X,d)-r,np.abs(X)-r)
    D2=np.where(Y<=END,abs(D),np.hypot(D,Y-END))
    return s,D,D2

def work_z(x,y):
    z=TOP-.61*np.clip(1.+sdf(x,y,WH,DH,CORNER)/1.63,0.,1.)**2
    d=0.
    for r,wh,h in PATHS:
        q=coords(x,y,r)[2]/wh
        p=np.clip(q,0.,1.)
        z0=h*(1.-.315*p*p)*np.clip(1.-(p-.68)/.32,0.,1.)**2
        d=np.maximum(d,z0)
    for X,Y,w,h,r,hole in DISHES:
        q=sdf(x-X,y-Y,w*.5,h*.5,r)
        p=np.clip(-q/6.01,0.,1.)
        d=np.maximum(d,hole*p*p*(3.-2.*p))
    return z-d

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

def cradle():
    P=(
      (3.063,180.31,141.88,27.27,0.),(3.262,181.73,143.04,27.91,0.),
      (3.698,182.89,143.89,28.12,0.),(4.473,183.66,144.69,28.58,0.),
      (6.013,184.36,145.28,28.76,0.),(8.142,184.54,145.61,28.9,0.),
      (15.32,184.49,145.60,28.85,0.),(18.856,184.15,145.23,28.67,0.),
      (20.701,183.27,144.32,28.19,0.),(21.62,182.032,143.13,27.7,0.),
      (21.73,179.46,140.81,26.6,0.),(21.73,172.67,135.67,23.34,4.88),
      (21.52,171.40,134.45,22.82,4.32),(20.81,170.84,133.87,22.47,3.81),
      (19.57,170.68,133.73,22.39,3.19),(17.8,170.65,133.70,22.37,1.62),
      (15.1,170.64,133.70,22.365,.158),(8.13,170.62,133.69,22.361,0.),
      (6.914,170.50,133.57,22.34,0.),(6.55,170.34,133.42,22.27,0.),
      (6.314,169.55,132.82,21.99,0.))
    QQ=[]
    for z,x,y,r,d in P:
        A=smooth_rr(x,y,r)
        A[:,1]+=d*np.maximum(0.,1.-(A[:,0]/32.5)**2)**2*(A[:,1]>0.)
        QQ.append(xy(A,z))
    V,F,_=loft(QQ)
    Q=V[np.asarray(F)]
    uv=np.stack((.5+(Q[:,:,0]+Q[:,:,2]*.361)/381.,.5+(Q[:,:,1]+.271*Q[:,:,2])/310.),axis=-1)
    return V,F,uv.reshape(-1,2)

def mesh_liner():
    w,h=DIM
    xx=np.linspace(-WH,WH,w);yy=np.linspace(-DH,DH,h)
    X,Y=np.meshgrid(xx,yy)
    u=np.clip((np.abs(X)-WH+CORNER)/CORNER,0.,1.);v=np.clip((np.abs(Y)-DH+CORNER)/CORNER,0.,1.)
    X-=np.sign(X)*CORNER*u*(1.-np.sqrt(1.-v*v*.5))
    Y-=np.sign(Y)*CORNER*v*(1.-np.sqrt(1.-u*u*.5))
    Z=work_z(X,Y)
    V=np.c_[X.ravel(),Y.ravel(),Z.ravel()]
    Q=np.arange(w*h).reshape(h,w)
    i=Q[:-1,:-1].ravel();j=i+1;k=i+w+1;l=i+w
    F=np.r_[np.c_[i,j,k],np.c_[i,k,l]]
    O=np.r_[Q[0,:-1],Q[:-1,-1],Q[-1,1:][::-1],Q[1:,0][::-1]]
    N=len(O);k=np.arange(N)
    A=V[O,:2]
    B=np.r_[V,xy(A*[.99882,.99864],FBASE+.43),xy(A*[.99672,.99637],FBASE),
          [[0.,0.,FBASE]]]
    for a,b in ((w*h+k,O),(w*h+k+N,w*h+k)):
        j=np.roll(a,-1);q=np.roll(b,-1)
        F=np.r_[F,np.c_[a,j,q],np.c_[a,q,b]]
    n=w*h+k+N
    F=np.r_[F,np.c_[np.full(N,len(B)-1),np.roll(n,-1),n]]
    U=(.5+B[F,:2]/[381.,310.]).reshape(-1,2)
    return B,F.tolist(),U

def foot(x,y):
    t=np.arange(96)*math.tau/96.
    P,F,_=loft([xy(np.c_[r*np.cos(t)+x,r*np.sin(t)+y],z) for z,r in (
      (.026,8.28),(.154,9.25),(.399,9.86),(.82,10.13),(2.58,10.18),(2.99,9.93),(3.023,9.32))])
    return P,F,(.5+P[np.asarray(F),:2]/[381.,310.]).reshape(-1,2)

def parts():
    return {TRAY:cradle(),LINER:mesh_liner(),**{n:foot(*s) for n,s in zip(FEET,FS)}}

def triangulated_top(X,Y):
    # Exact interpolation within the regular part of the archived contact mesh.
    # All placement samples remain inside the straight (not rounded-corner) grid.
    X=np.asarray(X);Y=np.asarray(Y);w,h=DIM
    if np.any((abs(X)>=WH-CORNER-1.35)&(abs(Y)>=DH-CORNER-1.35)):raise ValueError("Contact fixture left the rectangular top grid")
    dx=2.*WH/(w-1.);dy=2.*DH/(h-1.)
    x=(X+WH)/dx;y=(Y+DH)/dy
    i=np.floor(x);j=np.floor(y);a=x-i;b=y-j
    x0=-WH+i*dx;y0=-DH+j*dy
    A=work_z(x0,y0);B=work_z(x0+dx,y0);D=work_z(x0,y0+dy);C=work_z(x0+dx,y0+dy)
    return np.where(a>=b,(1.-a)*A+(a-b)*B+b*C,(1.-b)*A+(b-a)*D+a*C)

def graphics(U,V):
    X=(U-.5)*381.;Y=(V-.5)*310.;F=np.zeros_like(X)
    def soft(x,w):return np.clip((w-abs(x))/.105,0.,1.)
    for r,wh,g in PATHS:
        ss,d,_=coords(X,Y,r);m=np.rint(ss/10.);t=m*10.
        ln=np.where(m%5==0,2.56,1.00)
        radius=wh+1.55
        tick=soft(ss-t,.247)*np.clip((d-radius)/.22,0.,1.)*np.clip((radius+ln-d)/.24,0.,1.)*(np.abs(t)<=math.pi*r/2.+END-CY-6.)
        F=np.maximum(F,tick)
        q=np.rint(abs(ss)/50.).astype(np.int32)*50
        q=np.clip(q,0,int(math.floor((math.pi*r/2.+END-CY-8.)/50.))*50)
        s0=q*np.where(ss<0,-1.,1.)
        xx=ss-s0;yd=d-radius-1.60
        f=np.zeros_like(F)
        for place,z in enumerate((q//100,(q//10)%10,q%10)):
           width=np.where(q>=100,3,np.where(q>=10,2,1))
           shift=np.where(width==3,0,np.where(width==2,1,2))
           base=(-9.14+1.62*shift)+place*6.4
           a=xx/.448-base;b=(4.03-yd)/.444
           u=np.floor(a).astype(np.int32);v=np.floor(b).astype(np.int32)
           mask=(u>=0)&(u<5)&(v>=0)&(v<7)&(place>=shift)
           value=PIX[z[mask],v[mask],u[mask]]
           f[mask]=np.maximum(f[mask],value)
        F=np.maximum(F,f)
    return F

def material_set(out):
    rng=np.random.default_rng(470042);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t)
    a=lattice(rng,17);b=lattice(rng,124);c=lattice(rng,389);d=lattice(rng,701)
    flow=212.*V+.481*a+.432*np.sin(math.tau*(4.4*U+1.31*V))+.41*b
    grain=.64*np.sin(math.tau*flow)+.37*np.sin(math.tau*(87.*V+.8*a+.75*b))
    pore=np.maximum(0.,-np.sin(math.tau*(179.*V+.52*a+.716*b)))**10
    M={}
    for n,col,r,f,h in (
       (WAL,(.316,.142,.055),.558,.174*grain+.078*a+.04*b-.127*pore,.011*grain+.007*c-.013*pore),
       (MOSS,(.161,.221,.134),.792,.051*a+.081*b+.082*c+.057*d,.022*c+.019*d),
       (CORK,(.203,.120,.062),.790,.081*a+.132*b+.108*c-.18*pore,.020*b+.012*c-.013*pore)):
        base=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==MOSS:
            K=graphics(U,V)[...,None]
            base=base*(1.-K)+K*np.asarray([.556,.504,.339],np.float32)
        M[n]=material(out,n,base,r+.04*a+.027*b,h,270.)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Moss Arc mapped millimetric UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n!=TRAY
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
       o["design intent"]="Graduated bead-order preparation surface; loose beads and lifted insert pose are photo fixtures."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WAL,MOSS,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if len(b.verts)-len(b.edges)+len(b.faces)!=2:raise ValueError("A closed blind-walled solid was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    up=(0.,0.,1.);dn=(0.,0.,-1.)
    def rz(n,xy,z=24.,dd=dn):
        p=ray(n,np.r_[xy,z],dd,25.)
        if p is None:raise ValueError("Missing real contact face "+n)
        return float(p[2])
    witness=[];endcaps=[];length=[];wall=[]
    for r,w,h in PATHS:
        a=(math.pi*r/2.+END-CY)
        ss=np.linspace(-a,a,1501)
        path=curve(ss,r);arc=float(np.sum(np.linalg.norm(np.diff(path,axis=0),axis=1)))
        if not 0.<2.*a-arc<.0012:raise ValueError("Graduation is not arc length measured along the real path")
        length.append(round(2.*a,3))
        for s in np.linspace(-a+.87,a-.87,43):
            C=curve(s,r);N=normal(s,r)
            c=rz(LINER,C)
            if abs((TOP-c)-h)>.066:raise ValueError("Real path did not reach its recessed bead floor")
            for f in (-1.,1.):
                land=rz(LINER,C+f*(w+1.24)*N)
                hip=rz(LINER,C+f*(w*.822)*N)
                if abs(land-TOP)>.032 or not .57<land-hip<2.19:raise ValueError("True rounded path sidewall lost")
                wall.append(land-hip)
            witness.append(TOP-c)
        for j in (-1.,1.):
            c=rz(LINER,(j*r,END-.51));d=rz(LINER,(j*r,END+w+1.48))
            if d-c<h-.052:raise ValueError("Capped necklace channel opened to edge")
            endcaps.append(d-c)
    wells=[]
    for X,Y,w,h,r,depth in DISHES:
        A=np.asarray([(X+dx,Y+dy) for dx in (-2.,0.,2.) for dy in (-2.2,0.,2.2)])
        V=np.asarray([rz(LINER,a) for a in A])
        if np.max(abs(V-(TOP-depth)))>.005:raise ValueError("A sorting dish no longer has a real blind floor")
        if abs(rz(LINER,(X,Y+h/2.+1.44))-TOP)>.038:raise ValueError("A solid lip no longer holds beads in temporary working dish")
        wells.append(TOP-V.min())
    z0=rz(TRAY,(0.,0.));z1=rz(LINER,(0.,0.),4.,up)
    if not .048<z1-z0<.061:raise ValueError("The removable flock insert is not seated close to its actual bottom")
    fit=[]
    for sx,sy in ((1,0),(-1,0),(0,1),(0,-1)):
      q=np.asarray((sx,sy,0.),float)
      for z in (8.27,10.62,13.20,15.51):
         for t in (-41.34,0.,42.55):
           p=np.asarray((-sy*t,sx*t,z));K=ray(TRAY,p,q,188.);L=ray(LINER,p+188.*q,-q,64.)
           if K is None or L is None:raise ValueError("Can't find side cradle or removable flock insert")
           fit.append(float((K-L)@q))
    if not .486<min(fit)<max(fit)<1.186:raise ValueError(f"Cradle side fit {min(fit),max(fit)}")
    a=ray(TRAY,(0.,1.,19.57),(0.,1.,0.),144.);b=ray(TRAY,(39.4,1.,19.57),(0.,1.,0.),144.)
    if a is None or b is None or not 3.17<a[1]-b[1]<3.20:raise ValueError("Lift-out thumb relief no longer exists")
    for n,(x,y) in zip(FEET,FS):
        p=rz(n,(x,y),4.2);q=rz(TRAY,(x,y),1.1,up)
        if not .035<q-p<.049:raise ValueError("Quiet foot is not seated underneath real cradle")
    return dict(three_actual_length_mm=length,centerline_floor_samples=len(witness),rounded_flank_witnesses=len(wall),
       closed_end_rays=len(endcaps),depths_mm=[min(witness),max(witness)],sorting_dishes_depth_mm=wells,
       cradle_bottom_gap_mm=float(z1-z0),side_clearance_mm=[min(fit),max(fit)],thumb_lift_cut_mm=float(a[1]-b[1]))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable jewelry design board inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if max(abs(E-[369.08,291.22,21.704]))>.045:raise ValueError(f"Wrong bead layout board dimensions {E}")
    print("H470 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def bead(r,b):
    rr=min(r*.22,.86)
    a=np.arange(40)*math.tau/40.
    q=((-1.,.49),(-.966,.615),(-.84,.777),(-.63,.902),(-.322,.976),(-.105,.998),
        (.154,1.),(.49,.935),(.724,.841),(.892,.691),(.975,.522),(1.,.402))
    Q=[(p*b,r*z) for p,z in q]+[(b,rr+.352),(b-.249,rr+.113),(b-.518,rr),
       (-b+.46,rr),(-b+.184,rr+.119),(-b,rr+.317)]
    return loft([np.c_[np.full(len(a),x),k*np.cos(a),k*np.sin(a)] for x,k in Q],True)

def place_bead(d,position,angle):
    P,F,UV=d;x,y=math.cos(angle),math.sin(angle)
    P=P@np.asarray([[x,y,0.],[-y,x,0.],[0.,0.,1.]])+np.r_[position,0.]
    # Use exact conforming top triangles from the physical exported grid, not imaginary contact planes.
    F0=np.asarray(F)
    p=np.r_[P,P[F0].mean(axis=1),.5*(P[F0[:,0]]+P[F0[:,1]])]
    z=np.max(triangulated_top(p[:,0],p[:,1])-p[:,2])+.041
    P[:,2]+=z
    return P,F,UV

def staged_beads():
    B={}
    for lane,cb,n,ds in ((0,1,19,8.43),(2,0,19,6.49)):
       R=PATHS[lane][0]
       for j in range(-n,n+1):
          s=j*ds
          q=curve(s,R)
          u=tangent(s,R);phi=math.atan2(u[1],u[0])
          if lane==0:
              r=3.05+.83*(.5+.5*math.cos(.93*j)) if j else 4.29;b=r*(.78 if j%5 else .87)
          else:
              r=2.5+.57*(.5+.5*math.cos(.83*j));b=r*(.84 if j%4 else .94)
          color=(j+2*(j//6)+cb)%5 if j else 4
          B[f"Photo only design lane {lane+1} bead {j:+03d}"]=(place_bead(bead(r,b),q,phi),color)
    for k,(x,y,w,h,e,f) in enumerate(DISHES):
       for j in range(6):
           q=(x+(j%3-1)*8.23+.4*math.sin(8*j),y+(j//3-.55)*7.81+.43*math.cos(j*7.3))
           r=2.21+.76*(.5+.5*math.sin((j+1.3)*(k+2.21)));bw=r*.78
           C=place_bead(bead(r,bw),q,.71*(j+1))
           B[f"Photo only working dish {k+1} sorted bead {j+1}"]=(C,(k+1)%5 if j!=0 else k%5)
    return B

VIEWS={
 "hero":((.272,-.515,.512),(.0,-.004,.010),.574,3,4),
 "plan":((.007,-.027,.591),(0.,0.,.009),.538,4,4),
 "use":((.246,-.450,.647),(.002,-.004,.010),.574,3,4),
 "detail":((.117,-.248,.226),(.005,-.062,.015),.235,3,4),
 "insert":((.2884,-.50465,.397),(.0034,.01835,.026),.595,3,4)
}

def stage(s,v):
    if v=="insert":s.objects[LINER].location=(.023,.041,.036)
    if v in ("use","detail"):
        C=[
        solid("Photo only oxblood satin fired bead",(.392,.105,.085),.452),
        solid("Photo only honey limestone bead",(.592,.371,.190),.518),
        solid("Photo only dark juniper dyed bead",(.055,.126,.099),.421),
        solid("Photo only warm porcelain bead",(.689,.572,.404),.432),
        solid("Photo only champagne focal bead",(.456,.302,.135),.349,.571)]
        for n,(d,c) in staged_beads().items():mesh(n,d,C[c])

def lights(s):
    L=(
      ((-.363,-.454,.565),35.7,.335,.418,(1.,.867,.724),(-.007,-.009,.016)),
      ((.386,-.165,.306),14.3,.176,.258,(.890,.946,1.),(.016,-.025,.013)),
      ((.271,.328,.431),28.2,.242,.321,(1.,.912,.783),(.008,.010,.012)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.129,.131,.106,1.);B["Strength"].default_value=.379
    s.view_settings.exposure=-.211
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.228,.206,.183,1.)
def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s);p,t,z,y,x=VIEWS[view]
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
