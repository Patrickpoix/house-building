"""H438 / Mellow: dedicated passive-style stereo level knob for desktop speakers.
Original physical design, not electronics or audio performance data.
Class / port arrangement reference: https://www.fostex.jp/en/products/pc-1e/
https://mackie.com/en/products/studio-monitoring/big-knob-series/big_knob_passive.html
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|rear [px] [spp]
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

ID="H438"
FLOOR="01 Smoked oak weighted lower enclosure"
FOOT=("02 Left soft foot","03 Right soft foot")
LH="04 Slate left wedge cheek"
RH="05 Slate right wedge cheek"
FACE="06 Rounded low front rail"
DECK="07 Inclined device panel with through bearing"
BACK="08 Rear three opening analog panel"
RING="09 Fixed machined collar"
SHAFT="10 Captive central bearing shaft"
KNOB="11 Fluted analog level rotor"
MARK="12 Pale moving position marker"
TAB="13 Under dial angular sweep lug"
SL="14 Negative endpoint casting"
SR="15 Positive endpoint casting"
IN="16 Recessed mini stereo jack"
OL="17 Left RCA grounded outer jack"
OR="18 Right RCA grounded outer jack"
I0="19 Dark input insulator"
I1="20 Cream left output insulator"
I2="21 Oxblood right output insulator"
TICKS=tuple(str(22+i)+" Level tick "+str(i+1) for i in range(11))
WOOD="Smoked oak furniture oil grain"
MIST="Warm slate powdered aluminum"
DECK_M="Soft slate with cream etched level legend"
BACK_M="Dark umber rear panel and line legends"
METAL="Honey bronze satin control metal"
PALE="Warm cream rotary marks"
DARK="Dark graphite elastomer and input dielectric"
RED="Soft madder red right output dielectric"
EDGE="Satin dull nickel connector metal"
RX=0.;AY=-3.6;AZ=22.37
N=16
E=13
CENTER=np.array((0.,AY,AZ))
TILT=math.radians(16.5)
LOCAL=np.array(((1.,0.,0.),(0.,math.cos(TILT),-math.sin(TILT)),(0.,math.sin(TILT),math.cos(TILT))))
PORTS=((-26.22,18.24),(3.78,18.64),(24.23,18.64))
BY=42.16
FONT={"L":("1000","1000","1000","1000","1111"),"E":("1111","1000","1110","1000","1111"),
      "V":("10001","10001","10001","01010","00100"),"I":("111","010","010","010","111"),
      "N":("1001","1101","1011","1001","1001"),"R":("1110","1001","1110","1010","1001")}

class Skin:
    def __init__(self,uv="normal"):
        self.P=[];self.F=[];self.U=[];self.I={};self.uv=uv
    def vertex(self,p):
        q=tuple(round(float(x),7) for x in p)
        if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
        return self.I[q]
    def face(self,A):
        self.F.append(tuple(self.vertex(p) for p in A))
        V=np.asarray(A)
        if self.uv=="deck":
            v=(V-CENTER)@LOCAL;self.U.extend((.5+x/102.,.5+y/98.) for x,y,z in v)
        elif self.uv=="rear":self.U.extend((.5+p[0]/102.,p[2]/38.) for p in A)
        else:self.U.extend((.5+p[0]/102.,.5+p[1]/98.) for p in A)
    def bridge(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r,x=0.,y=0.):
    Q=[]
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,N)
        Q.extend(np.c_[x+a*(w/2-r)+r*np.cos(t),y+b*(h/2-r)+r*np.sin(t)])
    return np.asarray(Q)

def subdivide(A):
    Q=[]
    for a,b in zip(A,np.roll(A,-1,axis=0)):
        n=max(1,int(math.ceil(np.linalg.norm(b-a)/2.7)))
        Q.extend(a+(b-a)*t for t in np.arange(n)/n)
    return np.asarray(Q)

def plate(p,z):
    return np.c_[p,np.full(len(p),z)]

def local(A):
    return A@LOCAL.T+CENTER

def outline(S):
    return np.asarray([plate(rr(w,d,r,x,y),z) for w,d,r,z,x,y in S])

def oak():
    return outline(((90.17,83.40,11.12,1.34,0.,-1.33),(94.69,87.73,13.18,2.29,0.,-1.33),
       (97.05,90.41,14.57,4.02,0.,-1.33),(97.68,90.89,14.93,6.38,0.,-1.33),
       (96.79,90.12,14.50,7.99,0.,-1.33),(93.54,87.04,13.01,8.74,0.,-1.33),
       (91.80,85.24,12.23,8.92,0.,-1.33)))

def foot(s):
    return outline(((11.26,55.6,5.01,0.,s*31.4,-.54),(14.66,58.9,6.37,.42,s*31.4,-.54),
      (15.05,59.2,6.74,1.09,s*31.4,-.54),(15.05,59.2,6.74,1.79,s*31.4,-.54),
      (13.41,57.8,6.06,2.16,s*31.4,-.54)))

def panel_top_z(y):
    return AZ+math.tan(TILT)*(y-AY)

def cheek(s):
    A=[]
    for y,w,x in ((-36.4,4.55,42.18),(-33.0,7.02,43.43),(-28.4,8.11,44.19),(-21.8,8.64,44.48),
        (25.6,8.64,44.48),(32.11,7.38,44.11),(37.85,5.2,43.1),(39.6,3.12,42.5)):
        z=panel_top_z(y)-1.18;h=z-8.13
        p=rr(w,h,min(2.6,w*.44,h*.44),x*s,8.13+h/2)
        A.append(np.c_[p[:,0],np.full(len(p),y),p[:,1]])
    return np.asarray(A)

def nose():
    return outline(((85.58,6.21,3.06,7.89,0.,-42.20),(87.10,7.12,3.44,8.18,0.,-42.68),
       (87.92,7.83,3.68,9.20,0.,-42.65),(87.36,7.39,3.55,10.22,0.,-41.87),
       (84.85,6.77,3.25,11.14,0.,-40.91)))

def deck():
    A=subdivide(rr(93.75,90.38,13.35,0.,0.))
    U=A/np.linalg.norm(A,axis=1)[:,None]
    D=[]
    for s,z in ((.982,0.),(1.002,-.54),(1.013,-1.22),(1.006,-2.07),(.988,-2.83)):
        D.append(local(plate(A*s,z)))
    for r,z in ((6.47,-2.83),(6.12,-2.45),(6.09,-.44),(6.43,0.)):
        D.append(local(plate(r*U,z)))
    return np.asarray(D)

def coords(a,b,c,d):
    t=np.arange(E)/E
    return np.r_[np.c_[a+(b-a)*t,np.full(E,c)],np.c_[np.full(E,b),c+(d-c)*t],
      np.c_[b-(b-a)*t,np.full(E,d)],np.c_[np.full(E,a),d-(d-c)*t]]

def perimeter(x,low,high):
    z=np.linspace(low,high,E+1)
    a=np.r_[np.concatenate([np.linspace(k,l,E,endpoint=False) for k,l in zip(x[:-1],x[1:])]),x[-1]]
    return np.r_[np.c_[a[:-1],np.full(len(a)-1,z[0])],np.c_[np.full(E,a[-1]),z[:-1]],
      np.c_[a[:0:-1],np.full(len(a)-1,z[-1])],np.c_[np.full(E,a[0]),z[:0:-1]]]

def xz(P,y):
    return np.c_[P[:,0],np.full(len(P),y),P[:,1]]

def rear():
    Q=Skin("rear");C=np.array([x for x,z in PORTS])
    x=np.r_[-42.1,(C[:-1]+C[1:])/2,42.1]
    lo=9.45;hi=32.03
    for i,((a,b),r) in enumerate(zip(PORTS,(3.65,5.15,5.15))):
        W=coords(x[i],x[i+1],lo,hi);u=(W-[a,b])
        u=u/np.linalg.norm(u,axis=1)[:,None]
        J=xz(W,BY);K=xz(W,BY-3.85)
        for rr0,y in ((r+.49,BY),(r+.145,BY-.45),(r,BY-.95),(r,BY-3.39),(r+.28,BY-3.85)):
            A=xz(u*rr0+[a,b],y);Q.bridge(J,A);J=A
        Q.bridge(J,K)
    W=perimeter(x,lo,hi);a=xz(W,BY)
    def edge(w,h,r,t):
        V=W.copy();V[:,0]*=w/(2*abs(V[:,0]).max());V[:,1]-=(lo+hi)/2;V[:,1]*=h/(2*abs(V[:,1]).max())
        H=np.array([w/2-r,h/2-r]);B=np.clip(V,-H,H);U=V-B
        N=np.linalg.norm(U,axis=1);q=N>r
        V[q]=B[q]+r*U[q]/N[q,None]
        V[:,1]+=(lo+hi)/2
        return xz(V,BY-t)
    for w,h,r,t in ((88.51,26.58,4.89,0.),(91.12,28.02,5.65,.56),
                    (91.52,28.53,5.85,2.97),(89.56,27.30,5.40,3.85)):
        p=edge(w,h,r,t);Q.bridge(a,p);a=p
    Q.bridge(a,xz(W,BY-3.85))
    return Q.done()

def casing(S,knurl=False):
    a=np.arange(224)*math.tau/224;P=[]
    C=np.cos(a);T=np.sin(a);ripple=.326*np.cos(56*a)+.061*np.cos(112*a)
    for r,z in S:
        R=r+(ripple if knurl and 8.0<z<17.6 else 0.)
        P.append(local(np.c_[R*C,R*T,np.full(len(a),z)]))
    return np.asarray(P)

def bearing():
    return casing(((6.32,-2.42),(7.67,-1.13),(10.82,-.48),(11.16,.28),(11.15,.96),
      (10.73,1.65),(5.87,1.65),(5.72,1.26),(5.72,-1.54),(6.06,-2.42)))

def axle():
    return casing(((4.85,-4.92),(5.05,-3.92),(5.36,-1.38),(5.36,1.33),(5.02,3.12),
       (4.55,5.13),(4.55,11.66),(3.65,12.64),(2.88,13.26)))

def rotor():
    S=((1.12,11.77),(4.81,11.77),(7.44,11.05),(12.04,10.69),(23.83,9.97),
       (26.10,7.74),(26.45,5.73),(28.33,4.95),(29.85,5.40),(31.45,6.18),
       (32.3,7.87),(32.65,9.11),(32.75,15.71),(32.57,17.20),(32.10,18.31),
       (30.95,19.02),(29.02,19.40),(23.13,19.67),(14.0,19.08),(7.54,18.80),(1.02,18.74))
    return casing(S,True)

def sector(r0,r1,a,b,zs):
    a=np.linspace(math.radians(a),math.radians(b),34)
    p=np.r_[np.c_[r0*np.sin(a),-r0*np.cos(a)],np.c_[r1*np.sin(a[::-1]),-r1*np.cos(a[::-1])]]
    return np.asarray([local(plate(p,z)) for z in zs])

def stepped_sector(r0,r1,a,b,z0,z1):
    T=sector(r0,r1,a,b,(z0,z1));S=Skin()
    S.bridge(T[0],T[1])
    # Triangulate from paired annular sides: no concave cap fan enters the free sector.
    for H in T:
        n=len(H)//2
        for i in range(n-1):
            S.face((H[i],H[i+1],H[2*n-2-i]))
            S.face((H[i],H[2*n-2-i],H[2*n-1-i]))
    return S.done()

def marker():
    P=[]
    for w,h,r,z in ((1.42,8.07,.54,19.05),(1.61,8.51,.62,19.22),
      (1.61,8.51,.62,19.76),(1.42,8.10,.58,19.96)):
        P.append(local(plate(rr(w,h,r,0.,-21.3),z)))
    return np.asarray(P)

def dial_tick(i):
    theta=math.radians(-132.+i*26.4);c=math.cos(theta);s=math.sin(theta)
    H=[]
    for w,l,r,z in ((.91,3.71,.38,-.084),(1.16,4.07,.45,.052),(1.01,3.83,.42,.27)):
        if i in (0,5,10):l*=1.21
        A=rr(w,l,r,0.,-38.74)
        B=np.c_[A[:,0]*c-A[:,1]*s,A[:,0]*s+A[:,1]*c]
        H.append(local(plate(B,z)))
    return np.asarray(H)

def socket(i,inner=False):
    x,z=PORTS[i];t=np.arange(96)*math.tau/96;C=np.cos(t);S=np.sin(t)
    if i==0:
        U=((3.54,-.72),(3.71,-.25),(3.73,2.66),(3.47,3.41),(2.06,3.41),(1.99,2.76),
           (1.97,-.37),(2.14,-.72))
        V=((2.87,-.62),(3.01,-.43),(3.04,3.36),(2.12,3.66),(1.92,3.33),(1.90,-.53),(2.07,-.62))
    else:
        U=((5.30,-2.15),(5.56,-1.70),(5.66,-.82),(5.38,-.27),(5.44,1.08),
           (5.44,5.69),(5.23,6.76),(4.68,7.36),(3.62,7.36),(3.42,6.95),(3.42,.67),(3.64,-2.15))
        V=((3.61,2.22),(3.68,3.23),(3.68,6.49),(3.49,7.01),(1.85,7.01),(1.62,6.37),(1.62,2.53),(1.91,2.22))
    return np.asarray([np.c_[x+r*C,np.full(len(C),BY+y if i else BY-y),z+r*S] for r,y in (V if inner else U)])

def sweep(A,ring=False,uv="normal"):
    Q=Skin(uv)
    for a,b in zip(A[:-1],A[1:]):Q.bridge(a,b)
    if ring:Q.bridge(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.done()

def labels(out):
    rng=np.random.default_rng(43809);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None];a=lattice(rng,39);g=lattice(rng,131);f=lattice(rng,683)
    C=(1.+.039*a+.026*g+.021*f)[...,None]*np.array([.238,.276,.273],np.float32)
    H=material(out,MIST,C,.58+.021*a+.028*f,.0029*g+.0031*f,97.)
    d=v+.016*np.cos(math.tau*(1.21*u+.306))+.013*np.sin(math.tau*(.908*u+.657*v))
    k=np.sin(math.tau*(26.*d+.16*a+.073*g))
    p=np.exp(-9.*abs(np.sin(math.tau*(98.*d+.17*a+.19*g))))*(.58+.41*f)
    C=(1.+.072*a+.065*k+.034*g-.072*p)[...,None]*np.array([.491,.311,.184],np.float32)
    W=material(out,WOOD,C,.529+.027*a+.021*g+.027*p,.0062*k+.0016*f-.0074*p,99.)
    def atlas(name,data,zscale,shift,base):
        X=(u-.5)*102.;Y=v*zscale+shift;mark=np.zeros((n,n),np.float32)
        for text,x,y,sz in data:
            xc=x-(len(text)*5-1)*sz/2
            for j,c in enumerate(text):
                for i,row in enumerate(FONT[c]):
                    for l,k in enumerate(row):
                        if k!="1":continue
                        w=np.maximum(abs(X-(xc+(j*5+l)*sz)),abs(Y-(y+(2-i)*sz)))
                        mark=np.maximum(mark,np.clip((sz*.43-w)*15.,0.,1.))
        C=(1.+.025*a+.016*f)[...,None]*np.array(base,np.float32)
        C=C*(1.-.68*mark[...,None])+mark[...,None]*np.array([.627,.567,.441],np.float32)
        return material(out,name,C,.59+.022*g+.018*f,.0021*g+.0017*f,100.)
    S=atlas(DECK_M,(("LEVEL",0.,-43.4,.37),),98.,-49.,(.224,.249,.243))
    R=atlas(BACK_M,(("IN",-26.22,27.92,.50),("L",3.78,29.1,.57),("R",24.23,29.1,.57)),
        38.,0.,(.169,.176,.153))
    return H,W,S,R

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,m,soft=False):
    P,F,U=data
    d=bpy.data.meshes.new(n);d.from_pydata((P*.001).tolist(),[],F)
    if d.validate():raise ValueError("Invalid source "+n)
    d.materials.append(m);d.uv_layers.new(name="Mellow physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for q in d.polygons:q.material_index=0;q.use_smooth=soft
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    return o

def compose(out):
    D,W,S,R=labels(out)
    M=solid(METAL,(.567,.405,.231),.375,.715)
    C=solid(PALE,(.772,.666,.483),.567)
    I=solid(DARK,(.115,.123,.112),.738)
    E=solid(EDGE,(.580,.554,.465),.366,.70)
    B=solid(RED,(.440,.162,.113),.618)
    mesh(FLOOR,sweep(oak()),W,True)
    for n,k in zip(FOOT,(-1.,1.)):mesh(n,sweep(foot(k)),I,True)
    mesh(LH,sweep(cheek(-1)),D,True);mesh(RH,sweep(cheek(1)),D,True);mesh(FACE,sweep(nose()),D)
    mesh(DECK,sweep(deck(),True,"deck"),S);mesh(BACK,rear(),R)
    mesh(RING,sweep(bearing(),True),M);mesh(SHAFT,sweep(axle()),E)
    mesh(KNOB,sweep(rotor()),M,True);mesh(MARK,sweep(marker()),C)
    mesh(TAB,stepped_sector(24.22,28.84,-4.32,4.32,3.67,6.6),M)
    mesh(SL,stepped_sector(23.6,28.95,-151.64,-136.97,-.29,4.82),E)
    mesh(SR,stepped_sector(23.6,28.95,136.97,151.64,-.29,4.82),E)
    for i,n in enumerate(TICKS):mesh(n,sweep(dial_tick(i)),C)
    for i,(n,q,m) in enumerate(zip((IN,OL,OR),(I0,I1,I2),(I,C,B))):
        mesh(n,sweep(socket(i),True),E,True);mesh(q,sweep(socket(i,True),True),m,True)

def owns():
    return {FLOOR:WOOD,**{n:DARK for n in FOOT},LH:MIST,RH:MIST,FACE:MIST,DECK:DECK_M,BACK:BACK_M,
      RING:METAL,SHAFT:EDGE,KNOB:METAL,MARK:PALE,TAB:METAL,SL:EDGE,SR:EDGE,
      IN:EDGE,OL:EDGE,OR:EDGE,I0:DARK,I1:PALE,I2:RED,**{n:PALE for n in TICKS}}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    compose(out);bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def actual(o,mat,fmt):
    L=[s.material for s in o.material_slots]
    if len(L)!=1 or L[0] is None or L[0].name!=mat or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Actual UV or material mismatch "+o.name)
    if fmt=="blend" and mat in (DECK_M,BACK_M,WOOD,MIST):
        I=[n.image for n in L[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(f.packed_file and min(f.size)>=2048 for f in I):raise ValueError("Material was not packed")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not x.is_manifold for x in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    n=sum(not x.is_manifold or not x.is_contiguous for x in b.edges)
    t=sum(x.calc_area()<1.e-14 for x in b.faces);v=b.calc_volume(signed=True)
    if n or t or v<=0:raise ValueError("Actual archive geometry invalid "+str((o.name,n,t,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def turn(deg):
    K=Vector(CENTER)*.001;M=Matrix(LOCAL.tolist()).to_4x4()
    return Matrix.Translation(K)@M@Matrix.Rotation(math.radians(deg),4,"Z")@M.inverted()@Matrix.Translation(-K)

def turn_bvh(o,deg):
    b=bmesh.new();b.from_mesh(o.data);b.transform(turn(deg)@o.matrix_world)
    T=BVHTree.FromBMesh(b);b.free()
    return T

def trial(M):
    P=M[BACK][1]
    J=[]
    for i,(a,b) in enumerate(PORTS):
        ring=M[(IN,OL,OR)[i]][1];core=M[(I0,I1,I2)[i]][1]
        for X in np.linspace(-1.15,1.15,7):
            for Z in (-.59,.0,.59):
                q=(a+X,BY+9.4,b+Z)
                if any(cast(T,q,(0,-1,0),12.78) is not None for T in (P,ring,core)):
                    raise ValueError("Rear stereo port not actually open "+str(i))
                J.append(q)
    return J

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=owns()
    if set(O)!=set(E):raise ValueError("Extra proof cables or missing parts")
    V={n:actual(o,E[n],fmt) for n,o in O.items()}
    for a,b in ((FLOOR,LH),(FLOOR,RH),(FLOOR,FACE),(DECK,LH),(DECK,RH),(FACE,DECK),
       (BACK,LH),(BACK,RH),(DECK,RING),(KNOB,SHAFT),(TAB,KNOB),(KNOB,MARK),
        (DECK,SL),(DECK,SR),*((n,FLOOR) for n in FOOT)):
        if not V[a][1].overlap(V[b][1]):raise ValueError("Unseated geometry "+str((a,b)))
    for n,j in zip((IN,OL,OR),(I0,I1,I2)):
        if not V[n][1].overlap(V[BACK][1]) or not V[n][1].overlap(V[j][1]):
            raise ValueError("Rear jack sleeve or insulator unseated "+n)
    if V[SHAFT][1].overlap(V[RING][1]):raise ValueError("Real axle binds in the bushing")
    L=V[SL][1];R=V[SR][1]
    for d in np.linspace(-132.15,132.15,23):
        N=turn_bvh(O[TAB],float(d))
        if N.overlap(L) or N.overlap(R):raise ValueError("Angular swept lug binds early")
    if not turn_bvh(O[TAB],-134.45).overlap(L) or not turn_bvh(O[TAB],134.45).overlap(R):
        raise ValueError("Actual hard stops do not limit travel")
    op=trial(V)
    rim=(V[KNOB][0]-CENTER)@LOCAL
    z=max(float(((V[n][0]-CENTER)@LOCAL)[:,2].max()) for n in (SL,SR))
    skirt_gap=float(rim[:,2].min()-z)
    if not .118<skirt_gap<.143:raise ValueError("The visible rotor skirt grazes its hidden stops")
    report=dict(status="passed",format=fmt,solids=len(O),actual_rear_opening_probes=len(op),safe_sweep_deg=264.30,
      outer_stop_engages_beyond_deg=134.45,actual_skirt_clearance_mm=skirt_gap,
      scope="Geometric stop and connectors only, no audio testing.")
    with (out/("h438-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def cable_plug(i):
    x,z=PORTS[i]
    P=[]
    S=((1.36,-4.61),(1.57,-4.19),(1.58,.71),(3.27,.91),(4.35,1.54),(4.86,3.04),
       (4.91,11.61),(4.32,15.15),(2.44,17.93)) if i==0 else (
      (1.26,3.29),(1.49,3.61),(1.49,7.29),(4.21,7.46),(5.11,7.83),
      (5.46,9.38),(5.39,15.18),(4.67,18.05),(2.5,21.45))
    t=np.arange(72)*math.tau/72
    for r,y in S:P.append(np.c_[x+r*np.cos(t),np.full(len(t),BY+y),z+r*np.sin(t)])
    return np.asarray(P)

def cable(points):
    A=np.asarray(points)
    P=[];t=np.arange(48)*math.tau/48
    for u in np.linspace(0.,1.,104):
        a=A[0]*(1-u)**3+3*u*(1-u)**2*A[1]+3*u*u*(1-u)*A[2]+u**3*A[3]
        d=3*(1-u)**2*(A[1]-A[0])+6*(1-u)*u*(A[2]-A[1])+3*u*u*(A[3]-A[2])
        d=d/np.linalg.norm(d);N=np.cross((0.,0.,1.),d);N=N/np.linalg.norm(N);B=np.cross(d,N)
        P.append(a+2.02*np.cos(t)[:,None]*N+2.02*np.sin(t)[:,None]*B)
    return np.asarray(P)

def proof():
    M=[solid("Photo only braided input jack finish",(.271,.274,.240),.66),
       solid("Photo only woven left lead insulating shell",(.466,.515,.457),.69),
       solid("Photo only woven right lead insulating shell",(.445,.253,.186),.64)]
    for i,(x,z) in enumerate(PORTS):
        mesh("Photo only fully separate connected audio plug "+str(i+1),sweep(cable_plug(i)),M[i],True)
        d=BY+(16.22 if i==0 else 19.23)
        Q=((x,d,z),(x,d+28.,z-.99),(x+(-1+i)*37.,d+55.2,4.2),(x+(-1+i)*64.,d+127.4,2.19))
        mesh("Photo only braided audio line leaving frame "+str(i+1),sweep(cable(Q)),M[i],True)

def stage(sc):
    L=(
      ((-.273,-.149,.364),5.37,.140,.119,(1.,.870,.773),(0.,-.008,.021)),
      ((.258,-.240,.163),2.87,.109,.117,(.890,.944,1.),(.019,-.011,.031)),
      ((.249,.255,.258),3.39,.098,.147,(1.,.936,.855),(.007,.010,.028)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    A=sc.world.node_tree.nodes["Background"].inputs
    A["Color"].default_value=(.116,.129,.144,1.);A["Strength"].default_value=.33
    sc.view_settings.exposure=-.17
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.170,.203,.181,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.107,-.160,.148),(0.,-.003,.023),.179),
       "detail":((.092,-.142,.126),(0.,-.005,.031),.136),
       "use":((.113,-.145,.169),(0.,.007,.026),.206),
       "rear":((-.114,.158,.102),(0.,.006,.022),.178)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view=="use":
        R=turn(78.)
        for n in (KNOB,MARK,TAB):sc.objects[n].matrix_world=R@sc.objects[n].matrix_world
        proof()
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    stage(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=outdir(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|rear [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
