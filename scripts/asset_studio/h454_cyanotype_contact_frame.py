"""H454 / Helio Folio, original A4 split-back contact frame for botanical sun prints.
Two independently hinged pressure doors, a clear glass rebated face and two real swing catches.
Category: https://www.bostick-sullivan.com/product/8x10-printing-frame/
https://www.analoguelab.com.au/product/contact-printing-frames/
Visual and geometric tool only; no chemistry, light-dose or loading claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|sun|inspect|detail [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H454"
RIM="01 Rounded cherry contact frame with pane rebate"
PANE="02 Clear optical contact pane"
LEAF=("03 Near independent split pressure back","04 Far independent split pressure back")
FELT=("05 Near broad compliant contact pad","06 Far broad compliant contact pad")
PIN="07 Captive central hinge shaft"
SEAT=("08 Left fixed hinge knuckle","09 Right fixed hinge knuckle")
TABS=tuple(f"1{j} Hinge leaf and hollow brass barrel" for j in range(6))
CLIPS=("20 Near swing catch","21 Far swing catch")
BUTTON=("22 Near fixed swing journal","23 Far fixed swing journal")
BOOTS=("24 Near catch compression toe","25 Far catch compression toe")
FEET=tuple(f"3{j} Low cork inspection foot" for j in range(4))
SUNFEET=tuple(f"5{j} Cork exposure-side parking bumper" for j in range(4))
WOOD="Warm rose oiled cherry frame"
PANEL="Smoked pale lichen split back"
GLASS="Neutral clear physical contact glass"
CORK="Warm sage cork feet"
BRASS="Soft oxidized spring bronze"
SOFT="Deep moss contact felt"
OWN={RIM:WOOD,PANE:GLASS,PIN:BRASS,**{n:PANEL for n in LEAF},
     **{n:SOFT for n in (*FELT,*BOOTS)},**{n:BRASS for n in (*SEAT,*TABS,*CLIPS,*BUTTON)},
     **{n:CORK for n in (*FEET,*SUNFEET)}}
Z=20.45
PIV=162.68
LIFT=5.14
PARK=34.14
TABX=(-89.8,-55.9,-20.0,20.0,55.9,89.8)
SIGN=(-1,1,-1,1,-1,1)
FEET_XY=((-126.24,-160.3),(126.24,-160.3),(-126.24,160.3),(126.24,160.3))
GL_BOTTOM,GL_TOP=4.29,7.36
PAPERZ=(7.407,7.917)
A=np.arange(80)*math.tau/80.
UNIT=np.c_[np.cos(A),np.sin(A)]

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            if self.uv=="grip":u,v=.5+x/103.,.5+y/30.
            else:u,v=.5+x/282.,.5+y/361.
            self.U.append((u,v))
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

def loft(RR,ring=False,uv="disk"):
    A=Stitch(uv)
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

FRAME_SEC=((277.24,354.46,12.29,1.61),(280.05,357.72,13.92,2.21),
 (281.56,359.20,14.37,3.83),(281.70,359.26,14.40,5.80),(281.72,359.40,14.48,21.54),
 (280.89,358.55,14.14,23.41),(277.60,355.70,12.61,24.49),
 (229.99,323.07,7.79,24.49),(225.46,320.25,6.41,23.83),(224.78,319.82,6.14,22.43),
 (224.74,319.65,6.13,7.64),(224.47,319.43,6.08,5.20),(223.55,318.75,5.84,4.20),
 (213.07,301.65,4.02,4.15),(212.35,300.94,3.60,3.67),(212.23,300.86,3.56,2.36),
 (213.04,301.68,3.77,1.61))
def frame():
    return loft([place_rr(*p) for p in FRAME_SEC],True)

def glass():
    return loft([place_rr(w,h,r,z) for w,h,r,z in (
          (223.80,318.81,5.47,GL_BOTTOM),(224.08,319.16,5.69,4.51),
          (224.06,319.11,5.70,7.16),(223.73,318.77,5.48,GL_TOP))])

def board(j):
    s0=-1. if j==0 else 1.
    return box(0.,s0*79.35,11.23,19.65,218.69,150.55,6.13)

def felt(j):
    return box(0.,(-1 if j==0 else 1)*78.75,7.946,11.49,210.80,146.10,5.36)

def axial(Q,x,y=0.,z=Z):
    return np.c_[np.full(len(Q),x),Q[:,0]+y,Q[:,1]+z]

def shaft():
    return loft([axial(UNIT*r,x) for x,r in (
     (-120.68,2.04),(-120.19,2.48),(-118.73,2.63),(-111.24,2.65),(-108.47,2.37),
     (108.52,2.37),(111.28,2.66),(118.77,2.66),(120.20,2.514),(120.72,2.11))])

def tube(center,width,s=0):
    L=[]
    for x,r in ((-width/2,4.05),(-width/2+.45,4.43),(width/2-.46,4.43),(width/2,4.09),
                  (width/2,2.63),(width/2-.34,2.55),(-width/2+.34,2.55),(-width/2,2.64)):
        L.append(axial(UNIT*r,x+center))
    return loft(L,True)

# Local pivot leaf weld geometry, modeled as one keyed tube and a true radial mounting flange.
# A rectangular flange meets and extends the outer ring rather than crossing into its bore.
def barrel(center,sign):
    # Retain the cylindrical bearing as its own closed body. A separate leaf flange seats into it.
    return tube(center,14.05,sign)

FLANGES=tuple(f"4{j} Hinge mechanical leaf flange" for j in range(6))
for n in FLANGES:OWN[n]=BRASS

def flange(x,sign):
    # Stamped leaf profile has a proximal thick roll tongue, laid into the board top.
    return box(x,sign*8.84,18.88,21.36,11.52,16.04,2.20)

POST=("46 Left solid fixed seat foot","47 Right solid fixed seat foot")
for n in POST:OWN[n]=BRASS

def seat_foot(s):
    return box(s*119.1,0.,17.48,22.36,17.72,11.89,2.14)

def latch_poly():
    return np.array(((-8.96,-6.77),(-10.00,-3.61),(-10.23,.39),(-9.50,3.93),(-7.62,6.1),
         (-4.25,7.4),(4.25,7.4),(7.62,6.1),(9.50,3.93),(10.23,.39),(10.00,-3.61),
         (8.73,-7.96),(7.15,-12.44),(6.81,-20.11),(7.98,-27.26),(6.68,-33.48),
         (4.98,-35.32),(-4.98,-35.32),(-6.65,-33.49),(-7.61,-26.97),(-6.94,-19.20),(-7.39,-11.38)))

def radial_intersect(Q,U):
    E=np.roll(Q,-1,axis=0)-Q
    a=U[:,None,:];d=a[:,:,0]*E[None,:,1]-a[:,:,1]*E[None,:,0]
    with np.errstate(divide="ignore",invalid="ignore"):
        t=(Q[:,0]*E[:,1]-Q[:,1]*E[:,0])/d
        s=(Q[:,0]*a[:,:,1]-Q[:,1]*a[:,:,0])/d
    ok=(abs(d)>1.e-12)&(t>1.e-8)&(s>=-1.e-10)&(s<=1.+1.e-10)
    return np.min(np.where(ok,t,np.inf),axis=1)

def clip(j):
    S=-1. if j==0 else 1.;B=latch_poly()
    u=sorted({round(float(a),12) for a in list(A)+[math.atan2(y,x)%math.tau for x,y in B]})
    U=np.c_[np.cos(u),np.sin(u)]
    P=radial_intersect(B,U)[:,None]*U
    K=[]
    for x,k,z in ((P,.951,24.51),(P,.995,24.62),(P,1.,26.11),(P,.953,26.35),
           (U,3.21,26.35),(U,2.92,25.98),(U,2.92,24.81),(U,3.19,24.51)):
        A0=x*k;A0=A0*np.array([1.,S])+[0.,S*PIV]
        K.append(xy(A0,z))
    return loft(K,True)

def button(j):
    y=(-1 if j==0 else 1)*PIV
    return loft([xy(UNIT*r+[0.,y],z) for r,z in (
        (2.5,20.69),(3.19,21.),(3.38,23.21),(2.70,24.40),(2.71,31.53),
        (4.24,31.63),(5.82,32.08),(6.23,32.58),(6.04,33.52),(4.98,34.09))])

def shoe(j):
    # Shoe is tall enough to meet the panel, but fixed to the cam strip, not the moving timber.
    return box(0.,(-1 if j==0 else 1)*(PIV-29.91),19.57,25.11,11.65,12.47,2.52)

def foot(x,y):
    return box(x,y,0.,3.92,16.72,21.52,6.32)

def parts():
    D={RIM:frame(),PANE:glass(),PIN:shaft()}
    D.update({n:board(j) for j,n in enumerate(LEAF)})
    D.update({n:felt(j) for j,n in enumerate(FELT)})
    D.update({n:tube(x,9.3) for n,x in zip(SEAT,(-114.6,114.6))})
    D.update({n:seat_foot(s) for n,s in zip(POST,(-1.,1.))})
    D.update({n:barrel(x,s) for n,x,s in zip(TABS,TABX,SIGN)})
    D.update({n:flange(x,s) for n,x,s in zip(FLANGES,TABX,SIGN)})
    D.update({n:clip(j) for j,n in enumerate(CLIPS)})
    D.update({n:button(j) for j,n in enumerate(BUTTON)})
    D.update({n:shoe(j) for j,n in enumerate(BOOTS)})
    D.update({n:foot(x,y) for n,(x,y) in zip(FEET,FEET_XY)})
    D.update({n:box(x,y,23.62,PARK,13.97,19.24,6.21) for n,(x,y) in zip(SUNFEET,FEET_XY)})
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v

def material_set(out):
    rng=np.random.default_rng(454861)
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(q,q)
    a=lattice(rng,30);b=lattice(rng,133);c=lattice(rng,377);d=lattice(rng,17)
    X=(U-.5)*282.;Y=(V-.5)*361.
    long=np.where(abs(X)/138.>abs(Y)/177.,U,V)
    diag=np.abs(abs(X)/138.-abs(Y)/177.)
    g=np.sin(math.tau*(39.*long+1.2*d+.60*a))+.43*np.sin(math.tau*(90.*long+.7*b))
    g-=.43*np.exp(-(diag/.004)**2)
    M={}
    for n,col,r,f in ((WOOD,(.386,.186,.082),.548,.148*g+.061*a+.031*b),
     (PANEL,(.240,.324,.249),.638,.051*a+.034*b+.029*d),
     (SOFT,(.141,.191,.139),.787,.087*a+.051*b+.043*c),
     (CORK,(.221,.243,.150),.745,.072*a+.042*b+.055*c)):
        C=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,C,r+.045*a+.024*b,(.0091*g if n==WOOD else .0042*b)+.0016*c,278.)
    M[GLASS]=solid(GLASS,(.959,.973,.970),.071)
    p=M[GLASS].node_tree.nodes["Principled BSDF"].inputs
    p["Transmission Weight"].default_value=1.;p["IOR"].default_value=1.478
    p["Specular IOR Level"].default_value=.45
    M[BRASS]=solid(BRASS,(.426,.280,.113),.411,.66)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Helio authored face UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in (PIN,*TABS,*SEAT,*BUTTON)
    q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in the main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def door_names(j):
    s0=-1 if j==0 else 1
    return (LEAF[j],FELT[j],*[n for n,s in zip(TABS,SIGN) if s==s0],*[n for n,s in zip(FLANGES,SIGN) if s==s0])

def door(j,a):
    s0=-1 if j==0 else 1
    return Matrix.Translation((0.,0.,Z*.001))@Matrix.Rotation(a*s0,4,"X")@Matrix.Translation((0.,0.,-Z*.001))

def catch(j,a,lift=0.):
    s0=-1 if j==0 else 1
    return Matrix.Translation((0.,PIV*.001*s0,lift*.001))@Matrix.Rotation(a*s0,4,"Z")@Matrix.Translation((0.,-PIV*.001*s0,0.))

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    M=material_set(out)
    for n,d in parts().items():
        o=mesh(n,d,M[OWN[n]])
        if n in door_names(0) or n in door_names(1):o["split back hinge z millimeters"]=Z
        if n in CLIPS or n in BOOTS:o["catch center y millimeters"]=PIV if n in (CLIPS[1],BOOTS[1]) else -PIV
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
          export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,PANEL,SOFT,CORK):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    if m==GLASS:
        S=next(n for n in mats[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        if S.inputs["Transmission Weight"].default_value<.94:raise ValueError("Contact glass became opaque")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanical(M):
    R=M[RIM][1];P,G=M[PANE];H=M[PIN][1]
    if not R.overlap(G) or not 3.063<np.ptp(P[:,2])<3.077:
        raise ValueError("Optical glass not seated with the expected slab thickness")
    for n in FEET:
        Q,T=M[n]
        if abs(Q[:,2].min())>1.e-6 or not R.overlap(T):raise ValueError("Noncoplanar frame foot")
    for n in SUNFEET:
        Q,T=M[n]
        if abs(Q[:,2].max()-PARK)>.003 or not R.overlap(T):raise ValueError("Exposing-side cork feet do not support frame")
    for i,j in zip(SEAT,POST):
        if not M[i][1].overlap(H) or not M[i][1].overlap(M[j][1]) or not M[j][1].overlap(R):
            raise ValueError("Fixed hinge bearing not seated")
    for n,f,s in zip(TABS,FLANGES,SIGN):
        i=0 if s<0 else 1
        A=M[n][1];B=M[f][1]
        if A.overlap(H) or not A.overlap(B) or not M[LEAF[i]][1].overlap(B):
            raise ValueError("Moving hinge member is disconnected or binds")
    for j in range(2):
        f=M[FELT[j]][1];L=M[LEAF[j]][1];u=M[BUTTON[j]][1];T=M[CLIPS[j]][1];d=M[BOOTS[j]][1]
        if not f.overlap(L) or not d.overlap(T) or not d.overlap(L) or not u.overlap(R) or T.overlap(u):
            raise ValueError("Backer compression or free swing catches not registered")
        if L.overlap(R) or f.overlap(G):raise ValueError("Closed pressure leaf touches keep-out")
    aperture=0
    for x in np.linspace(-102,102,13):
        for y in np.linspace(-145.,145.,17):
            if cast(R,(x,y,-3.),(0,0,1),23.) is not None:raise ValueError("Frame masks active window")
            v=cast(G,(x,y,-3.),(0,0,1),23.)
            if v is None or not 4.27<v[2]<4.32:raise ValueError("Glazing does not cover active field")
            aperture+=1
    contact=[]
    for j in range(2):
        for x in (-90.,-42.,0.,42.,90.):
            for y in ((-143.,-96.,-26.,-9.) if j==0 else (143.,96.,26.,9.)):
                p=cast(M[FELT[j]][1],(x,y,7.412),(0,0,1),3.89)
                if p is None or not .56<p[2]-GL_TOP<.62 or p[2]-PAPERZ[1]>.041:
                    raise ValueError("Pressure pad doesn't align through the simulated paper stack")
                contact.append(float(p[2]-GL_TOP))
    return aperture,(min(contact),max(contact))

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected photo props or missing frame component")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    rays,gap=mechanical(M);checked=0
    for j in range(2):
        s0=Matrix.Identity(4)
        for alpha in (0.,18.,38.,62.,92.):
            for n in (CLIPS[j],BOOTS[j]):O[n].matrix_world=catch(j,math.radians(alpha),LIFT)
            bpy.context.view_layer.update()
            for n in (CLIPS[j],BOOTS[j]):
                _,Q=inspect(O[n],OWN[n],fmt)
                if any(Q.overlap(M[k][1]) for k in (RIM,BUTTON[j],LEAF[j])):
                    raise ValueError("Lift-and-turn catch strikes frame")
        N,T=inspect(O[CLIPS[j]],BRASS,fmt)
        D,B=inspect(O[BOOTS[j]],SOFT,fmt)
        for a in (13.,31.,53.,76.):
            A=door(j,math.radians(a))
            for n in door_names(j):O[n].matrix_world=A
            bpy.context.view_layer.update()
            for n in (LEAF[j],FELT[j]):
                P,V=inspect(O[n],OWN[n],fmt)
                if any(V.overlap(Q) for Q in (T,B,M[RIM][1],M[PANE][1],M[LEAF[1-j]][1])):
                    raise ValueError("Independent door collides during indexing")
            checked+=1
        for n in (*door_names(j),CLIPS[j],BOOTS[j]):O[n].matrix_world=s0
        bpy.context.view_layer.update()
    r=dict(status="passed",format=fmt,closed_solids=len(O),full_field_glass_probes=rays,
           pad_to_pane_stack_mm=gap,independent_open_angles_checked=checked,splitback_doors=2,
           scope="Contact-stack geometry and independent hinges; no claimed exposure rate or measured spring load.")
    with (out/("h454-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(r,f,indent=2)
    print(json.dumps(r),flush=True)

def stemboard():
    M=solid("Photo only light green contact masking leaf",(.142,.255,.143),.781)
    M2=solid("Photo only woodland sepia original",(.203,.152,.087),.714)
    mesh("Photo only thin warm print paper in frame",box(0.,0.,7.438,7.915,209.7,296.83,3.07),
         solid("Photo only warm sensitized print proxy",(.599,.592,.300),.777))
    # Original plant shapes are directly modeled at the inner surface, not a generated image.
    script_plant(0.,0.,7.384,7.441,1.12,M,M2,"Photo only in-frame botanical mask")

def script_plant(x,y,z0,z1,k,M,N,prefix):
    mesh(prefix+" stalk",box(x-7.2*k,y-1.8*k,z0,z1,3.12*k,116.*k,.9),N)
    for i in range(12):
        s=-1. if i%2 else 1.;p=np.array([x+s*(13.15+3.34*math.sin(i*.61))*k,y+(-50.1+i*9.97)*k])
        a=s*(.47+.16*math.sin(i*.58))
        U=UNIT*np.array([(17.58-.51*abs(i-4))*k,(6.13-.11*abs(i-5))*k])
        R=np.array(((math.cos(a),-math.sin(a)),(math.sin(a),math.cos(a))))
        Q=U@R.T+p
        mesh(prefix+" leaflet "+str(i),loft([xy(Q,z0),xy(Q,z1)]),M)
    for j,(a,b) in enumerate(((23.4,35.65),(41.9,47.6))):
        U=UNIT*np.array([9.9*k,9.9*k])+[x+a*k,y+b*k]
        mesh(prefix+" orb "+str(j),loft([xy(U,z0),xy(U,z1)]),M)

def positive():
    M=solid("Photo only completed deep indigo paper",(.036,.135,.244),.769)
    P=solid("Photo only finished botanical reserve",(.647,.748,.677),.772)
    Q=solid("Photo only deep shaded plant linear reserve",(.343,.505,.468),.78)
    mesh("Photo only finished botanical sunprint",box(241.4,-2.1,.052,.49,176.9,248.2,4.83),M)
    script_plant(242.9,-.18,.488,.529,1.12,P,Q,"Photo only finished indigo record")

VIEWS={
 "hero":((.295751,-.412442,.454159),(.001751,-.002442,.017159),.569),
 "inspect":((.268359,-.468613,.402127),(.004359,-.007613,.049127),.555),
 "detail":((.162,-.269,.205),(.010,.044,.054),.266),
 "sun":((.243855,-.395153,.546458),(.080855,.008847,.027458),.729)
}
def lights(s):
    L=(
     ((-.384,-.278,.537),13.7,.237,.198,(1.,.901,.765),(-.012,-.013,.022)),
     ((.388,-.231,.226),7.1,.178,.157,(.889,.95,1.),(.022,-.008,.017)),
     ((.392,.305,.369),8.6,.191,.153,(1.,.884,.755),(.042,.006,.026)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.125,.143,.132,1.);B["Strength"].default_value=.406
    s.view_settings.exposure=-.235
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.218,.262,.220,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt)
    if view in ("inspect","detail","sun"):stemboard()
    if view in ("inspect","detail"):
        j=1;T=door(j,math.radians(74. if view=="inspect" else 38.))
        for n in door_names(j):
            o=s.objects[n];o.matrix_world=T@o.matrix_world
        for n in (CLIPS[j],BOOTS[j]):
            o=s.objects[n];o.matrix_world=catch(j,math.radians(92.),LIFT)@o.matrix_world
    if view=="sun":
        T=Matrix.Translation((0.,0.,(PARK+.015)*.001))@Matrix.Rotation(math.pi,4,"X")
        for o in s.objects:
            if o.name in OWN or o.name.startswith("Photo only"):
                o.matrix_world=T@o.matrix_world
        positive()
    c=studio(s);lights(s);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=8;s.cycles.transmission_bounces=8
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
