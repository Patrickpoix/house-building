"""H467 / Hearth Weft, original four-sided hand pin loom for small woven yarn squares.
Seven triplet groups per side, 84 individually editable posts in true socketed rails, and a hollow timber frame.
Primary category context: https://schachtspindle.com/products/zoom-loom
https://schachtspindle.com/blogs/archives/upping-your-game-with-twill-coasters-on-the-zoom-loom
Render fixtures demonstrate tensioned swatches and an original open-weave example, not branded directions, load, or manufacture claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|warp|weave|edge [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H467"
FRAME="01 Rounded open-centered maple pin loom frame"
SIDE=("North","West","South","East")
RAILS=tuple(f"0{j+2} {s} sage pin rail with twenty-one pin seats and two fastener openings" for j,s in enumerate(SIDE))
PINS=tuple(tuple(f"{s} rounded weave peg {i+1:02d}" for i in range(21)) for s in SIDE)
SCREWS=tuple(tuple(f"{s} removable rail crown {i+1}" for i in range(2)) for s in SIDE)
FEET=tuple(f"10 Seat cork foot {j+1}" for j in range(4))
WOOD="Soft honey-matte maple"
FERN="Powdered warm sage pin rail"
STEEL="Muted light champagne pin metal"
BOLT="Dark satin bronze rail retainers"
CORK="Low-gloss bark cork supports"
OWN={FRAME:WOOD,**{n:FERN for n in RAILS},**{n:STEEL for q in PINS for n in q},
    **{n:BOLT for q in SCREWS for n in q},**{n:CORK for n in FEET}}
CTR=np.arange(-3.,4.)*14.7
PX=np.ravel(CTR[:,None]+[-4.19,0.,4.19])
SX=(-55.14,55.14)
REACH=62.85
BSTART,BTOP=14.602,19.182
PBASE,PTOP=14.658,29.542
A0=np.arange(64,dtype=np.float64)*math.tau/64.
PINR=.819
CY=24.683
STROKE=1.792
TH=.702
AMP=1.022
WP=PX[np.arange(len(PX))%3!=1].copy()
FP=WP[:10].copy()
XTRACK=np.ravel(WP[:,None]+[-STROKE,STROKE])
YTRACK=np.ravel(FP[:,None]+[-STROKE,STROKE])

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








def rotation(j):
    t=math.pi*.5*j
    return np.asarray([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])

def place(d,j):
    P,F,U=d
    q=P.copy();q[:,:2]=q[:,:2]@rotation(j).T
    # Remap face UVs to a shared physical atlas after moving rails and posts.
    uv=(.5+q[np.asarray(F),:2]/163.).reshape(-1,2)
    return q,F,uv

def timber():
    o=((148.66,148.66,9.31,2.851),(150.38,150.38,10.24,3.18),(151.31,151.31,10.55,3.89),
     (151.83,151.83,10.69,5.473),(151.87,151.87,10.74,11.33),(151.60,151.60,10.58,13.44),
     (150.84,150.84,10.24,14.249),(149.73,149.73,9.78,14.545))
    i=((113.07,113.07,7.41,14.545),(111.54,111.54,6.72,14.18),(110.57,110.57,6.32,13.27),
        (110.39,110.39,6.21,11.12),(110.42,110.42,6.24,5.18),(110.77,110.77,6.57,3.66),(111.94,111.94,6.94,2.851))
    return loft([place_rr(*v) for v in o+i],True)

def rail():
    D=Stitch();sites=np.r_[SX[0],PX,SX[1]]
    cut=np.r_[[-58.25],(sites[1:]+sites[:-1])*.5,[58.25]]
    for i,x in enumerate(sites):
        H=5.578;Y=REACH;l,h=cut[i:i+2]
        u=np.linspace(l,h,13)
        top=np.c_[u,np.full(len(u),Y+H)];bottom=np.c_[u,np.full(len(u),Y-H)]
        right=np.c_[np.full(21,h),np.linspace(Y-H,Y+H,23)[1:-1]]
        left=np.c_[np.full(21,l),np.linspace(Y+H,Y-H,23)[1:-1]]
        P=np.r_[bottom,right,top[::-1],left]
        G=P-[x,Y];G/=np.linalg.norm(G,axis=1)[:,None]
        a=.942 if 0<i<len(sites)-1 else 1.552
        at=((BSTART,a+.072),(14.79,a),(18.85,a),(BTOP,a+.086))
        A=xy(P,BSTART);B=xy(P,BTOP);W=[xy(G*r+[x,Y],z) for z,r in at]
        for j in range(len(W)-1):D.join(W[j],W[j+1])
        D.join(A,W[0]);D.join(B,W[-1])
        for j in range(len(A)):
            k=(j+1)%len(A)
            if (i>0 and P[j,0]==P[k,0]==l) or (i<len(sites)-1 and P[j,0]==P[k,0]==h):continue
            D.face(A[j],A[k],B[k]);D.face(A[j],B[k],B[j])
    return D.data()

def pin(x,z=0.):
    sz=((PBASE,.679),(14.762,.814),(15.061,.840),(17.273,.836),(19.636,.832),
        (23.740,.832),(25.332,.843),(26.769,.871),(27.45,.959),
        (27.95,1.072),(28.41,1.081),(28.86,.972),(29.212,.781),(PTOP,.534))
    return loft([xy(r*np.c_[np.cos(A0),np.sin(A0)]+[x,REACH],zz+z) for zz,r in sz])

def fastener(x):
    Q=((14.61,1.291),(14.89,1.388),(15.49,1.403),(18.83,1.397),(19.174,1.44),
     (19.236,2.06),(19.39,2.174),(19.641,2.063),(19.737,1.708))
    return loft([xy(r*np.c_[np.cos(A0),np.sin(A0)]+[x,REACH],z) for z,r in Q])

def pad(x,y):
    return loft([xy(r*np.c_[np.cos(A0),np.sin(A0)]+[x,y],z) for z,r in (
        (.013,7.48),(.18,7.91),(.613,8.25),(2.15,8.27),(2.90,8.15),(3.041,7.598))])

def parts():
    D={FRAME:timber()};q=rail()
    for j,n in enumerate(RAILS):
        D[n]=place(q,j)
        for m,x in zip(PINS[j],PX):D[m]=place(pin(x),j)
        for m,x in zip(SCREWS[j],SX):D[m]=place(fastener(x),j)
    for n,(x,y) in zip(FEET,((-64.,-63.8),(64.,-63.8),(64.,63.8),(-64.,63.8))):
        D[n]=pad(x,y)
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v







def material_set(out):
    rng=np.random.default_rng(467817);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t)
    a=lattice(rng,19);b=lattice(rng,111);c=lattice(rng,349);d=lattice(rng,25)
    X=(U-.5)*163.;Y=(V-.5)*163.
    g=np.where(abs(X)>abs(Y),U,V)
    grain=np.sin(math.tau*(78.*g+.47*a+.63*d))+.36*np.sin(math.tau*(179.*g+.61*b+1.14*a))
    pore=np.maximum(0.,-np.sin(math.tau*(121.*g+.76*a+.42*d)))**14
    miter=np.exp(-((abs(X)-abs(Y))/.46)**2)
    M={}
    for n,col,r,f,h in (
       (WOOD,(.425,.206,.084),.580,.134*grain+.067*a+.038*b-.108*pore-.145*miter,.0068*grain+.0028*c-.0128*pore),
       (FERN,(.168,.276,.218),.624,.061*a+.047*b+.054*c,.0059*b+.0066*c),
       (CORK,(.189,.114,.064),.796,.086*a+.119*b+.093*c-.245*pore,.0182*b+.0074*c-.018*pore)):
        C=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.047*a+.020*b,h,142.)
    M[STEEL]=solid(STEEL,(.441,.365,.267),.417,.654)
    M[BOLT]=solid(BOLT,(.296,.172,.079),.479,.579)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Hearth Weft physical fabric UV physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n not in RAILS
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
       o["design intent"]="Independent wooden hand pin loom parts. Artwork and weaving samples are photo fixtures only."
       if n in RAILS:o["pin group positions"]="Seven groups of three independently set posts."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,FERN,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if o.name in RAILS and len(b.verts)-len(b.edges)+len(b.faces)!=-44:raise ValueError("One or more actual pin or fastener holes lost during transport")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.



def mechanics(M):
    def q(n,p,u,l):return cast(M[n][1],p,u,l)
    fits=[];top=[];seat=[];anchors=[];holes=[]
    for j,N in enumerate(RAILS):
      T=rotation(j)
      for k,n in enumerate(PINS[j]):
         xy0=T@np.asarray([PX[k],REACH])
         Q=M[n][0];C=Q[np.abs(Q[:,2]-PTOP)<.001,:2].mean(axis=0)
         if np.linalg.norm(C-xy0)>.0016:raise ValueError(f"Triplet pin escaped its precise center: {n}")
         for a in np.linspace(0.,math.tau,12,endpoint=False):
            d=np.array([math.cos(a),math.sin(a),0.]);p=np.r_[xy0,16.83]
            A=q(N,p,d,4.);B=q(n,p+3.5*d,-d,5.)
            if A is None or B is None:raise ValueError("Pin bore or shank missing")
            fits.append(float((A-B)@d))
         for za,dr in ((13.91,(0.,0.,1.)),(20.16,(0.,0.,-1.))):
            if q(N,np.r_[xy0,za],dr,6.) is not None:raise ValueError("Rail pin pocket became blind")
            holes.append(xy0)
         z=q(FRAME,np.r_[xy0,15.0],(0.,0.,-1.),2.5)
         if z is None or abs(z[2]-14.545)>.002:raise ValueError("Pinned rail is not over real frame wood")
         seat.append(Q[:,2].min()-z[2])
         V=q(n,np.r_[xy0,30.16],(0.,0.,-1.),1.7)
         if V is None or abs(V[2]-PTOP)>.001:raise ValueError("Rounded crown has no top")
         top.append(V[2]-BTOP)
      for n,x in zip(SCREWS[j],SX):
         dxy=T@np.asarray([x,REACH]);p=np.r_[dxy,16.83]
         for a in np.linspace(0.,math.tau,12,endpoint=False):
            d=np.array([math.cos(a),math.sin(a),0.])
            A=q(N,p,d,5.);B=q(n,p+3.5*d,-d,5.)
            if A is None or B is None:raise ValueError("Removable rail bolt no longer is in a real hole")
            anchors.append(float((A-B)@d))
    if min(fits)<.089 or max(fits)>.125 or min(anchors)<.139 or max(anchors)>.158:
        raise ValueError(f"Hardware does not seat in true rail bores: pins {min(fits),max(fits)}, screws {min(anchors),max(anchors)}")
    if not .106<min(seat)<.118 or not 10.355<min(top)<10.365:
        raise ValueError("The pin clear riser or support height changed")
    for x,y in ((0.,0.),(34.7,33.8),(-33.7,-33.4),(0.,54.12),(-53.33,0.)):
        if q(FRAME,(x,y,19.3),(0.,0.,-1.),20.) is not None:raise ValueError("Weaving aperture is not physically open")
    return {"individual_pins":sum(len(q) for q in PINS),"group_count":28,"pin_shank_fit_mm":(min(fits),max(fits)),
      "pin_riser_mm":min(top),"fastener_clearance_mm":(min(anchors),max(anchors)),
      "true_seat_opening_rays":len(holes),"frame_carry_plane_mm":14.545,"group_pitch_mm":14.7}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable hand pin loom inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    P=np.concatenate([d[0] for d in M.values()]);E=np.ptp(P,axis=0)
    if np.max(np.abs(E-[151.87,151.87,29.529]))>.018:raise ValueError(f"Wrong full loom dimensions {E}")
    print("H467 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def across(m,warp,full):
    track=XTRACK if warp else YTRACK
    p=float(track[m])
    intervals=YTRACK if warp else XTRACK
    t=np.r_[[-REACH,-REACH+2.11],intervals,[REACH-2.11,REACH]]
    H=np.zeros(len(t))
    if full:
      sign=1. if warp else -1.
      H[2:-2]=sign*AMP*np.where((m+np.arange(len(intervals)))%2==0,1.,-1.)
    x=np.unique(np.r_[np.linspace(-REACH,REACH,187),t])
    ix=np.minimum(np.searchsorted(t,x,side="right")-1,len(t)-2);ix=np.maximum(ix,0)
    cos=np.cos(math.pi*(x-t[ix])/(t[ix+1]-t[ix]))
    z=CY+.5*(1.+cos)*H[ix]+.5*(1.-cos)*H[ix+1]
    return np.c_[np.full(len(x),p),x,z] if warp else np.c_[x,np.full(len(x),p),z]

def curve(j,warp,full):
    c=float((WP if warp else FP)[j])
    P=across(j*2,warp,full);Q=across(j*2+1,warp,full)[::-1]
    a=np.linspace(math.pi,0.,25)[1:-1];b=np.linspace(0.,-math.pi,25)[1:-1]
    top=np.c_[c+STROKE*np.cos(a),REACH+STROKE*np.sin(a),np.full(len(a),CY)]
    low=np.c_[c+STROKE*np.cos(b),-REACH+STROKE*np.sin(b),np.full(len(b),CY)]
    if not warp:top=top[:,[1,0,2]];low=low[:,[1,0,2]]
    return np.r_[P,top,Q,low]

def cord(P):
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]
    L=np.c_[-T[:,1],T[:,0],np.zeros(len(T))];L/=np.linalg.norm(L,axis=1)[:,None]
    N=np.cross(T,L);N/=np.linalg.norm(N,axis=1)[:,None]
    h=np.arange(10,dtype=np.float64)*math.tau/10.
    w=np.arange(len(P),dtype=np.float64)*math.tau/len(P)
    r=TH+.028*np.cos(3.*h[None,:]+42.*w[:,None])+.009*np.sin(7.*h[None,:]+31.*w[:,None])
    A=P[:,None,:]+r[:,:,None]*(L[:,None,:]*np.cos(h)[None,:,None]+N[:,None,:]*np.sin(h)[None,:,None])
    return loft(A,True)

def yarn(full=True):
    oat=solid("Photo only soft oat doubled warp yarn",(.580,.442,.268),.851)
    rust=solid("Photo only amber rust doubled warp yarn",(.392,.161,.083),.855)
    pine=solid("Photo only pale pine soft weft yarn",(.264,.376,.307),.842)
    tea=solid("Photo only toasted taupe weft yarn",(.388,.267,.154),.855)
    for n,w in ((oat,.30),(rust,.29),(pine,.31),(tea,.31)):
       n.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=w
    for j in range(len(WP)):
       mesh(f"Photo only closed warp tension span {j:02}",cord(curve(j,True,full)),rust if j in (0,1,4,5,8,11,12) else oat)
    if full:
       for j in range(len(FP)):
          mesh(f"Photo only alternating interlaced weft span {j:02}",cord(curve(j,False,True)),pine if j not in (2,5,8) else tea)

VIEWS={
 "hero":((.132672,-.245089,.2661),(.001672,-.003089,.0121),.266),
 "warp":((.100579,-.216398,.277098),(.001579,-.003398,.013098),.272),
 "weave":((.136531,-.217023,.301317),(.002531,-.004023,.014317),.282),
 "edge":((.106,-.171,.123),(.017,-.060,.023),.095)
}

def stage(s,v):
    if v=="warp":yarn(False)
    if v in ("weave","edge"):yarn(True)

def lights(s):
    L=(
      ((-.169,-.207,.299),7.88,.155,.201,(1.,.888,.744),(-.010,-.002,.015)),
      ((.192,-.103,.132),3.61,.085,.123,(.884,.948,1.),(.021,-.006,.022)),
      ((.149,.174,.234),5.96,.106,.167,(1.,.902,.790),(.006,.007,.020)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.130,.132,.119,1.);B["Strength"].default_value=.409
    s.view_settings.exposure=-.259
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.223,.244,.195,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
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
