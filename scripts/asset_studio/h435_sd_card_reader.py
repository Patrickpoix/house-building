"""H435 / Hush: SD and microSD desktop card reader with independent insertion guides.
Original archive model; no electronics, rate or compatibility certification.
Class reference: https://www.sandisk.com/products/accessories/memory-card-readers/sandisk-imagemate-pro-usb-c-multi-card-reader-writer
https://documents.sandisk.com/content/dam/asset-library/en_us/assets/public/sandisk/product/accessories/pro-reader-sd-microsd/data-sheet-pro-reader-sd-microsd.pdf
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|rear [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H435"
BODY="01 Blue mineral tapered reader shell"
CAP="02 Compressed warm fiber palm insert"
FACE="03 Front face with separate SD and microSD entrances"
REAR="04 Rear lid with independent USB C opening"
SD="05 Stamped full size SD card throat"
MIC="06 Stamped microSD card throat"
STOP0="07 Full size SD card depth stop"
STOP1="08 MicroSD card depth stop"
HOST="09 Rear connection sleeve"
HST="10 Rear insulating tongue"
LED="11 Warm amber active marker"
FOOT=("12 Front soft cork runner","13 Rear soft cork runner")
BLUE="Mineral lake blue matte enamel"
FIBER="Warm pale oat compressed textile"
OXIDE="Satin antiqued honey champagne face"
END="Graphite gray connector lid"
CHROME="Brushed light nickel inlet metal"
BRICK="Dark charcoal guide stops"
DIODE="Small honey amber marker"
CORK="Warm textured desk footing"
X0=-11.70
X1=17.49
Z0=9.54
Z1=8.77
F=-22.43
R=22.39
HX=-10.46
HZ=9.15
K=13
N=14
PORTS=((X0,Z0,24.72,2.68,24.92),(X1,Z1,11.58,1.58,10.78))
FONT={"S":("0111","1000","0110","0001","1110"),"D":("1110","1001","1001","1001","1110"),
      "M":("10001","11011","10101","10001","10001"),"I":("111","010","010","010","111"),
      "C":("0111","1000","1000","1000","0111"),"R":("1110","1001","1110","1010","1001"),
      "O":("0110","1001","1001","1001","0110")}

class Surface:
    def __init__(self,kind="default"):
        self.P=[];self.F=[];self.U=[];self.I={};self.kind=kind
    def node(self,p):
        q=tuple(round(float(x),7) for x in p)
        if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
        return self.I[q]
    def face(self,A):
        self.F.append(tuple(self.node(p) for p in A))
        if self.kind=="top":self.U.extend((.5+p[0]/72.,.5+p[1]/45.) for p in A)
        elif self.kind=="sdcard":self.U.extend((.5+(p[0]-X0)/24.,(p[1]-(F+17.8-32.))/32.) for p in A)
        elif self.kind=="micro":self.U.extend((.5+(p[0]-X1)/11.,(p[1]-(F+6.78-15.0))/15.) for p in A)
        else:self.U.extend((.5+p[0]/73.,p[2]/21.) for p in A)
    def band(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r,cx=0.,cy=0.,n=N):
    R=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        R.extend(np.c_[cx+sx*(w/2-r)+r*np.cos(t),cy+sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(R)

def uvbox(a,b,c,d):
    t=np.arange(K)/K
    return np.r_[np.c_[a+(b-a)*t,np.full(K,c)],np.c_[np.full(K,b),c+(d-c)*t],
                 np.c_[b-(b-a)*t,np.full(K,d)],np.c_[np.full(K,a),d-(d-c)*t]]

def ring(w,h,p=10.4):
    Q=uvbox(-1.,1.,-1.,1.);Q=Q/(np.sum(abs(Q)**p,axis=1)**(1./p))[:,None]
    return Q*np.array([w/2.,h/2.])

def xz(A,y):
    return np.c_[A[:,0],np.full(len(A),y),A[:,1]]

def lap(xs,low,high):
    U=np.r_[np.concatenate([np.linspace(a,b,K,endpoint=False) for a,b in zip(xs[:-1],xs[1:])]),xs[-1]]
    V=np.linspace(low,high,K+1)
    return np.r_[np.c_[U[:-1],np.full(len(U)-1,low)],np.c_[np.full(K,U[-1]),V[:-1]],
         np.c_[U[:0:-1],np.full(len(U)-1,high)],np.c_[np.full(K,U[0]),V[:0:-1]]]

def plate_trim(P,y,w,d,r,z):
    A=np.array(P,float);A[:,0]*=w/(2.*abs(A[:,0]).max())
    A[:,1]-=9.52;A[:,1]*=d/(2.*abs(A[:,1]).max())
    h=np.array([w/2-r,d/2-r]);B=np.clip(A,-h,h);C=A-B
    ix=np.linalg.norm(C,axis=1)>r
    A[ix]=B[ix]+C[ix]/np.linalg.norm(C[ix],axis=1)[:,None]*r
    A[:,1]+=z
    return xz(A,y)

def front():
    B=np.array([-31.4,2.03,31.4]);lo=3.29;hi=15.75
    Q=Surface()
    for i,(x,z,w,h,stop) in enumerate(PORTS):
        C=uvbox(B[i],B[i+1],lo,hi)
        a=xz(C,F);b=xz(C,F+3.19)
        for dw,dz,t in ((1.84,.976,0.),(.91,.66,.29),(.65,.44,.73),(.63,.41,2.92),(.398,.373,3.19)):
            p=xz(ring(w+dw,h+dz)+[x,z],F+t);Q.band(a,p);a=p
        Q.band(a,b)
    J=lap(B,lo,hi);a=xz(J,F)
    for w,d,r,y in ((69.41,16.36,4.58,F),(69.91,16.96,4.88,F+.28),
                     (70.33,17.32,5.08,F+2.69),(69.96,17.0,4.87,F+3.19)):
        p=plate_trim(J,y,w,d,r,9.52);Q.band(a,p);a=p
    Q.band(a,xz(J,F+3.19))
    return Q.done()

def hardware(i):
    x,z,w,h,stop=PORTS[i]
    D=((w+.82,h+.64,-.27),(w+.87,h+.79,.11),(w+.91,h+.78,.6),(w+.81,h+.65,1.22),
       (w+.82,h+.68,stop-.87),(w+.75,h+.63,stop+.53),(w-.09,h-.084,stop+.53),
       (w,h,stop-.48),(w,h,1.03),(w+.08,h+.04,.31),(w+.05,h+.03,-.27))
    return np.asarray([xz(ring(a,b)+[x,z],F+t) for a,b,t in D])

def stop(i):
    x,z,w,h,d=PORTS[i]
    return np.asarray([xz(ring(a,b)+[x,z],F+t) for a,b,t in
      ((w-.45,h-.20,d-.04),(w+.23,h+.11,d+.14),(w+.23,h+.11,d+.74),(w-.37,h-.18,d+1.11))])

def rear():
    B=np.array([-31.4,31.4]);lo=3.28;hi=15.76;C=uvbox(B[0],B[1],lo,hi)
    J=lap(B,lo,hi)
    # Map the shared boundary about the offset port to preserve the actual bore.
    Q=Surface();a=xz(C,R);b=xz(C,R-3.14)
    P=C-np.array([HX,HZ]);P=P/(np.sum(abs(P)**4.1,axis=1)**(1./4.1))[:,None]
    for w,d,t in ((9.82,4.22,0.),(9.44,3.83,.34),(9.29,3.74,.65),
                 (9.31,3.74,2.81),(9.59,3.99,3.14)):
        p=xz(P*np.array([w/2,d/2])+[HX,HZ],R-t);Q.band(a,p);a=p
    Q.band(a,b)
    a=xz(J,R)
    for w,d,r,t in ((68.85,17.72,4.60,0.),(69.78,18.65,4.88,.33),(69.80,18.78,4.96,2.83),(69.24,18.29,4.72,3.14)):
        p=plate_trim(J,R-t,w,d,r,9.97);Q.band(a,p);a=p
    Q.band(a,xz(J,R-3.14))
    return Q.done()

def shell():
    S=((68.7,15.77,4.71,-22.05,9.32),(70.88,17.81,5.29,-21.11,9.61),
       (72.27,18.66,5.81,-18.6,9.82),(73.21,19.48,6.02,-14.9,9.95),
       (73.67,20.00,6.26,-5.,10.21),(73.25,20.54,6.48,8.,10.47),
       (73.08,21.04,6.72,16.52,10.72),(71.11,20.63,6.43,20.54,10.58),
       (69.42,18.46,5.54,22.06,10.11),(66.29,15.92,4.61,21.99,10.01),
       (67.69,17.50,5.09,18.96,10.15),(68.81,18.22,5.28,11.11,10.38),
       (68.94,17.33,5.15,-13.88,9.79),(67.99,16.65,4.87,-19.17,9.61),
       (66.31,14.28,4.19,-21.82,9.44))
    return np.asarray([xz(rr(w,h,r,0.,z),y) for w,h,r,y,z in S])

def zstack(spec):
    S=[]
    for w,d,r,z,x,y in spec:
        P=rr(w,d,r,x,y);S.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(S)

def cap():
    A=zstack(((61.87,34.93,8.93,17.18,0.,.39),(63.05,35.91,9.67,17.83,0.,.45),
      (63.5,36.4,9.98,18.68,0.,.49),(63.36,36.13,9.78,19.29,0.,.52),
      (62.41,35.31,9.57,19.79,0.,.55),(60.21,33.89,8.91,19.98,0.,.59)))
    A[:,:,2]+=.045*A[:,:,1]+.718*(1.-(A[:,:,0]/34.)**2)
    return A

def usb():
    S=((9.49,3.97,-.40),(9.64,4.16,-.08),(9.69,4.16,.44),(9.60,4.12,1.48),
       (9.53,4.10,5.84),(9.00,3.67,6.51),(8.45,3.00,6.51),
       (8.74,3.31,5.93),(8.74,3.31,.64),(8.62,3.19,-.40))
    return np.asarray([xz(ring(w,h,4.1)+[HX,HZ],R-t) for w,h,t in S])

def tab():
    S=((5.91,.98,1.08),(6.29,1.15,1.49),(6.29,1.15,5.75),(6.45,1.33,6.23),(6.45,1.33,6.88))
    return np.asarray([xz(ring(w,h,4.1)+[HX,HZ],R-t) for w,h,t in S])

def light():
    S=((4.06,1.13,-.227),(4.19,1.28,-.07),(4.10,1.17,.310),(3.92,1.06,.63))
    return np.asarray([xz(rr(w,h,r,28.31,13.72),F+y) for (w,h,y),r in zip(S,(.52,.56,.52,.50))])

def pad(y):
    return zstack(((56.61,5.57,2.10,0.,0.,y),(61.4,6.06,2.52,.31,0.,y),
      (62.37,6.73,2.92,1.08,0.,y),(62.37,6.73,2.92,1.87,0.,y),(60.76,6.21,2.67,2.54,0.,y)))

def sweep(A,ring=False,kind="default"):
    Q=Surface(kind)
    for a,b in zip(A[:-1],A[1:]):Q.band(a,b)
    if ring:Q.band(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.done()

def surface_looks(out):
    rng=np.random.default_rng(43522);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,27);f=lattice(rng,621);b=lattice(rng,122);c=lattice(rng,421)
    A=(1.+.028*a+.019*b+.022*f)[...,None]*np.array([.270,.363,.427],np.float32)
    T=material(out,BLUE,A,.533+.037*a+.021*f,.0021*b+.0055*f,74.)
    weave=np.sin(math.tau*(260*u+.17*c))*np.sin(math.tau*(276*v+.2*f))
    V=(1.+.047*a+.022*b+.045*weave+.021*f)[...,None]*np.array([.631,.533,.391],np.float32)
    W=material(out,FIBER,V,.781+.037*a+.046*weave,.0063*weave+.0036*f,64.)
    x=(u-.5)*73.;z=v*21.
    ink=np.zeros((n,n),np.float32)
    for text,XX,ZZ in (("SD",X0,13.10),("MICRO",X1,12.25)):
        px=XX-.36*(len(text)*4.5-1)/2.
        for i,ch in enumerate(text):
            for j,row in enumerate(FONT[ch]):
                for k,a0 in enumerate(row):
                    if a0=="0":continue
                    d=np.maximum(abs(x-(px+(i*4.5+k)*.36)),abs(z-(ZZ+(2-j)*.36)))
                    ink=np.maximum(ink,np.clip((.157-d)*16.,0,1))
    F=(1.+.035*a+.024*b+.018*c)[...,None]*np.array([.538,.441,.333],np.float32)
    F=F*(1.-.64*ink[...,None])+ink[...,None]*np.array([.077,.071,.056],np.float32)
    C=material(out,OXIDE,F,.48+.027*a+.038*b,.0021*b+.0023*c,70.)
    C.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.50
    return T,W,C

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Hush physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for t in q.polygons:t.material_index=0;t.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def expected():
    return {BODY:BLUE,CAP:FIBER,FACE:OXIDE,REAR:END,SD:CHROME,MIC:CHROME,STOP0:BRICK,STOP1:BRICK,HOST:CHROME,HST:BRICK,
         LED:DIODE,**{n:CORK for n in FOOT}}

def compose(out):
    A,B,T=surface_looks(out)
    G=solid(END,(.176,.182,.169),.533);M=solid(CHROME,(.574,.548,.478),.368,.69)
    C=solid(BRICK,(.080,.102,.097),.61);F0=solid(CORK,(.158,.143,.109),.738)
    L=solid(DIODE,(.642,.424,.118),.36)
    q=L.node_tree.nodes["Principled BSDF"].inputs
    q["Emission Color"].default_value=(.812,.527,.114,1.);q["Emission Strength"].default_value=.12
    mesh(BODY,sweep(shell(),True),A,True);mesh(CAP,sweep(cap(),False,"top"),B,True)
    mesh(FACE,front(),T);mesh(REAR,rear(),G)
    for i,n,s in ((0,SD,STOP0),(1,MIC,STOP1)):
        mesh(n,sweep(hardware(i),True),M)
        mesh(s,sweep(stop(i)),C)
    mesh(HOST,sweep(usb(),True),M);mesh(HST,sweep(tab()),C)
    mesh(LED,sweep(light()),L)
    for n,y in zip(FOOT,(-15.35,15.35)):mesh(n,sweep(pad(y)),F0,True)

def where(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    compose(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def actual(o,m,fmt):
    A=[s.material for s in o.material_slots]
    if len(A)!=1 or A[0] is None or A[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Incorrect actual material or UV "+o.name)
    if fmt=="blend" and m in (BLUE,FIBER,OXIDE):
        I=[n.image for n in A[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(q.packed_file and min(q.size)>=2048 for q in I):raise ValueError("Missing PBR maps")
    g=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=g.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);g.to_mesh_clear()
    if fmt=="glb" and any(not j.is_manifold for j in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    a=sum(not j.is_manifold or not j.is_contiguous for j in b.edges)
    f=sum(t.calc_area()<1.e-14 for t in b.faces);V=b.calc_volume(signed=True)
    if a or f or V<=0:raise ValueError("Actual part invalid "+str((o.name,a,f,V)))
    P=np.asarray([tuple(p.co) for p in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def hit(T,p,d,l):
    w,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if w is None else np.asarray(tuple(w))*1000.

def trial(G):
    Q=[];positions=[]
    for i,(x,z,w,h,depth) in enumerate(PORTS):
        P=G[FACE][1]
        n=SD if i==0 else MIC;S=G[STOP0 if i==0 else STOP1][1];K=G[n][1]
        side=(w/2.-.45);hh=1.01 if i==0 else .48
        for dx in np.linspace(-side,side,13):
            for dz in (-hh,0.,hh):
                p=(x+dx,F-4.72,z+dz)
                if hit(P,p,(0,1,0),depth+4.3) is not None or hit(K,p,(0,1,0),depth+4.3) is not None:
                    raise ValueError("Card width or thickness guide is obstructed "+n)
                a=hit(S,p,(0,1,0),depth+6.12)
                if a is None or not depth-.075<a[1]-F<depth+.175:
                    raise ValueError("Card stop is not behind a true pocket "+n)
                Q.append(float(a[1]-F))
        positions.append([min(Q[-39:]),max(Q[-39:])])
    for u in np.linspace(-3.11,3.11,9):
        for dz in (-1.09,1.09):
            P=(HX+u,R+4.85,HZ+dz)
            if any(hit(G[n][1],P,(0,-1,0),10.2) is not None for n in (REAR,HOST,HST)):
                raise ValueError("Rear separate link to host is not open")
    return positions

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("Missing independent reader components or extra photo props")
    G={n:actual(o,E[n],fmt) for n,o in O.items()}
    if not 73.56<np.ptp(G[BODY][0][:,0])<73.75 or not 20.60<G[CAP][0][:,2].max()<21.6:
        raise ValueError("Wrong pocket-reader size")
    for a,b in ((CAP,BODY),(FACE,BODY),(REAR,BODY),(FACE,SD),(FACE,MIC),(STOP0,SD),(STOP1,MIC),(HOST,REAR),
      *((n,BODY) for n in FOOT)):
        if not G[a][1].overlap(G[b][1]):raise ValueError("Unseated archive parts "+str((a,b)))
    d=trial(G)
    report=dict(status="passed",format=fmt,parts=len(G),card_corridor_rays=78,rear_port_corridor_rays=18,
      actual_sd_stop_mm=d[0],actual_micro_stop_mm=d[1],scope="Visual geometric fit, not a standards or file reading test.")
    with (out/("h435-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def photo_card(i):
    if i==0:
        P=np.array(((-11.84,-31.89),(-11.98,-31.68),(-11.98,-.16),(-11.77,0.),(9.25,0.),
                   (11.96,-2.67),(11.96,-9.45),(11.63,-9.63),(11.63,-12.92),(11.96,-13.12),
                   (11.96,-31.61),(11.77,-31.89)))
        x=X0;L=F+17.8;z=Z0;th=2.10
    else:
        P=np.array(((-5.43,-14.92),(-5.43,-.15),(-5.25,0.),(3.18,0.),(5.43,-2.20),
                    (5.43,-5.07),(3.89,-5.49),(3.89,-7.22),(5.43,-7.6),(5.43,-14.92)))
        x=X1;L=F+6.78;z=Z1;th=.99
    # Ear-clipping of the small concave write-lock/thumb-notch outline.
    def ear(A):
        V=A[:,:2];Q=list(range(len(A)));out=[]
        def k(i,j,l):return (V[j,0]-V[i,0])*(V[l,1]-V[i,1])-(V[j,1]-V[i,1])*(V[l,0]-V[i,0])
        sign=np.sign(sum(k(0,i,i+1) for i in range(1,len(A)-1)))
        while len(Q)>3:
            for j,b in enumerate(Q):
                a=Q[j-1];c=Q[(j+1)%len(Q)]
                if sign*k(a,b,c)<1.e-9 or any(min(sign*k(a,b,t),sign*k(b,c,t),sign*k(c,a,t))>=-1.e-8 for t in Q if t not in (a,b,c)):continue
                out.append((a,b,c));Q.pop(j);break
            else:raise ValueError("The believable temporary card profile failed triangulation")
        out.append(tuple(Q));return out
    Q=Surface("sdcard" if i==0 else "micro")
    a=np.c_[P+[x,L],np.full(len(P),z-th/2)]
    b=np.c_[P+[x,L],np.full(len(P),z+th/2)]
    Q.band(a,b)
    T=ear(a)
    for e in T:Q.face(a[list(e)]);Q.face(b[list(e)])
    return Q.done()

def card_label(out,i):
    n=RESOLUTION;w=(np.arange(n,dtype=np.float32)+.5)/n
    x=(w[None,:]-.5);y=w[:,None]
    grid=.020*np.sin(126.9*x+53.4*y)+.011*np.cos(173.*y-12.*x)
    base=np.array([.276,.342,.295] if i==0 else [.456,.253,.177],np.float32)
    RGB=(1.+grid)[...,None]*base
    m=np.zeros((n,n),np.float32)
    name="SD" if i==0 else "MICRO"
    for j,c in enumerate(name):
        for k,row in enumerate(FONT[c]):
            for l,p in enumerate(row):
                if p=="0":continue
                a=(j*4.8+l-len(name)*2.4)*(.039 if i==0 else .029)
                b=.252+(2-k)*(.041 if i==0 else .033)
                r=np.maximum(abs(x-a),abs(y-b))
                m=np.maximum(m,np.clip((.013-r)*(82. if i==0 else 101.),0.,1.))
    RGB=RGB*(1.-.80*m[...,None])+m[...,None]*np.array([.677,.660,.538],np.float32)
    a=solid("Photo only "+name+" removable card printed shell",tuple(base),.606)
    q=a.node_tree;I=q.nodes.new("ShaderNodeTexImage")
    I.image=save_image("Photo only removable memory label "+name,RGB,False,output=out,pack=True);I.extension="EXTEND"
    q.links.new(I.outputs["Color"],q.nodes["Principled BSDF"].inputs["Base Color"])
    return a

def photo_set(out):
    for i in (0,1):mesh("Photo only removable expressly keyed card "+str(i+1),photo_card(i),card_label(out,i))

def portrait_lights(sc,view):
    A=(
      ((-.205,-.104,.283),3.36,.105,.083,(1.,.883,.752),(0.,-.006,.008)),
      ((.190,-.210,.132),2.26,.093,.104,(.885,.931,1.),(.0,-.018,.013)),
      ((.218,.222,.177),2.04,.104,.100,(1.,.932,.853),(0.,.014,.008)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],A):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    q=sc.world.node_tree.nodes["Background"].inputs
    q["Color"].default_value=(.124,.136,.150,1.);q["Strength"].default_value=.39
    sc.view_settings.exposure=-.18
    m=bpy.data.materials.get("Temporary - matte gray")
    if m:m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.216,.229,.207,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.092,-.135,.111),(0.,-.002,.009),.119),
       "detail":((.069,-.115,.056),(.005,-.015,.008),.089),
       "use":((.079,-.131,.133),(0.,-.011,.010),.142),
       "rear":((-.084,.121,.093),(0.,.002,.009),.120)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,mode)
    if view=="use":photo_set(out)
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    portrait_lights(sc,view)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=where(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
