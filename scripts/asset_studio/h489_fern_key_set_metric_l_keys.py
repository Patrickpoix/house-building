"""H489 / Fern Key Set, original metric household hex L-key set in a pull-through organizer.
Seven separate across-flat keys, proper real six-sided profiles, softly tapered long tips and a real open-bore labeled dock.
Category context only: https://www.wera.de/en/tools/950-7-hex-plus-1-l-key-set-metric-chrome-plated
One category, not counted by sizes. No torque, material treatment, manufacture, fit certification or operation safety claim.
The demonstration furniture fastener is a photo fixture only.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|dock|ends|use [width] [samples]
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

ASSET="H489"
SS=(2.,2.5,3.,4.,5.,6.,8.)
YY=(-34.61,-24.01,-13.74,-2.85,8.76,21.48,34.91)
BORE=(-42.2,-29.45,-18.80,-8.52,2.51,15.11,28.23,44.55)
LX=(56.3,63.3,73.5,86.71,100.92,117.26,135.43)
SH=(12.11,14.821,18.69,23.37,28.20,31.45,36.60)
ZAX=14.48
UP=np.asarray([0.,0.,1.])
YZ=np.asarray([0.,1.,0.])
XAX=np.asarray([1.,0.,0.])
A=np.arange(96)*math.tau/96.
RACK="01 Actual seven round bore olive key dock"
BASE="02 Solid honey maple lower organizer shoe"
KEYS=tuple(f"Key {s:g} mm continuous six flat L shape" for s in SS)
BANDS=tuple(f"Coded subdued band {s:g} mm" for s in SS)
OLIVE="Fine olive polymer dock"
STEEL="Neutral warm black oxide brush texture"
WOOD="Oat maple base softly oiled"
PAPRIKA="Muted paprika formed collar"
SAGE="Faded fern formed collar"
SAND="Warm blonde formed collar"
OWN={RACK:OLIVE,BASE:WOOD,**dict.fromkeys(KEYS,STEEL),**{n:(PAPRIKA,SAGE,SAND)[i%3] for i,n in enumerate(BANDS)}}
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


def uv(d,mode=0):
    p,f,u=d;C=p[np.asarray(f)]
    if mode:
        W=.5+np.stack(((C[:,:,0]+20.)/33.,C[:,:,1]/111.),axis=-1)
    else:
        W=.5+np.stack((C[:,:,0]/241.,(C[:,:,1]+.221*C[:,:,2])/117.),axis=-1)
    return p,f,W.reshape(-1,2)

def hx(s):
    a=math.pi/6.+np.arange(6)*math.tau/6.
    P=s/np.sqrt(3.)*np.c_[np.cos(a),np.sin(a)]
    return np.asarray([[p*.933+q*.067,p*.933+r*.067] for p,q,r in zip(P,np.roll(P,1,axis=0),
                       np.roll(P,-1,axis=0))]).reshape(-1,2)

def key_x(i):
    x=-42.83-3.02*i;R=4.39+SS[i]*1.365
    return x,R

def key(i):
    s=SS[i];y=YY[i];x,R=key_x(i);a=LX[i]
    H=hx(s);Q=[]
    def add(p,u,w=1.):
        N=np.cross(u,YZ)
        Q.append(np.asarray(p)+w*(H[:,0,None]*YZ[None,:]+H[:,1,None]*N[None,:]))
    T=ZAX+R+SH[i]
    for z,w in ((T,.841),(T-.145*s,.943),(T-.291*s,1.),(T-.432*s,1.),(ZAX+R+.82,1.),(ZAX+R,1.)):
        add((x,y,z),-UP,w)
    for t in np.linspace(0.,math.pi/2.,42)[1:]:
        add((x+R-R*math.cos(t),y,ZAX+R-R*math.sin(t)),(math.sin(t),0.,-math.cos(t)))
    o=x+R
    for u,w in ((1.08,1.),(a*.35,1.),(a*.76,1.),(a-1.34*s,1.),(a-.812*s,.947),(a-.637*s,.815),
       (a-.483*s,.763),(a-.352*s,.924),(a-.236*s,1.003),(a-.117*s,.893),(a-.031*s,.742),(a,.519)):
        add((o+u,y,ZAX),XAX,w)
    return uv(loft(Q))

def holders_radius(i):return SS[i]/math.sqrt(3.)+.217

def boundary(a,b,l,u,x):
    t=np.arange(25)/25.
    P=np.r_[np.c_[a+(b-a)*t,np.full(len(t),l)],np.c_[np.full(len(t),b),l+(u-l)*t],
        np.c_[b-(b-a)*t,np.full(len(t),u)],np.c_[np.full(len(t),a),u-(u-l)*t]]
    return np.c_[np.full(len(P),x),P]

def rack():
    C=Stitch()
    for i,(a,b) in enumerate(zip(BORE[:-1],BORE[1:])):
        Q=[];P=[]
        for n,(x,q) in enumerate(((-19.84,.77),(-19.29,.29),(-18.19,0.),(-5.82,0.),(-4.72,.26),(-4.13,.77))):
            ap=a+q if i==0 else a;bp=b-q if i==len(SS)-1 else b
            T=boundary(ap,bp,3.68+q,24.86-q,x);Q.append(T)
        for y,C0 in zip((YY[i],YY[i]),(Q[0],Q[-1])):
            L=C0[:,1:]-[y,ZAX];d=L/np.linalg.norm(L,axis=1,keepdims=True)
            E=np.c_[C0[:,0],np.asarray([y,ZAX])+(holders_radius(i)+.415)*d];C.join(C0,E);P.append((E,d))
        V=[P[0][0]]
        for x,q in ((-18.92,.0),(-5.04,.0)):
            d=P[0][1]
            V.append(np.c_[np.full(len(d),x),np.asarray([YY[i],ZAX])+holders_radius(i)*d])
        # Keep polar rays registered across the two ends of a given bore.
        V.append(np.c_[P[-1][0][:,0],np.asarray([YY[i],ZAX])+(holders_radius(i)+.415)*P[0][1]])
        if not np.allclose(P[-1][0],V[-1],atol=1.e-8):raise ValueError("Bore direction must be identical at both clip shoulders")
        for v,w in zip(V[:-1],V[1:]):C.join(v,w)
        for q,w in zip(Q[:-1],Q[1:]):
            for j in list(range(0,25))+list(range(50,75))+(list(range(75,100)) if i==0 else [])+(list(range(25,50)) if i==len(SS)-1 else []):
               k=(j+1)%len(q);C.face(q[j],q[k],w[k]);C.face(q[j],w[k],w[j])
    return uv(C.data(),1)

def rr(w,h,r,z,x=0.,y=0.):
    Q=[]
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=j*math.pi/2.+np.linspace(0.,math.pi/2.,24)
        Q.extend(np.c_[x+a*(w-r)+r*np.cos(t),y+b*(h-r)+r*np.sin(t),np.full(len(t),z)])
    return np.asarray(Q)

def base():
    P=((1.73,16.18,44.77,7.34),(1.85,17.87,46.56,8.16),(2.31,18.43,47.20,8.32),
       (3.22,18.80,47.77,8.47),(4.59,18.67,47.66,8.38),(5.01,18.10,47.01,8.10))
    return uv(loft([rr(w,h,r,z,-11.94,1.18) for z,w,h,r in P]))

def band(i):
    y=YY[i];s=SS[i];R=s/math.sqrt(3.)
    P=((-28.65,R+.126),(-28.51,R+.307),(-28.02,R+.47),(-24.51,R+.47),(-24.16,R+.31),
        (-23.95,R+.131),(-23.95,R+.033),(-28.65,R+.033))
    return uv(loft([np.c_[np.full(len(A),x),y+r*np.cos(A),ZAX+r*np.sin(A)] for x,r in P],True))

def parts():
    return {RACK:rack(),BASE:base(),**{n:key(i) for i,n in enumerate(KEYS)},**{n:band(i) for i,n in enumerate(BANDS)}}

GLYPH={
 "2":("111","001","111","100","111"),"3":("111","001","111","001","111"),
 "4":("101","101","111","001","001"),"5":("111","100","111","001","111"),
 "6":("111","100","111","101","111"),"8":("111","101","111","101","111"),
 ".":("0","0","0","0","1")
}

def label_mask(U,V):
    x=(U-.5)*33.-20.;y=(V-.5)*111.;K=np.zeros_like(x)
    for s,c in zip(SS,YY):
        a=f"{s:g}";w=sum(len(GLYPH[m][0])+1 for m in a)-1
        l=c-w*.61/2.
        for m in a:
            W=GLYPH[m]
            for j,row in enumerate(W):
                for i,k in enumerate(row):
                    if k!="1":continue
                    a0=np.clip((.303-abs(y-(l+.61*i+.31)))*43.,0.,1.)
                    b=np.clip((.31-abs(x-(-12.98+.62*j)))*43.,0.,1.)
                    K=np.maximum(K,a0*b)
            l+=.61*(len(W[0])+1)
    return K

def material_set(out):
    rng=np.random.default_rng(489237);u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u);a=lattice(rng,17);b=lattice(rng,89);c=lattice(rng,265);d=lattice(rng,707)
    w=np.cos(math.tau*(91.*V+.62*a+.21*np.cos(3.83*U)))
    l=label_mask(U,V)
    M={}
    for n,col,r,f,h,metal in (
       (OLIVE,(.209,.302,.168),.630,.049*a+.061*b+.073*c+.042*d,.0092*b+.0115*c+.0103*d,.029),
       (STEEL,(.227,.225,.197),.458,.052*a+.047*b+.072*w+.051*d,.0087*w+.0075*d,.691),
       (WOOD,(.467,.276,.139),.565,.132*w+.061*a+.055*b+.047*c,.0092*w+.0074*b+.0094*c,.033)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        if n==OLIVE:K=K*(1.-.91*l[...,None])+np.asarray([.751,.641,.437],np.float32)*.83*l[...,None]
        m=material(out,n,K,r+.035*a+.041*c,h,491.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=metal;M[n]=m
    M[PAPRIKA]=solid(PAPRIKA,(.423,.179,.116),.637)
    M[SAGE]=solid(SAGE,(.291,.369,.179),.651)
    M[SAND]=solid(SAND,(.535,.353,.168),.628)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Fern Key Set authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Household metric L key set. Inert furniture fastener and assembly demonstration are photo-only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (OLIVE,STEEL,WOOD):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=-12 if o.name==RACK else 0 if o.name in BANDS else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def xyz(a,r,z):
    return np.asarray([r*math.cos(a),r*math.sin(a),z])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    shafts=[];gaps=[];openers=[];ends=[]
    for i,n in enumerate(KEYS):
        y=YY[i];s=SS[i];x0,r=key_x(i)
        for x in (-17.33,-11.28,-6.17):
            for j in range(6):
                a=j*math.tau/6.;d=np.asarray([0.,math.cos(a),math.sin(a)])
                p=np.asarray([x,y,ZAX]);v=hit(n,p,d,7.0)
                k=hit(RACK,p,d,7.0)
                if v is None or k is None or abs((v-p)@d-.5*s)>.004:
                    raise ValueError("The long actual six flats are missing or cannot fit storage")
                shafts.append(float(2.*((v-p)@d)))
                gaps.append(float((k-v)@d))
        for j in range(19):
            a=(j+.041)*math.tau/19.;rr=min(1.47,.46*s)
            p=np.asarray([-21.2,y+rr*math.cos(a),ZAX+rr*math.sin(a)])
            if hit(RACK,p,XAX,20.5) is not None:raise ValueError("The actual storage opening is obstructed")
            openers.append(1)
        T=ZAX+r+SH[i]
        for j in range(6):
            t=j*math.tau/6.;d=np.asarray([math.sin(t),math.cos(t),0.])
            q=np.asarray([x0,y,T-.62*s]);a=hit(n,q,d,8.9)
            if a is None or abs(float((a-q)@d)-.5*s)>.004:
                raise ValueError("The genuine short across-flats drive end disappeared")
            ends.append(float(2.*((a-q)@d)))
        p=np.asarray([x0+r+LX[i]+4.2,y,ZAX])
        a=hit(n,p,-XAX,7.1)
        if a is None or abs(a[0]-(x0+r+LX[i]))>.004:raise ValueError("Round beveled long end changed extent")
    if not .252<min(gaps)<max(gaps)<.946:
        raise ValueError(f"The actual key retention case lost positive geometrical bore relief: {min(gaps),max(gaps)}")
    return dict(actual_organized_sizes=len(SS),real_long_across_flat_probes=len(shafts),
      real_short_across_flat_probes=len(ends),storage_through_bore_rays=len(openers),
      actual_rack_clearance_mm=[min(gaps),max(gaps)],machining_torque_and_service_performance_simulated=False)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("The complete seven-size set, one category, lost an editable piece")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 154.21<E[0]<156.96 or not 95.48<E[1]<95.61 or not 64.45<E[2]<64.78:
        raise ValueError(f"Original nested L key set extent changed: {E}")
    print("H489 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def transform(q,T,R=None):
    p,f,u=q
    return (p if R is None else p@R.T)+np.asarray(T),f,u

FCX=13.49
FCY=-94.31

def screw():
    C0=hx(5.234)[:,[1,0]]
    q=C0/np.linalg.norm(C0,axis=1,keepdims=True)
    T=[]
    for z,r in ((6.92,5.02),(7.41,5.31),(12.18,5.34),(13.59,6.67),(14.26,7.04),
                (19.58,7.08),(20.42,6.68),(20.76,6.12)):
        T.append(np.c_[q*r+[FCX,FCY],np.full(len(q),z)])
    T.extend([np.c_[C0*s+[FCX,FCY],np.full(len(q),z)] for s,z in ((1.156,20.76),(1.04,20.34),(1.,19.88),(1.,13.24),(.94,12.57))])
    return uv(loft(T))

def witness_block():
    Q=((2.19,26.28,19.34,4.16),(2.47,26.88,19.96,4.54),(3.39,27.19,20.39,4.71),
        (11.98,27.19,20.39,4.71),(13.49,26.84,19.98,4.52),(14.10,25.83,19.13,4.13))
    return uv(loft([rr(w,h,r,z,FCX,FCY) for z,w,h,r in Q]))

def use_transform(d):
    i=4;xx,r=key_x(i);z=ZAX+r+SH[i]
    return transform(d,(FCX-xx,FCY+YY[i],13.841+z),np.diag([1.,-1.,-1.]))

def stage_data(v,P):
    Q={}
    for n,d in P.items():
        if v=="dock":
            for i,T in ((1,(-24.6,-54.1,3.19)),(4,(-30.8,-82.7,4.27))):
                if n in (KEYS[i],BANDS[i]):d=transform(d,T)
        if v=="ends" and n in (KEYS[6],BANDS[6],KEYS[4],BANDS[4]):
            d=transform(d,(-19.3,-62.8 if n in (KEYS[6],BANDS[6]) else -52.7,6.31))
        if v=="use":
            d=use_transform(d) if n in (KEYS[4],BANDS[4]) else transform(d,(-49.5,9.83,0.))
        Q[n]=(d,OWN[n])
    if v=="use":
        Q["Inert demonstration maple panel"]=(witness_block(),"FixtureWood")
        Q["Inert demonstration recessed hex head"]=(screw(),"FixtureMetal")
    return Q

VIEWS={
    "hero":((-.246,-.331,.292),(.001,.000,.024),.221,4,5),
    "dock":((-.262,-.381,.319),(-.009,-.041,.023),.242,4,5),
    "ends":((.247,-.244,.154),(.047,-.025,.016),.143,3,4),
    "use":((.143,-.398,.311),(.006,-.038,.045),.307,4,5)
}
def stage(s,v):
    if v=="hero":return
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="use":
        Q["FixtureWood"]=solid("Photo only furniture-toned inert demonstration block",(.392,.235,.131),.705)
        Q["FixtureMetal"]=solid("Photo only chamfered inert demonstration fastener",(.451,.319,.166),.443,.569)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,k) in stage_data(v,parts()).items():mesh("Photo only "+v+" "+n,d,Q[k])

def lights(s,v):
    L=(
      ((-.395,-.364,.392),58.6,.304,.415,(1.,.897,.748),(-.029,-.012,.027)),
      ((.431,-.145,.332),23.7,.239,.315,(.907,.945,1.),(.018,-.003,.026)),
      ((.037,.293,.330),53.6,.313,.409,(.965,.966,.832),(-.010,.002,.029)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.126,.136,.122,1.);B["Strength"].default_value=.292
    s.view_settings.exposure=-.276
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.232,.216,.180,1.)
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
