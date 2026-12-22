"""H473 / Silt Arch, original set of three planters' drainage feet.
Each low ceramic bridge holds a pot above the tabletop, opens a real radial underside passage and has independent grip pads.
Category context: https://www.wmpot.co.uk/pot-feet and https://www.henrywatson.com/UK/small-pot-feet.html
Example cutaway, potted foliage and suspended drainage droplets are photo fixtures. Geometry only; no load, slip or drainage-rate promise.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|drain [width] [samples]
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

ASSET="H473"
CLAY="Burnt apricot microtextured ceramic"
TOPMAT="Fennel textured pot contact strips"
SOLEM="Dusky cocoa cork rubber soles"
NAMES=tuple(tuple(f"{i+1:02d} {n}" for n in ("Arched ceramic foot body",
    "Left cushioned top inset","Right cushioned top inset","Left quiet base shoe","Right quiet base shoe")) for i in range(3))
OWN={n:m for t in NAMES for n,m in zip(t,(CLAY,TOPMAT,TOPMAT,SOLEM,SOLEM))}
PHI=tuple(math.radians(q) for q in (-91.4,28.6,148.6))
RM=65.37
BASEZ=2.562
DECK=24.831
PADZ=26.204
POTZ=26.258
SADDLE=8.861
SOLE=14.11
POT_R=82.0
X0=-26.58
X1=35.12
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

def sdf(x,y,a,b,r):
    xp=abs(x)-a+r;yp=abs(y)-b+r
    return np.hypot(np.maximum(xp,0.),np.maximum(yp,0.))+np.minimum(np.maximum(xp,yp),0.)-r

def wash(a):
    p=np.clip(a,0.,1.);return p*p*(3.-2.*p)

XPRO=((X0,14.74,19.50),(-26.35,15.24,20.1),(-25.91,15.88,21.23),(-25.11,16.49,22.16),
      (-24.19,17.04,23.49),(-23.21,17.54,24.485),(-22.05,18.12,DECK),(-19.38,18.86,DECK),
      (-16.50,19.29,DECK),(-10.,19.86,DECK),(0.,20.29,DECK),(9.7,20.16,DECK),
      (13.91,19.90,DECK),(15.39,19.75,24.893),(16.24,19.715,25.363),
      (17.41,19.73,26.309),(18.77,19.88,27.806),(20.58,20.137,29.741),
      (23.08,20.353,31.567),(25.31,20.56,32.227),(27.28,20.53,32.32),(28.98,20.27,32.12),
      (30.63,19.70,31.056),(31.91,18.82,28.946),(32.85,17.91,26.017),(33.86,16.88,23.718),
      (34.53,15.87,22.064),(34.92,15.14,20.64),(X1,14.77,19.86))
XP=np.asarray(XPRO)

def section(x):
    w=np.interp(x,XP[:,0],XP[:,1]);t=np.interp(x,XP[:,0],XP[:,2])
    a=BASEZ+.146*max(0.,1.-min(x-X0,X1-x)/3.37)
    F=np.linspace(-.838,.838,84);y=F*w
    z=t-.217*abs(F)**4
    z=z-1.177*np.maximum(wash(-sdf(x+5.34,y-SADDLE,15.95,3.42,1.71)/.65),
        wash(-sdf(x+5.34,y+SADDLE,15.95,3.42,1.71)/.65))
    outer=np.asarray(((.848,t-.126),(.883,t-.209),(.915,t-.508),(.946,t-1.098),(.970,t-1.912),
         (.991,t-3.021),(1.,t-4.43),(.991,t-5.43),(.972,a+3.06),(.957,a+1.68),
         (.936,a+.778),(.906,a+.237),(.868,a),(.646,a),(.602,a+.116),
         (.564,a+.445),(.531,a+1.067),(.506,a+1.877)))
    out=outer.copy();out[:,0]*=w
    b=np.linspace(0.,math.pi,41)[1:-1]
    arch=np.c_[.506*w*np.cos(b),a+1.877+(7.16+1.14*math.cos((x+2.)/27.))*np.sin(b)**.865]
    S=np.r_[np.c_[y,z],out,arch,out[::-1]*[-1.,1.]]
    # The left and right shoulder add one continuous perimeter around the open floor arch.
    return np.c_[np.full(len(S),x),S]

def skin_uv(d):
    P,F,_=d;S=P[np.asarray(F)]
    U=(S[:,:,0]+30.+S[:,:,2]*.143)/72.
    V=(S[:,:,1]+23.+S[:,:,2]*.163)/53.
    return P,F,np.stack((U,V),axis=-1).reshape(-1,2)

def ceramic():
    xx=np.unique(np.r_[XP[:,0],np.linspace(X0,X1,129)])
    L=[section(x) for x in xx]
    D=Stitch()
    for a,b in zip(L[:-1],L[1:]):D.join(a,b)
    for Q in (L[0],L[-1]):
        # Ear clipping the concave bridged cross-section leaves both end openings real.
        P=Q[:,[1,2,0]]
        for f in ears(P):D.face(*Q[np.asarray(f)])
    return skin_uv(D.data())

def tangent_map(d,i):
    A=np.asarray([[math.cos(PHI[i]),math.sin(PHI[i]),0.],[-math.sin(PHI[i]),math.cos(PHI[i]),0.],[0.,0.,1.]])
    P,F,U=d
    return (P+[RM,0.,0.])@A,F,U

def parts():
    raw=ceramic()
    mk=[raw]+[box(23.719,PADZ,-5.34,s*SADDLE,29.14,5.14,1.63,.412) for s in (-1.,1.)]
    mk+=[box(.067,2.536,-3.28,s*SOLE,33.19,4.42,1.62,.428) for s in (-1.,1.)]
    return {n:tangent_map(d,i) for i,nn in enumerate(NAMES) for n,d in zip(nn,mk)}

def material_set(out):
    rng=np.random.default_rng(473472);f=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(f,f)
    a=lattice(rng,19);b=lattice(rng,127);c=lattice(rng,399);d=lattice(rng,737)
    speck=np.maximum(0.,c+.28*d-.43)**5
    coat=.066*np.sin(math.tau*(42.1*V+.19*a+.617*np.sin(math.tau*U*1.77)))
    M={}
    for n,col,r,f,h in (
        (CLAY,(.466,.203,.104),.631,.090*a+.055*b+.050*c-.178*speck+coat,.0083*b+.0136*d-.026*speck),
        (TOPMAT,(.230,.278,.165),.761,.048*a+.097*b+.080*c+.031*d,.017*c+.010*d),
        (SOLEM,(.159,.094,.055),.784,.088*a+.119*b+.089*c-.192*speck,.0155*b+.012*d-.022*speck)):
        base=np.array(col,np.float32)[None,None,:]*(1.+f)[...,None]
        M[n]=material(out,n,base,r+.037*a+.021*b,h,78.)
    return M
def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Silt Arch local ceramic map").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Three individual drainage feet; planter, plants and drainage droplets appear only in photos."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CLAY,TOPMAT,SOLEM):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    if len(b.verts)-len(b.edges)+len(b.faces)!=2:raise ValueError("A closed arch or isolated grip pad was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def axis(i):
    a=PHI[i];return np.asarray([math.cos(a),math.sin(a),0.]),np.asarray([-math.sin(a),math.cos(a),0.])

def mechanics(M):
    def ray(n,p,d,l):return cast(M[n][1],p,d,l)
    Z=np.asarray([0.,0.,1.]);floors=[];seat=[];holding=[];root=[];roof=[];clear=[]
    for i,nn in enumerate(NAMES):
        R,S=axis(i);body=nn[0]
        def P(x,y,z):return (RM+x)*R+y*S+z*Z
        for z in (4.34,7.11,8.73):
            for y in (-5.28,-2.6,0.,2.56,5.31):
                for d,x in ((R,X0-2.08),(-R,X1+2.4)):
                    if ray(body,P(x,y,z),d,X1-X0+5.71) is not None:
                        raise ValueError("Open radial porcelain arch became blocked")
                    clear.append(y)
        for x in (-24.3,-18.7,-6.11,5.3,18.38,31.3):
            for y in (-5.1,0.,5.13):
                p=ray(body,P(x,y,.41),Z,16.)
                if p is None or not 9.8<p[2]<12.91:raise ValueError("True overhead roof of underpass lost")
                roof.append(float(p[2]))
        for npad,sgn in zip(nn[1:3],(-1.,1.)):
            y=sgn*SADDLE
            for x in (-17.45,-11.0,-5.42,1.17,7.29):
              for dy in (-1.29,0.,1.32):
                v=ray(npad,P(x,y+dy,27.72),-Z,5.3)
                a=ray(body,P(x,y+dy,26.36),-Z,5.6)
                b=ray(npad,P(x,y+dy,22.92),Z,2.17)
                if v is None or a is None or b is None or abs(v[2]-PADZ)>.0018:
                    raise ValueError("Non-slip grip strip did not land on the real shallow bed")
                if math.hypot(RM+x,y+dy)>=POT_R-4.37:
                    raise ValueError("The contact support sample misses the actual planter base")
                if not 1.158<DECK-a[2]<1.265:raise ValueError("Elastomer pocket is no longer a true bed")
                holding.append(float(v[2]));seat.append(float(b[2]-a[2]))
        for npad,sgn in zip(nn[3:],(-1.,1.)):
            for x in (-15.6,-6.1,1.3,9.2):
                y=sgn*SOLE;h=ray(npad,P(x,y,-1.2),Z,2.);a=ray(npad,P(x,y,3.1),-Z,1.4)
                b=ray(body,P(x,y,2.48),Z,2.)
                if h is None or a is None or b is None or not .023<b[2]-a[2]<.039:
                    raise ValueError("Quiet sole did not seat under the actual flank")
                floors.append(float(h[2]))
        for y in (-6.17,0.,6.09):
            z=28.44;q=ray(body,P(13.5,y,z),R,15.)
            if q is None:raise ValueError("The high curved outer toe is missing")
            radius=np.linalg.norm(q[:2])
            if not 84.64<radius<86.03:
                raise ValueError(f"Actual retainer still did not clear the outer pot at {z}: {radius}")
            root.append(float(radius))
    if max(holding)-min(holding)>.0021 or min(seat)<.060 or max(seat)>.112 or max(floors)-min(floors)>.002:
        raise ValueError(f"Sole and saddle planes or bed tolerance drifted: {min(seat),max(seat)}")
    air=POTZ-min(floors);ok=[]
    for a in np.linspace(0.,math.tau,181,endpoint=False):
        v=np.asarray([math.cos(a),math.sin(a),0.])
        for z in (4.923,7.14):
            hit=any(ray(d[0],z*Z,v,110.) is not None for d in NAMES)
            if not hit:ok.append(a)
    if len(ok)<190 or not 26.184<air<26.198:raise ValueError("Real sides no longer leave space under the pot")
    return dict(separate_ceramic_arches=len(NAMES),real_underside_through_rays=len(clear),arch_ceiling_mm=[min(roof),max(roof)],
       dry_open_radial_escape_witnesses=len(ok),six_contact_strip_rays=len(holding),cushion_bed_gap_mm=[min(seat),max(seat)],
       lip_inner_radius_at_28mm=[min(root),max(root)],physical_air_gap_mm=air,
       horizontal_planter_base_to_pad_geometry_mm=round(POTZ-np.mean(holding),3))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable three-foot and independent pad inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([r[0] for r in M.values()]),axis=0)
    if not (188.74<E[0]<188.95 and 167.55<E[1]<167.75 and 32.18<E[2]<32.33):
        raise ValueError(f"Foot set or prop escaped its calibrated layout: {E}")
    print("H473 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def lathe(Q,cut=False,closed=True):
    t=np.linspace(0.,math.pi,168) if cut else np.arange(176)*math.tau/176.
    A=[xy(np.c_[r*np.cos(t),r*np.sin(t)],z) for z,r in Q]
    if not cut:return skin_uv(loft(A,closed))
    if not closed:raise ValueError("Half shell requires one closed pottery section")
    b=Stitch()
    for x,y in zip(A,A[1:]+A[:1]):b.join(x,y,False)
    for p in (0,-1):
       z=np.asarray(A)[:,p,:]
       for f in ears(z[:,[0,2,1]]):b.face(*z[np.asarray(f)])
    return skin_uv(b.data())

POT=((POTZ,74.78),(POTZ,79.22),(26.308,80.01),(26.651,80.847),(27.399,81.679),
     (29.11,82.109),(34.96,82.83),(40.76,84.19),(53.22,87.02),(64.33,89.90),
     (73.41,92.27),(79.77,94.05),(82.40,94.66),(83.51,94.47),(84.29,93.59),
     (84.53,92.61),(84.50,90.16),(84.19,89.18),(83.33,88.42),(82.03,88.12),
     (79.70,87.90),(70.72,85.68),(62.31,83.66),(50.22,80.35),(39.82,78.045),
     (36.50,76.81),(34.879,75.07),(34.19,72.11),(34.00,59.55),(33.80,31.16),
     (33.70,10.36),(33.44,9.554),(33.034,9.183),(27.243,9.183),(26.522,9.472),(POTZ,9.93))

def tube(P,r,k=0):
    T=np.roll(P,-1,axis=0)-np.roll(P,1,axis=0);T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1)[:,None]
    L=np.zeros_like(T);L[:,np.argmin(np.max(abs(T),axis=0))]=1.
    L-=(L*T).sum(axis=1)[:,None]*T;L/=np.linalg.norm(L,axis=1)[:,None]
    M=np.cross(T,L);a=np.arange(14)*math.tau/14.
    s=np.linspace(0.,1.,len(P));r=np.broadcast_to(r,len(s))
    v=1.+(.092*np.sin(k+13.*s))[:,None]*np.cos(4.*a)[None,:]
    Q=P[:,None,:]+r[:,None,None]*v[:,:,None]*(L[:,None,:]*np.cos(a)[None,:,None]+M[:,None,:]*np.sin(a)[None,:,None])
    return skin_uv(loft(Q))

def elliptic_leaf(b,l,a,k):
    u=np.linspace(.008,.994,36);q=np.arange(34)*math.tau/34.
    V=np.asarray([math.cos(a),math.sin(a),0.]);W=np.asarray([-math.sin(a),math.cos(a),0.])
    b=np.asarray(b,float);Z=np.asarray([0.,0.,1.])
    A=b+u[:,None]*l*V+(.29*l*np.sin(math.pi*u)*(.85+.15*np.sin(k))+.10*l*u-.13*l*u*u)[:,None]*Z
    w=l*(.29+.047*np.cos(k))*np.sin(math.pi*u)**.80
    v=(.38+.45*np.sin(math.pi*u))
    B=A[:,None,:]+(w[:,None]*np.cos(q)[None,:])[:,:,None]*W+((v[:,None]*np.sin(q)[None,:])-.037*l*np.sin(math.pi*u)[:,None]*np.cos(q)[None,:]**2)[:,:,None]*Z
    return skin_uv(loft(B))

def plant():
    soil=solid("Photo only brown indoor soil",( .121,.074,.039),.883)
    so=lathe(((45.,67.6),(46.3,76.3),(72.66,83.18),(73.19,84.82),(73.56,80.93),(74.13,73.2),(74.42,56.)),
             False,False)
    mesh("Photo only softened pot substrate",so,soil)
    M=solid("Photo only reddish peperomia stems",(.257,.144,.077),.645)
    C=[solid(f"Photo only natural succulent leaf tone {i+1}",c,.496) for i,c in enumerate(
       ((.106,.229,.105),(.147,.278,.121),(.186,.317,.137),(.079,.188,.085)))]
    for i in range(12):
       a=i*2.3999632297;z=90.+19.*(.50+.50*math.sin(i*.651))+9.*math.cos(i*.331)
       base=np.asarray([2.31*math.sin(i),3.32*math.cos(i*1.32),73.8]);p=np.linspace(0.,1.,21)
       v=np.asarray([math.cos(a),math.sin(a),0.])
       r=(13.6+17.0*(i%3)/2.);k=base+v*r
       k[2]=z
       mid=base[None,:]+(k-base)[None,:]*(p[:,None]**1.31)+[0.,0.,1.45]*np.sin(math.pi*p)[:,None]
       mesh(f"Photo only curved leaf stem {i+1}",tube(mid,1.12-.59*p,i),M)
       mesh(f"Photo only broad indoor succulent leaf {i+1}",elliptic_leaf(k,27.0+5.9*(i%4),a,i),C[i%len(C)])

def droplets():
    W=solid("Photo only clear cool drainage marker",(.729,.866,.911),.103)
    p=W.node_tree.nodes["Principled BSDF"].inputs
    p["Transmission Weight"].default_value=.903;p["IOR"].default_value=1.333
    for j,(z,r) in enumerate(((5.89,1.92),(12.23,1.52),(18.78,1.4),(25.67,1.22))):
       A=((z-1.42,.31),(z-1.15,.61),(z-.77,r*.87),(z-.146,r),
          (z+.32,r*.936),(z+.96,r*.67),(z+1.48,.59),(z+1.71,.28))
       d=lathe(A,False,False);P,F,U=d
       mesh(f"Photo only separated drainage waypoint {j+1}",(P+[.22*j,-.092*j,0.],F,U),W)
    d=lathe(((.058,2.42),(.093,4.71),(.237,7.13),(.39,8.02),(.612,7.09),(.822,4.11),(.906,2.15)),False,False)
    mesh("Photo only shallow puddle at drainage outlet",d,W)

VIEWS={
 "hero":((.262383,-.309281,.262797),(.010383,.006719,.020797),.231,4,5),
 "detail":((.100,-.215,.060),(-.003,-.065,.013),.093,3,4),
 "use":((.300974,-.346821,.174212),(.005974,-.001821,.059212),.253,4,5),
 "drain":((.220501,-.298324,.176056),(.012501,.002676,.046056),.233,4,5)
}

def stage(s,v):
    if v in ("use","drain"):
        P=solid("Photo only sage feldspar planter",(.217,.330,.241),.433);d=lathe(POT,v=="drain",True)
        mesh("Photo only real drain-hole pot "+v,d,P)
        if v=="use":plant()
        else:droplets()

def lights(s,v):
    L=(
      ((-.212,-.264,.348),17.87,.199,.242,(1.,.864,.720),(-.003,-.002,.020)),
      ((.258,-.161,.149),8.01,.136,.155,(.870,.943,1.),(.007,-.025,.020)),
      ((.159,.216,.351),11.86,.149,.229,(1.,.903,.790),(.010,.005,.037)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.145,.152,.134,1.);B["Strength"].default_value=.403
    s.view_settings.exposure=-.214
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.207,.222,.197,1.)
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
