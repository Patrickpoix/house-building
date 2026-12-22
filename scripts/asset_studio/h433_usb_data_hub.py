"""H433 / Ledge: compact four-outlet desktop USB data hub.
Mechanical visual study only. No electronics, certified mating dimensions or power claims.
Class reference: https://www.ankerjapan.com/products/a8340?variant=44435179110561
Port appearance: https://www.keyelco.com/product-pdf.cfm?p=14086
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

ASSET="H433"
HULL="01 Sage sculpted desk hub outer shell"
LID="02 Oiled cherry inset palm panel"
FRONT="03 Front apron with four true data sockets"
REAR="04 Rear inlet apron and ventilation"
BOARD="05 Deep green recessed carrier"
PAD0="06 Front soft grip strip"
PAD1="07 Rear soft grip strip"
FACES=("08 Downstream A1 metal throat","09 Downstream A2 metal throat",
  "10 Downstream C1 metal throat","11 Downstream C2 metal throat","12 Upstream C metal throat")
CORE=("13 A1 insulating tongue","14 A2 insulating tongue","15 C1 insulating tongue",
  "16 C2 insulating tongue","17 Host C insulating tongue")
DOORS=("18 Small A1 optical status bead","19 Small A2 optical status bead",
  "20 Small C1 optical status bead","21 Small C2 optical status bead")
SAGE="Matte green gray powder enamel"
CHERRY="Soft warm cherry furniture oil"
PANEL="Mild graphite front apron with painted legends"
BACKMAT="Mild graphite rear apron with painted legends"
STEEL="Neutral light nickel port linings"
COREMAT="Dusk blue insulation and cup backs"
FOAM="Dark saddle rubber strips"
PCBMAT="Muted fir carrier board"
AMBER="Warm amber telltale inserts"
CZ=13.78
F=-28.31
R=28.24
COL=(-39.15,-13.06,12.84,36.58)
REARX=-27.23
E=12
D=16
UP=(("A",COL[0],CZ,-1),("A",COL[1],CZ,-1),("C",COL[2],CZ,-1),("C",COL[3],CZ,-1),("C",REARX,CZ,1))
ALPHA={"1":("010","110","010","010","111"),"2":("111","001","111","100","111"),
       "A":("010","101","111","101","101"),"C":("111","100","100","100","111"),
       "H":("101","101","111","101","101"),"O":("111","101","101","101","111"),
       "S":("111","100","111","001","111"),"T":("111","010","010","010","010")}

class Stitched:
    def __init__(self,selector):
        self.P=[];self.F=[];self.U=[];self.I={};self.sel=selector
    def idx(self,p):
        t=tuple(round(float(x),7) for x in p)
        if t not in self.I:self.I[t]=len(self.P);self.P.append(t)
        return self.I[t]
    def face(self,p):
        self.F.append(tuple(self.idx(q) for q in p))
        if self.sel=="lid":self.U.extend((.5+q[0]/114.5,.5+q[1]/59.) for q in p)
        else:self.U.extend((.5+q[0]/116.,q[2]/28.5) for q in p)
    def between(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face((A[i],A[j],B[j]));self.face((A[i],B[j],B[i]))
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face((c,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r,x=0.,z=0.,n=D):
    A=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        A.extend(np.c_[x+sx*(w/2-r)+r*np.cos(t),z+sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def xz(A,y):
    return np.c_[A[:,0],np.full(len(A),y),A[:,1]]

def box(a,b,c,d):
    t=np.arange(E)/E
    return np.r_[np.c_[a+(b-a)*t,np.full(E,c)],np.c_[np.full(E,b),c+(d-c)*t],
                 np.c_[b-(b-a)*t,np.full(E,d)],np.c_[np.full(E,a),d-(d-c)*t]]

def loop(w,h,p=3.8):
    A=box(-1,1,-1,1);A=A/(np.sum(abs(A)**p,axis=1)**(1./p))[:,None]
    return A*np.array([w/2.,h/2.])

def rim(tag,w,h,power=None):
    return loop(w,h,(8.0 if tag=="A" else 4.1) if power is None else power)

def poly_section(xs,z0,z1):
    xx=np.r_[np.concatenate([np.linspace(a,b,E,endpoint=False) for a,b in zip(xs[:-1],xs[1:])]),xs[-1]]
    zz=np.linspace(z0,z1,E+1)
    return np.r_[np.c_[xx[:-1],np.full(len(xx)-1,z0)],np.c_[np.full(E,xx[-1]),zz[:-1]],
        np.c_[xx[:0:-1],np.full(len(xx)-1,z1)],np.c_[np.full(E,xx[0]),zz[:0:-1]]]

def round_out(P,y,w,h,r):
    Q=np.array(P,float)
    Q[:,0]*=w/(2.*abs(Q[:,0]).max());Q[:,1]=(Q[:,1]-13.6)*h/(2.*abs(Q[:,1]-13.6).max())
    K=np.array([w/2-r,h/2-r])
    C=np.clip(Q,-K,K);T=Q-C;sel=np.linalg.norm(T,axis=1)>r
    Q[sel]=C[sel]+r*T[sel]/np.linalg.norm(T[sel],axis=1)[:,None]
    Q[:,1]+=13.6
    return xz(Q,y)

def dims(kind):
    if kind=="A":return (12.58,5.40)
    if kind=="C":return (8.77,3.34)
    return (6.1,2.4)

def panel(front):
    if front:tags=("A","A","C","C");C=COL;region=(-51.2,51.2);face=F;sg=-1
    else:tags=("C","vent","vent");C=(REARX,11.2,31.23);region=(-51.2,51.2);face=R;sg=1
    bottom=6.25;top=20.95
    xs=np.r_[region[0],[(a+b)*.5 for a,b in zip(C[:-1],C[1:])],region[1]]
    Q=Stitched("apron");y0=face-sg*3.36
    for i,(x,k) in enumerate(zip(C,tags)):
        z=11.04 if k=="vent" else CZ;V=box(xs[i],xs[i+1],bottom,top)
        a=xz(V,face);b=xz(V,y0)
        w,h=dims(k)
        for t,depth in ((1.122,0.),(1.060,.247),(1.044,.68),(1.044,2.88),(1.096,3.36)):
            P=xz(rim(k,w*t,h*t)+[x,z],face-sg*depth)
            Q.between(a,P);a=P
        Q.between(a,b)
    X=poly_section(xs,bottom,top);a=xz(X,face)
    for w,h,r,z in ((109.31,23.09,5.57,0.),(110.89,24.55,6.13,.44),(110.41,24.01,5.96,3.12),(108.83,22.71,5.46,3.36)):
        P=round_out(X,face-sg*z,w,h,r);Q.between(a,P);a=P
    Q.between(a,xz(X,y0))
    return Q.done()

def case():
    spine=((104.5,20.7,4.88,-27.25),(107.64,23.40,6.12,-26.72),
        (111.82,25.42,7.19,-24.31),(113.38,26.62,7.74,-20.06),
        (114.1,27.0,7.94,-15.82),(114.1,27.0,7.94,15.92),
        (113.31,26.61,7.74,20.82),(111.85,25.4,7.14,24.31),
        (108.49,23.81,6.2,26.98),(105.28,21.39,5.46,27.62),
        (102.89,19.10,4.3,27.08),(104.71,21.78,5.11,24.09),
        (105.39,22.23,5.16,20.48),(105.39,22.23,5.16,-20.48),
        (104.71,21.88,5.1,-24.11),(102.41,19.06,4.12,-27.16))
    return np.asarray([xz(rr(w,h,r,0.,13.55),y) for w,h,r,y in spine])

def zstacks(spec):
    A=[]
    for w,d,r,z,cy in spec:
        P=rr(w,d,r,0.,cy);A.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(A)

def lid():
    spec=((103.42,45.24,10.30,25.88,.42),(104.64,46.61,10.92,26.29,.43),
      (105.5,47.22,11.23,27.29,.5),(104.87,46.30,10.94,28.26,.58),
      (103.62,45.42,10.69,28.89,.65),(100.55,42.5,10.07,29.47,.65))
    A=zstacks(spec)
    A[:,:,2]+=.29*(1-(A[:,:,0]/55.)**2)
    return A

def board():
    return zstacks(((101.3,41.8,5.11,5.42,.37),(102.8,42.4,5.72,5.86,.37),
      (102.8,42.4,5.72,7.12,.37),(101.8,41.09,5.4,7.36,.37)))

def pad(y):
    return zstacks(((84.06,5.87,2.23,0.,y),(88.89,6.20,2.80,.44,y),
      (90.54,6.64,3.01,.95,y),(90.54,6.64,3.01,1.89,y),(86.21,5.84,2.44,2.48,y)))

def throat(kind,x,z,sg):
    face=F if sg==-1 else R;w,h=dims(kind)
    out=[]
    for a,b,t in ((w+.62,h+.56,-.36),(w+.86,h+.79,-.054),(w+.86,h+.79,.33),(w+.76,h+.70,.85),
      (w+.81,h+.71,5.84),(w+.57,h+.48,6.55),(w-.321,h-.303,6.55),(w,h,5.81),
      (w,h,.47),(w-.21,h-.14,.131),(w-.18,h-.102,-.36)):
        out.append(xz(rim(kind,a,b)+[x,z],face-sg*t))
    return np.asarray(out)

def tongue(kind,x,z,sg):
    face=F if sg==-1 else R
    if kind=="A":w,h,d=9.74,1.57,1.38
    else:w,h,d=6.30,1.15,.0
    S=((w-.46,h-.25,1.01),(w,h,1.39),(w,h,5.68),(w+.27,h+.17,6.07),(w+.27,h+.17,6.92))
    return np.asarray([xz(rim(kind,a,b)+[x,z+d],face-sg*t) for a,b,t in S])

def dot(x):
    return np.asarray([xz(rr(w,h,r,x,19.97),y) for w,h,r,y in
       ((2.22,.80,.33,F-.229),(2.4,.96,.36,F-.046),(2.32,.88,.33,F+.32),(2.14,.68,.25,F+.58))])

def sweep(A,closed=False,uv="normal"):
    Q=Stitched(uv)
    for i in range(len(A)-1):Q.between(A[i],A[i+1])
    if closed:Q.between(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.done()

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def surface_art(out):
    rng=np.random.default_rng(433822);n=RESOLUTION
    t=(np.arange(n,dtype=np.float32)+.5)/n;u=t[None,:];v=t[:,None]
    a=lattice(rng,31);b=lattice(rng,621)
    D=(1.+.025*a+.021*b)[...,None]*np.array([.269,.383,.338],np.float32)
    S=material(out,SAGE,D,.536+.020*a+.033*b,.0018*a+.0049*b,114.1)
    c=lattice(rng,24);f=lattice(rng,122);g=lattice(rng,621)
    t=v+.031*np.sin(math.tau*(.91*u+.18))+.012*np.cos(math.tau*(1.7*u+.21*v))
    flow=np.sin(math.tau*(26.*t+.19*c+.097*f))
    pores=np.exp(-9.3*abs(np.sin(math.tau*(91.*t+.16*c+.15*f))))*(.59+.41*g)
    L=(1.+.080*flow+.046*c+.022*f-.069*pores)[...,None]*np.array([.556,.363,.218],np.float32)
    W=material(out,CHERRY,L,.505+.032*c+.019*f+.021*pores,.0063*flow+.0015*g-.0073*pores,106.5)
    results=[]
    p=(np.arange(n,dtype=np.float32)+.5)/n
    X=(p[None,:]-.5)*116.;Z=p[:,None]*28.5
    for z,label,xx in ((PANEL,("A1","A2","C1","C2"),COL),(BACKMAT,("HOST",),(REARX,))):
        raw=np.zeros((n,n),np.float32)
        for text,center in zip(label,xx):
            for i,c in enumerate(text):
                for j,row in enumerate(ALPHA[c]):
                    for r,v0 in enumerate(row):
                        if v0=="0":continue
                        a0=center+(i*4+r-(len(text)*4-2)*.5)*.399
                        b0=8.21+(2-j)*.399
                        ds=np.maximum(abs(X-a0),abs(Z-b0))
                        raw=np.maximum(raw,np.clip((.168-ds)*16.,0.,1.))
        K=(1.+.023*a+.012*b)[...,None]*np.array([.152,.196,.181],np.float32)
        I=np.array([.636,.676,.576],np.float32)
        K=K*(1.-raw[...,None]*.76)+raw[...,None]*I
        results.append(material(out,z,K,.607+.024*a+.024*b-.048*raw,.0022*b+.0009*a,116.))
    return S,W,*results

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Ledge physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def compose(out):
    S,W,Fp,Rp=surface_art(out)
    B=solid(STEEL,(.560,.549,.471),.363,.74)
    K=solid(COREMAT,(.118,.231,.260),.56)
    D=solid(FOAM,(.120,.141,.123),.756)
    P=solid(PCBMAT,(.063,.107,.089),.722)
    J=solid(AMBER,(.588,.357,.136),.422)
    q=J.node_tree.nodes["Principled BSDF"].inputs
    q["Emission Color"].default_value=(.713,.371,.113,1.);q["Emission Strength"].default_value=.105
    mesh(HULL,sweep(case(),True),S,True)
    mesh(LID,sweep(lid(),False,"lid"),W,True)
    mesh(FRONT,panel(True),Fp);mesh(REAR,panel(False),Rp)
    mesh(BOARD,sweep(board()),P)
    for n,y in ((PAD0,-17.31),(PAD1,17.31)):mesh(n,sweep(pad(y)),D)
    for n,m,spec in zip(FACES,CORE,UP):
        mesh(n,sweep(throat(*spec),True),B);mesh(m,sweep(tongue(*spec)),K)
    for n,x in zip(DOORS,COL):mesh(n,sweep(dot(x)),J,True)

def owners():
    return {HULL:SAGE,LID:CHERRY,FRONT:PANEL,REAR:BACKMAT,BOARD:PCBMAT,PAD0:FOAM,PAD1:FOAM,
        **{n:STEEL for n in FACES},**{n:COREMAT for n in CORE},**{n:AMBER for n in DOORS}}

def outdir(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    compose(out);bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    M=[s.material for s in o.material_slots]
    if len(M)!=1 or M[0] is None or M[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Incorrect material or UV "+o.name)
    if fmt=="blend" and m in (SAGE,CHERRY,PANEL,BACKMAT):
        I=[n.image for n in M[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed surface")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not v.is_manifold for v in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    c=sum(not v.is_manifold or not v.is_contiguous for v in b.edges)
    a=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if c or a or v<=0:raise ValueError("Actual component invalid "+str((o.name,c,a,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,maxl):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),maxl*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def gauge(M):
    all_open=[];profiles=[]
    for n,t,spec in zip(FACES,CORE,UP):
        k,x,z,sg=spec;S=(0.,-float(sg),0.);f=F if sg==-1 else R;L=f+sg*4.8
        A=M[(FRONT if sg==-1 else REAR)][1];C=M[n][1];J=M[t][1]
        for dx in ((-4.,-2.44,0.,2.44,4.) if k=="A" else (-2.8,-1.5,0.,1.5,2.8)):
            ys=(-1.87,-.77) if k=="A" else (-1.125,1.125)
            for dz in ys:
                p=(x+dx,L,z+dz)
                if any(cast(B,p,S,9.25) is not None for B in (A,C,J)):
                    raise ValueError("Real free plug corridor obstructed "+str((n,dx,dz)))
                all_open.append(n)
        dz=1.38 if k=="A" else 0
        q=cast(J,(x,L,z+dz),S,13.)
        aa=cast(C,(x,L,z+((2.93) if k=="A" else 1.84)),S,13.)
        if q is None or not .84<abs(q[1]-f)<1.15 or aa is None:
            raise ValueError("Socket shell or insulating core missing at "+n)
        P=M[t][0]
        width,height=dims(k)
        xgap=width/2.-np.max(abs(P[:,0]-x))
        zgap=height/2.-np.max(abs(P[:,2]-z))
        if not (.97<xgap<1.42 and .36<zgap<1.18):
            raise ValueError("Tongue is not correctly centered or leaves no usable cavity "+n)
        profiles.append((n,float(xgap),float(zgap)))
    return all_open,profiles

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    E=owners();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(E):raise ValueError("Extra photo props or lost hub pieces")
    M={n:inspect(o,E[n],fmt) for n,o in O.items()}
    if not 114.05<np.ptp(M[HULL][0][:,0])<114.16 or not 29.5<M[LID][0][:,2].max()<29.80:
        raise ValueError("Wrong device scale")
    for n in (LID,FRONT,REAR,PAD0,PAD1):
        if not M[HULL][1].overlap(M[n][1]):raise ValueError("Unregistered to case "+n)
    for n,spec in zip(FACES,UP):
        if not M[n][1].overlap(M[FRONT if spec[-1]==-1 else REAR][1]):
            raise ValueError("Loose connector throat "+n)
    op,fit=gauge(M)
    report=dict(status="passed",format=fmt,solids=len(M),downstream_sockets=4,host_sockets=1,
        actual_open_passage_rays=len(op),actual_tongue_x_and_z_clearance_mm=fit,
        scope="Geometry alone; no USB interoperability or power certification.")
    with (out/("h433-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def male(x,sg):
    face=F if sg==-1 else R
    out=[]
    for a,b,t in ((8.38,2.91,-.50),(8.49,2.96,.06),(8.49,2.96,4.32),(8.12,2.73,4.72),
      (7.26,1.93,4.72),(7.21,1.89,4.35),(7.39,2.01,.12),(7.42,2.05,-.50)):
        out.append(xz(rim("C",a,b)+[x,CZ],face-sg*t))
    return np.asarray(out)

def overmold(x,sg):
    face=F if sg==-1 else R
    return np.asarray([xz(rr(w,h,r,x,CZ),face-sg*t) for w,h,r,t in
      ((6.31,6.12,2.79,-15.98),(7.65,7.04,3.09,-13.49),(10.3,7.76,3.44,-11.53),
       (11.41,8.13,3.77,-8.62),(11.41,8.13,3.77,-2.09),(10.21,6.80,2.98,-.48))])

def cable_curve(P):
    P=np.asarray(P)
    R=[]
    for t in np.linspace(0.,1.,112):
        Q=P[0]*(1-t)**3+P[1]*3*t*(1-t)**2+P[2]*3*t*t*(1-t)+P[3]*t**3
        d=3*(1-t)**2*(P[1]-P[0])+6*(1-t)*t*(P[2]-P[1])+3*t*t*(P[3]-P[2])
        d=d/np.linalg.norm(d);n=np.cross(d,(0.,0.,1.));n=n/np.linalg.norm(n);a=np.cross(d,n)
        g=np.arange(48)*math.tau/48.
        R.append(Q+2.10*np.cos(g)[:,None]*n+2.10*np.sin(g)[:,None]*a)
    return np.asarray(R)

def proof():
    S=solid("Photo only connector nickel",(.535,.576,.550),.298,.69)
    for x,sg in ((COL[-1],-1),(REARX,1)):
        C=solid("Photo only warm braided gray data lead "+str(sg),(.291,.286,.225),.721)
        mesh("Photo only mating dummy connector shell "+str(sg),sweep(male(x,sg),True),S)
        mesh("Photo only connector strain relief "+str(sg),sweep(overmold(x,sg)),C,True)
        y0=(F if sg<0 else R)+sg*14.1
        # Leave the far ends outside the frame; show real strain relief, not a cut cable.
        pts=((x,y0,CZ-.21),(x,y0+sg*26.,CZ-.39),
          (x-sg*60.,y0+sg*52.,4.32),(x-sg*120.,y0+sg*112.,2.20))
        mesh("Photo only soft cable curve "+str(sg),sweep(cable_curve(pts)),C,True)

def lights(sc):
    L=(
      ((-.242,-.104,.317),4.13,.118,.085,(1.,.874,.756),(0.,-.008,.011)),
      ((.220,-.221,.147),2.64,.101,.104,(.895,.945,1.),(.010,-.013,.011)),
      ((.228,.227,.179),2.54,.093,.114,(1.,.929,.855),(.002,.008,.015)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,q)
    r=sc.world.node_tree.nodes["Background"].inputs
    r["Color"].default_value=(.112,.132,.138,1.);r["Strength"].default_value=.39
    sc.view_settings.exposure=-.19
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.199,.238,.206,1.)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((.116,-.187,.121),(0.,-.003,.016),.175),
       "detail":((.092,-.149,.074),(.017,-.014,.015),.118),
       "rear":((-.118,.173,.110),(0.,.006,.016),.172),
       "use":((.102,-.159,.137),(-.006,.001,.012),.216)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,mode)
    if view=="use":proof()
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    lights(sc)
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
