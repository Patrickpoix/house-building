"""H447 / Rainfield, original studio watercolor palette for controlled wet dilution.
Three independent sloped wash troughs and six removable glaze-lined color pans.
Class references: https://www.holbein.co.jp/en/products/removable-pans-palette.html
and https://www.jacksonsart.com/en-us/ceramic-palette-slanted-10-wells
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|pans [px] [spp]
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

ASSET="H447"
TRAY="01 Slip cast ceramic wash deck"
BASE="02 Warm ash weighted counter plinth"
PANS=tuple(f"1{j+1} Removable pigment pan" for j in range(6))
PADS=tuple(f"2{j+1} Counter cushion" for j in range(4))
GLAZE="Cream iron-speckled ceramic glaze"
ASH="Raked grain warm oiled ash plinth"
CUP="Pale young celadon pigment pans"
MAT="Muted cinnamon cushion"
OWN={TRAY:GLAZE,BASE:ASH,**{n:CUP for n in PANS},**{n:MAT for n in PADS}}
XS=(-116.,45.7,80.85,116.)
YS=(-74.7,-24.9,24.9,74.7)
TOP=18.82
W=232.
H=149.4
N=24
RAD=10.19
SPECS=(
    (-36.50,-49.8,145.0,41.32,10.08,-.050,.00),
    (-34.82,0.,143.3,41.61,9.15,.040,.009),
    (-37.23,49.8,144.0,41.81,8.63,-.043,-.010),
)
LOC=tuple((j,i,(XS[i]+XS[i+1])/2,(YS[j]+YS[j+1])/2) for j in range(3) for i in (1,2))
RING=((.998,0),(.981,.32),(.948,1.20),(.903,2.60),(.837,3.91),(.746,4.56))

class Stitch:
    def __init__(self,typ="tray",center=(0,0)):
        self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ;self.center=center
    def face(self,*vv):
        f=[]
        cx,cy=self.center
        for v in vv:
            q=tuple(round(float(k),8) for k in v)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            f.append(self.I[q]);x,y,z=q
            if self.typ=="cup":st=((x-cx)/30.5+.5,(y-cy)/39.3+.5)
            elif self.typ=="ash":st=(x/240.+.5,y/156.+.5)
            else:st=(x/W+.5,y/H+.5)
            self.U.append(st)
        self.F.append(tuple(f))
    def join(self,A,B,closed=True):
        for j in range(len(A) if closed else len(A)-1):
            k=(j+1)%len(A)
            self.face(A[j],A[k],B[k]);self.face(A[j],B[k],B[j])
    def cap(self,A,c=None,flip=False):
        if c is None:c=np.mean(A,axis=0)
        for j in range(len(A)):
            k=(j+1)%len(A)
            self.face(c,A[k] if flip else A[j],A[j] if flip else A[k])
    def data(self):return np.asarray(self.P),self.F,self.U

def xy(A,z):
    return np.c_[A,np.broadcast_to(z,len(A))]

def cell(a,b,c,d):
    def ls(x,y):return np.linspace(x,y,N,endpoint=False)
    return np.r_[np.c_[ls(a,b),np.full(N,c)],np.c_[np.full(N,b),ls(c,d)],
                 np.c_[ls(b,a),np.full(N,d)],np.c_[np.full(N,a),ls(d,c)]]

def rr(w,h,r):
    P=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,17)
        P.extend(np.c_[sx*(w/2-r)+r*np.cos(t),sy*(h/2-r)+r*np.sin(t)])
    return np.asarray(P)

def soft(Q,W0,H0,r):
    A=np.array([W0/2-r,H0/2-r]);B=np.clip(Q,-A,A);D=Q-B;v=np.linalg.norm(D,axis=1)
    q=Q.copy();mask=v>r;q[mask]=B[mask]+r*D[mask]/v[mask,None]
    return q

def outline(Q,w,h,r):
    return soft(Q*np.array([w/W,h/H]),w,h,r)

def well_profile(Q,x,y,w,h,p):
    A=Q-np.array([x,y])
    return A/np.sum(abs(A/np.array([w/2.,h/2.]))**p,axis=1)[:,None]**(1/p)

def raw_wash(j):
    x,y,w,h,z,sx,sy=SPECS[j]
    L=well_profile(cell(XS[0],XS[1],YS[j],YS[j+1]),x,y,w,h,3.79)
    Q=[]
    for k,drop in RING:
        R=L*k
        z0=TOP-drop
        q=np.clip(drop/6.5,0.,1.)*.40
        Q.append(xy(R+[x,y],z0+q*(sx*R[:,0]+sy*R[:,1])))
    for k,raised in ((.647,2.54),(.552,1.263),(.440,.568),(.310,.260),(.185,.039)):
        R=L*k
        Q.append(xy(R+[x,y],z+raised+sx*R[:,0]+sy*R[:,1]))
    return Q,np.array([x,y,z])

def slot(j,i):
    C=cell(XS[i],XS[i+1],YS[j],YS[j+1])
    x=(XS[i]+XS[i+1])/2; y=(YS[j]+YS[j+1])/2
    A=well_profile(C,x,y,30.34,42.16,3.86)
    Y=[]
    for k,z in ((.998,TOP),(.967,18.51),(.946,17.84),(.919,16.83),(.890,15.18),
                (.857,14.52),(.828,14.338),(.658,14.300),(.479,14.300),(.275,14.300)):
        Y.append(xy(A*k+[x,y],z))
    return Y,np.array([x,y,14.300])

def ceramic():
    S=Stitch("tray")
    for j in range(3):
        for i in range(3):
            Q=cell(XS[i],XS[i+1],YS[j],YS[j+1])
            O=xy(soft(Q,W,H,RAD),TOP)
            R,C=raw_wash(j) if i==0 else slot(j,i)
            S.join(O,R[0])
            for a,b in zip(R[:-1],R[1:]):S.join(a,b)
            S.cap(R[-1],C)
    T=[]
    for i in range(3):T.extend(cell(XS[i],XS[i+1],YS[0],YS[1])[:N])
    for j in range(3):T.extend(cell(XS[-2],XS[-1],YS[j],YS[j+1])[N:2*N])
    for i in reversed(range(3)):T.extend(cell(XS[i],XS[i+1],YS[-2],YS[-1])[2*N:3*N])
    for j in reversed(range(3)):T.extend(cell(XS[0],XS[1],YS[j],YS[j+1])[3*N:])
    T=np.asarray(T)
    R=[xy(outline(T,w,h,r),z) for w,h,r,z in (
       (W,H,RAD,TOP),(233.42,150.59,10.23,18.48),(234.41,151.84,10.73,17.24),
       (234.53,151.98,10.74,15.43),(233.98,151.19,10.69,10.81),
       (232.21,149.82,10.26,7.75),(230.05,147.32,9.93,6.38),(227.16,144.55,9.54,5.55))]
    for a,b in zip(R[:-1],R[1:]):S.join(a,b)
    S.cap(R[-1],flip=True)
    return S.data()

def loft(R,ring=False,typ="tray",center=(0,0)):
    S=Stitch(typ,center)
    for a,b in zip(R[:-1],R[1:]):S.join(a,b)
    if ring:S.join(R[-1],R[0])
    else:S.cap(R[0],flip=True);S.cap(R[-1])
    return S.data()

def plinth():
    return loft([xy(rr(w,h,r),z) for w,h,r,z in (
       (226.34,145.15,10.97,1.07),(232.51,151.81,11.21,1.33),
       (237.31,156.43,12.55,2.97),(237.58,156.91,12.69,4.34),
       (235.24,154.74,11.67,5.61),(231.96,151.76,10.94,6.06))],False,"ash")

def cushion(x,y):
    return loft([xy(rr(w,h,r)+[x,y],z) for w,h,r,z in (
       (16.43,13.58,5.13,0.),(17.35,14.57,5.49,.31),(17.29,14.63,5.52,1.41),
       (16.16,13.51,5.17,1.59))])

def cup(x,y):
    A=rr(2.,2.,.995)
    AD=A/np.linalg.norm(A,axis=1)[:,None]
    # Finger lip projects on the rear only, outside the seating skirt.
    S=[]
    for w,h,z,tab in ((22.18,30.58,14.384,0.),(22.69,31.05,14.545,0.),(23.47,31.88,15.33,0.),
      (24.91,33.06,17.26,0.),(26.14,35.22,19.28,.45),(27.13,36.41,20.90,.935),
      (27.28,36.54,21.28,1.12),(26.70,36.30,21.69,.974),(24.39,34.04,21.71,.66),
      (23.63,33.82,21.37,.33),(22.78,32.42,20.31,.04),(21.45,30.92,17.61,0.),
      (19.51,28.39,16.46,0.),(17.46,26.08,16.223,0.)):
        Q=AD/(np.sum(abs(AD/[w/2,h/2])**3.93,axis=1)**(1/3.93))[:,None]
        Q[:,1]+=tab*np.maximum(AD[:,1],0.)**10
        S.append(xy(Q+[x,y],z))
    return loft(S,False,"cup",(x,y))

def parts():
    d={TRAY:ceramic(),BASE:plinth()}
    d.update({n:cup(x,y) for n,(_,_,x,y) in zip(PANS,LOC)})
    d.update({n:cushion(x,y) for n,(x,y) in zip(PADS,((-87.52,-52.55),(-87.52,52.55),(87.52,-52.55),(87.52,52.55)))})
    return d

def solid(n,c,r,m=0):
    M=bpy.data.materials.new(n);M.use_nodes=True;M.diffuse_color=(*c,1.)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return M

def finishes(out):
    rng=np.random.default_rng(477013)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(rng,34);b=lattice(rng,130);c=lattice(rng,420);d=lattice(rng,19)
    fleck=np.clip((c-1.82)*.49,0.,.55)
    edge=np.clip((np.maximum(abs(U-.5),abs(V-.5))-.457)/.036,0.,1.)
    clay=np.array((.647,.584,.479),np.float32)[None,None,:]*(1+.042*a+.026*b-.150*fleck)[...,None]
    glaze_shade=np.array((.362,.265,.154),np.float32)
    clay=clay*(1.-edge[...,None]*.176)+glaze_shade*edge[...,None]*.176
    waterglass=np.array((.498,.568,.433),np.float32)[None,None,:]*(1+.049*a+.012*b-.114*fleck)[...,None]
    G=np.sin(math.tau*(37.*V+1.02*d+.91*a+.21*U))+.37*np.sin(math.tau*(91*V+.7*b))
    tex=np.array((.385,.211,.094),np.float32)[None,None,:]*(1+.119*G+.067*a+.036*b)[...,None]
    return {
      GLAZE:material(out,GLAZE,clay,.465+.035*a+.021*c+.031*edge,.0018*b+.0006*c,185.),
      CUP:material(out,CUP,waterglass,.471+.038*a+.017*c,.0018*b+.0006*c,47.7),
      ASH:material(out,ASH,tex,.595+.048*G+.019*b,.0087*G+.0019*c,195.),
      MAT:solid(MAT,(.177,.109,.070),.786)}

def mesh(n,d,m,soft0=False,pivot=(0.,0.,0.)):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata(((P-np.array(pivot))*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid mesh "+n)
    q.materials.append(m);q.uv_layers.new(name="Rainfield authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft0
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
    M=finishes(out)
    piv={n:(x,y,14.384) for n,(_,_,x,y) in zip(PANS,LOC)}
    for n,d in parts().items():mesh(n,d,M[OWN[n]],True,piv.get(n,(0,0,0)))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                              export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,name,fmt):
    M=[s.material for s in o.material_slots]
    if len(M)!=1 or M[0] is None or M[0].name!=name or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Wrong material slots or UV "+o.name)
    if fmt=="blend" and name in (GLAZE,CUP,ASH):
        I=[n.image for n in M[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed PBR "+o.name)
    ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ob.to_mesh();b=bmesh.new();b.from_mesh(m)
    b.transform(o.matrix_world);ob.to_mesh_clear()
    if fmt=="glb" and any(not v.is_manifold for v in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    if any(not v.is_manifold or not v.is_contiguous for v in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces) or b.calc_volume(signed=True)<=0:
        raise ValueError("Not a closed ceramic unit "+o.name)
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def height(T,x,y):
    q=cast(T,(x,y,39.),(0,0,-1),43.)
    if q is None:raise ValueError("Lost ceramic floor")
    return float(q[2])

def mechanical(M):
    A,T=M[TRAY];B,F=M[BASE]
    if not (234.36<np.ptp(A[:,0])<234.64 and 151.81<np.ptp(A[:,1])<152.08 and T.overlap(F)):
        raise ValueError("Slab does not seat on joinery plinth")
    for n in PADS:
        p,R=M[n]
        if abs(p[:,2].min())>1.e-6 or not R.overlap(F):raise ValueError("Foot lift")
    depths=[];slopes=[];probes=0
    for j,(x,y,w,h,z,sx,sy) in enumerate(SPECS):
        deep=height(T,x,y)
        a,b=height(T,x-23.,y),height(T,x+23.,y)
        slope=(b-a)/46.
        if abs(deep-z)>.035 or not .036<abs(slope)<.055 or slope*sx<=0:
            raise ValueError("Missing functional dilution slope "+str((j,b,a,slope)))
        G=[]
        for dx in np.linspace(-37.,37.,9):
            for dy in np.linspace(-8.,8.,7):
                q=height(T,x+dx,y+dy)
                if not 7.15<q<15.25:raise ValueError("No true wash depression "+str((j,dx,dy,q)))
                probes+=1;G.append(q)
        if not 18.75<height(T,x,y+23.84)<18.87:
            raise ValueError("No ridge between liquid cells")
        depths.append(TOP-min(G));slopes.append(slope)
    seats=[]
    for n,(j,i,x,y) in zip(PANS,LOC):
        P,K=M[n];gap=float(P[:,2].min()-height(T,x,y))
        if not .079<gap<.091 or T.overlap(K):raise ValueError("Pan floating or binding "+str((n,gap)))
        if not 16.19<height(K,x,y)<16.27:raise ValueError("Solid block in place of pigment pan")
        for dx,dy in ((-7.,0.),(7.,0.),(0.,-9.),(0.,9.)):
            if not 15.90<height(K,x+dx,y+dy)<17.7:raise ValueError("Pan water cup lacks floor")
            if not 14.288<height(T,x+dx,y+dy)<14.375:raise ValueError("Pan seat sloped or missing")
        seats.append(gap)
    return probes,depths,slopes,seats

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected paint props or missing accessory")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    probes,depths,slopes,gap=mechanical(M)
    P={}
    for n in PANS:
        o=O[n];imm=o.matrix_world.copy()
        for dz in (1.0,3.40,7.0):
            o.matrix_world=Matrix.Translation((0.,0.,dz*.001))@imm
            bpy.context.view_layer.update()
            Q=inspect(o,CUP,fmt)[1]
            if Q.overlap(M[TRAY][1]):raise ValueError("Pan cannot be lifted through the real seat")
        o.matrix_world=imm
    d=dict(status="passed",format=fmt,closed_solids=len(O),wash_wells=3,removable_color_pans=6,
           broad_wash_floor_probes=probes,wash_depth_mm=depths,wash_floor_grade=slopes,
           cup_seating_gap_mm=gap,pan_lift_test_mm=[1.,3.40,7.0])
    with (out/("h447-audit-"+fmt+".json")).open("x",encoding="utf-8") as f:json.dump(d,f,indent=2)
    print(json.dumps(d),flush=True)

def wash_paint(j,z):
    P,C=raw_wash(j)
    Q=np.asarray(P+[np.broadcast_to(C,P[0].shape)])
    ix=[]
    for i in range(Q.shape[1]):
        R=Q[:,i]
        q=np.where((R[:-1,2]>=z)&(R[1:,2]<z))[0]
        if not len(q):raise ValueError("Photo paint level above rim or below floor")
        k=q[0];a,b=R[k],R[k+1]
        d=(z-a[2])/(b[2]-a[2])
        v=a*(1.-d)+b*d
        ix.append(v[:2])
    p=np.asarray(ix);xy0=C[:2]
    Q=[]
    for k,d in ((.959,-.105),(.997,-.029),(.999,0.),(.985,.058),(.955,.104)):
        Q.append(xy((p-xy0)*k+xy0,z+d))
    return loft(Q)

def pan_paint(x,y):
    S=rr(18.42,27.15,6.67)+[x,y]
    return loft([xy(S,16.740),xy(S,17.043),xy((S-[x,y])*.964+[x,y],17.126)])

def brush():
    # A simple round studio brush is a photograph prop only, not an additional allocated category.
    a=np.arange(68)*math.tau/68
    D=np.c_[np.cos(a),np.sin(a)]
    axis=np.array((.991,-.133,.0015));axis/=np.linalg.norm(axis)
    n=np.cross(axis,[0,0,1.]);n/=np.linalg.norm(n);k=np.cross(n,axis)
    root=np.array((-27.3,-86.5,3.55))
    def sec(A):
        return loft([root+axis*d+(D[:,0,None]*n+D[:,1,None]*k)*r for d,r in A])
    ink=solid("Photo only dark sable fibers",(.116,.077,.047),.889)
    neck=solid("Photo only aged brass ferrule",(.448,.341,.145),.391,.60)
    handle=solid("Photo only warm rosewood brush",(.278,.106,.048),.525)
    mesh("Photo only watercolor brush tuft",sec(((-16.,.15),(-12.42,.86),(-7.12,2.18),(-3.52,2.68),(.52,2.37))),ink,True)
    mesh("Photo only watercolor brush ferrule",sec(((-.28,2.38),(.44,2.59),(12.27,2.82),(15.08,2.85),(16.05,2.68))),neck,True)
    mesh("Photo only brush lacquered handle",sec(((14.69,2.62),(17.26,3.08),(27.14,3.34),(48.78,2.70),
            (72.13,1.92),(90.67,1.10),(98.77,.43))),handle,True)

def tinted(name,c):
    M=solid(name,c,.532)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["IOR"].default_value=1.34;q["Specular IOR Level"].default_value=.22
    return M

def use(sc):
    C=((.192,.321,.279),(.405,.240,.072),(.293,.096,.073))
    for j,col in enumerate(C):
        mesh("Photo only watered pigment "+str(j),wash_paint(j,SPECS[j][4]+(1.52,1.82,1.95)[j]),
              tinted("Photo only watered glaze pig "+str(j),col),True)
    for i,(_,_,x,y) in enumerate(LOC):
        P=(.209,.344,.291) if i in (0,4) else ((.435,.225,.073) if i in (1,3) else (.435,.144,.103))
        mesh("Photo only concentrated color "+str(i),pan_paint(x,y),tinted("Photo only concentrated pigment "+str(i),P),True)
    brush()

VIEWS={
    "hero":((.117671,-.226290,.315791),(.000671,-.001290,.010791),.365),
    "detail":((-.076,-.233,.102),(-.020,-.022,.011),.166),
    "use":((.049091,-.220908,.319716),(.003091,-.013908,.019716),.348),
    "pans":((.173395,-.217939,.229840),(.034395,-.019939,.018840),.410),
}
def lights(sc):
    L=(
       ((-.235,-.241,.413),9.41,.151,.176,(1.,.913,.817),(0.,-.014,.015)),
       ((.279,-.182,.177),4.46,.113,.113,(.889,.960,1.),(.017,-.021,.016)),
       ((.225,.232,.237),5.72,.129,.112,(1.,.878,.767),(.018,.025,.013)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=sc.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.115,.138,.135,1.);b["Strength"].default_value=.381
    sc.view_settings.exposure=-.25
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.184,.238,.209,1.)

def render(out,fmt,view,w="1920",spp="64"):
    p,t,z=VIEWS[view];f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    if view=="use":use(sc)
    if view=="pans":
        for n,q in zip((PANS[1],PANS[3]),((.071,-.025,-.0143),(.076,.017,-.0143))):
            o=sc.objects[n];o.matrix_world=Matrix.Translation(q)@o.matrix_world
    c=studio(sc);lights(sc)
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    out=directory(args[0]);cmd=args[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(args)==3 and args[2] in ("blend","glb"):audit(out,args[2])
    elif cmd=="render" and len(args) in (4,5,6) and args[2] in ("blend","glb") and args[3] in VIEWS:
        render(out,*args[2:])
    else:raise ValueError(__doc__)
