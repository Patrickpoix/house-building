"""H446 / Alder Ledger, an original two-upper/five-lower Chinese-style framed desk abacus.
The historical two/five layout is documented by UNESCO and the Smithsonian. Original geometry and
finishes; demonstration uses the simple decimal convention and parks the second upper counter.
https://ich.unesco.org/en/RL/chinese-zhusuan-knowledge-and-practices-of-mathematical-calculation-through-the-abacus-00853
https://americanhistory.si.edu/collections/object-groups/the-abacus-the-numeral-frame-and-counters/the-chinese-abacus
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use [px] [spp]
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
from lookdev import load,orient,studio


def lattice(U,V,nx,ny,seed):
    """Deterministic periodic rectangular noise sampled on an existing UV grid."""
    u=np.asarray(U[0],np.float32)*nx;v=np.asarray(V[:,0],np.float32)*ny
    x=np.floor(u).astype(np.int32);y=np.floor(v).astype(np.int32)
    a=(u-x).astype(np.float32);b=(v-y).astype(np.float32)
    a=a*a*(3.-2.*a);b=b*b*(3.-2.*b)
    n=np.random.default_rng(seed).standard_normal((ny,nx),dtype=np.float32)
    row=n[:,x%nx]*(1.-a)+n[:,(x+1)%nx]*a
    return row[y%ny]*(1.-b[:,None])+row[(y+1)%ny]*b[:,None]

ASSET="H446"
PITCH=20.90
X=tuple(PITCH*(j-6) for j in range(13))
Z=11.85
BEAM=(11.13,20.19)
ENDL=-52.49
ENDU=52.59
THICK=8.08
STEP=8.28
GAP=.165
ROD_RADIUS=1.369
ARCHIVE="3705928146305"
DEMO="0000000004242"
RAILS=("01 Lower alder frame crossmember","02 Upper alder frame crossmember")
BEVEL=("03 Left frame stile","04 Right frame stile")
CENTER="05 Smoked reckoning beam"
RODS=tuple(f"R{j+1:02d} Continuous brass shaft" for j in range(13))
MARK=tuple(f"M{j+1:02d} Beveled place marker" for j in (0,3,6,9,12))
FEET=tuple(f"F{j+1} Soft inset underside foot" for j in range(4))
OX="Toasted alder oil finish"
DARK="Smoked ash reckoning beam"
UP="Burnished dark cherry wood bead"
MAPLE="Light maple bead"
OLIVE="Muted sage stained hardwood bead"
BRASS="Warm brushed brass"
INK="Dark copper inset counting dots"
PAD="Dark olive high grip foot"
OWN={**{k:OX for k in (*RAILS,*BEVEL)},CENTER:DARK,
     **{k:BRASS for k in RODS},**{k:INK for k in MARK},**{k:PAD for k in FEET}}

def bead_name(j,upper,k):
    return f"B{j+1:02d} {'Upper' if upper else 'Lower'} counter {k+1}"

for j in range(13):
    for upper,n in ((True,2),(False,5)):
        for k in range(n):OWN[bead_name(j,upper,k)]=UP if upper else (OLIVE if j in (0,3,6,9,12) else MAPLE)

class Stitch:
    def __init__(self,typ="beam",center=(0,0,0)):
        self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ;self.center=center
    def face(self,*P):
        ii=[];uu=[];cx,cy,cz=self.center
        for p in P:
            q=tuple(round(float(a),8) for a in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ii.append(self.I[q]);x,y,z=q
            if self.typ=="bead":u=math.atan2(z-cz,x-cx)/math.tau+.5;v=.5+(y-cy)/8.18
            elif self.typ=="stile":u=.5+y/127.;v=.5+(x-cx)/17.4
            elif self.typ=="paper":u=.5+(x-cx)/83.;v=.5+(y-cy)/54.
            else:u=.5+x/309.;v=.5+(y-cy)/13.8
            uu.append((u,v))
        if self.typ=="bead" and max(p[0] for p in uu)-min(p[0] for p in uu)>.52:
            uu=[(u+1. if u<.5 else u,v) for u,v in uu]
        self.U.extend(uu);self.F.append(tuple(ii))
    def join(self,A,B,cycle=True):
        for j in range(len(A) if cycle else len(A)-1):
            k=(j+1)%len(A);self.face(A[j],A[k],B[k]);self.face(A[j],B[k],B[j])
    def cap(self,A,flip=False):
        c=np.mean(A,axis=0)
        for j in range(len(A)):
            k=(j+1)%len(A)
            self.face(c,A[k] if flip else A[j],A[j] if flip else A[k])
    def data(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r):
    l=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(j*math.pi/2,(j+1)*math.pi/2,16)
        l.extend(np.c_[x*(w/2-r)+r*np.cos(a),y*(h/2-r)+r*np.sin(a)])
    return np.asarray(l)

def xy(A,z):
    return np.c_[A,np.broadcast_to(z,len(A))]

def xz(A,y,x=0.,z=Z):
    return np.c_[A[:,0]+x,np.full(len(A),y),A[:,1]+z]

def loft(R,ring=False,typ="beam",center=(0,0,0)):
    b=Stitch(typ,center)
    for a,z in zip(R[:-1],R[1:]):b.join(a,z)
    if ring:b.join(R[-1],R[0])
    else:b.cap(R[0],True);b.cap(R[-1])
    return b.data()

def angles(w,h):
    a=list(np.arange(72)*math.tau/72)
    a.extend(math.atan2(z,x)%math.tau for x in (-w/2,w/2) for z in (-h/2,h/2))
    a=np.array(sorted({round(float(u),12) for u in a}))
    return np.c_[np.cos(a),np.sin(a)]

def box(A,w,h):
    return A/(np.max(abs(A)/(w/2,h/2),axis=1)[:,None])

def member(ya,yb,middle=False):
    h=15.14 if middle else 18.20
    A=angles(PITCH,h)
    P=box(A,PITCH,h)
    S=Stitch("beam",(0.,.5*(ya+yb),Z))
    Y=(ya,ya+.64,yb-.64,yb)
    H=(h-.96,h,h,h-.96)
    spec=((ya,1.75),(ya+.46,1.633),(yb-.46,1.631),(yb,1.78)) if middle else (
         (ya,1.87),(ya+.48,1.650),(yb-.48,1.648),(yb,1.86))
    for x in X:
        R=[xz(P*[1.,d/h],y,x) for y,d in zip(Y,H)]
        Q=[xz(A*r,y,x) for y,r in spec]
        S.join(R[0],Q[0]);S.join(Q[0],Q[1]);S.join(Q[1],Q[2]);S.join(Q[2],Q[3]);S.join(Q[3],R[-1])
        for i in range(len(P)):
            j=(i+1)%len(P)
            if abs(P[i,1]-P[j,1])<1.e-6 and abs(abs(P[i,1])-h/2)<1.e-6:
                for a,b in zip(R[:-1],R[1:]):
                    S.face(a[i],a[j],b[j]);S.face(a[i],b[j],b[i])
    W=PITCH*len(X)/2.
    for sign,x0 in ((-1.,X[0]),(1.,X[-1])):
        P0=P[abs(P[:,0]-sign*PITCH/2)<1.e-6]
        P0=P0[np.argsort(P0[:,1])]
        ends=[xz(P0*[1.,d/h],y,x0) for y,d in zip(Y,H)]
        specs=((sign*(W+8.36),.77,.0),(sign*(W+13.2),.63,.25)) if middle else (
            (sign*(W+6.42),1.,.0),(sign*(W+12.13),.92,.63),(sign*(W+14.6),.78,1.61))
        for x,k,delta in specs:
            Q=[np.c_[np.full(len(P0),x),np.full(len(P0),y+(delta if i<2 else -delta)),Z+P0[:,1]*(d/h)*k]
                for i,(y,d) in enumerate(zip(Y,H))]
            S.join(ends[0],Q[0],False);S.join(Q[-1],ends[-1],False)
            for a,b,c,e in zip(ends[:-1],ends[1:],Q[:-1],Q[1:]):
                for j in (0,-1):
                    S.face(a[j],b[j],e[j]);S.face(a[j],e[j],c[j])
            ends=Q
        for a,b in zip(ends[:-1],ends[1:]):S.join(a,b,False)
    return S.data()

def stile(x):
    q=[]
    for z,w,h,r in ((1.19,15.12,106.43,6.7),(1.62,16.17,109.03,7.20),(3.34,17.19,113.74,8.02),
        (18.51,17.51,113.94,8.21),(19.9,16.77,112.97,7.70),(20.79,15.29,111.61,6.99)):
        A=rr(w,h,r)+[x,0.]
        q.append(xy(A,z))
    return loft(q,False,"stile",(x,0,0))

def rod(x):
    t=np.arange(48)*math.tau/48
    unit=np.c_[np.cos(t),np.sin(t)]
    q=[]
    for y,r in ((-61.10,1.388),(-60.87,1.587),(-60.37,1.699),(-55.22,1.699),(-54.49,ROD_RADIUS),
          (54.51,ROD_RADIUS),(55.20,1.691),(60.54,1.691),(60.93,1.626),(61.12,1.404)):
        q.append(xz(unit*r,y,x))
    return loft(q)

def bead(x,y,upper):
    t=np.arange(56)*math.tau/56;A=np.c_[np.cos(t),np.sin(t)]
    spec=((-4.04,2.45),(-3.97,3.90),(-3.63,5.16),(-2.91,6.47),(-1.94,7.55),(-.85,8.53),
          (-.33,8.66),(.30,8.63),(.87,8.48),(1.96,7.54),(2.96,6.31),(3.66,5.12),(3.97,3.88),
          (4.04,2.43),(3.91,1.94),(3.51,1.751),(-3.55,1.751),(-3.92,1.938))
    if upper:
        spec=tuple((v,r if r<2.8 else r*.958) for v,r in spec)
    return loft([xz(A*r,y+v,x) for v,r in spec],True,"bead",(x,y,Z))

def place_digits(seq):
    O={}
    for j,d in enumerate(map(int,seq)):
        n=d%5
        k=d//5
        lower=[ENDL+THICK/2+GAP+i*STEP for i in range(5-n)]
        lower+=[BEAM[0]-THICK/2-GAP-i*STEP for i in reversed(range(n))]
        upper=[BEAM[1]+THICK/2+GAP] if k else []
        upper+=[ENDU-THICK/2-GAP-i*STEP for i in reversed(range(2-k))]
        for i,y in enumerate(lower):O[bead_name(j,False,i)]=(X[j],y,Z)
        for i,y in enumerate(upper):O[bead_name(j,True,i)]=(X[j],y,Z)
    return O

def pin(x):
    return loft([xy(rr(w,h,min(w,h)/2-.02)+[x,15.69],z) for w,h,z in (
          (2.77,2.38,19.28),(2.91,2.59,19.36),(2.91,2.58,19.49),(2.71,2.39,19.58))])

def foot(x,y):
    return loft([xy(rr(w,h,r)+[x,y],z) for w,h,r,z in (
         (12.86,12.28,5.22,0.),(13.28,12.65,5.37,.21),(13.27,12.64,5.34,1.50),
         (12.61,12.04,5.02,1.80))])

def parts():
    Q={RAILS[0]:member(-62.70,ENDL),RAILS[1]:member(ENDU,62.70),CENTER:member(*BEAM,True)}
    Q.update({n:stile(x) for n,x in zip(BEVEL,(-144.32,144.32))})
    Q.update({n:rod(x) for n,x in zip(RODS,X)})
    Q.update({n:pin(X[j]) for n,j in zip(MARK,(0,3,6,9,12))})
    Q.update({n:foot(x,y) for n,(x,y) in zip(FEET,((-144.14,-41.17),(-144.14,41.17),(144.14,-41.17),(144.14,41.17)))})
    for n,(x,y,z) in place_digits(ARCHIVE).items():Q[n]=bead(x,y,"Upper" in n)
    return Q

def solid(n,c,r,m=0):
    t=bpy.data.materials.new(n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    b=t.node_tree.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value=(*c,1.);b["Roughness"].default_value=r;b["Metallic"].default_value=m
    return t

def finishes(out):
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(U,V,24,113,734);b=lattice(U,V,137,384,851);c=lattice(U,V,10,57,923)
    flow=np.sin(math.tau*(20.1*V+.96*a+.62*c+.15*U))+.42*np.sin(math.tau*(47*V+.2*a+.63*c))
    th=np.sin(math.tau*(33*V+1.14*c+.24*np.sin(math.tau*U)))+.41*np.sin(math.tau*(77*V+.74*a))
    D={}
    for tag,color,rough,noise in ((OX,(.389,.222,.106),.513,flow),(DARK,(.132,.081,.048),.569,flow),
          (UP,(.228,.073,.041),.480,th),(MAPLE,(.548,.388,.204),.554,th),
          (OLIVE,(.195,.278,.165),.553,th)):
        RGB=np.array(color,np.float32)[None,None,:]*(1.+.142*noise+.071*a+.035*b)[...,None]
        if tag in (UP,MAPLE,OLIVE):
            edge=np.maximum(abs(V-.5)-.31,0)*.39
            RGB*=1.-edge[...,None]
        D[tag]=material(out,tag,RGB,rough+.032*noise+.018*b,.0087*noise+.0021*b,116.)
    for n,c,r,m in ((BRASS,(.450,.328,.146),.392,.63),(INK,(.548,.294,.123),.45,.50),
        (PAD,(.087,.115,.078),.779,0.)):D[n]=solid(n,c,r,m)
    return D

def mesh(n,d,m,soft=False,pivot=(0,0,0)):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata(((P-np.array(pivot))*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid mesh "+n)
    q.materials.append(m);q.uv_layers.new(name="Alder Ledger authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);o.location=np.array(pivot)*.001
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from project root")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    P=place_digits(ARCHIVE);M=finishes(out)
    for n,d in parts().items():
        o=mesh(n,d,M[OWN[n]],n in P or n in RODS,P.get(n,(0,0,0)))
        if n in P:
            o.lock_location=(True,False,True);o.lock_rotation=(True,True,True);o.lock_scale=(True,True,True)
            o["counter deck"]= "upper" if "Upper" in n else "lower"
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    S=[s.material for s in o.material_slots]
    if len(S)!=1 or S[0] is None or S[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material or UV "+o.name)
    if fmt=="blend" and m in (OX,DARK,UP,MAPLE,OLIVE):
        I=[n.image for n in S[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing wood finish payload")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q)
    b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not v.is_manifold for v in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    if any(not v.is_manifold or not v.is_contiguous for v in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces) or b.calc_volume(signed=True)<=0:
        raise ValueError("Physical member is not closed "+o.name)
    K=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return K,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def state_checks(M):
    O=place_digits(ARCHIVE)
    proof={}
    for example in tuple(str(k)*13 for k in range(10))+(DEMO,ARCHIVE):
        P=place_digits(example);actual=[]
        for j in range(13):
            e=0
            for u,n in ((True,2),(False,5)):
                a,b=(BEAM[1],ENDU) if u else (ENDL,BEAM[0])
                G=[]
                for k in range(n):
                    name=bead_name(j,u,k);Q,T=M[name];_,y,_=P[name];cx,cy,cz=O[name]
                    mn=Q[:,1].min()-cy+y;mx=Q[:,1].max()-cy+y
                    if mn<a+.141 or mx>b-.141:raise ValueError("Counter deck stop crossed "+name)
                    G.append((mn,mx))
                if any(v[0]-k[1]<.185 for k,v in zip(G[:-1],G[1:])):raise ValueError("Counters collide")
                # Pairwise actual end-face distances from the reckoning rail recover the represented value.
                adj=[k[0]-a if u else b-k[1] for k in (G if u else G[::-1])]
                q=0
                for i,dd in enumerate(adj):
                    if abs(dd-(GAP+i*STEP))>.076:break
                    q+=1
                e+=q*(5 if u else 1)
            actual.append(str(e))
        if "".join(actual)!=example:raise ValueError("Place-value proof disagrees with geometry "+example)
        proof[example]="".join(actual)
    return proof

def mechanical(M):
    P,R=M[RAILS[0]];Q,S=M[RAILS[1]];A,T=M[CENTER]
    if not 300.5<np.ptp(P[:,0])<302.0 or not 125.30<np.max(Q[:,1])-np.min(P[:,1])<125.50:
        raise ValueError("Frame proportions out of design")
    for n in BEVEL:
        if not all(M[n][1].overlap(U) for U in (R,S,T)):raise ValueError("Disengaged frame joinery")
    for i,n in enumerate(FEET):
        p,F=M[n]
        if abs(p[:,2].min())>1.e-6 or not F.overlap(M[BEVEL[i//2]][1]):raise ValueError("Foot unseated")
    if any(not M[n][1].overlap(T) for n in MARK):raise ValueError("Place markers must seat in beam")
    nbores=0;bead_rays=0
    for j,x in enumerate(X):
        r=M[RODS[j]][1]
        if not r.overlap(R) or not r.overlap(S) or r.overlap(T):raise ValueError("Shaft end seating or crosspiece binding")
        for k,y in ((R,-64.),(S,51.),(T,10.)):
            for dx,dz in ((0.,0.),(1.38,0.),(-1.38,0.),(0.,1.38),(0.,-1.38)):
                if cast(k,(x+dx,y,Z+dz),(0.,1.,0.),15.) is not None:raise ValueError("Partially blocked frame bore")
                nbores+=1
            if cast(k,(x+2.27,y,Z),(0.,1.,0.),15.) is None:raise ValueError("Frame guide hole overcut")
        for u,n in ((True,2),(False,5)):
            for k in range(n):
                name=bead_name(j,u,k);p,B=M[name]
                y=float(np.mean([p[:,1].min(),p[:,1].max()]))
                if any(B.overlap(k) for k in (r,T,R,S)):raise ValueError("Counter not free on axle")
                for dx,dz in ((0.,0.),(-1.53,0.),(1.53,0.),(0.,-1.53),(0.,1.53)):
                    if cast(B,(x+dx,y-4.3,Z+dz),(0.,1.,0.),8.60) is not None:raise ValueError("Counter bore not open")
                    bead_rays+=1
                if cast(B,(x+2.24,y-4.3,Z),(0.,1.,0.),8.60) is None:raise ValueError("Counter annulus overcut")
    return nbores,bead_rays,state_checks(M)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Extra proof props or omitted bead")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    a,b,d=mechanical(M)
    result=dict(status="passed",format=fmt,solids=len(O),shafts=13,upper_counters=26,lower_counters=65,
      frame_bore_probes=a,bead_bore_probes=b,distinct_geometry_states=len(d),archive_reading=d[ARCHIVE],
      proof_reading=d[DEMO],minimal_counter_interval_mm=STEP-THICK)
    with (out/("h446-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)

FONT={"1":("010","110","010","010","111"),"2":("111","001","111","100","111"),
      "4":("101","101","111","001","001"),"5":("111","100","111","001","111"),
      "7":("111","001","010","010","010"),"8":("111","101","111","101","111"),
      "+":("000","010","111","010","000"),"=":("000","111","000","111","000"),
      ",":("0","0","0","1","1")}

def proof_paper():
    M=solid("Photo only soft washed calculation card",(.637,.565,.401),.811,0.)
    I=solid("Photo only sepia pencil on card",(.100,.121,.078),.902)
    marker=solid("Photo only muted green ruling",(.288,.354,.216),.882)
    center=np.array([105.5,-82.7])
    C=rr(87.5,32.6,2.91)+center
    mesh("Photo only worked sum card",loft([xy(C,.05),xy(C,.39)],False,"paper",(*center,0.)),M)
    for j,(text,y,k) in enumerate((("2,718 + 1,524",-80.7,1.02),("= 4,242",-92.1,1.22))):
        x=70.
        for ch in text:
            if ch==" ":x+=1.9*k;continue
            for row,r in enumerate(FONT[ch]):
                for ix,v in enumerate(r):
                    if v=="1":
                        Q=rr(.86*k,.89*k,.20)+[x+ix*k,y+(4-row)*k]
                        mesh("Photo only graphite stroke",loft([xy(Q,.384),xy(Q,.406)]),I)
            x+=(len(FONT[ch][0])+1.)*k
    P=rr(72.,.31,.14)+[105.5,-84.02]
    mesh("Photo only line for the sum",loft([xy(P,.382),xy(P,.405)]),marker)

VIEWS={
 "hero":((.107839,-.263607,.305412),(-.000161,.000393,.011412),.432),
 "detail":((.240,-.230,.172),(.076,.012,.010),.168),
 "use":((.140397,-.268536,.306512),(.014397,-.027536,.025512),.432)
}

def stage(sc):
    L=(
     ((-.314,-.217,.401),10.95,.205,.159,(1.,.897,.761),(0.,-.007,.017)),
     ((.324,-.252,.188),6.74,.132,.154,(.876,.952,1.),(.025,-.022,.014)),
     ((.203,.256,.259),6.82,.169,.124,(1.,.860,.713),(.010,.025,.015)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=sc.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.102,.126,.114,1.);b["Strength"].default_value=.39
    sc.view_settings.exposure=-.15
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.186,.232,.199,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="use":
        A=place_digits(ARCHIVE)
        for n,P in place_digits(DEMO).items():
            d=np.asarray(P)-np.asarray(A[n]);o=sc.objects[n];o.matrix_world=Matrix.Translation(Vector(d)*.001)@o.matrix_world
        proof_paper()
    c=studio(sc);stage(sc);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
