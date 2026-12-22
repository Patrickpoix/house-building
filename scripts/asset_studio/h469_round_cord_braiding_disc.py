"""H469 / Ember Ring, original handheld 32-place round cord-braiding disc.
Two material layers grip the individual threads through full-depth collars; the center inlet releases the finished cord beneath.
Category context: https://www.beadalon.com/images/kumihimo%20braiding%20disc%20instructions.pdf
Photo cords demonstrate eight individually captured feeds and one geometrically interlaced round section, not a load or tension claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|plan|use|braid [width] [samples]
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

ASSET="H469"
TOP="01 Thirty-two slot terracotta grip layer"
BODY="02 Thirty-two slot oat support layer"
GUIDE="03 Removable eased center braiding guide"
CLAY="Toasted terracotta microcellular EVA with cream numbers"
OAT="Warm oat resilient lower layer"
PALE="Ivory-bisque polished acetal guide"
OWN={TOP:CLAY,BODY:OAT,GUIDE:PALE}
N=32
R=78.31
Z=.061
ZLOW=5.372
ZUP=5.414
ZF=12.631
RI=19.92
RZ=6.42
BEGIN=.19634954084936207
TWIST=.229
BROOT=2.31
AMP=.758
SC=.065
TH=(.533,.521)
AR=np.arange(N)*math.tau/N
# Inside leg ends in a continuously rounded pocket; the .94 mm waist is actual mesh, not paint.
EDGE=((78.303,1.038),(77.82,.843),(76.982,.639),(76.23,.548),(75.33,.492),(74.23,.470),
 (73.42,.471),(72.35,.479),(71.08,.545),(69.88,.612),(68.41,.698),(67.33,.761),(66.48,.819),(65.67,.873))
PROFILE=((.061,77.51,.185),(.136,77.84,.142),(.331,78.10,.109),(.724,78.291,.032),
 (1.482,78.31,0.),(3.76,78.31,0.),(4.77,78.249,.029),(5.09,78.069,.083),(5.372,77.792,.126),
 (5.414,77.792,.126),(5.668,78.11,.107),(5.992,78.249,.036),(6.46,78.31,0.),
 (10.853,78.31,0.),(11.679,78.261,.073),(12.011,78.142,.136),(12.391,77.953,.216),
 (12.561,77.64,.255),(12.631,77.22,.304))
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

def rxy(r,A,z):
    return np.c_[r*np.cos(A),r*np.sin(A),np.full(len(A),z)]

def orient_xy(q,a):
    return q@np.asarray([[math.cos(a),math.sin(a),0.],[-math.sin(a),math.cos(a),0.],[0.,0.,1.]])

def atlas(d):
    P,F,_=d;return P,F,(.5+P[np.asarray(F),:2]/165.).reshape(-1,2)

def edge(z,out,d):
    # The outer contour of a sector. A true U profile with a waist, not an alpha cutout.
    w=EDGE[0][1]+d
    a=math.asin(w/out)
    b=math.pi/N
    P=rxy(out,np.linspace(-b,-a,14,endpoint=False),z)
    Q=rxy(out,np.linspace(a,b,15),z)
    lo=np.asarray([[u+(out-R)*(.36+.64*(u-65.67)/(R-65.67)),-v-d,z] for u,v in EDGE])
    lo[0,0]=math.sqrt(out*out-w*w)
    hi=lo[::-1].copy();hi[:,1]*=-1.
    a=np.linspace(-math.pi/2.,math.pi/2.,17)[1:-1]
    U=np.c_[lo[-1,0]-(EDGE[-1][1]+d)*np.cos(a),(EDGE[-1][1]+d)*np.sin(a),np.full(len(a),z)]
    return np.r_[P,lo,U,hi[0:-1],Q]

def inside_layer(z):
    return RI+.29*max(0.,1.-(z-Z)/.65,1.-(ZF-z)/.82)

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

def band(prof):
    M=Stitch();h=math.pi/N
    A=np.linspace(-h,h,19)
    O=[edge(*r) for r in prof]
    lists={}
    for k in (0,-1):
        z=prof[k][0]
        safe=rxy(61.49,A,z);inner=rxy(inside_layer(z),A,z)
        P=np.r_[O[k],safe[::-1]]
        lists[k]=(P,ears(P),safe,inner)
    for a in AR:
        Q=[orient_xy(p,a) for p in O]
        for p,q in zip(Q[:-1],Q[1:]):M.join(p,q,False)
        I=[orient_xy(rxy(inside_layer(z),A,z),a) for z,r,d in prof]
        for p,q in zip(I[:-1],I[1:]):M.join(p,q,False)
        for P,F,Sa,In in lists.values():
            p=orient_xy(P,a)
            for f in F:M.face(*(p[np.asarray(f)]))
            M.join(orient_xy(Sa,a),orient_xy(In,a),False)
    return atlas(M.data())

GUIDE_R=((.474,18.79),(.690,19.27),(1.012,19.66),(1.561,19.673),(11.579,19.697),
    (12.212,19.692),(12.294,19.777),(12.632,19.84),(12.665,21.74),(12.748,21.94),
    (13.054,21.982),(13.376,21.67),(13.462,21.11),(13.487,19.96),(13.38,19.32),
    (13.17,18.746),(12.84,18.22),(12.241,17.73),(11.538,17.492),(10.828,17.422),
    (2.282,17.424),(1.562,17.609),(1.019,17.912),(.642,18.286),(.474,18.525))

def parts():
    aa=np.arange(288,dtype=np.float64)*math.tau/288.
    return {TOP:band(PROFILE[9:]),BODY:band(PROFILE[:9]),
       GUIDE:atlas(loft([rxy(r,aa,z) for z,r in GUIDE_R],True))}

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

def numbering(U,V):
    X=(U-.5)*165.;Y=(V-.5)*165.;r=np.hypot(X,Y)
    s=math.tau/N;j=np.rint(np.arctan2(Y,X)/s).astype(np.int32)%N
    a=j*s
    xx=X*np.sin(a)-Y*np.cos(a);yy=X*np.cos(a)+Y*np.sin(a)
    q=j+1
    xd=xx/.546;yd=(59.933-yy)/.647
    out=np.zeros_like(X)
    for ox,d,ok in ((np.where(q>=10,-5.78,-2.52),q%10,q<10),(np.full_like(X,-5.78),q//10,q>=10),
                    (np.full_like(X,.68),q%10,q>=10)):
        px=xd-ox;ix=np.floor(px).astype(np.int32);iy=np.floor(yd).astype(np.int32)
        m=(ix>=0)&(ix<5)&(iy>=0)&(iy<7)&ok
        out[m]=np.maximum(out[m],PIX[d[m],iy[m],ix[m]])
    f=np.hypot(xx,yy-48.65)
    qmark=(j%8==0)*np.clip((1.15-f)/.17,0.,1.)
    i=np.clip((.254-np.abs(r-44.32))/.167,0.,1.)*.65
    return np.maximum(out,np.maximum(i,qmark))

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def material_set(out):
    rng=np.random.default_rng(469404);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t)
    a=lattice(rng,29);b=lattice(rng,131);c=lattice(rng,421);d=lattice(rng,713)
    pits=np.clip(-c-.32,0.,1.)**2
    O={}
    for n,col,rr,va,h in (
        (CLAY,(.312,.107,.060),.728,.058*a+.043*b+.069*c+.046*d-.080*pits,.008*b+.011*d-.035*pits),
        (OAT,(.524,.348,.202),.774,.061*a+.058*b+.078*c+.039*d-.112*pits,.012*b+.014*d-.039*pits)):
        base=np.array(col,np.float32)[None,None,:]*(1.+va)[...,None]
        if n==CLAY:
           f=numbering(U,V)[...,None]
           base=base*(1.-f)+f*np.asarray([.704,.565,.384],np.float32)
        O[n]=material(out,n,base,rr+.035*b+.029*d,h,140.)
    O[PALE]=solid(PALE,(.619,.455,.296),.417)
    return O
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Ember Ring millimetric local UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n==GUIDE or n.startswith("Photo only")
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
       o["design intent"]="Handheld rotary-pattern cord braiding disc; fabric sample is photo fixture only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CLAY,OAT):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if len(b.verts)-len(b.edges)+len(b.faces)!=0:raise ValueError("A true continuous through-aperture was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    found=[];mouth=[];root=[];width=[];seats=[];backs=[]
    for j,a in enumerate(AR):
        U=np.asarray([math.cos(a),math.sin(a),0.]);V=np.asarray([-math.sin(a),math.cos(a),0.]);W=np.asarray([0.,0.,1.])
        for n,z in ((TOP,7.388),(TOP,10.697),(BODY,2.122),(BODY,3.522)):
          for x,arr in ((74.21,width),(77.04,mouth),(65.91,root)):
            P=x*U+z*W;k=ray(n,P,V,3.);l=ray(n,P,-V,3.)
            if k is None or l is None:raise ValueError("Slot has missing grip flank")
            arr.append(float((k-l)@V))
          p=ray(n,81.*U+z*W,-U,20.)
          if p is None or not 64.774<(p@U)<64.838:raise ValueError("True rounded end of the slot was lost")
          for b in (-.212,.211):
            q=74.21*U+b*V
            for s in (-1.,1.):
                y=-.63 if s>0 else 13.41
                if ray(n,q+y*W,s*W,14.2) is not None:raise ValueError("A body notch no longer passes its full thickness")
                found.append(j)
          q=ray(n,79.50*U+z*W+.799*V,-U,2.5)
          if q is None:raise ValueError("Slot flared entry is inconsistent")
          h=ray(n,z*W,U,22.);g=ray(GUIDE,22.*U+z*W,-U,3.)
          if h is None or g is None:raise ValueError("The center guide is not truly seated")
          seats.append(float((h-g)@U))
          b=ray(n,80.*U+z*W+4.2*V,-U,4.)
          if b is None or not 78.12<b@U<78.25:raise ValueError("Rigid tooth between grooves is missing")
          backs.append(b)
        for k in (0.,13.,16.9):
          q=k*U+14.55*W
          if any(ray(n,q,-W,15.2) is not None for n in OWN):
            raise ValueError("Finished cord cannot leave down the central hole")
    if not (.929<min(width)<max(width)<.952 and 1.27<min(mouth)<max(mouth)<1.318 and
       1.69<min(root)<max(root)<1.76 and .220<min(seats)<max(seats)<.255):
        raise ValueError(f"Real width or fit changed: waist={min(width),max(width)}, mouth={min(mouth),max(mouth)}, guide={min(seats),max(seats)}")
    p=ray(GUIDE,(20.14,0.,14.3),(0.,0.,-1.),2.2);q=ray(TOP,(22.45,0.,14.3),(0.,0.,-1.),2.2)
    bevel=ray(GUIDE,(21.20,0.,14.3),(0.,0.,-1.),2.2)
    if p is None or q is None or bevel is None or not .830<p[2]-q[2]<.871 or not .803<bevel[2]-q[2]<.826:
        raise ValueError("The crest and eased outer shoulder of the center lip were lost")
    hi=ray(BODY,(35.15,2.11,6.43),(0.,0.,-1.),3.)
    lo=ray(TOP,(35.15,2.11,4.41),(0.,0.,1.),3.)
    if hi is None or lo is None or abs(hi[2]-ZLOW)>.002 or abs(lo[2]-ZUP)>.002:
        raise ValueError("The independent laminated edge lost its registered seam")
    return dict(numbered_positions=N,true_axial_slot_rays=len(found),laminate_seam_mm=float(lo[2]-hi[2]),
      waist_mm=(min(width),max(width)),flared_mouth_mm=(min(mouth),max(mouth)),
      pressure_pocket_mm=(min(root),max(root)),removable_center_radial_fit_mm=(min(seats),max(seats)),
      true_drop_throat_samples=N*3,between_slot_web_witnesses=len(backs),
      guide_lip_height_mm=float(p[2]-q[2]))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable braiding-disc inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if max(abs(E-[156.612,156.612,13.426]))>.065:raise ValueError(f"The real braided disc envelope changed: {E}")
    print("H469 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def bez(a,b,c,d,n):
    u=np.linspace(0.,1.,n,endpoint=False)[:,None]
    A,B,C,D=map(np.asarray,(a,b,c,d))
    return (1.-u)**3*A+3.*(1.-u)**2*u*B+3.*(1.-u)*u*u*C+u**3*D

def phase(j):
    return (1 if j%2==0 else -1),math.pi*.5*(j//2)

def filament(j,braid=True):
    sign,theta=phase(j);theta0=theta+sign*BEGIN
    ss=np.linspace(0.,1.,41,endpoint=False)
    tail=np.c_[74.23+(10.21+.7*math.sin(j))*(.5+.5*np.cos(math.pi*ss)),
        (-12.-.6*(j%2))+(13.95+.6*(j%2))*ss]
    zz=np.linspace(1.95,11.13,20,endpoint=False)
    vert=np.c_[np.full(len(zz),74.23),zz]
    tt=np.linspace(0.,math.pi/2.,35,endpoint=False)
    arc=np.c_[71.05+3.18*np.cos(tt),11.13+3.18*np.sin(tt)]
    zbeg=14.31
    across=bez((71.05,zbeg),(59.76,14.31),(39.25,14.381),(24.,14.410),91)
    easy=bez((24.,14.410),(21.867,14.413),(19.145,14.58),(17.,14.58),32)
    rb=BROOT+sign*AMP*math.cos(4.*BEGIN)
    lead=bez((17.,14.58),(9.5,14.58),(rb+.73,8.53),(rb,RZ),75)
    P=np.r_[tail,vert,arc,across,easy,lead]
    Y=np.c_[P[:,0]*math.cos(theta0),P[:,0]*math.sin(theta0),P[:,1]]
    if not braid:return Y
    z=np.linspace(RZ,-43.7,330)
    s=BEGIN+TWIST*(RZ-z)
    r=BROOT+sign*AMP*np.cos(4.*s)
    th=theta+sign*s
    # The CW and CCW groups trade radial over/under order at every crossing.
    return np.r_[Y,np.c_[r*np.cos(th),r*np.sin(th),z]]

def thread_mesh(P,j):
    T=np.zeros_like(P);T[1:-1]=P[2:]-P[:-2];T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1)[:,None]
    l=np.c_[-P[:,1],P[:,0],np.zeros(len(P))]
    l/=np.linalg.norm(l,axis=1)[:,None]
    l-=(l*T).sum(axis=1)[:,None]*T;l/=np.linalg.norm(l,axis=1)[:,None]
    n=np.cross(T,l)
    a=np.arange(14)*math.tau/14.;zz=P[:,2];rr=np.linalg.norm(P[:,:2],axis=1)
    a0=TH[j%2]
    squeezed=np.clip((rr-71.51)/1.81,0.,1.)*np.clip((13.64-zz)/.85,0.,1.)*np.clip((zz+.89)/1.72,0.,1.)
    wide=a0*(1.-squeezed)+.413*squeezed
    phase=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]*1.97
    wav=1.+.036*np.cos(3.*a[None,:]+phase[:,None]+.34*j)+.014*np.sin(7.*a[None,:]-phase[:,None])
    Q=P[:,None,:]+wav[:,:,None]*(wide[:,None,None]*l[:,None,:]*np.cos(a)[None,:,None]+a0*n[:,None,:]*np.sin(a)[None,:,None])
    return loft(Q)

def stage(s,view):
    if view not in ("use","braid"):return
    C=[solid("Photo only "+n,co,.727) for n,co in (
        ("oat flax",(.604,.455,.243)),("muted burgundy cotton",(.254,.058,.076)),
        ("ink olive cotton",(.089,.148,.108)),("pale milk linen",(.582,.562,.401)))]
    for m in C:m.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.37
    for j in range(8):
        mesh(f"Photo only independent interlacing cloth feed {j+1:02}",thread_mesh(filament(j),j),C[(j+2*(j//4))%4])
    for o in s.objects:
        if o.type=="MESH":o.location=(0.,0.,SC)

VIEWS={
 "hero":((.143,-.233,.214),(.000,0.,.0068),.222,3,4),
 "plan":((.003,-.034,.267),(0.,0.,.0072),.231,4,4),
 "use":((.152,-.280,.293),(.001,-.004,.058),.250,3,4),
 "braid":((.144,-.253,.087),(.0,-.005,.060),.112,3,4)
}

def lights(s,view):
    Z0=SC if view in ("use","braid") else 0.
    L=(
      ((-.163,-.209,.278),9.1,.145,.183,(1.,.879,.724),(-.002,-.003,.014)),
      ((.174,-.082,.159),3.52,.085,.088,(.868,.930,1.),(.004,-.009,.007)),
      ((.153,.166,.226),5.71,.103,.128,(1.,.886,.751),(.002,.010,.007)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=(p[0],p[1],p[2]+Z0);o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,(q[0],q[1],q[2]+Z0))
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.149,.155,.128,1.);B["Strength"].default_value=.361
    s.view_settings.exposure=-.183
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.194,.231,.192,1.)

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
