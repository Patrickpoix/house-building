"""H455 / Coptic Dot, an original little household paper-signature piercer with a captive point and full cap.
Paper-folio context only, not leather, not a general-purpose punch and not a device safety or manufacture assessment.
Primary craft context: https://bythebook.uark.edu/2020/12/07/basic-bookbinding-pamphlet-sewing/
https://blogs.libraries.indiana.edu/lilly/2026/03/09/how-to-make-a-japanese-accounting-ledger-daifuku-cho/
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|use|closed|detail [width] [samples]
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

ASSET="H455"
GRIP="01 Oiled plumwood antiroll palm grip"
FERR="02 Satin brass captive socket and paper depth shoulder"
POINT="03 Short round captive paper point"
SEAL="04 Recessed resilient cap retention ring"
CAP="05 Paprika plain blind protective cap"
BAND="06 Warm chalk enamel index band"
WOOD="Oiled plumwood grain"
BRASS="Natural patinated satin brass"
STEEL="Soft blue-gray paper-tool steel"
SOFT="Dark espresso soft silicone"
SHELL="Warm paprika enamel over polymer"
LINE="Warm chalk-ivory enamel"
OWN={GRIP:WOOD,FERR:BRASS,POINT:STEEL,SEAL:SOFT,CAP:SHELL,BAND:LINE}
Z0=10.981
AN=np.arange(96,dtype=np.float64)*math.tau/96.
C,S=np.cos(AN),np.sin(AN)
GR=((-53.4,3.12),(-53.21,5.26),(-52.73,7.26),(-51.81,8.95),(-50.36,10.09),(-47.25,11.43),
    (-42.52,12.30),(-36.42,12.86),(-30.93,13.03),(-25.16,12.88),(-19.22,12.37),(-13.02,11.44),
    (-7.13,10.34),(-2.62,9.21),(1.38,8.31),(4.85,7.66),(7.55,7.22),(9.65,7.06),(10.55,7.10),
    (11.09,7.05),(11.31,6.92),(11.31,5.88),(11.51,5.72),(13.44,5.70),(14.16,5.54),(16.40,5.54),(16.62,5.29))
FO=((11.55,6.86),(11.70,7.01),(12.35,7.02),(12.73,6.98),(13.06,6.83),(14.66,6.65),(17.23,6.61),
    (19.25,6.60),(21.00,6.49),(22.52,6.43),(23.66,6.42),(23.90,6.18),(23.99,6.10),(24.62,6.10),
    (24.71,6.18),(24.98,6.41),(26.18,6.42),(27.22,6.48),(28.30,6.47),(28.70,6.32),
    (29.03,6.13),(29.36,5.71),(29.54,4.91),(29.64,4.64))
FI=((11.55,6.20),(11.70,5.92),(12.35,5.82),(13.56,5.82),(14.35,5.67),(16.88,5.67),(17.20,5.45),
    (18.04,4.48),(19.42,2.82),(20.92,1.52),(22.26,.802),(23.66,.750),(29.22,.750),(29.48,.800),(29.64,.91))
PT=((23.24,.484),(23.36,.586),(24.04,.635),(28.92,.633),(29.64,.623),(30.12,.590),(31.44,.522),
    (32.71,.412),(34.19,.286),(35.32,.181),(36.02,.099),(36.22,.077),(36.30,.058))
CO=((21.17,7.39),(21.27,7.69),(21.58,7.92),(22.04,8.03),(23.17,8.09),(25.13,8.10),
    (27.79,8.10),(30.8,8.085),(32.84,8.075),(33.04,7.89),(34.09,7.885),(34.27,8.066),
    (35.80,8.053),(37.91,7.981),(39.62,7.832),(41.10,7.572),(42.38,7.113),(43.20,6.576),
    (43.89,5.683),(44.29,4.482),(44.51,3.05),(44.58,1.574))
CI=((21.17,6.92),(21.36,6.82),(22.14,6.795),(23.13,6.795),(23.84,6.56),(24.72,6.56),
    (25.14,6.795),(27.12,6.805),(28.92,6.80),(29.92,6.73),(30.44,6.40),(31.51,5.74),
    (33.67,4.78),(36.81,3.71),(39.18,3.27),(40.42,2.84),(41.22,2.31),(41.68,1.66),(41.79,.83))
BD=((33.12,7.945),(33.17,8.035),(33.92,8.034),(34.00,7.94),(33.95,7.865),(33.16,7.866))
AXIS=(0.,0.,Z0)

class Stitch:
    def __init__(self,uv="disk"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def face(self,*pp):
        ix=[]
        for p in pp:
            x,y,z=q=tuple(round(float(v),8) for v in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q])
            if self.uv=="axial":u,v=(math.atan2(z-Z0,y)/math.tau)%1.,(x+54.)/101.
            else:u,v=.5+x/125.,.5+y/110.
            self.U.append([u,v])
        if self.uv=="axial":
            uv=self.U[-len(pp):]
            if max(a[0] for a in uv)-min(a[0] for a in uv)>.5:
                for a in uv:
                    if a[0]<.5:a[0]+=1.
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

def spin(p,loop=False,grip=False):
    D=Stitch("axial");rr=[]
    for x,r in p:
        y,z=r*C,r*S
        if grip:
            k=max(0.,min(1.,(9.65-x)/11.))
            y=y*(1.+k*.023*np.cos(AN*3.0))
            z=np.maximum(-10.980,z*(1.+k*.014*np.cos(AN*3.0)))
        rr.append(np.c_[np.full(len(C),x),y,z+Z0])
    for a,b in zip(rr[:-1],rr[1:]):D.join(a,b)
    if loop:D.join(rr[-1],rr[0])
    else:D.cap(rr[0]);D.cap(rr[-1])
    return D.data()

def ring():
    t=np.arange(40,dtype=np.float64)*math.tau/40.
    return spin(list(zip(24.30+.348*np.cos(t),6.352+.287*np.sin(t))),True)

def parts():
    return {GRIP:spin(GR,grip=True),FERR:spin(FO+FI[::-1],True),POINT:spin(PT),
            SEAL:ring(),CAP:spin(CI[-1::-1]+CO),BAND:spin(BD,True)}

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v


def material_set(out):
    rng=np.random.default_rng(455019)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,22);b=lattice(rng,104);c=lattice(rng,387);d=lattice(rng,15)
    grain=np.sin(math.tau*(49.*U+.51*a+.27*d+.095*np.sin(V*11.)))+.26*np.sin(math.tau*(119.*U+1.1*a+.20*d))
    pore=np.maximum(0.,-np.sin(math.tau*(72.*U+.6*d+1.14*a)))**13
    pit=(np.maximum(pore*.83+b*.808-.71,0.))**2
    M={}
    for n,col,r,f,h in (
      (WOOD,(.233,.083,.042),.56,.163*grain-.101*pit+.071*d+.041*b,.0058*grain-.018*pit+.0021*c),
      (BRASS,(.466,.250,.110),.478,.058*a+.039*b+.030*d,.0017*np.sin(math.tau*(422.*U+.31*a))+.0010*c),
      (SHELL,(.415,.094,.051),.625,.060*a+.045*b+.052*c,.0033*b+.0050*c)):
        color=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,color,r+.043*a+.023*b,h,25.1)
    M[BRASS].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.60
    M[STEEL]=solid(STEEL,(.370,.416,.452),.302,.65)
    M[SOFT]=solid(SOFT,(.074,.044,.034),.756)
    M[LINE]=solid(LINE,(.682,.457,.280),.534)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Coptic Dot authored physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=n in OWN
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def shift(x=0.,y=0.,z=0.):
    return Matrix.Translation((x*.001,y*.001,z*.001))

def carry():
    return shift(0.)

def working():
    return shift(-Z0,0.,44.02)@Matrix.Rotation(math.pi*.5,4,"Y")

def build(out):
    P=parts()
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
        o=mesh(n,d,M[OWN[n]])
        o["design intent"]="Original stationary paper-folio tool. Closed cap seated at origin; cap can move along +X."
        o["description"]="Small household bookbinding prop. Not dimensioned or tested for manufacture."
        o["cap X translation modeling range mm"]=29. if n in (CAP,BAND) else 0.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)
def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,BRASS,SHELL):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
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

def radial(T,x,j,outer=True):
    c,s=C[j],S[j];start=(x,24.*c,Z0+24.*s) if outer else (x,0.,Z0)
    d=(0.,-c,-s) if outer else (0.,c,s)
    h=cast(T,start,d,24.)
    if h is None:raise ValueError(f"No radial surface x={x:.5f}, azimuth={j}, outside={outer}")
    return float(math.hypot(h[1],h[2]-Z0))

def mechanics(M):
    W,F,P,R,Ca,B=(M[n][1] for n in OWN)
    joint=[];needle=[];snap=[];hard=[];cover=[];band=[]
    for j in range(0,len(C),6):
        for x in (11.85,12.44,13.63,14.32,15.15,16.23):
            joint.append(radial(F,x,j,False)-radial(W,x,j))
        for x in (23.41,24.87,25.44,26.83,28.47,29.27):
            needle.append(radial(F,x,j,False)-radial(P,x,j))
        for x in (24.17,24.30,24.44):
            snap.append(radial(R,x,j)-radial(Ca,x,j,False))
        for displacement in (0.,1.1,2.3,3.7,5.9,8.2):
            for x in np.linspace(21.22+displacement,29.59,9) if 21.22+displacement<29.62 else ():
                hard.append(radial(Ca,x-displacement,j,False)-radial(F,x,j))
        for x in (30.11,31.72,33.74,35.78,36.23):
            cover.append(radial(Ca,x,j,False)-radial(P,x,j))
        for x in (33.32,33.62,33.85):
            band.append(radial(Ca,x,j)-radial(B,x,j,False))
    if min(joint)<.056 or max(joint)>.242:
        raise ValueError(f"Hard sleeve-to-neck fit invalid {min(joint):.5f}..{max(joint):.5f}")
    if min(needle)<.107 or max(needle)>.193:raise ValueError("Captive round point missed bore")
    if min(snap)<.047 or max(snap)>.097:raise ValueError("Missing constrained soft retention interference")
    if min(hard)<.059 or min(cover)<3.5:raise ValueError("Rigid cap crosses fixed sleeve or point")
    if min(band)<.014 or max(band)>.033:raise ValueError("Thin index band floats or is buried")
    cov=[]
    for y,z in ((0.,Z0),(.41,Z0),(-.41,Z0),(.28,Z0+.29),(-.28,Z0-.29)):
        front=cast(Ca,(46.,y,z),(-1.,0.,0.),24.)
        back=cast(Ca,(40.0,y,z),(1.,0.,0.),13.)
        if front is None or back is None:raise ValueError("Protective cap is not blind")
        cov.append((float(back[0])-float(M[POINT][0][:,0].max()),float(front[0]-back[0])))
    if min(v[0] for v in cov)<5.44 or min(v[1] for v in cov)<2.52:raise ValueError("A covered point meets cap wall")
    span=[]
    for x in (-45.31,-40.31,-34.43,-30.29,-25.17,-20.11):
        A=[]
        for y in np.linspace(-8.,8.,33):
            hit=cast(W,(x,float(y),-3.),(0.,0.,1.),14.)
            if hit is not None and -.01<hit[2]<.045:A.append(float(y))
        if len(A)<4:raise ValueError("Wood palm grip lacks anti-roll plane")
        span.append(max(A)-min(A))
    return {"neck_radial_clearance_mm":(min(joint),max(joint)),
        "point_socket_radial_clearance_mm":(min(needle),max(needle)),
        "soft_retainer_model_interference_mm":(min(snap),max(snap)),
        "cap_axial_wall_clearance_mm":min(v[0] for v in cov),"cap_hard_extraction_min_mm":min(hard),
        "protective_cap_tip_clearance_mm":min(cover),"antiroll_contact_widest_mm":max(span),
        "ray_count":len(joint)+len(needle)+len(snap)+len(hard)+len(cover)+len(band)+2*len(cov)+6*33}

def audit(out,fmt):
    s=load(out,ASSET,fmt)
    objects={o.name:o for o in s.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable part inventory mismatch: "+str(sorted(set(objects)^set(OWN))))
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    P=np.concatenate([d[0] for d in M.values()]);size=np.ptp(P,axis=0)
    if abs(size[0]-97.98)>.025 or not 24.8<size[1]<27.2 or not 22.2<size[2]<24.6:
        raise ValueError(f"Tool shape scaling lost: {size}")
    print("H455 actual reopened "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(size))))

def folio(z0,y0=-.1,grade=0):
    D=Stitch()
    L=46.-grade*.25;K=11.4;rad=.84+grade*.035
    t=math.atan2(K,L)
    angles=sorted(set([round(i*math.tau/72.,9) for i in range(72)]+[round(a,9) for a in (t,math.pi-t,math.pi+t,math.tau-t)]))
    def zl(P,h):return np.c_[P,h+np.abs(P[:,0])*(.248+grade*.006)]
    for j in (-1,0,1):
        U=np.c_[np.cos(angles),np.sin(angles)]
        U[abs(U)<1.e-8]=0.
        X=np.divide(L,np.abs(U[:,0]),out=np.full(len(U),1.e12),where=abs(U[:,0])>1.e-8)
        Y=np.divide(K,np.abs(U[:,1]),out=np.full(len(U),1.e12),where=abs(U[:,1])>1.e-8)
        out=U*np.minimum(X,Y)[:,None]
        out[abs(abs(out[:,0])-L)<1.e-5,0]=np.sign(out[abs(abs(out[:,0])-L)<1.e-5,0])*L
        out[abs(abs(out[:,1])-K)<1.e-5,1]=np.sign(out[abs(abs(out[:,1])-K)<1.e-5,1])*K
        c0=np.asarray((0.,2*K*j+y0))
        inner=rad*U+c0;outer=np.round(out,5)+c0
        A,B=zl(inner,z0),zl(outer,z0)
        AA,BB=zl(inner,z0+.195),zl(outer,z0+.195)
        D.join(A,B);D.join(AA,BB);D.join(A,AA)
        for i in range(len(out)):
            k=(i+1)%len(out)
            if ((out[i,0]==out[k,0] and abs(out[i,0])==L) or
                (out[i,1]==out[k,1] and ((j==-1 and out[i,1]==-K) or (j==1 and out[i,1]==K)))):
                D.face(B[i],B[k],BB[k]);D.face(B[i],BB[k],BB[i])
    return D.data()

def tile(points,z0,z1):
    D=Stitch();P=np.asarray(points,np.float64)
    a=np.c_[P,np.full(len(P),z0)];b=np.c_[P,np.full(len(P),z1)]
    D.join(a,b);D.cap(a);D.cap(b);return D.data()

def pad(s,x0,x1,y0,y1,h):
    D=Stitch()
    def xyz(x,y,z):return float(s)*x,y,z
    def section(y):
        return [xyz(x0,y,.014),xyz(x1,y,.014),xyz(x1,y,h+.245*x1),xyz(x0,y,h+.245*x0)]
    p=section(y0);q=section(y1);D.join(p,q);D.cap(p);D.cap(q);return D.data()

def proof():
    m=solid("Photo only dark herb cork supports",(.132,.148,.107),.836)
    paper=solid("Photo only fleck warm oat folio",(.641,.526,.366),.823)
    cover=solid("Photo only muted moss folio cover",(.235,.299,.188),.792)
    mount=solid("Photo only old plum paper cradle",(.208,.107,.087),.774)
    mark=solid("Photo only copper finish lines",(.463,.200,.103),.7)
    for s,h in ((-1,"Left"),(1,"Right")):
        mesh("Photo only "+h+" sloping paper cradle",pad(s,3.25,42.7,-38.2,38.2,8.21),m)
    mesh("Photo only cradle front foot",tile([(-41,-42),(41,-42),(42,-40),(42,-36),(-42,-36),(-42,-40)],.016,2.71),mount)
    mesh("Photo only cradle rear foot",tile([(-41,42),(41,42),(42,40),(42,36),(-42,36),(-42,40)],.016,2.71),mount)
    mesh("Photo only folded moss cover",folio(8.26,grade=2),cover)
    for j in range(4):mesh(f"Photo only folded sewing folio {j+1}",folio(8.54+j*.275,grade=1),paper)
    # Reference ticks surround, but never fill, the three real sewing holes.
    for y in (-22.9,-.1,22.7):
        for sign in (-1,1):
            a=sign*1.45;b=sign*2.94
            # Separate shallow closed marking tiles follow the true folded paper plane.
            X=Stitch()
            q=[(a,y-.078),(b,y-.078),(b,y+.078),(a,y+.078)]
            P=[(x,z,9.576+.254*abs(x)) for x,z in q];Q=[(x,z,h+.025) for x,z,h in P]
            X.join(P,Q);X.cap(P);X.cap(Q)
            mesh(f"Photo only sewing tick {y:.1f} {sign}",X.data(),mark)

VIEWS={
  "hero":((.103,-.216,.151),(-.001,-.009,.010),.145),
  "use":((.13266,-.212873,.172434),(.00366,-.005873,.038434),.207),
  "closed":((-.034,-.219,.132),(-.003,-.001,.008),.134),
  "detail":((-.103,-.168,.096),(.032,-.008,.011),.073)
}
PLACEMENT={
  "hero":(6.5,-23.,-2.883),
  "detail":(10.9,-18.7,-2.883),
  "closed":(0.,0.,0.),
}

def stage_geometry(s,view):
    if view=="use":
        proof();T=working()
        for n in (GRIP,FERR,POINT,SEAL):s.objects[n].matrix_world=T@s.objects[n].matrix_world
        for n in (CAP,BAND):s.objects[n].hide_render=True
        return
    T=shift(*PLACEMENT[view])
    if view in ("hero","detail"):
        T=T@shift(32.,0.,Z0)@Matrix.Rotation(math.radians(-15. if view=="hero" else 14.),4,"Z")@shift(-32.,0.,-Z0)
    for n in (CAP,BAND):s.objects[n].matrix_world=T@s.objects[n].matrix_world

def lights(s):
    L=(
      ((-.178,-.145,.228),3.65,.112,.176,(1.,.866,.733),(-.010,-.003,.012)),
      ((.166,-.063,.086),1.31,.058,.104,(.866,.931,1.),(.013,-.008,.021)),
      ((.079,.147,.218),3.35,.091,.171,(1.,.92,.795),(.001,.001,.035)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.108,.127,.116,1.);B["Strength"].default_value=.442
    s.view_settings.exposure=-.24
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.191,.230,.190,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage_geometry(s,view)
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
