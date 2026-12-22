"""H448 / Sienna Sweep, original blunt flexible oil-paint mixing spatula.
A visibly rounded solid polymer mixing paddle, not a cutting tool. Visual asset, no fabrication claims.
Category: https://www.liquitex.com/en-row/collections/knives
Rounded polymer palette tools: https://www.liquitex.com/en-row/products/plastic-painting-knives-set
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|clearance [px] [spp]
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

ASSET="H448"
HANDLE="01 Pearwood rounded palette grip"
FERRULE="02 Warm bronze oval joining collar"
PADDLE="03 Rounded flexible mixing paddle"
PAD="04 Tactile umber thumb cushion"
PEAR="Warm toasted pear oil finish"
BRONZE="Fine brushed warm bronze joining collar"
GRAPH="Muted stone green resilient paint polymer"
SOLE="Soft ochre silicone thumb inlay"
OWN={HANDLE:PEAR,FERRULE:BRONZE,PADDLE:GRAPH,PAD:SOLE}
C=22.40
A=np.arange(80)*math.tau/80.
UNIT=np.c_[np.cos(A),np.sin(A)]
# x from handle to blunt nose, center y, center z, width and full-height section.
# Broad front never tapers into a point or cutting edge.
SWEEP=(
  (-34.83,0.,C,5.95,3.40),(-34.49,0.,C,6.49,3.77),
  (-33.89,0.,C,7.65,4.93),(-32.53,0.,C,7.93,5.19),
  (-30.61,0.,C,7.81,5.12),(-27.71,0.,C,6.59,4.04),
  (-21.0,0.,C,6.57,4.03),(-14.0,0.,C,6.17,3.90),
  (-9.62,.11,22.17,6.10,3.81),(-6.00,.21,21.18,6.03,3.68),
  (-2.71,.41,19.62,6.25,3.51),(1.16,.59,16.33,6.46,3.29),
  (5.12,.69,11.90,6.83,3.01),(8.73,.68,8.31,7.49,2.66),
  (12.16,.54,5.90,8.59,2.42),(14.67,.41,4.72,9.99,2.29),
  (17.29,.26,4.36,11.89,2.21),(20.90,.06,4.20,16.90,2.14),
  (24.45,-.12,4.12,22.32,2.08),(29.94,-.29,4.06,28.40,2.03),
  (36.27,-.41,3.98,31.21,2.00),(42.22,-.42,3.96,32.11,1.995),
  (49.67,-.26,3.965,32.07,1.978),(56.86,-.13,3.925,31.02,1.955),
  (62.43,.03,3.891,29.83,1.92),(66.80,.13,3.879,27.01,1.884),
  (69.43,.19,3.873,23.42,1.84),(71.78,.25,3.871,18.06,1.782),
  (72.71,.26,3.872,13.43,1.710),(73.15,.27,3.873,9.84,1.629),
  (73.38,.27,3.873,7.96,1.545),
)
GRIP_SECT=(
    (-109.00,-.4,23.88,8.12,7.38),(-108.49,-.4,23.92,10.79,9.77),
    (-106.25,-.35,24.06,15.14,13.28),(-102.64,-.3,24.27,18.38,15.53),
    (-96.61,-.20,24.48,21.89,17.56),(-87.80,-.04,24.65,24.35,18.52),
    (-78.30,.10,24.56,24.52,18.18),(-68.34,.25,24.24,23.58,17.36),
    (-57.82,.24,23.72,21.72,16.33),(-49.01,.16,23.22,20.01,15.22),
    (-42.42,.10,22.87,18.55,14.31),(-35.66,.06,22.63,17.76,13.76),
    (-29.30,.02,22.45,17.21,13.28),(-25.93,0.,C,16.70,12.85),
    (-22.22,0.,C,15.99,12.28),(-19.16,0.,C,15.39,11.89),
    (-18.22,0.,C,14.64,11.41),(-18.19,0.,C,8.55,5.50),
    (-18.69,0.,C,7.86,4.87),(-21.23,0.,C,7.65,4.75),
    (-30.38,0.,C,7.65,4.78),(-32.49,0.,C,7.68,4.79),
    (-34.79,0.,C,7.47,4.68),(-35.13,0.,C,6.91,4.02),
)
COLLAR_SECT=(
    (-27.69,0.,C,16.72,12.85),(-27.43,0.,C,17.32,13.34),
    (-26.62,0.,C,17.52,13.47),(-24.50,0.,C,17.08,13.16),
    (-20.96,0.,C,16.68,12.88),(-17.18,0.,C,15.52,11.90),
    (-14.38,0.,C,13.06,9.20),(-12.64,0.,C,10.28,7.54),
    (-12.08,0.,C,9.48,7.01),(-12.06,0.,C,7.15,4.66),
    (-12.64,0.,C,6.84,4.49),(-15.55,0.,C,6.82,4.42),
    (-17.59,0.,C,6.92,4.46),(-18.13,0.,C,9.20,6.45),
    (-19.13,0.,C,14.58,11.19),(-22.24,0.,C,15.60,11.92),
    (-25.90,0.,C,16.23,12.46),(-27.65,0.,C,16.18,12.31),
)
def deflect(x):
    q=np.clip((x-3.72)/69.66,0.,1.)
    return 1.038*q*q*(3.-2.*q)

class Stitch:
    def __init__(self,typ="side"):self.P=[];self.F=[];self.U=[];self.I={};self.typ=typ
    def face(self,*points):
        ids=[];uv=[]
        for p in points:
            t=tuple(round(float(x),8) for x in p)
            if t not in self.I:self.I[t]=len(self.P);self.P.append(t)
            ids.append(self.I[t]);x,y,z=t
            if self.typ=="paddle":uv.append((.5+(x-18.)/112.,.5+y/37.))
            elif self.typ=="top":uv.append((.5+(x+45.)/22.,.5+y/16.))
            elif self.typ=="proof":uv.append((.5+x/264.,.5+y/150.))
            else:uv.append((.5+(x+50.)/126.,.5+y/29.))
        self.U.extend(uv);self.F.append(tuple(ids))
    def join(self,A,B):
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A,flip=False):
        c=np.mean(A,axis=0)
        for i in range(len(A)):
            j=(i+1)%len(A)
            self.face(c,A[j] if flip else A[i],A[i] if flip else A[j])
    def data(self):return np.asarray(self.P),self.F,self.U

def section(s,p=2.27):
    x,y,z,w,h=s
    D=UNIT/(np.sum(abs(UNIT/np.array([w/2,h/2]))**p,axis=1)**(1/p))[:,None]
    return np.c_[np.full(len(D),x),D[:,0]+y,D[:,1]+z]

def loft(R,ring=False,typ="side"):
    s=Stitch(typ)
    for a,b in zip(R[:-1],R[1:]):s.join(a,b)
    if ring:s.join(R[-1],R[0])
    else:s.cap(R[0],True);s.cap(R[-1],False)
    return s.data()

def rr(w,h,r):
    p=[]
    for j,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,20)
        p.extend(np.c_[sx*(w/2-r)+r*np.cos(t),sy*(h/2-r)+r*np.sin(t)])
    return np.array(p)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def cushion():
    R=[]
    for w,h,r,z in ((19.85,9.73,4.41,30.19),(20.89,10.60,4.58,30.26),(20.74,10.51,4.55,30.70),
                    (19.91,9.81,4.40,31.23),(18.30,8.35,4.06,31.37)):
        a=rr(w,h,r)+[-47.14,.21]
        R.append(xy(a,z-(a[:,0]+47.14)*.094-.018*(a[:,1]-.21)**2))
    return loft(R,False,"top")

def parts():
    return {HANDLE:loft([section(s) for s in GRIP_SECT]),
      FERRULE:loft([section(s,2.27) for s in COLLAR_SECT],True),
      PADDLE:loft([section(s,2.27+.92*(.5+.5*math.tanh((s[0]-15.)/11.))) for s in SWEEP],False,"paddle"),
      PAD:cushion()}

def solid(n,c,r,m=0):
    P=bpy.data.materials.new(n);P.use_nodes=True;P.diffuse_color=(*c,1.)
    i=P.node_tree.nodes["Principled BSDF"].inputs
    i["Base Color"].default_value=(*c,1.);i["Roughness"].default_value=r;i["Metallic"].default_value=m
    return P

def finishes(out):
    rng=np.random.default_rng(58348)
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION;U,V=np.meshgrid(u,u)
    a=lattice(rng,34);b=lattice(rng,128);c=lattice(rng,401);d=lattice(rng,21)
    g=np.sin(math.tau*(26.7*V+1.70*d+.52*a+.22*U))+.44*np.sin(math.tau*(79*V+.72*b+.14*U))
    wood=np.array((.351,.179,.078),np.float32)[None,None,:]*(1.+.153*g+.068*a+.025*c)[...,None]
    fleck=np.clip((c-1.67)*.32,0,.56)
    mix=np.array((.195,.276,.234),np.float32)[None,None,:]*(1.+.06*a+.025*b-.075*fleck)[...,None]
    dots=np.clip(np.sin(math.tau*U*32)*np.cos(math.tau*V*18)-.10,0,.62)
    soft=np.array((.274,.121,.056),np.float32)[None,None,:]*(1.+.039*a+.083*dots)[...,None]
    D={PEAR:material(out,PEAR,wood,.512+.034*g+.027*b,.0082*g+.0021*c,125.),
      GRAPH:material(out,GRAPH,mix,.463+.045*a+.033*c,.0025*b+.0009*c,105.),
      SOLE:material(out,SOLE,soft,.675+.035*dots+.014*c,.0086*dots+.0011*b,30.),
      BRONZE:solid(BRONZE,(.427,.292,.133),.371,.65)}
    return D

def mesh(n,data,m,soft=True):
    P,F,U=data
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Sienna Sweep authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for p in q.polygons:p.material_index=0;p.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from project root")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    T=finishes(out)
    for n,d in parts().items():
        o=mesh(n,d,T[OWN[n]])
        if n==PADDLE:
            o.shape_key_add(name="Basis");k=o.shape_key_add(name="Paint contact flex")
            for v in k.data:v.co.z-=float(deflect(v.co.x*1000.))*.001
            k.value=0.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False,export_morph=True)

def inspect(o,name,fmt):
    S=[s.material for s in o.material_slots]
    if len(S)!=1 or S[0] is None or S[0].name!=name or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Invalid surface assignment "+o.name)
    if fmt=="blend" and name in (PEAR,GRAPH,SOLE):
        I=[n.image for n in S[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(I)<3 or not all(i.packed_file and min(i.size)>=2048 for i in I):raise ValueError("Missing packed finish "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not a.is_manifold for a in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not a.is_manifold or not a.is_contiguous for a in b.edges)
    zero=sum(f.calc_area()<1.e-14 for f in b.faces);V=b.calc_volume(signed=True)
    if bad or zero or V<=0:raise ValueError(f"Inward/invalid part {o.name}: edges={bad}, degenerate_faces={zero}, signed_mm3={V*1.e9:.8f}")
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.;R=BVHTree.FromBMesh(b);b.free()
    return P,R

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def vertical(R,x,y,d):
    return cast(R,(x,y,39. if d==-1. else 0.),(0.,0.,d),44.)

def mechanical(M,pressed):
    P,L=M[PADDLE];Q,R=M[HANDLE];B,F=M[FERRULE];H,J=M[PAD];D,L1=pressed
    if not -109.02<Q[:,0].min()<-108.97 or not 73.35<P[:,0].max()<73.41:
        raise ValueError("Desk hand scale lost")
    if not F.overlap(R) or not R.overlap(J) or not R.overlap(L):
        raise ValueError("Ferrule, thumb cushion or locked handle seat detached")
    if F.overlap(L) or F.overlap(L1):raise ValueError("Misaligned ferrule pinches the stem")
    for y,z in ((0.,0.),(-2.5,0.),(2.5,0.),(0.,1.48),(0.,-1.48)):
        a=cast(R,(-15.,y,C+z),(-1.,0.,0.),22.)
        if a is None or not -35.17<a[0]<-34.50 or cast(F,(-11.2,y,C+z),(-1.,0.,0.),17.) is not None:
            raise ValueError("Guide socket is not a seated open-sided passage with intact blind end")
    fit=[];t=[];d=[]
    for x in (25.,33.,41.,51.,60.,68.,72.6):
        for y in (-3.,0.,3.):
            A=vertical(L,x,y,1.);B=vertical(L,x,y,-1.);C1=vertical(L1,x,y,1.)
            if A is None or B is None or C1 is None:raise ValueError("Mixing paddle surface incomplete")
            if not 1.53<B[2]-A[2]<2.20 or A[2]<2.88 or C1[2]<1.72:
                raise ValueError("Rounded mix section or slight pressure clearance lost")
            if abs((A[2]-C1[2])-deflect(x))>.029:raise ValueError("Paint contact flex scale not preserved")
            t.append(B[2]-A[2]);d.append(A[2]-C1[2])
    for x in (-104.,-95.,-83.,-71.,-59.,-47.,-37.):
        q=vertical(R,x,0.,1.)
        if q is None or not 14.0<q[2]<20.85:raise ValueError("Handle no longer stands off the work surface")
        fit.append(q[2])
    return t,d,fit

def audit(out,fmt):
    s=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in s.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected render proof or missing component")
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    o=O[PADDLE]
    if not o.data.shape_keys or not o.data.shape_keys.key_blocks.get("Paint contact flex"):raise ValueError("No roundtrip paint contact shape")
    k=o.data.shape_keys.key_blocks["Paint contact flex"]
    if abs(k.value)>1.e-8:raise ValueError("Archive should be in its neutral shape")
    k.value=1.;bpy.context.view_layer.update()
    t,d,f=mechanical(M,inspect(o,GRAPH,fmt))
    k.value=0.;bpy.context.view_layer.update()
    r=dict(status="passed",format=fmt,closed_solids=len(O),real_paddle_section_probes=len(t),blunt_sample_thickness_mm=(min(t),max(t)),
      visual_flex_mm=(min(d),max(d)),grip_clearance_mm=(min(f),max(f)),
      scope="Blunt polymer paint-mixing spatula geometry; no material force or manufacturing certification.")
    with (out/("h448-audit-"+fmt+".json")).open("x",encoding="utf-8") as file:json.dump(r,file,indent=2)
    print(json.dumps(r),flush=True)

def board():
    R=[]
    for w,h,r,z in ((112.1,75.6,7.2,.02),(113.7,77.2,7.78,.24),(114.1,77.7,7.89,.88),(112.7,76.7,7.35,1.16)):
        R.append(xy(rr(w,h,r)+[70.,-.69],z))
    return loft(R,False,"proof")

def swath(sg):
    a=np.arange(88)*math.tau/88
    E=np.c_[np.cos(a),np.sin(a)]
    # Paint swatch swells on the tool side then feathers out, underneath a real staged contact pose.
    q=E.copy()
    q[:,0]*=(28.6 if sg==1 else 22.3)
    q[:,1]*=(12.7 if sg==1 else 7.4)*(1.-.30*E[:,0])
    if sg==1:q[:,0]+=95.0;q[:,1]+=-1.48+.12*(q[:,0]-95.)
    else:q[:,0]+=99.2;q[:,1]+=7.34+.11*(q[:,0]-99.2)
    cx=np.mean(q,axis=0)
    R=[]
    for k,z in ((.91,1.103),(.99,1.127),(1.00,1.254),(.967,1.416),(.829,1.75),(.619,2.02),(.402,2.214),(.212,2.368)):
        P=(q-cx)*k+cx
        b=z+(.418 if sg>0 else .19)*((99.-P[:,0])/36.)*(k**.85)
        R.append(xy(P,b))
    return loft(R,False,"proof")

def dollop(x,y,z,w,h):
    A=rr(w,h,min(w,h)*.478)
    R=[]
    for k,t in ((.86,1.098),(1.0,1.186),(.963,1.33),(.838,1.69),(.694,z*.704),(.459,z*.93),(.223,z)):
        P=A*k+[x+.46*(1.-k),y-.51*(1.-k)]
        R.append(xy(P,t))
    return loft(R,False,"proof")

def table_pose(use_board):
    data=parts()
    G=data[HANDLE][0]
    G=G[G[:,0]<-48.]
    P=data[PADDLE][0]
    P=P[P[:,0]>12.].copy()
    if use_board:P[:,2]-=deflect(P[:,0])
    board_h=1.16 if use_board else 0.
    def h(A,a):return np.min(A[:,2]*math.cos(a)-A[:,0]*math.sin(a))
    lo,hi=math.radians(-14.),0.
    for _ in range(46):
        a=(lo+hi)*.5
        if h(G,a)<h(P,a)-board_h:lo=a
        else:hi=a
    a=(lo+hi)*.5
    z0=-min(h(G,a),h(P,a)-board_h)+.016
    tip=P[(P[:,0]>72.1)&(abs(P[:,1])<2.44)]
    z=min(tip[:,2]*math.cos(a)-tip[:,0]*math.sin(a))+z0
    return a,z0,z

def proof(tip_surface):
    H=solid("Photo only unpolished cream studio mixing slab",(.422,.407,.322),.755)
    mesh("Photo only artist mixing slab",board(),H,True)
    P=solid("Photo only opaque sienna oil",(.381,.129,.060),.487)
    Q=solid("Photo only opaque ochre oil",(.557,.287,.072),.484)
    T=solid("Photo only bone tone oil",(.677,.571,.374),.481)
    G=solid("Photo only blue green oil",(.099,.246,.228),.502)
    mesh("Photo only wide blended stroke",swath(1),P,True)
    mesh("Photo only warm color feather",swath(-1),Q,True)
    mesh("Photo only exposed thick paint at the blunt paddle",dollop(73.13,.24,tip_surface+.135,10.8,9.03),P,True)
    for j,(x,y,z,w,h,c) in enumerate(((111.4,-24.1,3.88,15.24,10.90,T),(84.4,23.12,3.64,16.1,10.6,Q),
        (61.0,-24.3,4.19,11.9,10.13,G),(118.43,18.4,3.78,11.9,9.88,P))):
        mesh("Photo only impasto pigment "+str(j),dollop(x,y,z,w,h),c,True)

VIEWS={
    "hero":((.113820,-.165776,.196276),(-.016180,-.002776,.011276),.213),
    "detail":((.088,-.116,.087),(-.012,0.,.014),.136),
    "use":((.106006,-.184726,.228811),(.019006,-.008726,.004811),.315),
    "clearance":((.048727,-.185339,.043706),(-.018273,-.002339,.010706),.247),
}
def lights(S):
    L=(
      ((-.171,-.153,.283),6.71,.144,.127,(1.,.911,.782),(-.022,-.007,.019)),
      ((.241,-.184,.127),4.29,.111,.143,(.880,.955,1.),(.019,-.004,.014)),
      ((.158,.209,.226),4.86,.133,.146,(1.,.879,.749),(.001,.001,.012)))
    for o,(p,w,a,b,c,q) in zip([o for o in S.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    b=S.world.node_tree.nodes["Background"].inputs;b["Color"].default_value=(.112,.134,.132,1.);b["Strength"].default_value=.386
    S.view_settings.exposure=-.20
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.175,.229,.208,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    S=load(out,ASSET,fmt)
    a,z0,h=table_pose(view=="use")
    if view=="use":
        proof(h)
        S.objects[PADDLE].data.shape_keys.key_blocks["Paint contact flex"].value=1.
    Transform=Matrix.Translation((0.,0.,z0*.001))@Matrix.Rotation(a,4,"Y")
    for n in OWN:
        o=S.objects[n];o.matrix_world=Transform@o.matrix_world
    c=studio(S);lights(S);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    S.render.resolution_x=int(w);S.render.resolution_y=int(w)*3//4;S.render.resolution_percentage=100
    S.cycles.samples=int(spp);S.render.image_settings.file_format="PNG";S.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
