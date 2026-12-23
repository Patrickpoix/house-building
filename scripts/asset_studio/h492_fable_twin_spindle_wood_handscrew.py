"""H492 / Fable Handscrew, original twin-spindle adjustable wooden clamp.
Independent jaw angles, true open cheek bearings, bronze journals and internally threaded swivel nuts.
Type reference only: https://www.ponyjorgensen.com/blogs/comprehensive-guide-to-handscrew-clamps/
https://besseytools.com/getmedia/01dd8924-d978-4974-815f-5cf45e54db72/BESSEY_Woodworking_Specialty-Clamps_EN.pdf
Visual and relaxed geometric pose only, not a certified tool, manufacturing design, load rating or assembly procedure.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|joints|angle|bench [width] [samples]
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

ASSET="H492"
X0=-4.29
XX=(X0,47.61)
YY=(-29.84,29.84)
Z0=27.14
AX=math.radians(6.34)
PITCH=3.90
ORIGIN_Z=.023
UP=np.asarray([0.,0.,1.])
YAX=np.asarray([0.,1.,0.])
NX=84
AA=np.arange(NX)*math.tau/NX
DN=np.c_[np.cos(AA),np.sin(AA)]
WOOD="Warm honey maple natural curved grain"
HANDLE_W="Smoked persimmon hardwood fine radial pores"
CARBON="Neutral warm graphite spindle steel"
BRONZE="Weathered bronze pivot journal"
PLATES={(j,h):f"{'Near' if j==0 else 'Far'} {'lower' if h==0 else 'upper'} two-hole curved maple cheek" for j in range(2) for h in range(2)}
CORE={(j,k):f"{'Near' if j==0 else 'Far'} laminated jaw {'nose pad' if k==0 else 'middle bridge' if k==1 else 'heel bridge'}" for j in range(2) for k in range(3)}
NUT={(j,k):f"Station {k+1} {'near' if j==0 else 'far'} genuine helical swivel nut" for j in range(2) for k in range(2)}
PINS={(j,k,h):f"Station {k+1} {'near' if j==0 else 'far'} {'lower' if h==0 else 'upper'} captive bronze journal" for j in range(2) for k in range(2) for h in range(2)}
SCREWS=("01 Near handle opposed pitch spindle","02 Far handle opposed pitch spindle")
GRIPS=("03 Warm lathe turned near handle","04 Warm lathe turned far handle")
FERRULES=("05 Near spindle trim collar","06 Far spindle trim collar")
OWN={**dict.fromkeys(PLATES.values(),WOOD),**dict.fromkeys(CORE.values(),WOOD),
     **dict.fromkeys(NUT.values(),CARBON),**dict.fromkeys(PINS.values(),BRONZE),
     **dict.fromkeys(SCREWS,CARBON),**dict.fromkeys(GRIPS,HANDLE_W),**dict.fromkeys(FERRULES,BRONZE)}
RING={*NUT.values(),*FERRULES}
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


def uv(d,tag=0):
    p,f,u=d;P=p[np.asarray(f,int)]
    if tag==1:
        U=.5+(P[:,:,1]+.69*P[:,:,0])/321.;V=.5+(P[:,:,2]+.24*P[:,:,0]-27.)/82.
    elif tag==2:
        U=.5+(P[:,:,0]+.18*P[:,:,1])/216.;V=.5+(P[:,:,1]+.72*P[:,:,2]-16.)/132.
    else:
        U=.5+P[:,:,0]/263.;V=.5+(P[:,:,1]+.41*(P[:,:,2]-25.))/142.
    return p,f,np.stack((U,V),axis=-1).reshape(-1,2)

def jaw_width(x):
    return np.interp(x,[-94.67,-85.60,-41.21,-24.89,-4.29,46.61,63.18,83.52,90.38],
       [8.88,11.62,11.62,11.78,12.52,12.68,12.44,11.97,9.17])

def edge_cell(xa,xb,z,b,side,cx):
    # Each rectangle side has equal angular rather than linear sampling.
    # The shared x-divider bisects both spindles, making each side's vertical sampling identical.
    t=np.arange(32)/32.
    c=YY[side]
    w=jaw_width(xa)-b;v=jaw_width(xb)-b
    A0=math.atan2(xa-cx,w);A1=math.atan2(xb-cx,v)
    def xr(phi):
        xa0=np.full(len(phi),xa);xb0=np.full(len(phi),xb)
        for i in range(36):
            q=(xa0+xb0)*.5
            k=np.arctan2(q-cx,jaw_width(q)-b)<phi
            xa0=np.where(k,q,xa0);xb0=np.where(k,xb0,q)
        q=(xa0+xb0)*.5
        q[0]=xa if phi[0]==A0 else xb
        return q
    a=xr(A0+(A1-A0)*t);e=xr(A1-(A1-A0)*t)
    d=xb-cx;f=cx-xa
    y=d*np.tan((-1.+2.*t)*math.atan2(v,d))
    u=f*np.tan((1.-2.*t)*math.atan2(w,f))
    q=np.r_[np.c_[a,c-jaw_width(a)+b],np.c_[np.full(len(t),xb),c+y],
            np.c_[e,c+jaw_width(e)-b],np.c_[np.full(len(t),xa),c+u]]
    return np.c_[q,np.full(len(q),z)]

def plate(j,h):
    C=Stitch();B=(-94.67,.5*(XX[0]+XX[1]),90.38)
    zs=(.023,.38,.98,1.93,12.964,13.82,14.3,14.51) if h==0 else (39.17,39.41,39.97,40.62,51.72,52.49,52.88,53.19)
    bs=(.81,.37,.13,0.,0.,.21,.46,.87)
    for k in range(2):
        L=[edge_cell(B[k]+(b if k==0 else 0.),B[k+1]-(b if k==1 else 0.),z,b,j,XX[k]) for z,b in zip(zs,bs)]
        e=np.asarray([XX[k],YY[j]])
        V=L[0][:,:2]-e;V/=np.linalg.norm(V,axis=1,keepdims=True)
        def inner(z,r):
            return np.c_[e+V*r,np.full(len(V),z)]
        M=[inner(z,r) for z,r in ((zs[0],5.535),(zs[0]+.43,5.224),(zs[-1]-.44,5.224),(zs[-1],5.526))]
        C.join(L[0],M[0]);C.join(M[-1],L[-1])
        for p,q in zip(M[:-1],M[1:]):C.join(p,q)
        idx=list(range(0,32))+list(range(64,96))+(list(range(96,128)) if k==0 else list(range(32,64)))
        for p,q in zip(L[:-1],L[1:]):
            for i in idx:
                u=(i+1)%len(p);C.face(p[i],p[u],q[u]);C.face(p[i],q[u],q[i])
    return uv(C.data())

def jaw_core(j,k):
    c=YY[j]
    X=((-94.1,-23.52),(12.87,24.58),(65.81,89.62))[k]
    sq=[]
    for a,(zz,w) in enumerate(((11.98,1.1),(13.48,.41),(15.21,.0),(36.18,.0),
        (39.68,.41),(41.67,1.1))):
        x0,x1=X[0]+w*.67,X[1]-w*.67
        n=np.linspace(x0,x1,60,endpoint=False)
        m=np.linspace(x1,x0,60,endpoint=False)
        t=np.arange(28)/28.
        R=np.r_[np.c_[n,c-jaw_width(n)+w],np.c_[np.full(len(t),x1),c+(t*2.-1.)*(jaw_width(x1)-w)],
          np.c_[m,c+jaw_width(m)-w],np.c_[np.full(len(t),x0),c+(1.-t*2.)*(jaw_width(x0)-w)]]
        sq.append(np.c_[R,np.full(len(R),zz)])
    return uv(loft(sq))

def yl(x,y,r,z=Z0,mode=0):
    q=np.asarray(r)
    V=DN*(q if q.ndim==0 else q[:,None])
    return np.c_[x+V[:,0],np.full(len(V),y),z+V[:,1]*(1. if mode==0 else 1.038)]

def phase(y,theta,k,j):
    hand=(2*j-1)*(1 if k==0 else -1)
    return (theta/math.tau-hand*y/PITCH+.071*(k+1.))%1.

def flank(t):
    # Softened trapezoidal arc, same on bore and spindle with genuinely opposed helical leads.
    return np.interp(t,[0.,.17,.31,.66,.80,1.],
        [0.,0.,1.,1.,0.,0.])

def range_y(a,b,step=.224):
    n=math.ceil((b-a)/step)
    return np.linspace(a,b,n+1)

def sigma(j):
    return -1 if j==0 else 1

def screw(k):
    x=XX[k];s=sigma(k)
    lo,hi=(-105.71,51.51) if k==0 else (-51.51,105.71)
    L=[]
    for y in range_y(lo,hi):
        smooth=np.clip((abs(y)-9.18)/4.23,0.,1.)*np.clip((55.2-abs(y))/1.52,0.,1.)
        base=3.68+.15*(1.-smooth)
        taper=np.clip(min(y-lo,hi-y)/1.43,0.,1.)
        r=(base+1.032*smooth*flank(phase(y,AA,k,int(y>0))))*(.786+.214*taper)
        L.append(yl(x,y,r))
    return uv(loft(L),2)

def barrel(j,k):
    x=XX[k];yc=YY[j]
    L=[]
    for q,r in ((-11.25,7.52),(-10.93,7.95),(-10.17,8.18),(-7.77,8.26),(0.,8.36),
        (7.77,8.26),(10.17,8.18),(10.93,7.95),(11.25,7.52)):
        L.append(yl(x,yc+q,r,mode=1))
    for q in range_y(-11.25,11.25)[::-1]:
        y=yc+q
        r=3.68+1.032*flank(phase(y,AA,k,j))+.267+.455*np.clip((abs(q)-10.1)/1.15,0.,1.)
        L.append(yl(x,y,r))
    return uv(loft(L,True),2)

def journal(j,k,h):
    x=XX[k];y=YY[j]
    seq=((5.878,4.79),(6.65,5.30),(8.36,5.55),(10.482,5.54),(11.11,5.23),(11.51,4.93),
       (26.10,4.93),(26.20,5.74),(26.59,6.15),(27.32,6.16),(27.66,5.75),(27.82,5.23)) if h else (
       (5.878,4.79),(6.65,5.30),(8.36,5.55),(10.482,5.54),(11.11,5.23),(11.51,4.93),
       (27.09,4.93),(27.14,5.74),(27.32,6.13),(27.90,6.15),(28.31,5.70))
    # The journal rides in the bored cheek; exterior flange remains separate from the shader's edge.
    P=[]
    for v,r in seq:
        z=Z0+sigma(h)*v
        P.append(np.c_[np.asarray([x,y])+DN*r,np.full(len(DN),z)])
    return uv(loft(P),2)

def grip(k):
    x=XX[k];s=sigma(k)
    rows=((61.44,5.21),(62.21,6.63),(63.69,7.68),(66.28,7.81),(70.19,7.43),
      (72.9,7.35),(74.8,8.38),(77.78,9.52),(81.34,10.62),(86.19,11.06),
      (91.97,11.14),(98.14,10.73),(104.19,10.39),(110.77,10.46),(115.78,9.99),
      (119.98,8.54),(123.24,6.54),(125.36,4.38),(126.32,2.4))
    return uv(loft([yl(x,s*a,r*(1.+.035*np.cos(8*AA)*np.clip((a-70.)/10.,0.,1.)*np.clip((125.-a)/7.5,0.,1.))) for a,r in rows]),1)

def ferrule(k):
    s=sigma(k);x=XX[k]
    P=((60.13,5.29),(60.45,6.39),(61.39,7.16),(62.64,7.28),(64.14,7.39),(65.09,7.37),
       (65.82,7.09),(65.82,5.13),(60.13,5.04))
    return uv(loft([yl(x,s*a,r) for a,r in P],True),1)

def parts():
    return {**{n:plate(*k) for k,n in PLATES.items()},**{n:jaw_core(*k) for k,n in CORE.items()},
       **{n:barrel(*k) for k,n in NUT.items()},**{n:journal(*k) for k,n in PINS.items()},
       **{n:screw(k) for k,n in enumerate(SCREWS)},**{n:grip(k) for k,n in enumerate(GRIPS)},
       **{n:ferrule(k) for k,n in enumerate(FERRULES)}}

def material_set(out):
    rng=np.random.default_rng(492627);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,17);b=lattice(rng,87);c=lattice(rng,237);d=lattice(rng,673)
    growth=np.cos(math.tau*(79.*V+.57*a+.17*b+.42*np.cos(math.tau*(U*.9+V*.37))))
    pores=np.cos(math.tau*(144.*V+.31*a+.42*b))
    brushed=np.cos(math.tau*(129.*U+.59*a+.12*b))
    vals=(
      (WOOD,(.498,.322,.179),.559,.113*growth+.034*pores+.063*a+.044*d,.0098*growth+.0101*pores+.0082*d,.013),
      (HANDLE_W,(.373,.154,.095),.580,.115*growth+.045*pores+.048*a+.052*d,.0087*growth+.0119*pores+.0112*d,.014),
      (CARBON,(.186,.176,.149),.475,.067*a+.041*b+.054*brushed+.047*d,.0051*brushed+.0089*d,.698))
    M={}
    for n,col,r,f,h,m in vals:
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        o=material(out,n,C,r+.027*a+.047*c,h,438.)
        o.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=m
        M[n]=o
    M[BRONZE]=solid(BRONZE,(.427,.263,.134),.508,.609)
    return M


def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Fable Handscrew authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household adjustable wooden handscrew. Bench contact fixture and alternate jaw pose are photo only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,HANDLE_W,CARBON):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-2 if o.name in PLATES.values() else 0 if o.name in RING else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.




def e(a):
    return np.asarray([math.cos(a),0.,math.sin(a)])

def ep(a):
    return np.asarray([math.cos(a),math.sin(a),0.])

def position(k,y):
    return np.asarray([XX[k],y,Z0])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual ray missed "+n+" "+str(np.round(p,3)))
        return q
    r=[];thru=0;g=[];bounds=[];threads=[];support=[]
    for j in range(2):
        for k in range(2):
            c=position(k,YY[j])
            for h in range(2):
                n=PLATES[j,h];pin=PINS[j,k,h]
                for z in ((5.93,8.91,12.36) if h==0 else (42.34,47.68,49.25)):
                    p=np.asarray([*c[:2],z])
                    for i in range(43):
                        d=ep((i+.331)*math.tau/43.)
                        r.append(float((must(n,p,d,7.)-must(pin,p,d,7.))@d))
                z0=-5.1 if h==0 else 37.83;z1=16. if h==0 else 54.13
                for i in range(31):
                    a=(i+.19)*math.tau/31.;p=np.r_[c[:2],z0]+4.57*ep(a)
                    if hit(n,p,UP,z1-z0) is not None:
                        raise ValueError("Actual jaw cheek has a blocked journal bore")
                    thru+=1
                p=np.r_[c[:2],Z0+9.4*sigma(h)]
                y=must(pin,p,ep(.318),7.)
                support.append(float(np.linalg.norm(y[:2]-p[:2])))
            nu=NUT[j,k];sc=SCREWS[k]
            angles=np.linspace(.03,math.tau+.03,30,endpoint=False)
            for y in np.linspace(YY[j]-8.2,YY[j]+8.15,16):
                for a in angles:
                    p=position(k,y);d=e(a)
                    b=float((must(nu,p,d,8.)-p)@d)
                    v=float((must(sc,p,d,8.)-p)@d)
                    g.append(b-v)
                    bounds.append(v)
            for i in range(69):
                a=(i+.33)*math.tau/69.
                p=position(k,YY[j]-12.1)+3.45*e(a)
                if hit(nu,p,YAX,24.2) is not None:
                    raise ValueError("An actual swivel nut has a closed screw bore")
                threads.append(1)
            for i in range(15):
                a=(i+.49)*math.tau/15.
                u=position(k,YY[j]+.125)
                t=must(sc,u,e(a),8.)
                v=must(sc,u+PITCH*YAX,e(a),8.)
                if abs(np.linalg.norm(t-u)-np.linalg.norm(v-u-PITCH*YAX))>.065:
                    raise ValueError("Actual spindle shell lost its repeat lead")
    if not .276<min(r)<=max(r)<.302 or not .119<min(g)<=max(g)<.425:
        raise ValueError(f"Journal or helical channel fit failed: {min(r),max(r),min(g),max(g)}")
    if not 3.675<min(bounds)<3.689 or not 4.693<max(bounds)<4.723 or min(support)<5.47:
        raise ValueError("Actual cut thread peaks or retaining shoulder missing")
    return dict(hollow_cheek_bearing_rays=thru,true_swivel_journal_fit_rays=len(r),journal_radial_relief_mm=[min(r),max(r)],
       threaded_barrel_open_bore_rays=len(threads),actual_helical_nut_fit_probes=len(g),
       independent_pitch_rays=60,helical_clearance_mm=[min(g),max(g)],verified_spindle_peak_root_mm=[min(bounds),max(bounds)],
       display_only=True,load_or_tightening_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The two adjustable jaws and separate spindle assembly are incomplete")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 185.00<E[0]<185.12 or not 252.60<E[1]<252.70 or not 55.80<E[2]<56.25:
        raise ValueError(f"Original handscrew extent mismatch {E}")
    print("H492 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def tf(d,T,R=None):
    p,f,u=d
    return (p if R is None else p@R.T)+np.asarray(T),f,u

def around(d,c,R,T=None):
    c=np.asarray(c)
    return tf(d,c-c@R.T+(0. if T is None else np.asarray(T)),R)

def jaw_rotation(j,q):
    a=sigma(j)*q;c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,-s,0.],[s,c,0.],[0.,0.,1.]])

def move(j,k,q):
    return np.asarray([(XX[k]-X0)*(math.cos(q)-1.),sigma(j)*(XX[k]-X0)*math.sin(q),0.])

def spin_rotation(k,q):
    a=-(1 if k==0 else -1)*(XX[k]-X0)*math.sin(q)*math.tau/PITCH
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,0.,-s],[0.,1.,0.],[s,0.,c]])

def clamp_pose(P,q=0.):
    U={}
    for table in (PLATES,CORE):
        for (j,h),n in table.items():U[n]=around(P[n],(X0,YY[j],0.),jaw_rotation(j,q))
    for table in (NUT,PINS):
        for t,n in table.items():U[n]=tf(P[n],move(*t[:2],q))
    for grp in (SCREWS,GRIPS,FERRULES):
        for k,n in enumerate(grp):
            U[n]=around(P[n],(XX[k],0.,Z0),spin_rotation(k,q),move(0,k,q)*[1.,0.,0.])
    return U

def sample_fixture(z0,z1):
    a=np.linspace(-88.31,-47.49,43,endpoint=False)
    b=np.linspace(-47.49,-88.31,43,endpoint=False)
    def h(x):
        # Resolve the actual tapered wooden cheek contour in the turned photograph pose.
        x=np.asarray(x);l=np.full_like(x,-94.7);r=np.full_like(x,-36.0)
        c,t=math.cos(AX),math.sin(AX)
        for j in range(38):
            q=(l+r)*.5
            inside=X0+c*(q-X0)+t*jaw_width(q)<x
            l=np.where(inside,q,l);r=np.where(inside,r,q)
        q=(l+r)*.5
        return YY[1]+t*(q-X0)-c*jaw_width(q)-.312
    L=np.r_[np.c_[a,-h(a)],np.c_[np.full(26,-47.49),h(-47.49)*(-1.+2.*np.arange(26)/26.)],
       np.c_[b,h(b)],np.c_[np.full(26,-88.31),h(-88.31)*(1.-2.*np.arange(26)/26.)]]
    p=L.mean(0)
    return uv(loft([np.c_[p+(L-p)*k,np.full(len(L),z)] for z,k in (
       (z0,.977),(z0+.295,1.),(z1-.295,1.),(z1,.977))]))

def stage_data(v,P):
    a=AX if v in ("angle","bench") else 0.
    G=clamp_pose(P,a)
    Z=ORIGIN_Z-min(q[0][:,2].min() for q in G.values())
    if v=="joints":
        G[PLATES[1,1]]=tf(G[PLATES[1,1]],(7.54,15.19,24.12))
        for k in range(2):G[PINS[1,k,1]]=tf(G[PINS[1,k,1]],(3.83,7.74,15.49))
    Q={n:(tf(d,(0.,0.,Z)),OWN[n]) for n,d in G.items()}
    if v=="bench":
        Q["Photo only tapered oak lower coupon"]=(tf(sample_fixture(10.48,24.88),(0.,0.,Z)),"FixtureOak")
        Q["Photo only tapered walnut upper coupon"]=(tf(sample_fixture(24.95,37.18),(0.,0.,Z)),"FixtureWalnut")
    return Q

VIEWS={
    "hero":((-.157,-.363,.483),(-.010,-.001,.028),.388,4,5),
    "joints":((-.246,-.182,.413),(.004,.013,.039),.348,4,5),
    "angle":((.069,.064,.554),(-.013,.002,.025),.390,4,5),
    "bench":((-.188,-.406,.388),(-.013,-.002,.023),.400,4,5)
}
def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="bench":
        Q["FixtureOak"]=solid("Photo only pale red oak wedge sample",(.525,.351,.211),.642)
        Q["FixtureWalnut"]=solid("Photo only warm walnut wedge sample",(.288,.165,.089),.654)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.346,-.344,.403),56.6,.313,.361,(1.,.882,.751),(-.029,-.020,.033)),
      ((.402,-.100,.362),29.5,.227,.299,(.865,.931,1.),(.011,-.001,.031)),
      ((.006,.305,.348),48.8,.321,.379,(1.,.926,.774),(-.001,.014,.032)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.132,.149,.145,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.324
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.165,.188,.193,1.)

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
