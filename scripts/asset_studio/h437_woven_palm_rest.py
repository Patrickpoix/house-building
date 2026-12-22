"""H437 / Weft: padded keyboard palm rest with shallow left and right crowns.
The cushion is a visual rest object, not a medical or posture intervention.
Class/function reference: https://www.osha.gov/etools/computer-workstations/components/wrist-palm-support
A generic keyboard only appears in the context photograph, never in either archive.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|layers [px] [spp]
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

ID="H437"
CORK="01 Beveled warm cork support plate"
FOOT=("02 Front nonslip strip","03 Rear nonslip strip")
FOAM="04 Independently shaped compressible core"
COVER="05 Oat and terra woven double crown cushion cover"
SEAM="06 Continuous braided edge piping"
FLAP="07 Envelope overlap closure patch"
LOOP="08 Open rear pull loop"
OAK="Warm cork grain"
TEXTILE="Oat linen and soft terracotta twill"
INNER="Warm light cushion foam core"
SEAM_M="Muted clay knotted thread"
FOAM_M="Soft walnut nonslip adhesive foot"
FLAP_M="Brushed dust terracotta underside textile"
CO=-2.10
XW=346.9
YW=89.13
LOOP_X=131.7
LOOP_Y=41.66
N=16

class Patch:
    def __init__(self):
        self.P=[];self.F=[];self.U=[];self.I={}
    def idx(self,q):
        t=tuple(round(float(x),7) for x in q)
        if t not in self.I:self.I[t]=len(self.P);self.P.append(t)
        return self.I[t]
    def face(self,A):
        self.F.append(tuple(self.idx(p) for p in A))
        self.U.extend((.5+p[0]/351.,.5+(p[1]-CO)/94.) for p in A)
    def band(self,A,B):
        for i in range(len(A)):
            h=(i+1)%len(A)
            self.face((A[i],A[h],B[h]));self.face((A[i],B[h],B[i]))
    def sheet(self,A):
        n,m=A.shape[:2]
        for j in range(n-1):
            for k in range(m-1):
                self.face((A[j,k],A[j+1,k],A[j+1,k+1]))
                self.face((A[j,k],A[j+1,k+1],A[j,k+1]))
    def cap(self,A):
        q=np.mean(A,axis=0)
        for i in range(len(A)):self.face((q,A[i],A[(i+1)%len(A)]))
    def done(self):return np.asarray(self.P),self.F,self.U

def rr(w,h,r,x=0.,y=0.,n=N):
    Q=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,n)
        Q.extend(np.c_[x+sx*(w/2-r)+r*np.cos(t),y+sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(Q)

def mix(a,b,t):
    return a*(1-t)+b*t

def smooth(x):
    p=np.clip(x,0.,1.);return p*p*(3.-2.*p)

def outline(w,h,r,x,y):
    P=rr(w,h,r,x,y)
    X=P[:,0];Y=P[:,1]
    f=1.50*np.exp(-((X-94.)/67.)**4)+1.63*np.exp(-((X+95.)/70.)**4)
    Y=Y-(f*(.55+.45*np.sign(Y-CO)))
    return np.c_[X,Y]

def stacks(spec,sculpt=True):
    A=[]
    for w,h,r,z,x,y in spec:
        P=(outline if sculpt else rr)(w,h,r,x,y)
        A.append(np.c_[P,np.full(len(P),z)])
    return np.asarray(A)

def frame():
    return stacks(((335.90,77.89,18.94,.82,0.,CO),(341.30,83.22,21.04,1.49,0.,CO),
       (344.80,86.60,22.46,2.62,0.,CO),(345.63,87.50,22.92,4.16,0.,CO),
       (343.2,84.96,21.71,5.34,0.,CO),(340.29,82.32,20.67,5.70,0.,CO)))

def strip(y):
    return stacks(((305.64,9.14,3.65,0.,0.,y),(316.86,11.66,4.92,.40,0.,y),
           (323.09,12.93,5.25,.97,0.,y),(323.09,12.93,5.25,1.69,0.,y),
           (317.30,11.97,4.94,2.21,0.,y)),False)

def crown(x,y):
    x=np.asarray(x);y=np.asarray(y)
    a=1.92*np.exp(-((x+82.3)/57.8)**4)
    b=1.78*np.exp(-((x-84.1)/53.4)**4)
    taper=2.46*smooth((abs(x)-127.)/47.0)
    d=np.where(y<-2.,3.69*(abs(y+2.)/46.8)**2.06,2.18*(abs(y+2.)/45.0)**2.52)
    roll=.403*np.cos((y-3.1)/29.8)
    return 18.62+a+b-taper-d+roll

def lozenge(w,h,r,level,spec):
    X=np.linspace(-w/2,w/2,154);T=np.linspace(-1.,1.,59);P=[]
    for xx in X:
        a=h/2-r+math.sqrt(max(0.,r*r-max(0.,abs(xx)-(w/2-r))**2))
        Y=CO+a*T
        f=1.50*np.exp(-((xx-94.)/67.)**4)+1.63*np.exp(-((xx+95.)/70.)**4)
        Y=Y-(f*(.55+.45*np.sign(Y-CO)))*abs(T)**1.34
        if spec=="top":Z=crown(xx,Y)+level
        else:Z=np.full(len(Y),level)
        P.append(np.c_[np.full(len(T),xx),Y,Z])
    return np.asarray(P)

def extent(P):
    return np.r_[P[:-1,0],P[-1,:-1],P[:0:-1,-1],P[0,:0:-1]]

def soft_layers(what):
    if what=="foam":
        A=lozenge(338.85,81.43,20.09,4.86,"base")
        B=lozenge(341.21,83.14,20.72,-1.15,"top")
        specs=((.08,.12),(.54,.44),(.84,.86))
    else:
        A=lozenge(342.65,84.27,21.33,4.93,"base")
        B=lozenge(XW,YW,24.37,0.,"top")
        specs=((.63,.11),(.86,.29),(1.02,.50),(1.046,.69),(1.028,.87))
    Q=Patch();Q.sheet(B)
    L=extent(A);H=extent(B);a=L
    if what=="foam":Q.sheet(A)
    for t,s in specs:
        b=mix(L,H,t);b[:,2]=mix(L[:,2],H[:,2],s)
        Q.band(a,b);a=b
    Q.band(a,H)
    if what=="cover":
        # Thin lined textile shell with a real open bottom, not a nested solid.
        I=lozenge(XW-1.74,YW-1.30,23.86,-.84,"top")
        J=extent(lozenge(341.02,83.01,20.94,5.17,"base"))
        K=extent(I)
        Q.sheet(I);Q.band(L,J);a=J
        for t,s in ((.54,.13),(.81,.32),(1.02,.56),(1.020,.78)):
            b=mix(J,K,t);b[:,2]=mix(J[:,2],K[:,2],s)
            Q.band(a,b);a=b
        Q.band(a,K)
    return Q.done()

def seam_curve():
    A=extent(lozenge(342.65,84.27,21.33,4.93,"base"))
    B=extent(lozenge(XW,YW,24.37,0.,"top"))
    return np.c_[mix(A[:,:2],B[:,:2],.966),mix(A[:,2],B[:,2],.452)]

def piping():
    # Resample by chord length for even fabric spacing along the tablet-shaped contour.
    C=seam_curve();D=np.r_[C,C[:1]]
    seg=np.r_[0.,np.cumsum(np.linalg.norm(D[1:]-D[:-1],axis=1))]
    a=np.linspace(0.,seg[-1],360,endpoint=False)
    C=np.c_[np.interp(a,seg,D[:,0]),np.interp(a,seg,D[:,1]),np.interp(a,seg,D[:,2])]
    Q=[]
    u=np.arange(20)*math.tau/20
    for i,p in enumerate(C):
        t=C[(i+1)%len(C)]-C[i-1];t=t/np.linalg.norm(t)
        n=np.cross((0.,0.,1.),t);n=n/np.linalg.norm(n);v=np.cross(t,n)
        R=.739+.041*np.cos(a[i]*math.tau/3.19+u*.86)
        k=p+.17*n
        Q.append(k+R[:,None]*np.cos(u)[:,None]*n+R[:,None]*np.sin(u)[:,None]*v)
    return np.asarray(Q)

def patch():
    return stacks(((99.02,16.06,6.13,4.42,106.44,30.43),(104.33,18.29,7.02,4.73,106.44,30.51),
      (104.33,18.29,7.02,5.19,106.44,30.51),(101.53,16.35,5.93,5.64,106.60,30.61)),False)

def loop_eye():
    S=((22.41,14.24,5.13,3.75),(23.48,15.22,5.71,4.04),(23.48,15.22,5.71,5.40),
       (22.09,13.85,4.96,5.71),(11.49,7.96,3.56,5.71),(10.60,7.07,3.25,5.34),
       (10.60,7.07,3.25,4.03),(11.58,7.99,3.56,3.75))
    return stacks(tuple((w,d,r,z,LOOP_X,LOOP_Y) for w,d,r,z in S),False)

def sweep(A,ring=False):
    Q=Patch()
    for a,b in zip(A[:-1],A[1:]):Q.band(a,b)
    if ring:Q.band(A[-1],A[0])
    else:Q.cap(A[0]);Q.cap(A[-1])
    return Q.done()

def finishes(out):
    rng=np.random.default_rng(437376);n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u=t[None,:];v=t[:,None]
    a=lattice(rng,28);g=lattice(rng,233);f=lattice(rng,681);h=lattice(rng,479)
    q=np.clip((g+.29*f-.31)*.45,0.,.45);p=np.clip((h+.26*a-.67)*.44,0.,.23)
    C=(1.+.081*a+.055*g+.027*f-.195*q+.155*p)[...,None]*np.array([.601,.422,.273],np.float32)
    A=material(out,OAK,C,.702+.037*a+.061*q,.0066*g+.0017*f-.014*q,344.)
    x=(u-.5)*351.;y=(v-.5)*94.+CO
    V=math.tau*(y*(1.78+.008*g)+.178*a);U=math.tau*(x*(1.75+.004*h)+.128*f)
    line1=np.sin(V);line2=np.sin(U)
    direction=np.sign(np.cos(math.tau*x/9.4));b=np.sin(math.tau*(x*.489+y*.486*direction)+.363*a)
    W=line1*line2;I=(.58*W+.39*b+.12*f)
    K=(1.+.099*W+.065*b+.071*a+.025*g+.023*f)[...,None]*np.array([.572,.401,.302],np.float32)
    speck=np.maximum(0.,h+.34*f-.47)
    K=K*(1.-.035*speck[...,None])
    S=material(out,TEXTILE,K,.768+.029*a+.039*W+.018*f,.0104*I+.002*h,347.)
    return A,S

def solid(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1)
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def mesh(n,data,m,soft=False):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source geometry "+n)
    q.materials.append(m);q.uv_layers.new(name="Weft physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def assemble(out):
    A,W=finishes(out)
    C=solid(INNER,(.590,.467,.346),.756);F=solid(FOAM_M,(.131,.123,.103),.771)
    T=solid(SEAM_M,(.435,.294,.221),.829);U=solid(FLAP_M,(.469,.317,.236),.801)
    mesh(CORK,sweep(frame()),A,True)
    for n,y in zip(FOOT,(-26.21,29.16)):mesh(n,sweep(strip(y)),F,True)
    mesh(FOAM,soft_layers("foam"),C,True);mesh(COVER,soft_layers("cover"),W,True)
    mesh(SEAM,sweep(piping(),True),T,True)
    mesh(FLAP,sweep(patch()),U,True)
    mesh(LOOP,sweep(loop_eye(),True),U,True)

def owners():
    return {CORK:OAK,**{n:FOAM_M for n in FOOT},FOAM:INNER,COVER:TEXTILE,SEAM:SEAM_M,FLAP:FLAP_M,LOOP:FLAP_M}

def where(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ID/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,n,fmt):
    q=[x.material for x in o.material_slots]
    if len(q)!=1 or q[0] is None or q[0].name!=n or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Wrong actual UV or material "+o.name)
    if fmt=="blend" and n in (TEXTILE,OAK):
        imgs=[v.image for v in q[0].node_tree.nodes if v.type=="TEX_IMAGE" and v.image]
        if len(imgs)<3 or not all(i.packed_file and min(i.size)>=2048 for i in imgs):raise ValueError("Missing packed fibre maps")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not h.is_manifold for h in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    a=sum(not h.is_manifold or not h.is_contiguous for h in b.edges)
    k=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if a or k or v<=0:raise ValueError("Actual solid invalid "+str((o.name,a,k,v)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def hit(T,x,y,fromz=36.):
    q,_,_,_=T.ray_cast(Vector((x,y,fromz))*.001,Vector((0.,0.,-1.)),.039)
    return None if q is None else q.z*1000.

def probe(M):
    P,T=M[COVER];V,U=M[FOAM]
    a=[];t=[]
    for x in np.linspace(-126.,126.,22):
        for y in (-28.,-16.,-3.,9.5,22.,32.):
            c=hit(T,x,y);v=hit(U,x,y)
            if c is None or v is None or abs(c-crown(x,y))>.039 or not 1.105<c-v<1.183:
                raise ValueError("Broken broad support or buried inner core "+str((x,y,c,v)))
            u=hit(T,x,y,c-.021)
            if u is None or not .795<c-u<.879 or not .259<u-v<.363:
                raise ValueError("Actual cloth thickness or the free space over the core was lost")
            a.append(c-v);t.append(c-u)
    z0=hit(T,0.,-5.2)
    b=[hit(T,x,-5.2)-z0 for x in (-88.,81.)]
    if not (1.85<b[0]<1.96 and 1.72<b[1]<1.83):raise ValueError("The two broad crowns lost their center relief")
    for x in np.linspace(LOOP_X-3.7,LOOP_X+3.7,9):
        if hit(M[LOOP][1],x,LOOP_Y+1.04) is not None:raise ValueError("Pull loop is not open")
    return a,b,t

def audit(out,fmt):
    sc=load(out,ID,fmt);bpy.context.view_layer.update()
    E=owners();O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(E):raise ValueError("Keyboard proof prop leaked into the archive")
    M={n:inspect(o,E[n],fmt) for n,o in O.items()}
    P=M[COVER][0]
    if not (345.9<np.ptp(P[:,0])<348.9 and 87.6<np.ptp(P[:,1])<90.2 and 20.3<P[:,2].max()<21.45):
        raise ValueError("Wrong full size palm rest dimensions")
    for n,k in ((COVER,CORK),(FOAM,CORK),(COVER,SEAM),(COVER,FLAP),(LOOP,FLAP),*((n,CORK) for n in FOOT)):
        if not M[n][1].overlap(M[k][1]):raise ValueError("Actual construction loose: "+str((n,k)))
    g,c,t=probe(M)
    report=dict(status="passed",format=fmt,solids=len(M),textile_over_foam_probes=len(g),
    actual_textile_shell_thickness_mm=[min(t),max(t)],
    actual_outer_dimensions_mm=np.ptp(P,axis=0).tolist(),actual_cover_to_foam_mm=[min(g),max(g)],
    shallow_crowns_over_center_mm=c,scope="Geometry and visual assembly only, not a force or medical test.")
    with (out/("h437-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def keyboard_context():
    B=solid("Photo only studio muted evergreen keyboard body",(.243,.308,.278),.61)
    K=solid("Photo only warm parchment keys",(.676,.597,.476),.59)
    S=solid("Photo only dark clay modifier keys",(.463,.349,.281),.63)
    def add(w,d,h,x,y,m,i):
        A=stacks(((w,d,2.2,h-4.87,x,y),(w-.56,d-.53,2.09,h-2.51,x,y),(w-1.41,d-1.35,1.88,h-.44,x,y),
          (w-2.32,d-2.28,1.48,h,x,y)),False)
        mesh("Photo only keyboard cap "+str(i),sweep(A),m)
    A=stacks(((343.71,107.48,9.32,1.18,0.,110.12),(350.44,112.39,11.75,3.28,0.,110.12),
       (352.87,114.17,12.46,8.80,0.,110.12),(351.98,113.40,12.13,13.51,0.,110.12),
       (348.72,109.80,10.47,15.59,0.,110.12)),False)
    mesh("Photo only compact contextual keyboard chassis",sweep(A),B,True)
    for j,y in enumerate((64.,154.1)):
        P=stacks(((312.4,7.48,3.27,.142,0.,y),(318.1,8.33,3.69,.522,0.,y),
            (318.1,8.33,3.69,1.48,0.,y)),False)
        mesh("Photo only keyboard foot "+str(j+1),sweep(P),S,True)
    i=0;dy=17.94
    lengths=((28,23,21,22,118,22,21,27,21),
      (29,17,17,17,17,17,17,17,17,17,17,17,17,34),
      (26,17,17,17,17,17,17,17,17,17,17,17,17,31),
      (25,17,17,17,17,17,17,17,17,17,17,17,17,30),
      (19,17,17,17,17,17,17,17,17,17,17,17,17,17,23))
    for j,row in enumerate(lengths):
        p=(sum(row)+(len(row)-1)*2.58)
        x=-p/2
        for k,w in enumerate(row):
            add(w,15.37,21.50+.87*j,x+w/2,72.5+dy*j,S if (k==0 or k==len(row)-1) else K,i)
            x+=w+2.58;i+=1

def stage(sc):
    L=(
       ((-.411,-.223,.462),10.5,.173,.167,(1.,.890,.772),(0.,-.013,.016)),
       ((.336,-.326,.283),6.07,.167,.148,(.897,.945,1.),(.014,.017,.016)),
       ((.382,.335,.347),5.97,.159,.171,(1.,.938,.861),(0.,.012,.009)))
    for o,(p,w,a,b,c,t) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c
        orient(o,t)
    I=sc.world.node_tree.nodes["Background"].inputs
    I["Color"].default_value=(.125,.137,.145,1.);I["Strength"].default_value=.39
    sc.view_settings.exposure=-.12
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.202,.247,.219,1.)

def render(out,fmt,view,w="1920",spp="64"):
    V={"hero":((.221,-.316,.295),(.002,-.003,.012),.468),
       "detail":((.189,-.228,.187),(.092,-.006,.012),.248),
       "use":((.221,-.365,.374),(0.,.048,.012),.552),
       "layers":((.235,-.322,.319),(0.,.012,.021),.472)}
    p,t,s=V[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,fmt)
    if view=="use":keyboard_context()
    if view=="layers":
        for n,z,y in ((COVER,.037,.009),(SEAM,.037,.009),(FLAP,.037,.009),(LOOP,.037,.009),(FOAM,.018,.003)):
            o=sc.objects[n];o.matrix_world=Matrix.Translation((0.,y,z))@o.matrix_world
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    stage(sc)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    p=where(r)
    if a=="build" and not args:return build(p)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(p,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(p,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|layers [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
