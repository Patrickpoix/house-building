"""H472 / Bracken Gauge, original five-position hand tassel winding frame.
Two keyed telescoping slides, true indexed locks and real rounded crossbars with a central leader relief.
Category reference: https://clover-mfg.com/en/topics/tassel-makers/
The open frame supports wraps at a selected length and gives access to the tie. No knife, cutting implement, fiber-strength or manufacturing claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|wound|short|latch|finished [width] [samples]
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

ASSET="H472"
MAPLE="Toasted pale maple winding frame"
CLAY="Burnt cinnamon smooth powder coat"
METAL="Champagne brushed steel adjustable rails"
BOLT="Satin honey bronze indexed lock pin"
SAGE="Low-gloss walnut-green polymer guide collar"
LOW="01 Fixed lower rounded winding bridge"
UP="02 Moving upper rounded winding bridge"
SIDE=("Left","Right")
NAM=tuple(tuple(f"{s} {j}" for j in ("hollow keyed maple cheek guide","five-bore calibrated metal slider",
  "upper bored saddle plate","inboard saddle cheek","outboard saddle cheek","lower saddle tongue",
  "fluted removable index pin")) for s in SIDE)
OWN={LOW:MAPLE,UP:CLAY,**{k:m for s in NAM for k,m in zip(s,(MAPLE,METAL,CLAY,SAGE,SAGE,SAGE,BOLT))}}
BORES={n for s in NAM for n in s[:3]}
PRE=np.asarray([25.74,41.12,56.50,71.88,87.26])
Y=56.50
SHORT=25.74
YL=8.512
LO=-59.31
ZH=8.89
XS=(-34.87,34.87)
HL=95.42
RT=.662
GR=np.asarray([-18.15+i*1.88 for i in range(20)])
AR=np.linspace(0.,math.tau,72,endpoint=False)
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

def zipper(D,A,B,x):
    # The exterior cell edge samples must match its neighboring tile; the
    # independent circular bore keeps truly uniform diameter around its full lap.
    # Merge angular events without inserting extras onto those shared outer edges.
    def sequence(P):
        a=np.arctan2(P[:,1],P[:,0]-x)
        j=np.argsort(a)
        return P[j],a[j]
    A,a=sequence(A);B,b=sequence(B)
    i=j=0;na=len(A);nb=len(B)
    while i<na or j<nb:
        u=a[i] if i<na else math.inf;v=b[j] if j<nb else math.inf
        if u<=v:
            D.face(A[(i-1)%na],A[i],B[(j-1)%nb]);i+=1
        else:
            D.face(A[(i-1)%na],B[j],B[(j-1)%nb]);j+=1

def strip(hh,xlo,xhi,radii,thick,half):
    """Tiled analytic plate with closed edge, eased faces and genuine axial holes.
    Local coordinates are X along the shank, Y across the profile, Z through thickness.
    """
    H=np.asarray(hh,float);D=Stitch()
    partition=np.r_[xlo,.5*(H[1:]+H[:-1]),xhi]
    nA,nB=15,9;beta=.53 if thick>8. else .38
    def width(x):
        elo=np.clip((x-xlo)/8.8,0.,1.);ehi=np.clip((xhi-x)/8.8,0.,1.)
        bulge=np.sqrt(max(0.,1.-(1.-min(elo,ehi))**2))
        return half*(.64+.36*bulge)
    for k,(x,rad) in enumerate(zip(H,radii)):
        l,h=partition[k:k+2]
        u=np.linspace(l,h,nA,endpoint=False);v=np.linspace(h,l,nA,endpoint=False)
        P=np.asarray([(p,-width(p)) for p in u]+[(h,width(h)*p) for p in np.linspace(-1.,1.,nB,endpoint=False)]
          +[(p,width(p)) for p in v]+[(l,width(l)*p) for p in np.linspace(1.,-1.,nB,endpoint=False)])
        scale_x=np.maximum(0.,1.-abs(P[:,0]-xlo)/5.)-np.maximum(0.,1.-abs(P[:,0]-xhi)/5.)
        Q=P+np.c_[scale_x*beta*.84,-beta*P[:,1]/np.vectorize(width)(P[:,0])]
        D0=np.c_[np.cos(AR),np.sin(AR)]
        C0=[x,0.]+D0*(rad+.40);C1=[x,0.]+D0*rad
        zz=thick*.5
        c=np.c_[C1,np.full(len(AR),-zz+.42)]
        d=np.c_[C1,np.full(len(AR),zz-.42)]
        a=np.c_[C0,np.full(len(AR),-zz)]
        b=np.c_[C0,np.full(len(AR),zz)]
        G0=np.c_[P,np.full(len(P),-zz+beta)]
        G1=np.c_[P,np.full(len(P),zz-beta)]
        J0=np.c_[Q,np.full(len(P),-zz)]
        J1=np.c_[Q,np.full(len(P),zz)]
        D.join(a,c);D.join(c,d);D.join(d,b);zipper(D,a,J0,x);zipper(D,b,J1,x)
        def seg(A,B,i,j):
            D.face(A[i],A[j],B[j]);D.face(A[i],B[j],B[i])
        for i in range(len(P)):
            j=(i+1)%len(P)
            # Shared tile interfaces are omitted completely, not capped intersections.
            if nA<=i<nA+nB and k<len(H)-1 or 2*nA+nB<=i and k>0:continue
            seg(J0,G0,i,j);seg(G0,G1,i,j);seg(G1,J1,i,j)
    P,F,_=D.data();Q=P[np.asarray(F)]
    uv=np.stack(((Q[:,:,0]-xlo+4.)/(xhi-xlo+8.),.5+(Q[:,:,1]+.63*Q[:,:,2])/(2*half+17.)),axis=-1)
    return P,F,uv.reshape(-1,2)

def sideward(d,dx,dy,dz):
    P,F,U=d;return np.c_[-P[:,1]+dx,P[:,0]+dy,P[:,2]+dz],F,U

def loopsection(y,hw,hh,r,x,z):
    p=smooth_rr(hw,hh,r)
    return np.c_[p[:,0]+x,np.full(len(p),y),p[:,1]+z]

def sleeve(x):
    Q=((-69.31,7.885,7.03,3.19),(-68.83,8.43,7.55,3.49),(-67.74,8.67,7.69,3.60),
        (-56.,8.74,7.76,3.67),(-14.31,8.75,7.77,3.66),(4.41,8.64,7.58,3.62),
        (7.13,8.49,7.42,3.49),(7.93,7.93,7.11,3.21),
        (7.93,3.723,2.932,.94),(7.23,3.439,2.714,.73),
        (6.39,3.412,2.676,.71),(-68.08,3.412,2.676,.71),(-68.83,3.467,2.749,.76),
        (-69.31,3.763,2.934,.92))
    P,F,_=loft([loopsection(y,a,b,r,x,ZH) for y,a,b,r in Q],True)
    K=P[np.asarray(F)];A=np.stack((.5+(K[:,:,1]+12.)/93.,.5+(K[:,:,0]-x+.6*(K[:,:,2]-ZH))/33.),axis=-1)
    return P,F,A.reshape(-1,2)

def barrel(y,upper):
    Q=[]
    if upper:xx=(-39.981,-39.78,-39.18,-38.1,-35.1,-28.2,-23.5,-18.2,-9.5,-5.10,-3.47,-2.46,-1.72,-1.04,-.26,0.,.26,1.04,1.72,2.46,3.47,5.10,9.5,18.2,23.5,28.2,35.1,38.1,39.18,39.78,39.981)
    else:xx=(-30.78,-30.53,-29.86,-29.15,-26.86,-23.5,-18.2,-9.5,-5.1,-3.47,-2.46,-1.72,-1.04,-.26,0.,.26,1.04,1.72,2.46,3.47,5.1,9.5,18.2,23.5,26.86,29.15,29.86,30.53,30.78)
    cap=abs(xx[0]);a=8.49 if upper else 8.77;b=7.42 if upper else 7.61
    c=np.cos(AR);k=1. if upper else -1.
    for x in xx:
        tip=np.clip((abs(x)-(cap-2.61))/2.57,0.,1.)
        core=1.-tip*tip*.296
        wing=.095*math.exp(-((abs(x)-20.8)/3.67)**2)
        notch=3.48*max(0.,1.-(x/2.57)**2)**1.7
        Q.append(np.c_[np.full(len(AR),x),y+(a*core+wing)*c-k*notch*np.maximum(0.,k*c)**2,
                       ZH+(b*core+.066*wing)*np.sin(AR)])
    P,F,_=loft(Q);A=P[np.asarray(F)]
    U=np.stack((.5+A[:,:,0]/91.,.5+(A[:,:,1]-y+.44*(A[:,:,2]-ZH))/42.),axis=-1)
    return P,F,U.reshape(-1,2)

def fastener(x):
    p=[]
    for z,r in ((6.29,1.28),(6.61,1.416),(7.59,1.417),(15.302,1.417),(15.587,1.37),
        (15.65,3.71),(15.88,4.77),(16.42,5.52),(17.29,5.69),(20.01,5.69),
        (20.61,5.42),(21.14,4.71),(21.33,4.49)):
        RR=r*(1.+.033*np.cos(12.*AR)) if r>4.7 else r
        p.append(np.c_[x+RR*np.cos(AR),YL+RR*np.sin(AR),np.full(len(AR),z)])
    return uvmesh(loft(p))

def parts(y=Y):
    D={LOW:barrel(LO,False),UP:barrel(y,True)}
    D0=strip(YL-PRE[::-1],-HL,-1.38,(1.577,)*len(PRE),4.49,3.11)
    plate=strip((0.,),-5.89,6.741,(1.593,),2.79,5.02)
    for x,n in zip(XS,NAM):
        D[n[0]]=sleeve(x)
        D[n[1]]=sideward(D0,x,y,ZH)
        D[n[2]]=sideward(plate,x,YL,13.955)
        D[n[3]]=box(5.402,12.527,x-4.606,6.068,2.71,20.73,1.13,.41)
        D[n[4]]=box(5.402,12.527,x+4.606,6.068,2.71,20.73,1.13,.41)
        D[n[5]]=box(3.538,5.597,x,4.91,10.523,18.82,1.93,.44)
        D[n[6]]=fastener(x)
    return D

def shift(d,y):
    p,f,u=d
    return p+[0.,y-Y,0.],f,u

TEXTBASE=(.613,.510,.351)

def markings(U,V):
    # strip() puts the five true hole centers and physical pitch in the UV long axis.
    lo=-HL;hi=-1.38;x=U*(hi-lo+8.)+lo-4.
    v=(V-.5)*23.22
    E=np.zeros_like(U)
    for k,t in enumerate(YL-PRE[::-1]):
       # Five adjacent cream dot counts mark the different indexed settings.
       for i in range(k+1):
          a=t+(.92*(i-.5*k))
          q=np.hypot(x-a,(v-2.91)*1.32)
          E=np.maximum(E,np.clip((.300-q)/.11,0.,1.))
    return E

def material_set(out):
    rng=np.random.default_rng(472258);f=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(f,f);a=lattice(rng,19);b=lattice(rng,137);c=lattice(rng,409);d=lattice(rng,681)
    p=.67*np.sin(math.tau*(209.*V+.52*a+.39*b))+.29*np.sin(math.tau*(69.*V+.55*a+.87*d))
    pore=np.maximum(0.,-np.sin(math.tau*(152.*V+.65*a+.67*b)))**12
    brush=.042*np.sin(math.tau*(412.*V+.12*a))
    M={}
    for n,col,rr,bias,h in (
       (MAPLE,(.440,.250,.111),.568,.143*p+.052*a+.041*b-.115*pore,.0087*p+.0054*d-.012*pore),
       (CLAY,(.388,.140,.065),.611,.066*a+.051*b+.073*c,.0062*b+.0084*c),
       (METAL,(.367,.285,.176),.418,.078*a+.043*b+brush,.0019*b+.0025*d)):
        C=np.array(col,np.float32)[None,None,:]*(1.+bias)[...,None]
        if n==METAL:
            k=markings(U,V)[...,None]
            C=C*(1.-k)+k*np.asarray(TEXTBASE,np.float32)
        M[n]=material(out,n,C,rr+.027*a+.023*b,h,99.)
        if n==METAL:M[n].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.729
    M[SAGE]=solid(SAGE,(.153,.201,.118),.619)
    M[BOLT]=solid(BOLT,(.489,.309,.126),.442,.673)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Bracken Gauge local physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n not in BORES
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
       o["design intent"]="Repeat-length textile wrap and tie frame; wool wraps and finished tassel are photos only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (MAPLE,CLAY,METAL):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=5 if o.name in {p[1] for p in NAM} else (1 if o.name in BORES else 0)
    if len(b.verts)-len(b.edges)+len(b.faces)!=2-2*g:raise ValueError("A through-sleeve or indexed bore was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    X=np.asarray([1.,0.,0.]);Q=np.asarray([0.,1.,0.]);Z=np.asarray([0.,0.,1.])
    bore=[];lock=[];seat=[];guide=[];preset=[]
    for x,ns in zip(XS,NAM):
        g,rail,cap=ns[:3];p=ns[6]
        for k,y in enumerate(YL+Y-PRE):
            v=np.asarray([x,y,ZH])
            for d in (Z,-Z):
               if ray(rail,v-4.*d,d,8.) is not None:raise ValueError("An indexed lock perforation turned blind")
               bore.append(k)
            for j in range(16):
               a=(j+.42)*math.tau/16.;d=X*math.cos(a)+Q*math.sin(a)
               h=ray(rail,v,d,3.4)
               if h is None or not 1.573<np.linalg.norm(h-v)<1.583:raise ValueError("An indexed slide bore lost its true circular clearance")
            preset.append(Y-(y-YL))
        for z,n in ((ZH,rail),(13.955,cap)):
           k=np.asarray([x,YL,z])
           for j in range(22):
              a=(j+.28)*math.tau/22.;d=X*math.cos(a)+Q*math.sin(a)
              v=ray(n,k,d,3.7);h=ray(p,k+d*3.3,-d,3.)
              if v is None or h is None:raise ValueError("True plunger no longer fits its bored saddle")
              lock.append(float((v-h)@d))
        for y in (-12.21,-.31,5.37):
          for d in (X,-X,Z,-Z):
            v=np.asarray([x,y,ZH]);a=ray(g,v,d,4.6);b=ray(rail,v+4.75*d,-d,4.)
            if a is None or b is None:raise ValueError("A keyed metal rail no longer slides inside its real maple tube")
            guide.append(float((a-b)@d))
        for sx in (-2.2,0.,2.2):
            for sz in (-1.44,0.,1.44):
                p0=np.asarray([x+sx,-73.1,ZH+sz])
                if ray(g,p0,Q,84.) is not None:raise ValueError("Long keyed slide was modeled as a blind decorative groove")
                seat.append(x)
    if not .151<min(lock)<max(lock)<.183 or not .296<min(guide)<max(guide)<.456:
        raise ValueError(f"The index hardware or slide fits were lost: {min(lock),max(lock)}, {min(guide),max(guide)}")
    V=M[UP][0]
    t0=ray(UP,(0.,Y+12.8,ZH),-Q,8.9);t1=ray(UP,(5.94,Y+12.8,ZH),-Q,7.6)
    b0=ray(LOW,(0.,LO-13.1,ZH),Q,10.);b1=ray(LOW,(5.94,LO-13.1,ZH),Q,10.)
    if any(x is None for x in (t0,t1,b0,b1)) or not 3.46<t1[1]-t0[1]<3.50 or not 3.46<b0[1]-b1[1]<3.50:
        raise ValueError("The two soft rounded leader reliefs are missing")
    # A removed lock can traverse the full keyed rail travel; the opposite lock
    # is installed in the matching true bore only at the five discrete settings.
    C=[]
    limit=max(float(M[n][0][:,1].max()) for ns in NAM for n in ns[2:])
    for y in np.linspace(PRE[0],PRE[-1],123):
        d=y-Y;v=V[:,1]+d
        R0=y-HL
        if R0>1.78-4.1 or v.min()<limit+.71:raise ValueError("Travel exits the guide or winding bridge collides with its saddle")
        C.append(7.93-max(R0,-69.31))
    if min(C)<16.0 or np.max(abs(np.array(preset[:5])-PRE))>.002:
        raise ValueError("True socket positions lost their repeated span")
    gap=ray(LOW,(0.,0.,ZH),-Q,45.);gap2=ray(UP,(0.,0.,ZH),Q,65.)
    if gap is not None or gap2 is None or gap2[1]<47.7:
        raise ValueError("Open center for head tie has been obstructed")
    return dict(individual_through_pin_holes=len(bore)//2,actual_hole_traversal_rays=len(bore),guide_through_witnesses=len(seat),
       radial_lock_fit_mm=(min(lock),max(lock)),keyed_guide_fit_mm=(min(guide),max(guide)),
       true_top_and_bottom_leader_recess_mm=(float(t1[1]-t0[1]),float(b0[1]-b1[1])),
       wound_span_centers_mm=[round(y-LO,3) for y in PRE],checked_sweep_positions=len(C),min_engagement_mm=min(C))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable tassel gauge inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not (87.17<E[0]<87.33 and 134.1<E[1]<135.0 and 20.07<E[2]<20.38):
        raise ValueError(f"Physical winding frame inventory changed: {E}")
    print("H472 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def yarnpath(x,y):
    r=8.411
    t=np.linspace(0.,math.pi,45,endpoint=False)
    pu=np.c_[y+9.301*np.sin(t),ZH+r*np.cos(t)]
    pb=np.c_[LO-9.582*np.sin(t),ZH-r*np.cos(t)]
    hi=np.c_[np.linspace(LO,y,108,endpoint=False),np.full(108,ZH+r)]
    low=np.c_[np.linspace(y,LO,108,endpoint=False),np.full(108,ZH-r)]
    B=np.r_[hi,pu,low,pb]
    return np.c_[np.full(len(B),x),B]

def tube(P,rr,j=0,cyclic=False):
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0)
    if not cyclic:T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1)[:,None]
    # Cycle a stable basis to avoid degeneracy at axial turns.
    L=np.zeros_like(T);L[:,np.argmin(np.max(abs(T),axis=0))]=1.
    L-=(L*T).sum(axis=1)[:,None]*T
    L/=np.linalg.norm(L,axis=1)[:,None]
    N=np.cross(T,L)
    a=np.arange(11)*math.tau/11.;q=np.arange(len(P))*math.tau/len(P)
    R=rr*(1.+.042*np.cos(3.*a[None,:]+37.*q[:,None]+.25*j)+.013*np.sin(7.*a[None,:]+17.*q[:,None]))
    A=P[:,None,:]+R[:,:,None]*(L[:,None,:]*np.cos(a)[None,:,None]+N[:,None,:]*np.sin(a)[None,:,None])
    return loft(A,cyclic)

def woolmat():
    C=[solid("Photo only "+n,col,.833) for n,col in (("straw wool",(.591,.440,.225)),
       ("toast wool",(.427,.270,.127)),("muted rose wool",(.373,.140,.116)),
       ("light flax wool",(.662,.582,.393)),("warm graphite tie",(.145,.110,.080)))]
    for m in C:m.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.363
    return C

def wound():
    C=woolmat()
    for j,x in enumerate(GR):
        mesh(f"Photo only rounded wool turn {j+1:02}",tube(yarnpath(x,Y),RT,j,True),C[(j*3+j//4)%4])
    # This unknotted soft loop illustrates actual access from the open window without covering the height-setting screws.
    C0=smooth_rr(21.85,9.87,1.91)
    P=np.c_[C0[:,0]-.26,np.full(len(C0),40.9),C0[:,1]+ZH]
    mesh("Photo only separate tie through open center frame",tube(P,.43,3,True),C[4])

def finished():
    C=woolmat();cx=68.48;cy=21.72
    col=np.asarray([-.5,-.8,-.22,0.,.78,.78,.9,.15]);fz=np.asarray([0.,.96,.68,.11,-.131,-.59,-.77,-.89])
    for i in range(28):
        # Four layers of wavy, independently closed fibers are held at a narrow neck and fan into the skirt.
        a=i%7;j=i//7;p=np.linspace(0.,1.,108)
        dx=(a-3)*1.51;dz=(j-1.5)*1.27
        fan=.466+.616*(.5-.5*np.cos(math.pi*np.clip((p-.17)/.76,0.,1.)))
        x=cx+dx*fan+.45*np.sin(2.7*p+.17*i)*np.sin(math.pi*p)
        y=cy-(76.1+.98*col[a]+2.11*math.sin(i*.35))*p
        z=3.92+dz*fan+.54*np.cos(4.31*p+.37*i)*np.sin(math.pi*p)+.15*fz[a]
        mesh(f"Photo only finished spaced tassel fiber {i+1:02}",tube(np.c_[x,y,z],.50,i),C[(a*3+j)%4])
    a=np.linspace(0.,math.tau,105,endpoint=False)
    for i in range(5):
        S=np.c_[cx+2.91*np.cos(a),np.full(len(a),cy-12.9+.99*i),3.92+1.68*np.sin(a)]
        mesh(f"Photo only bound tassel neck round {i+1}",tube(S,.361,i,True),C[4])
    A=np.c_[cx+5.86*np.sin(a),cy+11.31+11.8*np.cos(a),np.full(len(a),3.13)]
    mesh("Photo only finished decorative soft hanging eye",tube(A,.622,3,True),C[1])

VIEWS={
 "hero":((.140828,-.260056,.231393),(-.001172,-.004056,.007393),.179,4,5),
 "wound":((.154759,-.282926,.267750),(-.001241,-.003926,.008750),.180,4,5),
 "short":((.136332,-.227005,.215772),(-.002668,-.017005,.004772),.164,4,5),
 "latch":((.166,-.094,.156),(.031,.016,.011),.117,3,4),
 "finished":((.153314,-.284509,.256031),(.010314,-.004509,.010031),.202,4,5)
}

def stage(s,v):
    if v=="short":
       for n in (UP,*(a[1] for a in NAM)):s.objects[n].location=(0.,(SHORT-Y)*.001,0.)
    if v=="wound":
       wound()
       for o in s.objects:
          if o.type=="MESH":o.location=(0.,0.,.00152)
    if v=="finished":finished()

def lights(s,v):
    L=(
      ((-.169,-.216,.233),8.35,.154,.189,(1.,.878,.735),(-.003,-.008,.012)),
      ((.182,-.082,.144),3.66,.102,.123,(.875,.945,1.),(.004,-.001,.009)),
      ((.114,.172,.241),6.06,.116,.162,(1.,.898,.789),(.018,.003,.011)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.146,.143,.124,1.);B["Strength"].default_value=.407
    s.view_settings.exposure=-.214
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.187,.217,.185,1.)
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
