"""H443 / Quiet Veil, original removable 14-in 16:10 laptop privacy filter.
Home accessory, optical-geometry illustration only; no tested privacy angle or certified laptop fit.
Size/category: https://www.3m.com/3M/en_XW/p/d/v101851354/
Removable class reference: https://www.kensington.com/en-gb/p/products/data-protection/privacy-screens/magpro-magnetic-privacy-screen-filter-for-laptops-14-1610/
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|face|side|remove|detail|control [px] [spp]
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

ASSET="H443"
WIDTH,HEIGHT=301.22,188.26
PITCH,THICK,DEPTH=.282,.047,.430
# 1,060 individually editable geometry cells are represented in one named mesh.
N=1060
CENTERS=(np.arange(N)-(N-1)/2)*PITCH
FRONT="01 Thin matte viewer-side optical skin"
BACK="02 Thin matte display-side optical skin"
CORE="03 Vertical black louver array"
RIM="04 Dark narrow sealed perimeter"
RAIL="05 Removable smoked sage top bridge"
TAB="06 Thumb lift warm clay loop"
SHOE=("07 Left attachment shoe","08 Right attachment shoe")
BUMPER=("09 Left lower spacer","10 Right lower spacer")
COUNTERX=(-71.42,71.42)
COUNTERZ=96.72
GLASS="Low-glare clear optical polymer"
BLACK="Light absorbing louver resin"
EDGE="Dark smoke sealed perimeter"
SAGE="Smoked sage baked bridge"
CLAY="Warm terracotta woven pull texture"
BRASS="Brushed warm nickel mounting shoes"
SOFT="Satin graphite soft pads"
OWN={FRONT:GLASS,BACK:GLASS,CORE:BLACK,RIM:EDGE,RAIL:SAGE,TAB:CLAY,
    **{n:BRASS for n in SHOE},**{n:SOFT for n in BUMPER}}

class Stitch:
    def __init__(self,typ="panel"):self.P=[];self.F=[];self.uv=[];self.I={};self.typ=typ
    def tri(self,*points):
        row=[]
        for p in points:
            q=tuple(round(float(a),8) for a in p)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            row.append(self.I[q])
            x,y,z=q
            uv=((x+151.5)/303.,(z-91.5)/11.8) if self.typ=="rail" else (
               ((x-105.)/28.,(z-94.)/12.8) if self.typ=="tab" else ((x+WIDTH/2)/WIDTH,(z+HEIGHT/2)/HEIGHT))
            self.uv.append(uv)
        self.F.append(tuple(row))
    def join(self,A,B):
        for j in range(len(A)):
            k=(j+1)%len(A)
            self.tri(A[j],A[k],B[k]);self.tri(A[j],B[k],B[j])
    def cap(self,A,flipped):
        M=np.mean(A,axis=0)
        for j in range(len(A)):
            k=(j+1)%len(A)
            self.tri(M,A[k] if flipped else A[j],A[j] if flipped else A[k])
    def data(self):return np.asarray(self.P),self.F,self.uv

def rr(w,h,r):
    A=[]
    for j,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,18)
        A.extend(np.c_[a*(w/2-r)+r*np.cos(t),b*(h/2-r)+r*np.sin(t)])
    return np.asarray(A)

def place(A,y,x=0,z=0):
    return np.c_[A[:,0]+x,np.full(len(A),y),A[:,1]+z]

def loft(rings,wall=False,typ="panel"):
    b=Stitch(typ)
    for a,c in zip(rings[:-1],rings[1:]):b.join(a,c)
    if wall:b.join(rings[-1],rings[0])
    else:b.cap(rings[0],True);b.cap(rings[-1],False)
    return b.data()

def plate():
    return {n:loft([place(rr(WIDTH-2*k,HEIGHT-2*k,3.52-k),y) for k,y in specs]) for n,specs in (
       (FRONT,((.055,-.281),(0,-.263),(0,-.224),(.042,-.216))),
       (BACK,((.042,.216),(0,.224),(0,.263),(.055,.281))))}

def rim():
    R=[]
    for k,y in ((.02,-.219),(-.255,-.171),(-.27,.150),(-.12,.271),
        (.08,.298),(.701,.302),(.872,.222),(.884,-.193),(.72,-.268),(.12,-.270)):
        R.append(place(rr(WIDTH-2*k,HEIGHT-2*k,3.52-k),y))
    return loft(R,True)

def height_limit(x):
    w=WIDTH/2-.72
    h=HEIGHT/2-.68
    R=2.82
    return h-R+math.sqrt(R*R-max(0,abs(x)-(w-R))**2)

def louver_parts():
    P=[];F=[];U=[]
    c0=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
       [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    for c in CENTERS:
        a,b=c-THICK/2,c+THICK/2
        H=height_limit(max(abs(a),abs(b)))
        t=.5*DEPTH
        q=np.array(((a,-t,-H),(b,-t,-H),(b,-t,H),(a,-t,H),(a,t,-H),(b,t,-H),(b,t,H),(a,t,H)))
        F.extend((c0+len(P)).tolist());P.extend(q)
        for f in c0:
            U.extend((.5+q[j,0]/WIDTH,.5+q[j,2]/HEIGHT) for j in f)
    return np.asarray(P),F,U

def rail():
    a=[]
    for w,h,r,y,z in ((289.24,7.15,2.01,-1.26,97.19),(299.47,8.32,2.47,-1.075,96.96),
        (301.82,8.62,2.65,-.748,96.78),(301.82,8.62,2.65,.377,96.78),
        (299.77,8.32,2.49,.676,96.79),(296.83,8.02,2.42,.772,96.76)):
        a.append(place(rr(w,h,r),y,0.,z))
    return loft(a,False,"rail")

def tab():
    a=[]
    for w,h,r,y,z in ((23.50,11.87,4.72,-.273,100.54),(24.13,12.29,4.83,-.172,100.59),
        (24.02,12.25,4.79,.523,100.59),(23.34,11.76,4.52,.676,100.55),
        (12.23,4.41,2.04,.667,103.46),(11.71,3.90,1.88,.476,103.45),
        (11.72,3.87,1.87,-.113,103.45),(12.17,4.32,2.02,-.231,103.46)):
        a.append(place(rr(w,h,r),y,118.55,z))
    return loft(a,True,"tab")

def shoe(x):
    return loft([place(rr(w,h,r),y,x,COUNTERZ) for w,h,r,y in (
      (51.67,2.55,1.15,.589),(52.8,3.07,1.36,.658),(52.85,3.08,1.40,1.036),(52.43,2.81,1.32,1.091))])

def bumper(x):
    return loft([place(rr(w,h,r),y,x,-92.75) for w,h,r,y in (
        (10.28,1.06,.48,.210),(10.57,1.18,.53,.287),(10.49,1.17,.55,.87),(10.13,1.01,.466,1.039))])

def parts():
    d=plate()
    d.update({CORE:louver_parts(),RIM:rim(),RAIL:rail(),TAB:tab(),
       **{n:shoe(x) for n,x in zip(SHOE,COUNTERX)},
       **{n:bumper(x) for n,x in zip(BUMPER,(-125.22,125.22))}})
    return d

def solid(n,c,r,m=0):
    t=bpy.data.materials.new(n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    q=t.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1.);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return t

def surfaces(out):
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(u,u)
    a=lattice(U,V,171,27,549);b=lattice(U,V,263,71,715)
    c=lattice(U,V,18,21,314);g=lattice(U,V,405,201,817)
    R=np.array([.145,.198,.161],np.float32)[None,None,:]*(1.+.066*a+.045*b+.03*g)[...,None]
    copper=np.array((.530,.354,.154),np.float32)
    d=np.clip((.006-abs(V-.485))*450.,0.,.80)*((U>.085)&(U<.902))
    R=R*(1.-d[...,None])+d[...,None]*copper
    B=np.cos(math.tau*U*102.)*np.cos(math.tau*V*62.)
    C=np.array([.316,.113,.060],np.float32)[None,None,:]*(1+.11*B+.09*a+.04*c)[...,None]
    D={SAGE:material(out,SAGE,R,.59+.046*a+.018*b,.0028*g+.0016*a,110.),
       CLAY:material(out,CLAY,C,.693+.039*B+.017*a,.0038*B+.0016*b,91.)}
    D[GLASS]=solid(GLASS,(.941,.924,.882),.079)
    i=D[GLASS].node_tree.nodes["Principled BSDF"].inputs
    i["Transmission Weight"].default_value=1.;i["IOR"].default_value=1.14
    i["Specular IOR Level"].default_value=.33
    for n,c,r,m in ((BLACK,(.009,.011,.012),.95,0.),(EDGE,(.037,.048,.040),.695,.10),
        (BRASS,(.468,.401,.294),.396,.66),(SOFT,(.100,.103,.090),.787,0.)):
        D[n]=solid(n,c,r,m)
    return D

def geometry(n,d,m,soft=False):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid source "+n)
    q.materials.append(m);q.uv_layers.new(name="Quiet Veil authored UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:f.material_index=0;f.use_smooth=soft
    b=bmesh.new();b.from_mesh(q);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(q);b.free();q.update()
    o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o)
    return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from main checkout")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    M=surfaces(out)
    for n,d in parts().items():geometry(n,d,M[OWN[n]],n==TAB)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
        export_normals=True,export_texcoords=True,export_apply=False)

def inspect(o,m,fmt):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=m or not o.data.uv_layers or {f.material_index for f in o.data.polygons}!={0}:
        raise ValueError("Wrong surface payload "+o.name)
    if fmt=="blend" and m in (SAGE,CLAY):
        im=[n.image for n in slots[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(im)<3 or not all(i.packed_file and min(i.size)>=2048 for i in im):raise ValueError("Missing packed PBR finish")
    if m==GLASS:
        q=next(n for n in slots[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED").inputs
        if q["Transmission Weight"].default_value<.94:raise ValueError("Optical material did not survive format")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    if any(not e.is_manifold or not e.is_contiguous for e in b.edges) or any(f.calc_area()<1.e-14 for f in b.faces) or b.calc_volume(signed=True)<=0:
        raise ValueError("Non-closed or degenerate shared part "+o.name)
    A=np.asarray([tuple(v.co) for v in b.verts])*1000.
    T=BVHTree.FromBMesh(b);b.free()
    return A,T

def cast(B,p,d,l):
    q,_,_,_=B.ray_cast(Vector(p)*.001,Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def mechanics(M):
    A,L=M[CORE]; F,T=M[FRONT]; R,Nn=M[BACK]
    if not WIDTH-.009<np.ptp(F[:,0])<WIDTH+.009 or not HEIGHT-.009<np.ptp(F[:,2])<HEIGHT+.009:
        raise ValueError("Display aperture not the designed 14 inch 16:10 format")
    if len(A)!=N*8 or not .559<np.max(R[:,1])-np.min(F[:,1])<.565:raise ValueError("Wrong louver count or stack gauge")
    x=np.unique(np.round(A[:,0],4))
    if len(x)!=N*2 or np.max(abs((x[1::2]-x[::2])-THICK))>.00025 or np.max(abs(np.diff(x[::2])-PITCH))>.00025:
        raise ValueError("Louver pitch and thickness not preserved")
    collar=M[RIM][1];rail=M[RAIL][1];tab=M[TAB][1]
    if not collar.overlap(T) or not collar.overlap(Nn) or not collar.overlap(rail) or not rail.overlap(tab):
        raise ValueError("Frame stack is not seated")
    for key,x0 in zip(SHOE,COUNTERX):
        p,j=M[key]
        if not j.overlap(rail) or not 1.087<p[:,1].max()<1.094:raise ValueError("Nonseated removable shoe")
        for x1 in (x0-22,x0,x0+22):
            q=cast(j,(x1,2.,COUNTERZ),(0.,-1.,0.),2.)
            if q is None or not 1.08<q[1]<1.10:raise ValueError("Non-coplanar screen mating face")
    for key in BUMPER:
        p,j=M[key]
        if not (j.overlap(Nn) or j.overlap(collar)) or not 1.031<p[:,1].max()<1.046:raise ValueError("Spacers not seated")
    if cast(tab,(118.55,-4.,103.45),(0.,1.,0.),8.) is not None or cast(tab,(118.55,-4.,105.79),(0.,1.,0.),8.) is None:
        raise ValueError("Missing through finger lift loop")
    clear=blocked=0
    for j in range(18,1039,45):
        x0=CENTERS[j]+.5*PITCH
        for z0 in (-77.,-51.,-26.,0.,26.,51.,77.):
            p=(x0,-.91,z0)
            if cast(L,p,(0.,1.,0.),1.90) is not None:raise ValueError("Normal path is inadvertently occluded")
            if cast(T,p,(0.,1.,0.),1.90) is None or cast(Nn,p,(0.,1.,0.),1.90) is None:
                raise ValueError("Optical skins incomplete")
            clear+=1
            for angle in (-48.,48.):
                a=math.radians(angle);p=(x0-math.tan(a)*(.91-DEPTH/2.),-.91,z0)
                if cast(L,p,(math.sin(a),math.cos(a),0.),2.20) is None:raise ValueError("Side path bypassed real black louvers")
                blocked+=1
    return clear,blocked,float(np.max(R[:,1])-np.min(F[:,1]))

def audit(out,fmt):
    sc=load(out,ASSET,fmt);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(O)!=set(OWN):raise ValueError("Unexpected proof fixture or missing part "+str(set(O)^set(OWN)))
    M={n:inspect(o,OWN[n],fmt) for n,o in O.items()}
    a,b,t=mechanics(M)
    d=dict(status="passed",format=fmt,parts=len(O),editable_louver_shells=N,normal_clear_rays=a,side_occluded_rays=b,
        skin_stack_thickness_mm=t,screen_fit_design="14-inch 16:10 geometry, demonstration cradle only",
        scope="Geometric louver sampling, not measured optical performance or security certification")
    with (out/("h443-audit-"+fmt+".json")).open("x",encoding="utf-8") as o:json.dump(d,o,indent=2)
    print(json.dumps(d),flush=True)

GLYPH={
 "A":("01110","10001","10001","11111","10001","10001","10001"),
 "D":("11110","10001","10001","10001","10001","10001","11110"),
 "E":("11111","10000","10000","11110","10000","10000","11111"),
 "G":("01110","10001","10000","10111","10001","10001","01111"),
 "I":("11111","00100","00100","00100","00100","00100","11111"),
 "L":("10000","10000","10000","10000","10000","10000","11111"),
 "M":("10001","11011","10101","10101","10001","10001","10001"),
 "N":("10001","11001","10101","10011","10001","10001","10001"),
 "O":("01110","10001","10001","10001","10001","10001","01110"),
 "R":("11110","10001","10001","11110","10100","10010","10001"),
 "S":("01111","10000","10000","01110","00001","00001","11110"),
 "T":("11111","00100","00100","00100","00100","00100","00100"),
 "U":("10001","10001","10001","10001","10001","10001","01110"),
 "V":("10001","10001","10001","10001","10001","01010","00100"),
}
def proof_screen():
    w,h=1100,688
    U,V=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
    pix=np.zeros((h,w,4),dtype=np.float32);pix[:,:,3]=1.
    pix[:,:,:3]=np.array([.650,.527,.321])[None,None,:]*(.93+.12*V+.021*np.cos(U*34)*np.cos(V*24))[...,None]
    def ink(mask,c):pix[mask,:3]=c
    def block(a,b,c,d,i):ink((U>a)&(U<b)&(V>c)&(V<d),i)
    def word(q,x,z,g,c):
        for j,t in enumerate(q):
            if t==" ":continue
            for i,r in enumerate(GLYPH[t]):
                for k,v in enumerate(r):
                    if v=="1":block(x+(j*6+k)*g,x+(j*6+k+.93)*g,z+(6-i)*g*w/h,z+(6.94-i)*g*w/h,c)
    dark=(.018,.052,.043);paper=(.859,.779,.587)
    block(.027,.973,.885,.965,dark)
    for x,c in ((.043,(.575,.243,.124)),(.060,(.637,.489,.170)),(.077,(.196,.427,.359))):
        ink((U-x)**2+(V-.924)**2*.42<.006**2,c)
    block(.047,.521,.109,.839,paper)
    block(.56,.953,.109,.839,(.076,.181,.155))
    word("STUDIO",.086,.708,.0088,dark)
    word("NOTES",.086,.598,.0088,dark)
    word("STUDIO NOTES",.103,.916,.0035,(.587,.647,.503))
    for i,(ww,c) in enumerate(((.38,(.254,.370,.280)),(.32,(.456,.456,.307)),(.35,(.423,.429,.278)),(.27,(.480,.469,.315)))):
        block(.086,.086+ww,.501-i*.070,.514-i*.070,c)
    for i,(c,a) in enumerate((((.523,.225,.134),.09),((.308,.471,.317),.215),((.193,.302,.395),.34))):
        block(a,a+.089,.166,.265,c)
    ink(((U-.755)/.143)**2+((V-.453)/.275)**2<1.,(.173,.384,.305))
    ink(((U-.806)/.057)**2+((V-.692)/.091)**2<1.,(.712,.396,.147))
    for k in range(8):
        z=.22+k*.057;x=.754+(.016 if k%2 else -.020)
        A=(U-x)*math.cos(.80)+(V-z)*(.49 if k%2 else -.49)
        B=(V-z)*math.cos(.80)-(U-x)*(.49 if k%2 else -.49)
        ink((A/.065)**2+(B/.027)**2<1.,(.509,.617,.339) if k%2 else (.289,.517,.382))
    ink((abs(U-.749)<.0048)&(V>.21)&(V<.69),(.678,.677,.388))
    word("MORNING",.637,.149,.0039,(.836,.779,.560))
    img=bpy.data.images.new("Temporary art Studio Notes original",width=w,height=h,alpha=False)
    img.pixels.foreach_set(pix.ravel());img.colorspace_settings.name="Linear Rec.709";img.update()
    M=solid("Photo only emissive graphite screen",(.049,.073,.064),.66)
    t=M.node_tree;n=t.nodes.new("ShaderNodeTexImage");n.image=img;n.interpolation="Linear"
    b=t.nodes["Principled BSDF"];t.links.new(n.outputs["Color"],b.inputs["Base Color"])
    t.links.new(n.outputs["Color"],b.inputs["Emission Color"]);b.inputs["Emission Strength"].default_value=1.28
    b.inputs["Specular IOR Level"].default_value=.12
    return M

LEAN=math.radians(-12.);OFFSET=(0.,31.2,118.7)

def screen_points(a,move=False):
    a=np.asarray(a)
    if move:
        phi=math.radians(3.7)
        A=a.copy()
        A[:,0]=a[:,0]*math.cos(phi)-a[:,2]*math.sin(phi)+1.5
        A[:,2]=a[:,0]*math.sin(phi)+a[:,2]*math.cos(phi)+43.
        A[:,1]-=9.
        a=A
    x,y,z=a.T
    C,S=math.cos(LEAN),math.sin(LEAN)
    return np.c_[x,C*y-S*z,S*y+C*z]+np.array(OFFSET)

def trans(move=False):
    zero=screen_points(np.zeros((1,3)),move)[0]*.001
    a=screen_points(np.eye(3),move)*.001
    return Matrix(((1000*(a[0,0]-zero[0]),1000*(a[1,0]-zero[0]),1000*(a[2,0]-zero[0]),zero[0]),
          (1000*(a[0,1]-zero[1]),1000*(a[1,1]-zero[1]),1000*(a[2,1]-zero[1]),zero[1]),
          (1000*(a[0,2]-zero[2]),1000*(a[1,2]-zero[2]),1000*(a[2,2]-zero[2]),zero[2]),(0.,0.,0.,1.)))

def chassis(zprof,cx=0.,cy=0.,typ="top"):
    A=[]
    for z,w,d,r in zprof:
        P=rr(w,d,r)+np.array([cx,cy])
        a=np.c_[P,np.full(len(P),z)]
        # Make the standard panel UV project onto XY for this temporary desktop base.
        A.append(a)
    return loft(A,False,typ)


def proof_reading_panel():
    """Photo-only textureless technical card; actual louver geometry still blocks the view."""
    M=solid("Supplement only lit warm Studio Notes backing",(.551,.458,.316),.72)
    q=M.node_tree.nodes["Principled BSDF"].inputs
    q["Emission Color"].default_value=(.551,.458,.316,1.);q["Emission Strength"].default_value=1.26
    q["Specular IOR Level"].default_value=.08
    return M

def proof_reading_art():
    colored={}
    inks={
      "header":((.058,.144,.094),.99),"paper":((.773,.693,.510),1.13),
      "ink":((.039,.060,.043),.86),"fern":((.139,.263,.172),.99),
      "shade":((.263,.421,.284),1.02),"sun":((.752,.373,.122),1.15),
      "sage":((.440,.574,.299),1.02),"ochre":((.710,.508,.235),1.04)}
    def fill(P,y,name):colored.setdefault(name,[]).append((P,y))
    def box(x,y,w,h,depth,k,r=.51):
        fill(rr(w,h,min(w,h,2*r)*.47)+[x+w/2,y+h/2],depth,k)
    def text(s,x,z,g,k):
        for j,t in enumerate(s):
            if t==" ":continue
            for i,a in enumerate(GLYPH[t]):
                for k0,v in enumerate(a):
                    if v=="1":box(x+(6*j+k0)*g,z+(6-i)*g,.88*g,.88*g,1.071,k,.14)
    box(-143.,69.,286.,17.,1.101,"header",1.8)
    box(-139.,-72.,145.,131.,1.101,"paper",1.85)
    box(16.,-72.,122.0,131.,1.101,"fern",1.85)
    for x,k in ((-135.,"sun"),(-128.,"ochre"),(-121.,"sage")):box(x,75.6,4.8,4.8,1.068,k,2.)
    text("STUDIO NOTES",-109.,74.,1.28,"paper")
    text("STUDIO",-123.,33.,3.04,"ink");text("NOTES",-123.,5.,3.04,"ink")
    for i,(w,k) in enumerate(((113.,"fern"),(89.,"shade"),(104.,"fern"),(78.,"shade"))):
        box(-121.,-10.5-i*8.2,w,2.28,1.074,k,.61)
    for i,k in enumerate(("sun","fern","ochre")):box(-120+i*38.1,-62.,27.6,11.,1.073,k,1.38)
    A=np.arange(88)*math.tau/88
    fill(np.c_[42.*np.cos(A)+77.,53.*np.sin(A)-.04],1.079,"shade")
    fill(np.c_[16.*np.cos(A)+106.,17.*np.sin(A)+38.9],1.065,"sun")
    for j in range(8):
        ti=(-1)**j*.54
        L=np.c_[20.5*np.cos(A),5.39*np.sin(A)]
        T=np.array(((math.cos(ti),-math.sin(ti)),(math.sin(ti),math.cos(ti))))
        fill(L@T.T+[74.4+(-1)**j*9.3,-53.+j*11.55],1.064-j*.00085,"sage" if j%2 else "ochre")
    box(74.01,-57.,2.13,87.5,1.052,"paper",.55)
    for name,rows in colored.items():
        G=[];F=[];U=[]
        for P,y in rows:
            a,b,c=loft([place(P,y),place(P,y+.006)])
            F.extend(tuple(v+len(G) for v in face) for face in b);G.extend(a);U.extend(c)
        n,c=inks[name]
        M=solid("Supplement only Studio Notes vector " + name,n,.69)
        q=M.node_tree.nodes["Principled BSDF"].inputs
        q["Emission Color"].default_value=(*n,1.);q["Emission Strength"].default_value=c
        q["Specular IOR Level"].default_value=.082
        o=geometry("Supplement only Studio Notes artwork " + name,(np.asarray(G),F,U),M)
        o.matrix_world=trans()

def ray_clear_skins(sc):
    """Optional visible-louver proof, neutral clear surface approximation for photos only."""
    p=solid("Supplement only neutral optical surface pass",(.95,.95,.95),.08)
    N=p.node_tree.nodes
    n=N.new("ShaderNodeBsdfTransparent")
    n.inputs["Color"].default_value=(.992,.986,.974,1.)
    p.node_tree.links.new(n.outputs["BSDF"],N["Material Output"].inputs["Surface"])
    for name in (FRONT,BACK):sc.objects[name].data.materials[0]=p

def fixture(mode):
    n=solid("Photo only pale oat laptop top and sidewalls",(.449,.352,.226),.54,.43)
    f=solid("Photo only warm graphite trim",(.046,.064,.060),.62)
    k=solid("Photo only charcoal low keyboard",(.102,.117,.101),.738)
    o=solid("Photo only nickel mount landing",(.281,.260,.203),.42,.45)
    reading=mode.endswith(("-read","-ray"))
    M=proof_reading_panel() if reading else proof_screen()
    pc=geometry("Photo only screen lid",loft([place(rr(w,h,r),y,0,3.02) for y,w,h,r in (
        (1.64,313.3,205.4,6.41),(2.84,315.,206.7,6.63),(6.62,315.4,207.0,6.73),
        (7.2,312.9,204.5,6.2))]),n)
    pc.matrix_world=trans()
    # Separate screen surface begins behind the two soft tabs and magnet shoe lands.
    A=rr(WIDTH-1.3,HEIGHT-1.2,3.37)
    # GLB-compatible mesh, but use screen-area UV (standard panel projection) for this photo only.
    d=loft([place(A,1.110),place(A,1.43)])
    pc=geometry("Photo only Studio Notes screen",d,M);pc.matrix_world=trans()
    if reading:proof_reading_art()
    for i,x in enumerate(COUNTERX):
        pc=geometry(f"Photo only demonstrator saddle land {i+1}",loft([place(rr(w,h,r),y,x,COUNTERZ) for w,h,r,y in (
          (53.33,3.46,1.47,1.143),(53.25,3.39,1.44,1.69))]),o)
        pc.matrix_world=trans()
    geometry("Photo only laptop base",chassis(((3.1,311.,208.,12.),(3.7,315.,212.,12.5),
         (9.6,316.8,214.,13.),(11.35,314.2,211.1,12.2)),0.,-63.),n)
    for i,(x,y) in enumerate(((-134.,-148.),(134.,-148.),(-134.,25.),(134.,25.))):
        geometry(f"Photo only laptop floor grip {i+1}",chassis(((0.,17.4,8.1,3.95),(.34,18.37,8.9,4.43),
                 (3.64,18.29,8.89,4.42),(3.98,17.8,8.44,4.15)),x,y),f)
    geometry("Photo only recessed keyboard bed",chassis(((10.80,284.,102.4,7.62),(11.72,282.6,101.3,7.17)),0.,-37.),f)
    for r in range(5):
        for j in range(14):
            if r==4 and 4<=j<=8:continue
            x=-130.+j*20.;y=3.94-r*19.3
            geometry(f"Photo only keyboard square {r}-{j}",chassis(((11.52,17.48,15.26,2.14),
                (12.91,18.38,16.18,2.37),(14.16,17.65,15.43,2.0)),x,y),k)
    geometry("Photo only space bar",chassis(((11.55,96.3,15.34,2.9),(12.83,97.9,16.54,3.28),(14.02,96.5,15.85,2.98)),-10.,-73.26),k)
    geometry("Photo only track pad",chassis(((11.31,112.3,54.2,4.03),(11.56,111.2,53.25,3.91)),0.,-120.5),f)
    hinge=rr(8.9,8.8,4.3)+[35.,12.07]
    geometry("Photo only laptop hinge axle",loft([np.c_[np.full(len(hinge),x),hinge] for x in (-138.,138.)]),k)

VIEWS={
 "hero":((.081418,-.534119,.335098),(-.002582,-.044119,.107098),.557),
 "face":((.029847,-.725403,.252545),(-.001153,-.037403,.108545),.467),
 "side":((.494517,-.307813,.258623),(-.012483,-.048813,.108623),.549),
 "control":((.494517,-.307813,.258623),(-.012483,-.048813,.108623),.549),
 "remove":((.238475,-.545951,.321544),(-.006525,-.042951,.120544),.615),
 "detail":((.180,-.382,.351),(.112,.040,.209),.128),
 "face-read":((.029847,-.725403,.252545),(-.001153,-.037403,.108545),.467),
 "side-read":((.494517,-.307813,.258623),(-.012483,-.048813,.108623),.549),
 "control-read":((.494517,-.307813,.258623),(-.012483,-.048813,.108623),.549),
 "face-ray":((.029847,-.725403,.252545),(-.001153,-.037403,.108545),.467),
 "side-ray":((.494517,-.307813,.258623),(-.012483,-.048813,.108623),.549),
}

def lights(sc):
    L=((( -.295,-.112,.569),19.4,.272,.172,(1.,.911,.800),(0.,.023,.097)),
       (( .284,-.362,.208),9.1,.160,.117,(.873,.948,1.),(.01,-.05,.098)),
       (( .284,.292,.391),11.5,.173,.205,(1.,.856,.716),(.046,.016,.074)))
    for o,(p,w,a,b,c,q) in zip([o for o in sc.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=sc.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.099,.128,.112,1.);B["Strength"].default_value=.42
    sc.view_settings.exposure=-.13
    G=bpy.data.materials.get("Temporary - matte gray")
    if G:G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.198,.173,.118,1.)

def render(out,fmt,view,w="1920",spp="72"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ASSET,fmt)
    for o in sc.objects:
        if o.name in OWN:
            o.matrix_world=trans(view=="remove")
            if view in ("control","control-read"):o.hide_render=True
    if view.endswith("-ray"):ray_clear_skins(sc)
    fixture(view)
    cam=studio(sc);lights(sc)
    p,t,s=VIEWS[view]
    cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.render.resolution_percentage=100
    sc.cycles.samples=int(spp);sc.cycles.transmission_bounces=12;sc.cycles.transparent_max_bounces=12;sc.cycles.max_bounces=15
    sc.render.image_settings.file_format="PNG";sc.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
